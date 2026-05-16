from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401 — registers Trade, Position, StrategyInstance with SQLAlchemy metadata
import app.strategies  # noqa: F401 — triggers @register decorators for all strategy impls
from app.api.router import api_router
from app.api.ws import router as ws_router, setup_event_broadcasting
from app.core.config import settings
from app.core.database import init_db
from app.core.logging import configure_logging, logger
from app.core.redis import close_redis, get_redis


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging(debug=settings.DEBUG)
    setup_event_broadcasting()
    logger.info("startup", app=settings.APP_NAME, mode=settings.MODE, version=settings.VERSION)

    await init_db()
    await get_redis()

    yield

    await close_redis()
    logger.info("shutdown", app=settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
app.include_router(ws_router)


@app.get("/", include_in_schema=False)
async def root() -> dict:
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "mode": settings.MODE,
        "docs": "/api/docs",
    }
