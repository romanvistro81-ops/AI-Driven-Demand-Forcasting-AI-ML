from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.db.models import Inventory
from app.ml.simulate import simulate_disruption

router = APIRouter()


class SimulateRequest(BaseModel):
    product_id: str
    current_stock: float | None = None
    disruption_days: int


class ChartPoint(BaseModel):
    day: int
    stock: float


class SimulateResponse(BaseModel):
    stockout_day: int | None
    revenue_lost: float
    chart_data: list[ChartPoint]


@router.post("/simulate", response_model=SimulateResponse)
def simulate(payload: SimulateRequest, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    product_id = (payload.product_id or "").strip()
    if not product_id:
        raise HTTPException(status_code=400, detail="product_id is required")

    if payload.current_stock is None:
        inv = db.get(Inventory, product_id)
        if inv is None:
            raise HTTPException(status_code=400, detail="current_stock not provided and no inventory row exists")
        current_stock = float(inv.stock_on_hand)
    else:
        current_stock = float(payload.current_stock)

    try:
        result = simulate_disruption(
            db,
            product_id=product_id,
            current_stock=current_stock,
            disruption_days=int(payload.disruption_days),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail="Simulation failed") from exc

    return {
        "stockout_day": result.stockout_day,
        "revenue_lost": result.revenue_lost,
        "chart_data": [{"day": p.day, "stock": p.stock} for p in result.chart_data],
    }
