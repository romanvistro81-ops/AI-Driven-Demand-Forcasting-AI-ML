from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Inventory, Product, SaleRecord


@dataclass(frozen=True)
class SalesRow:
    date: date
    product_id: str
    product_name: str
    units_sold: int
    unit_price: float


REQUIRED_COLUMNS = {"date", "product_id", "product_name", "units_sold", "unit_price"}


def _parse_date(value: str) -> date:
    value = (value or "").strip()
    return date.fromisoformat(value)


def _parse_int(value: str) -> int:
    value = (value or "").strip()
    return int(value)


def _parse_float(value: str) -> float:
    value = (value or "").strip()
    return float(value)


def parse_sales_csv(csv_text: str) -> list[SalesRow]:
    stream = io.StringIO(csv_text)
    reader = csv.DictReader(stream)

    if reader.fieldnames is None:
        raise ValueError("CSV missing header")

    normalized = {name.strip() for name in reader.fieldnames if name is not None}
    missing = REQUIRED_COLUMNS - normalized
    if missing:
        raise ValueError(f"CSV missing columns: {', '.join(sorted(missing))}")

    rows: list[SalesRow] = []
    errors: list[str] = []

    for idx, raw in enumerate(reader, start=2):
        try:
            raw_date = raw.get("date", "")
            raw_product_id = raw.get("product_id", "")
            raw_product_name = raw.get("product_name", "")
            raw_units = raw.get("units_sold", "")
            raw_unit_price = raw.get("unit_price", "")

            parsed_date = _parse_date(raw_date)
            product_id = str(raw_product_id).strip()
            product_name = str(raw_product_name).strip()
            units = _parse_int(str(raw_units))
            unit_price = _parse_float(str(raw_unit_price))

            if not product_id:
                raise ValueError("product_id is required")
            if not product_name:
                raise ValueError("product_name is required")
            if units < 0:
                raise ValueError("units_sold must be >= 0")
            if unit_price < 0:
                raise ValueError("unit_price must be >= 0")

            rows.append(
                SalesRow(
                    date=parsed_date,
                    product_id=product_id,
                    product_name=product_name,
                    units_sold=units,
                    unit_price=unit_price,
                )
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Row {idx}: {exc}")

    if errors:
        raise ValueError("; ".join(errors[:10]))

    if not rows:
        raise ValueError("CSV contained no data rows")

    return rows


def _upsert_products(db: Session, rows: list[SalesRow]) -> None:
    # SessionLocal uses autoflush=False, so flush pending rows before checking existing products.
    db.flush()
    product_map: dict[str, tuple[str, float]] = {}
    for r in rows:
        # last-seen name wins
        product_map[r.product_id] = (r.product_name, float(r.unit_price))

    existing = db.execute(select(Product).where(Product.id.in_(list(product_map.keys())))).scalars().all()
    existing_by_id = {p.id: p for p in existing}

    for pid, (name, unit_price) in product_map.items():
        existing_product = existing_by_id.get(pid)
        if existing_product is None:
            db.add(Product(id=pid, name=name, unit_price=float(unit_price)))
        else:
            if existing_product.name != name:
                existing_product.name = name
            if float(existing_product.unit_price) != float(unit_price):
                existing_product.unit_price = float(unit_price)


def _upsert_sale_records(db: Session, rows: list[SalesRow]) -> int:
    # Generic approach: upsert-by-select/update for portability (prototype scale).
    # Unique constraint (product_id, date) prevents duplicates.
    today = date.today()
    inventory_delta_by_product: dict[str, int] = {}
    imported = 0
    for r in rows:
        stmt = select(SaleRecord).where(SaleRecord.product_id == r.product_id, SaleRecord.date == r.date)
        existing = db.execute(stmt).scalars().first()
        if existing is None:
            db.add(
                SaleRecord(
                    product_id=r.product_id,
                    date=r.date,
                    units_sold=r.units_sold,
                    unit_price=float(r.unit_price),
                )
            )
            if r.date == today:
                inventory_delta_by_product[r.product_id] = inventory_delta_by_product.get(r.product_id, 0) + int(r.units_sold)
        else:
            if r.date == today:
                delta = int(r.units_sold) - int(existing.units_sold)
                if delta:
                    inventory_delta_by_product[r.product_id] = inventory_delta_by_product.get(r.product_id, 0) + delta
            existing.units_sold = r.units_sold
            existing.unit_price = float(r.unit_price)
        imported += 1

    # Keep inventory aligned with *today's* sales only.
    # Historical uploads often backfill data and shouldn't retroactively change current stock.
    # SessionLocal uses autoflush=False, so flush pending rows before checking/creating inventory.
    db.flush()
    for product_id, delta_units_sold in inventory_delta_by_product.items():
        inv = db.get(Inventory, product_id)
        if inv is None:
            inv = Inventory(product_id=product_id, stock_on_hand=0)
            db.add(inv)
        # Sales decrease stock; corrections (negative delta) increase stock.
        new_stock = int(inv.stock_on_hand) - int(delta_units_sold)
        inv.stock_on_hand = max(new_stock, 0)

    return imported


def process_sales_csv(db: Session, csv_text: str) -> dict:
    rows = parse_sales_csv(csv_text)

    unique_products = sorted({r.product_id for r in rows})
    response_product_id = unique_products[0] if len(unique_products) == 1 else "MULTI"

    _upsert_products(db, rows)
    rows_imported = _upsert_sale_records(db, rows)
    db.commit()

    return {"product_id": response_product_id, "rows_imported": rows_imported, "status": "success"}
