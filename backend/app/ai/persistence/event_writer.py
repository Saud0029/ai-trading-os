from __future__ import annotations

import asyncio
import logging

import structlog
from sqlalchemy import text
from sqlalchemy.exc import InterfaceError, OperationalError

from app.ai.schemas.events import AgentEvent
from app.core.database import engine

# Use stdlib logger so pytest caplog can capture log records for this module.
_stdlib_logger = logging.getLogger(__name__)

logger = structlog.get_logger(__name__)

_QUEUE_MAXSIZE = 1000
_ENQUEUE_TIMEOUT = 0.1   # seconds grace period before dropping
_RETRY_ATTEMPTS = 3
_RETRY_BASE_DELAY = 0.05  # seconds; doubles each attempt


class EventWriter:
    """Single background writer for agent_events.

    Agents call enqueue(); one asyncio.Task drains the queue serially.
    Zero concurrent write contention on agent_events.
    """

    def __init__(self) -> None:
        self._queue: asyncio.Queue[AgentEvent] = asyncio.Queue(maxsize=_QUEUE_MAXSIZE)
        self._stop_event: asyncio.Event = asyncio.Event()
        self._overflow_warned: bool = False
        self.dropped_events: int = 0

    @property
    def queue_size(self) -> int:
        return self._queue.qsize()

    async def enqueue(self, event: AgentEvent) -> bool:
        """Enqueue event for writing. Returns False if queue is full after grace period."""
        try:
            await asyncio.wait_for(
                self._queue.put(event),
                timeout=_ENQUEUE_TIMEOUT,
            )
            return True
        except asyncio.TimeoutError:
            self.dropped_events += 1
            if not self._overflow_warned:
                _stdlib_logger.warning(
                    "event_writer_overflow",
                    extra={
                        "dropped_total": self.dropped_events,
                        "queue_size": self._queue.qsize(),
                    },
                )
                self._overflow_warned = True
            else:
                _stdlib_logger.debug(
                    "event_writer_overflow",
                    extra={
                        "dropped_total": self.dropped_events,
                    },
                )
            return False

    async def run(self) -> None:
        """Main drain loop — started via asyncio.create_task() in main.py."""
        while not self._stop_event.is_set() or not self._queue.empty():
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            await self._write_with_retry(event)
            self._queue.task_done()

    async def stop(self) -> None:
        """Signal stop and drain remaining events with 5-second timeout."""
        self._stop_event.set()
        try:
            await asyncio.wait_for(self._drain_remaining(), timeout=5.0)
        except asyncio.TimeoutError:
            _stdlib_logger.warning(
                "event_writer_drain_timeout",
                extra={"remaining": self._queue.qsize()},
            )

    async def _drain_remaining(self) -> None:
        while not self._queue.empty():
            event = self._queue.get_nowait()
            await self._write_with_retry(event)
            self._queue.task_done()

    async def _write_with_retry(self, event: AgentEvent) -> None:
        for attempt in range(_RETRY_ATTEMPTS):
            try:
                async with engine.begin() as conn:
                    await conn.execute(
                        text(
                            "INSERT INTO agent_events "
                            "(event_id, agent_name, event_type, payload, "
                            "correlation_id, created_at) "
                            "VALUES (:eid, :name, :etype, CAST(:payload AS jsonb), "
                            ":cid, :created_at)"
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
            except (OperationalError, InterfaceError) as exc:
                if attempt == _RETRY_ATTEMPTS - 1:
                    _stdlib_logger.warning(
                        "event_writer_insert_failed",
                        extra={
                            "event_id": event.event_id,
                            "agent_name": event.agent_name,
                            "error": str(exc),
                        },
                    )
                    return
                delay = _RETRY_BASE_DELAY * (2**attempt)
                await asyncio.sleep(delay)
            except Exception as exc:
                _stdlib_logger.warning(
                    "event_writer_insert_failed",
                    extra={
                        "event_id": event.event_id,
                        "agent_name": event.agent_name,
                        "error": str(exc),
                    },
                )
                return


event_writer = EventWriter()
