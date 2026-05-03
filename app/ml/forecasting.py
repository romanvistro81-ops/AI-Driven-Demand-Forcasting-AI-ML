from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from math import sqrt

import mlflow
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import ForecastResult, ModelRegistry, SaleRecord
from app.ml.features import FeatureConfig, feature_names


@dataclass(frozen=True)
class ForecastPoint:
    date: date
    predicted_units: float


@dataclass(frozen=True)
class ForecastOutput:
    product_id: str
    horizon_days: int
    model_version: str
    mae: float | None
    points: list[ForecastPoint]
    forecast_result_id: int


@dataclass(frozen=True)
class PredictedDemand:
    product_id: str
    horizon_days: int
    model_version: str
    mae: float | None
    points: list[ForecastPoint]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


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


def forecast_product(
    db: Session,
    *,
    product_id: str,
    horizon_days: int = 30,
    feature_config: FeatureConfig = FeatureConfig(),
) -> ForecastOutput:
    prediction = predict_demand(db, product_id=product_id, horizon_days=horizon_days, feature_config=feature_config)
    points = prediction.points

    forecast_payload = {
        "points": [{"date": p.date.isoformat(), "predicted_units": p.predicted_units} for p in points],
        "horizon_days": horizon_days,
        "model_version": prediction.model_version,
        "generated_at": _utcnow().isoformat(),
    }

    record = ForecastResult(
        product_id=product_id,
        horizon_days=horizon_days,
        payload_json=forecast_payload,
        mae=prediction.mae,
        model_version=prediction.model_version,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return ForecastOutput(
        product_id=product_id,
        horizon_days=horizon_days,
        model_version=prediction.model_version,
        mae=prediction.mae,
        points=points,
        forecast_result_id=int(record.id),
    )


def predict_demand(
    db: Session,
    *,
    product_id: str,
    horizon_days: int = 30,
    feature_config: FeatureConfig = FeatureConfig(),
) -> PredictedDemand:
    """Return iterative daily demand predictions without persisting ForecastResult."""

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

    fnames = feature_names(feature_config)
    points: list[ForecastPoint] = []

    all_dates = list(dates)
    all_y = list(series)
    last_date = all_dates[-1]

    for step in range(1, horizon_days + 1):
        next_date = last_date + timedelta(days=step)
        all_dates.append(next_date)
        all_y.append(0.0)  # placeholder; features use prior values only

        i = len(all_y) - 1
        if i < max_lb:
            raise ValueError("Not enough history to forecast")

        row = _feature_row(all_dates, all_y, i, feature_config)
        df = pd.DataFrame([row], columns=fnames)
        yhat = float(model.predict(df)[0])
        if yhat < 0:
            yhat = 0.0

        all_y[i] = yhat
        points.append(ForecastPoint(date=next_date, predicted_units=yhat))

    mae_value = float(registry.best_mae) if registry.best_mae is not None else None

    return PredictedDemand(
        product_id=product_id,
        horizon_days=horizon_days,
        model_version=str(registry.model_version),
        mae=mae_value,
        points=points,
    )
