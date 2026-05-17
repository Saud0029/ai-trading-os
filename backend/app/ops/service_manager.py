from __future__ import annotations

import asyncio
import time
from datetime import UTC, datetime

from sqlalchemy import text

from app.core.database import engine
from app.core.redis import get_redis
from app.ops.schemas import OpsServiceStatus


async def _check_postgres() -> OpsServiceStatus:
    try:
        t0 = time.perf_counter()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return OpsServiceStatus(
            name="postgres",
            status="ok",
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            last_checked=datetime.now(UTC),
        )
    except Exception as exc:
        return OpsServiceStatus(
            name="postgres",
            status="error",
            error=str(exc),
            last_checked=datetime.now(UTC),
        )


async def _check_redis() -> OpsServiceStatus:
    try:
        t0 = time.perf_counter()
        redis = await get_redis()
        await redis.ping()
        return OpsServiceStatus(
            name="redis",
            status="ok",
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            last_checked=datetime.now(UTC),
        )
    except Exception as exc:
        return OpsServiceStatus(
            name="redis",
            status="error",
            error=str(exc),
            last_checked=datetime.now(UTC),
        )


async def check_all_services() -> list[OpsServiceStatus]:
    results = await asyncio.gather(
        _check_postgres(),
        _check_redis(),
    )
    return list(results)
