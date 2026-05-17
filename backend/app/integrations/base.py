from __future__ import annotations

import asyncio
import json
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Optional

from app.core.logging import logger
from app.core.redis import get_redis
from app.integrations.events import IntegrationChannel
from app.integrations.schemas import ConnectionState, IntegrationEvent, IntegrationStatus


class BaseIntegration(ABC):
    name: str
    integration_type: str

    def __init__(self) -> None:
        self._state: ConnectionState = ConnectionState.DISCONNECTED
        self._last_connected: Optional[datetime] = None
        self._last_event_at: Optional[datetime] = None
        self._error: Optional[str] = None
        self._events_received: int = 0
        self._reconnect_count: int = 0
        self._latency_ms: Optional[float] = None
        self._stop_event: asyncio.Event = asyncio.Event()
        self._task: Optional[asyncio.Task] = None  # type: ignore[type-arg]

    def is_configured(self) -> bool:
        """Return False to mark as disabled without cycling reconnects."""
        return True

    async def start(self) -> None:
        self._stop_event.clear()
        self._task = asyncio.create_task(
            self._run_with_reconnect(), name=f"integration_{self.name}"
        )

    async def stop(self) -> None:
        self._stop_event.set()
        await self.on_disconnect()
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        self._state = ConnectionState.DISCONNECTED

    async def _run_with_reconnect(self) -> None:
        if not self.is_configured():
            self._state = ConnectionState.DISABLED
            self._error = "not configured"
            logger.info("integration_disabled", integration=self.name)
            return

        while not self._stop_event.is_set():
            try:
                self._state = ConnectionState.CONNECTING
                await self.on_connect()
                self._state = ConnectionState.CONNECTED
                self._last_connected = datetime.now(timezone.utc)
                self._error = None
                self._reconnect_count = 0
                logger.info("integration_connected", integration=self.name)
                await self._emit_event("connected", {})
                await self._publish_status()
                await self.run()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                self._reconnect_count += 1
                self._error = str(exc)
                self._state = ConnectionState.ERROR
                logger.error(
                    "integration_error",
                    integration=self.name,
                    error=str(exc),
                    reconnect_count=self._reconnect_count,
                )
                await self._emit_event(
                    "error",
                    {"error": str(exc), "reconnect_count": self._reconnect_count},
                )
                await self._publish_status()
                if self._stop_event.is_set():
                    break
                backoff = min(2 ** min(self._reconnect_count, 6), 60)
                await asyncio.sleep(backoff)

        self._state = ConnectionState.DISCONNECTED

    async def on_connect(self) -> None:
        """Called before run(). Override to establish connection."""

    async def on_disconnect(self) -> None:
        """Called on stop. Override to close connection gracefully."""

    @abstractmethod
    async def run(self) -> None:
        """Main run loop. Must respect stop_event."""
        ...

    async def publish(self, channel: str, payload: dict[str, Any]) -> None:
        try:
            redis = await get_redis()
            await redis.publish(channel, json.dumps(payload, default=str))
        except Exception as exc:
            logger.warning(
                "integration_publish_failed", integration=self.name, error=str(exc)
            )

    async def _emit_event(self, event_type: str, payload: dict[str, Any]) -> None:
        event = IntegrationEvent(
            event_id=str(uuid.uuid4()),
            integration_name=self.name,
            event_type=event_type,
            payload=payload,
            timestamp=datetime.now(timezone.utc),
        )
        await self.publish(
            IntegrationChannel.INTEGRATION_EVENTS, event.model_dump(mode="json")
        )

    async def _publish_status(self) -> None:
        status = self.get_status()
        await self.publish(
            IntegrationChannel.CONNECTION_STATUS, status.model_dump(mode="json")
        )

    def _record_event(self) -> None:
        self._events_received += 1
        self._last_event_at = datetime.now(timezone.utc)

    def get_status(self) -> IntegrationStatus:
        return IntegrationStatus(
            name=self.name,
            integration_type=self.integration_type,
            state=self._state,
            last_connected=self._last_connected,
            last_event_at=self._last_event_at,
            error=self._error,
            events_received=self._events_received,
            reconnect_count=self._reconnect_count,
            latency_ms=self._latency_ms,
        )
