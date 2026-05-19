from __future__ import annotations

from datetime import datetime
from typing import Optional

import structlog
from sqlalchemy import text

from app.ai.persistence.event_writer import event_writer
from app.ai.schemas.events import AgentEvent
from app.core.database import SessionLocal, engine

logger = structlog.get_logger(__name__)


class EventStore:
    async def save_event(self, event: AgentEvent) -> bool:
        """Delegate to EventWriter queue. Returns True if enqueued, False if dropped."""
        return await event_writer.enqueue(event)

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


event_store = EventStore()
