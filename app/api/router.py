from fastapi import APIRouter

from app.api import auth
from app.api import forecast
from app.api import inventory
from app.api import simulate
from app.api import upload

api_router = APIRouter()
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(forecast.router, tags=["forecast"])
api_router.include_router(inventory.router, tags=["inventory"])
api_router.include_router(simulate.router, tags=["simulate"])
api_router.include_router(upload.router, tags=["upload"])

