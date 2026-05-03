from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import SaleRecord
from app.ml.forecasting import predict_demand


@dataclass(frozen=True)
class ChartPoint:
    day: int
    stock: float


@dataclass(frozen=True)
class SimulationResult:
    stockout_day: int | None
    revenue_lost: float
    chart_data: list[ChartPoint]


def _fallback_daily_demand(db: Session, product_id: str, *, window_days: int = 7) -> float:
    stmt = (
        select(SaleRecord.units_sold)
        .where(SaleRecord.product_id == product_id)
        .order_by(SaleRecord.date.desc())
        .limit(int(window_days))
    )
    rows = [float(r[0]) for r in db.execute(stmt).all()]
    if not rows:
        raise ValueError(f"No sales history found for product_id={product_id}")
    return sum(rows) / len(rows)


def simulate_disruption(
    db: Session,
    *,
    product_id: str,
    current_stock: float,
    disruption_days: int,
    horizon_days: int = 30,
    daily_reorder_quantity: float = 50.0,
    unit_price: float = 1500.0,
) -> SimulationResult:
    """Simulate stock evolution under a supply disruption.

    Assumptions (prototype):
    - Demand is taken from the model forecast if available; otherwise a simple recent average.
    - No replenishment during the disruption window.
    - Immediately when the disruption ends, a single replenishment of `daily_reorder_quantity` arrives.
    - Stock decreases by daily demand.
    """

    if horizon_days <= 0 or horizon_days > 365:
        raise ValueError("horizon_days must be between 1 and 365")
    if disruption_days < 0 or disruption_days > horizon_days:
        raise ValueError("disruption_days must be between 0 and horizon_days")
    if current_stock < 0:
        raise ValueError("current_stock must be >= 0")

    demand: list[float]
    try:
        prediction = predict_demand(db, product_id=product_id, horizon_days=horizon_days)
        demand = [float(p.predicted_units) for p in prediction.points]
    except ValueError:
        avg = _fallback_daily_demand(db, product_id)
        demand = [float(avg) for _ in range(horizon_days)]

    stock = float(current_stock)
    chart: list[ChartPoint] = []
    stockout_day: int | None = None

    for day_idx in range(1, horizon_days + 1):
        if disruption_days > 0 and day_idx == disruption_days + 1:
            stock += float(daily_reorder_quantity)

        stock -= float(demand[day_idx - 1])
        chart.append(ChartPoint(day=day_idx, stock=stock))

        if stockout_day is None and stock <= 0:
            stockout_day = day_idx

    revenue_lost = 0.0
    if stockout_day is not None:
        # Prototype loss: assume all demand after stockout is lost.
        revenue_lost = float(sum(demand[stockout_day - 1 :]) * float(unit_price))

    return SimulationResult(stockout_day=stockout_day, revenue_lost=revenue_lost, chart_data=chart)
