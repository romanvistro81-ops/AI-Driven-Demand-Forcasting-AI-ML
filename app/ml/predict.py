from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from math import sqrt

import mlflow
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import ModelRegistry, SaleRecord
from app.ml.features import FeatureConfig, feature_names


@dataclass(frozen=True)
class PredictPoint:
    day: date
    units: float
    lower: float
    upper: float


@dataclass(frozen=True)
class PredictOutput:
    product_id: str
    mae: float | None
    model_version: str
    forecasts: list[PredictPoint]
    reason: str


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


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _std(values: list[float]) -> float:
    mu = _mean(values)
    return sqrt(sum((v - mu) ** 2 for v in values) / len(values))


def _max_lookback(config: FeatureConfig) -> int:
    max_lb = 0
    if config.lags:
        max_lb = max(max_lb, max(config.lags))
    if config.rolling_windows:
        max_lb = max(max_lb, max(config.rolling_windows))
    return max_lb


def _feature_row(dates: list[date], y: list[float], i: int, config: FeatureConfig) -> list[float]:
    d = dates[i]
    row: list[float] = [
        float(d.weekday()),
        float(d.month),
        float(d.isocalendar().week),
    ]
    if config.include_trend:
        row.append(float(i))

    for lag in config.lags:
        row.append(float(y[i - lag]))

    for window in config.rolling_windows:
        window_values = [float(v) for v in y[i - window : i]]
        row.append(_mean(window_values))
        row.append(_std(window_values))

    return row


def _residual_std(model_version: str) -> float:
    try:
        run = mlflow.get_run(model_version)
    except Exception:  # noqa: BLE001
        return 0.0

    metrics = run.data.metrics if run else {}
    return float(metrics.get("resid_std", 0.0))


def _build_reason(model: object, df: pd.DataFrame, names: list[str]) -> str:
    try:
        import shap

        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(df)
        values = shap_values[0] if hasattr(shap_values, "__len__") else shap_values
        pairs = list(zip(names, values))
        pairs.sort(key=lambda p: abs(float(p[1])), reverse=True)
        top = pairs[:3]
        parts = [f"{name} ({float(val):+.2f})" for name, val in top]
        return "Top drivers: " + ", ".join(parts)
    except Exception:  # noqa: BLE001
        return "Top drivers: unavailable"


def predict_product(
    db: Session,
    *,
    product_id: str,
    horizon_days: int = 30,
    feature_config: FeatureConfig = FeatureConfig(),
) -> PredictOutput:
    if horizon_days <= 0 or horizon_days > 365:
        raise ValueError("horizon_days must be between 1 and 365")

    registry = db.get(ModelRegistry, product_id)
    if registry is None:
        raise ValueError(f"No trained model found for product_id={product_id}. Train first.")

    dates, series = _load_daily_series(db, product_id)

    max_lb = _max_lookback(feature_config)
    if len(series) <= max_lb:
        raise ValueError("Not enough history to forecast (need more data for lags/rolling windows)")

    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    model = mlflow.pyfunc.load_model(registry.model_uri)
    resid_std = _residual_std(str(registry.model_version))

    fnames = feature_names(feature_config)
    forecasts: list[PredictPoint] = []

    all_dates = list(dates)
    all_y = list(series)
    last_date = all_dates[-1]

    last_row: list[float] | None = None

    for step in range(1, horizon_days + 1):
        next_date = last_date + timedelta(days=step)
        all_dates.append(next_date)
        all_y.append(0.0)

        i = len(all_y) - 1
        if i < max_lb:
            raise ValueError("Not enough history to forecast")

        row = _feature_row(all_dates, all_y, i, feature_config)
        last_row = row
        df = pd.DataFrame([row], columns=fnames)
        yhat = float(model.predict(df)[0])
        if yhat < 0:
            yhat = 0.0

        all_y[i] = yhat

        lower = max(0.0, float(yhat - 1.96 * resid_std))
        upper = float(yhat + 1.96 * resid_std)

        forecasts.append(PredictPoint(day=next_date, units=yhat, lower=lower, upper=upper))

    last_df = pd.DataFrame([last_row], columns=fnames) if last_row is not None else pd.DataFrame()
    reason = _build_reason(model, last_df, fnames) if not last_df.empty else "Top drivers: unavailable"
    mae_value = float(registry.best_mae) if registry.best_mae is not None else None

    return PredictOutput(
        product_id=product_id,
        mae=mae_value,
        model_version=str(registry.model_version),
        forecasts=forecasts,
        reason=reason,
    )
