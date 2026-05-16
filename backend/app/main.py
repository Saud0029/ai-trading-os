import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401 — registers all ORM models including AIDecision, AILesson
import app.strategies  # noqa: F401 — triggers @register decorators for all strategy impls
from app.ai.manager import agent_manager
from app.api.router import api_router
from app.api.ws import broadcast_ai_channels, router as ws_router, setup_event_broadcasting
from app.core.config import settings
from app.core.database import init_ai_tables, init_db
from app.core.logging import configure_logging, logger
from app.core.redis import close_redis, get_redis


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging(debug=settings.DEBUG)
    setup_event_broadcasting()
    logger.info("startup", app=settings.APP_NAME, mode=settings.MODE, version=settings.VERSION)

    await init_db()
    await init_ai_tables()
    await get_redis()
    await agent_manager.start_all()
    ai_ws_task = asyncio.create_task(broadcast_ai_channels(), name="ai_ws_bridge")

    yield

    ai_ws_task.cancel()
    try:
        await ai_ws_task
    except asyncio.CancelledError:
        pass
    await agent_manager.stop_all()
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
