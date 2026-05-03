from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from math import sqrt
from typing import Any

import mlflow
import xgboost as xgb
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import TimeSeriesSplit
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import ModelRegistry, SaleRecord
from app.ml.features import FeatureConfig, build_supervised_dataset


@dataclass(frozen=True)
class TrainResult:
    product_id: str
    mae: float
    model_version: str
    status: str


def _date_range(start: date, end: date) -> list[date]:
    days: list[date] = []
    current = start
    while current <= end:
        days.append(current)
        current += timedelta(days=1)
    return days


def _load_daily_series(db: Session, product_id: str) -> tuple[list[date], list[float]]:
    stmt = (
        select(SaleRecord.date, SaleRecord.units_sold)
        .where(SaleRecord.product_id == product_id)
        .order_by(SaleRecord.date.asc())
    )
    rows = db.execute(stmt).all()
    if not rows:
        raise ValueError(f"No sales history found for product_id={product_id}")

    by_date: dict[date, float] = {d: float(units) for d, units in rows}
    start = rows[0][0]
    end = rows[-1][0]

    dates = _date_range(start, end)
    y = [float(by_date.get(d, 0.0)) for d in dates]
    return dates, y


def _choose_splits(n_samples: int, requested: int) -> int:
    # TimeSeriesSplit requires n_splits >= 2 and < n_samples.
    max_possible = n_samples - 1
    chosen = min(requested, max_possible)
    if chosen < 2:
        raise ValueError("Not enough samples for TimeSeriesSplit")
    return chosen


def train_product(
    db: Session,
    *,
    product_id: str,
    horizon_days: int = 30,
    n_splits: int = 5,
    feature_config: FeatureConfig = FeatureConfig(),
    xgb_params: dict[str, Any] | None = None,
) -> TrainResult:
    """Train an XGBoost model for a single product with strict TimeSeriesSplit evaluation.

    Rules (per plan Step 5):
    - Daily resample with missing dates filled with 0
    - TimeSeriesSplit only (no random split)
    - Log every train() call to MLflow with MAE and model artifact
    - Promote only if MAE improves (per-product ModelRegistry)
    """

    dates, series = _load_daily_series(db, product_id)

    X, y, target_dates, feature_names = build_supervised_dataset(dates, series, config=feature_config)
    if not X:
        raise ValueError("Not enough history to build features (need >= max lag/rolling window)")

    n_samples = len(X)
    splits = _choose_splits(n_samples, n_splits)

    params: dict[str, Any] = {
        "objective": "reg:squarederror",
        "n_estimators": 400,
        "learning_rate": 0.05,
        "max_depth": 6,
        "subsample": 0.9,
        "colsample_bytree": 0.9,
        "reg_lambda": 1.0,
        "random_state": 42,
        "n_jobs": 0,
    }
    if xgb_params:
        params.update(xgb_params)

    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)

    with mlflow.start_run() as run:
        run_id = run.info.run_id
        model_version = run_id
        model_uri = f"runs:/{run_id}/model"

        mlflow.log_params(
            {
                "product_id": product_id,
                "horizon_days": horizon_days,
                "fill_missing": "zero",
                "time_series_split": True,
                "n_splits": splits,
                "feature_names": ",".join(feature_names),
                "lags": ",".join(str(v) for v in feature_config.lags),
                "rolling_windows": ",".join(str(v) for v in feature_config.rolling_windows),
                "include_trend": feature_config.include_trend,
                **{f"xgb_{k}": v for k, v in params.items()},
            }
        )

        # Cross-validated MAE
        tscv = TimeSeriesSplit(n_splits=splits)
        fold_mae: list[float] = []
        residuals: list[float] = []

        for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X), start=1):
            X_train = [X[i] for i in train_idx]
            y_train = [y[i] for i in train_idx]
            X_test = [X[i] for i in test_idx]
            y_test = [y[i] for i in test_idx]

            model = xgb.XGBRegressor(**params)
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)

            mae = float(mean_absolute_error(y_test, y_pred))
            fold_mae.append(mae)
            mlflow.log_metric(f"fold_mae_{fold_idx}", mae)
            residuals.extend(float(y_t - y_p) for y_t, y_p in zip(y_test, y_pred))

        mean_mae = float(sum(fold_mae) / len(fold_mae))
        mlflow.log_metric("mae", mean_mae)
        if residuals:
            resid_mean = float(sum(residuals) / len(residuals))
            resid_std = sqrt(sum((r - resid_mean) ** 2 for r in residuals) / len(residuals))
            mlflow.log_metric("resid_std", float(resid_std))

        # Final model trained on full dataset.
        final_model = xgb.XGBRegressor(**params)
        final_model.fit(X, y)

        # Log model artifact.
        mlflow.xgboost.log_model(final_model, artifact_path="model")

        # Promotion rule (per-product ModelRegistry)
        existing = db.get(ModelRegistry, product_id)
        promoted = False

        if existing is None:
            db.add(
                ModelRegistry(
                    product_id=product_id,
                    best_mae=mean_mae,
                    model_version=model_version,
                    model_uri=model_uri,
                )
            )
            promoted = True
        else:
            if mean_mae < float(existing.best_mae):
                existing.best_mae = mean_mae
                existing.model_version = model_version
                existing.model_uri = model_uri
                promoted = True

        db.commit()

        status = "promoted" if promoted else "not_promoted"
        return TrainResult(product_id=product_id, mae=mean_mae, model_version=model_version, status=status)
