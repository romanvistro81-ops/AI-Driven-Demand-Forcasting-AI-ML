from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select

from app.db.models import Product
from app.db.session import SessionLocal
from app.ml.train import train_product


def _run_retrain() -> None:
    db = SessionLocal()
    try:
        products = db.execute(select(Product.id)).scalars().all()
        for product_id in products:
            try:
                train_product(db, product_id=product_id)
            except Exception:
                # Best-effort job; continue with other products.
                continue
    finally:
        db.close()


def schedule_nightly_retrain(scheduler: AsyncIOScheduler) -> None:
    trigger = CronTrigger(hour=2, minute=0, timezone="UTC")
    scheduler.add_job(
        _run_retrain,
        trigger=trigger,
        id="nightly_retrain",
        replace_existing=True,
        max_instances=1,
    )
