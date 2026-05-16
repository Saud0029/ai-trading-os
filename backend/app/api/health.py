import asyncio
import time
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.core.redis import get_redis

router = APIRouter(tags=["system"])


class ServiceStatus(BaseModel):
    status: str
    latency_ms: Optional[float] = None
    error: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    mode: str
    version: str
    services: dict[str, ServiceStatus]


async def _check_postgres() -> ServiceStatus:
    try:
        t0 = time.perf_counter()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return ServiceStatus(
            status="ok",
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
    except Exception as exc:
        return ServiceStatus(status="error", error=str(exc))


async def _check_redis() -> ServiceStatus:
    try:
        t0 = time.perf_counter()
        redis = await get_redis()
        await redis.ping()
        return ServiceStatus(
            status="ok",
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
    except Exception as exc:
        return ServiceStatus(status="error", error=str(exc))


@router.get("/health", response_model=HealthResponse, summary="System health check")
async def health_check() -> HealthResponse:
    postgres_status, redis_status = await asyncio.gather(
        _check_postgres(),
        _check_redis(),
    )

    services: dict[str, ServiceStatus] = {
        "postgres": postgres_status,
        "redis": redis_status,
    }

    overall = (
        "degraded"
        if any(s.status == "error" for s in services.values())
        else "ok"
    )

    return HealthResponse(
        status=overall,
        mode=settings.MODE,
        version=settings.VERSION,
        services=services,
    )
