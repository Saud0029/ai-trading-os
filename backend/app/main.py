import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import Response

import app.models  # noqa: F401 — registers all ORM models
import app.strategies  # noqa: F401 — triggers @register decorators for all strategy impls
from app.ai.manager import agent_manager
from app.ai.persistence.event_writer import event_writer
from app.api.router import api_router
from app.api.ws import (
    broadcast_ai_channels,
    broadcast_integration_channels,
    router as ws_router,
    setup_event_broadcasting,
)
from app.core.config import settings
from app.core.database import init_db
from app.core.logging import configure_logging, logger
from app.core.redis import close_redis, get_redis
from app.engine.trading_loop import trading_loop
from app.integrations.manager import integration_manager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging(debug=settings.DEBUG)
    setup_event_broadcasting()
    logger.info(
        "startup",
        app=settings.APP_NAME,
        mode=settings.MODE,
        environment=settings.ENVIRONMENT,
        version=settings.VERSION,
    )

    await init_db()
    await get_redis()

    event_writer_task = asyncio.create_task(event_writer.run(), name="event_writer")

    trade_loop_task: asyncio.Task | None = None
    if settings.MODE != "backtest":
        await agent_manager.start_all()
        await integration_manager.start_all()
        trade_loop_task = asyncio.create_task(
            trading_loop.start(), name="trading_loop"
        )
    else:
        logger.info("agent startup skipped", mode=settings.MODE)

    ai_ws_task = asyncio.create_task(broadcast_ai_channels(), name="ai_ws_bridge")
    int_ws_task = asyncio.create_task(
        broadcast_integration_channels(), name="int_ws_bridge"
    )

    from app.backtest.data.live_recorder import run_live_recorder
    bt_recorder_task = asyncio.create_task(run_live_recorder(), name="bt_live_recorder")

    yield

    if trade_loop_task is not None:
        await trading_loop.stop()

    for task in (ai_ws_task, int_ws_task, bt_recorder_task):
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    if trade_loop_task is not None:
        trade_loop_task.cancel()
        try:
            await trade_loop_task
        except asyncio.CancelledError:
            pass

    if settings.MODE != "backtest":
        await integration_manager.stop_all()
        await agent_manager.stop_all()

    await event_writer.stop()
    event_writer_task.cancel()
    try:
        await event_writer_task
    except asyncio.CancelledError:
        pass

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
        "environment": settings.ENVIRONMENT,
        "docs": "/api/docs",
    }


@app.get("/metrics", include_in_schema=False)
async def prometheus_metrics() -> Response:
    import asyncio as _asyncio
    from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

    from app.ops.metrics import collect_system_metrics, update_prometheus_gauges

    metrics = await _asyncio.to_thread(collect_system_metrics)
    update_prometheus_gauges(metrics)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
