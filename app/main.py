from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine
from app.scheduler.lifecycle import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    start_scheduler()
    yield
    stop_scheduler()


def create_app() -> FastAPI:
    application = FastAPI(title="Demand Forecasting API", lifespan=lifespan)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix="/api")

    @application.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, __: Exception):
        return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})

    return application


app = create_app()
