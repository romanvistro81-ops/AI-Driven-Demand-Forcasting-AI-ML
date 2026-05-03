from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.db.models import Inventory, Product

router = APIRouter()


class InventoryUpsertRequest(BaseModel):
    stock_on_hand: int


class InventoryResponse(BaseModel):
    product_id: str
    stock_on_hand: int
    updated_at: str


@router.get("/inventory/{product_id}", response_model=InventoryResponse)
def get_inventory(product_id: str, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    pid = (product_id or "").strip()
    if not pid:
        raise HTTPException(status_code=400, detail="product_id is required")

    row = db.get(Inventory, pid)
    if row is None:
        raise HTTPException(status_code=404, detail="Inventory not found")

    return {
        "product_id": row.product_id,
        "stock_on_hand": int(row.stock_on_hand),
        "updated_at": row.updated_at.isoformat(),
    }


@router.put("/inventory/{product_id}", response_model=InventoryResponse)
def upsert_inventory(
    product_id: str,
    payload: InventoryUpsertRequest,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    pid = (product_id or "").strip()
    if not pid:
        raise HTTPException(status_code=400, detail="product_id is required")

    if payload.stock_on_hand < 0:
        raise HTTPException(status_code=400, detail="stock_on_hand must be >= 0")

    product = db.get(Product, pid)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    row = db.get(Inventory, pid)
    if row is None:
        row = Inventory(product_id=pid, stock_on_hand=int(payload.stock_on_hand))
        db.add(row)
    else:
        row.stock_on_hand = int(payload.stock_on_hand)

    db.commit()
    db.refresh(row)

    return {
        "product_id": row.product_id,
        "stock_on_hand": int(row.stock_on_hand),
        "updated_at": row.updated_at.isoformat(),
    }
