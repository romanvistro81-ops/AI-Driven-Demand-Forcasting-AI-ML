from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.ml.forecasting import forecast_product
from app.ml.predict import predict_product
from app.ml.train import train_product

router = APIRouter()


class TrainRequest(BaseModel):
    product_id: str


class TrainResponse(BaseModel):
    product_id: str
    mae: float
    model_version: str
    status: str


class ForecastRequest(BaseModel):
    product_id: str
    horizon_days: int = 30


class ForecastPoint(BaseModel):
    date: str
    predicted_units: float


class ForecastResponse(BaseModel):
    product_id: str
    horizon_days: int
    model_version: str
    mae: float | None
    forecast_result_id: int
    points: list[ForecastPoint]


class PredictRequest(BaseModel):
    product_id: str
    horizon_days: int = 30


class PredictPoint(BaseModel):
    day: str
    units: float
    lower: float
    upper: float


class PredictResponse(BaseModel):
    product_id: str
    forecasts: list[PredictPoint]
    reason: str
    mae: float | None


@router.post("/train", response_model=TrainResponse)
def train(payload: TrainRequest, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    product_id = (payload.product_id or "").strip()
    if not product_id:
        raise HTTPException(status_code=400, detail="product_id is required")

    try:
        result = train_product(db, product_id=product_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail="Training failed") from exc

    return {
        "product_id": result.product_id,
        "mae": result.mae,
        "model_version": result.model_version,
        "status": result.status,
    }


@router.post("/forecast", response_model=ForecastResponse)
def forecast(payload: ForecastRequest, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    product_id = (payload.product_id or "").strip()
    if not product_id:
        raise HTTPException(status_code=400, detail="product_id is required")

    try:
        result = forecast_product(db, product_id=product_id, horizon_days=int(payload.horizon_days))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail="Forecast failed") from exc

    return {
        "product_id": result.product_id,
        "horizon_days": result.horizon_days,
        "model_version": result.model_version,
        "mae": result.mae,
        "forecast_result_id": result.forecast_result_id,
        "points": [{"date": p.date.isoformat(), "predicted_units": p.predicted_units} for p in result.points],
    }


@router.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    product_id = (payload.product_id or "").strip()
    if not product_id:
        raise HTTPException(status_code=400, detail="product_id is required")

    try:
        result = predict_product(db, product_id=product_id, horizon_days=int(payload.horizon_days))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail="Prediction failed") from exc

    return {
        "product_id": result.product_id,
        "forecasts": [
            {
                "day": p.day.isoformat(),
                "units": p.units,
                "lower": p.lower,
                "upper": p.upper,
            }
            for p in result.forecasts
        ],
        "reason": result.reason,
        "mae": result.mae,
    }
