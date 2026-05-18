from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Optional

import structlog
from asyncpg import DeadlockDetectedError
from sqlalchemy import text

from app.ai.schemas.events import AgentEvent
from app.core.database import SessionLocal, engine

logger = structlog.get_logger(__name__)

_DEADLOCK_MAX_RETRIES = 3
_DEADLOCK_BASE_DELAY = 0.05  # seconds


class EventStore:
    async def save_event(self, event: AgentEvent) -> None:
        for attempt in range(_DEADLOCK_MAX_RETRIES):
            try:
                async with engine.begin() as conn:
                    await self._ensure_partition(conn, event.timestamp)
                    await conn.execute(
                        text(
                            "INSERT INTO agent_events "
                            "(event_id, agent_name, event_type, payload, correlation_id, created_at) "
                            "VALUES (:eid, :name, :etype, CAST(:payload AS jsonb), :cid, :created_at)"
                        ),
                        {
                            "eid": event.event_id,
                            "name": event.agent_name,
                            "etype": event.event_type,
                            "payload": event.model_dump_json(),
                            "cid": event.correlation_id,
                            "created_at": event.timestamp,
                        },
                    )
                return
            except DeadlockDetectedError:
                if attempt == _DEADLOCK_MAX_RETRIES - 1:
                    logger.warning(
                        "agent_events deadlock: dropping event after retries",
                        event_id=event.event_id,
                        agent_name=event.agent_name,
                        attempts=_DEADLOCK_MAX_RETRIES,
                    )
                    return
                delay = _DEADLOCK_BASE_DELAY * (2 ** attempt)
                logger.warning(
                    "agent_events deadlock: retrying",
                    event_id=event.event_id,
                    attempt=attempt + 1,
                    retry_in_seconds=delay,
                )
                await asyncio.sleep(delay)

    async def replay(
        self,
        from_ts: datetime,
        to_ts: datetime,
        agent_name: Optional[str] = None,
    ) -> list[AgentEvent]:
        async with SessionLocal() as db:
            sql = (
                "SELECT event_id, agent_name, event_type, payload, correlation_id, created_at "
                "FROM agent_events WHERE created_at >= :from_ts AND created_at <= :to_ts"
            )
            params: dict = {"from_ts": from_ts, "to_ts": to_ts}
            if agent_name:
                sql += " AND agent_name = :agent_name"
                params["agent_name"] = agent_name
            sql += " ORDER BY created_at ASC LIMIT 1000"

            rows = await db.execute(text(sql), params)
            return [
                AgentEvent(
                    event_id=r[0],
                    agent_name=r[1],
                    event_type=r[2],
                    payload=r[3],
                    correlation_id=r[4],
                    timestamp=r[5],
                )
                for r in rows.fetchall()
            ]

    async def cleanup(self, retention_days: int) -> int:
        async with engine.begin() as conn:
            result = await conn.execute(
                text(
                    "DELETE FROM agent_events "
                    "WHERE created_at < now() - make_interval(days => :days)"
                ),
                {"days": retention_days},
            )
            return result.rowcount  # type: ignore[return-value]

    async def _ensure_partition(self, conn: object, ts: datetime) -> None:
        year = ts.year
        month = ts.month
        if month == 12:
            next_year, next_month = year + 1, 1
        else:
            next_year, next_month = year, month + 1

        partition_name = f"agent_events_{year:04d}_{month:02d}"
        from_val = f"{year:04d}-{month:02d}-01"
        to_val = f"{next_year:04d}-{next_month:02d}-01"

        await conn.execute(  # type: ignore[union-attr]
            text(
                f"CREATE TABLE IF NOT EXISTS {partition_name} "  # noqa: S608
                f"PARTITION OF agent_events "
                f"FOR VALUES FROM ('{from_val}') TO ('{to_val}')"
            )
        )
        await conn.execute(  # type: ignore[union-attr]
            text(
                f"CREATE INDEX IF NOT EXISTS idx_{partition_name}_ts "  # noqa: S608
                f"ON {partition_name} (created_at, agent_name)"
            )
        )


event_store = EventStore()
