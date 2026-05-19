from __future__ import annotations

import asyncio
import json
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Optional

from app.ai.events import AIChannel
from app.ai.schemas.agent import AgentStatus
from app.ai.schemas.events import AgentEvent
from app.core.logging import logger
from app.core.redis import get_redis


class BaseAgent(ABC):
    name: str
    subscribe_channels: list[str] = []
    max_restarts: int = 5
    _heartbeat_interval: float = 15.0

    def __init__(self) -> None:
        self._state: str = "starting"
        self._last_heartbeat: datetime = datetime.now(timezone.utc)
        self._last_event_type: Optional[str] = None
        self._events_processed: int = 0
        self._errors: int = 0
        self._restart_count: int = 0
        self._stop_event: asyncio.Event = asyncio.Event()
        self._task: Optional[asyncio.Task] = None  # type: ignore[type-arg]

    # ── Lifecycle ──────────────────────────────────────────────────────────

    async def start(self) -> None:
        self._stop_event.clear()
        self._task = asyncio.create_task(self._run_with_restart(), name=self.name)

    async def stop(self) -> None:
        self._stop_event.set()
        self._state = "stopped"
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass

    # ── Core loop with restart protection ─────────────────────────────────

    async def _run_with_restart(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._state = "running"
                await self._run_loop()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                self._errors += 1
                self._restart_count += 1
                await self._emit_event(
                    "agent_failure",
                    {"error": str(exc), "restart_count": self._restart_count},
                    correlation_id="system",
                )
                logger.error(
                    "agent_failure",
                    agent=self.name,
                    error=str(exc),
                    restart_count=self._restart_count,
                )
                if self._restart_count >= self.max_restarts:
                    self._state = "degraded"
                    logger.warning("agent_degraded", agent=self.name)

                backoff = min(2 ** self._restart_count, 60)
                await asyncio.sleep(backoff)

    # ── Pub/sub loop ───────────────────────────────────────────────────────

    async def _run_loop(self) -> None:
        redis = await get_redis()

        if self.subscribe_channels:
            pubsub = redis.pubsub()
            await pubsub.subscribe(*self.subscribe_channels)
            heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            try:
                async for message in pubsub.listen():
                    if self._stop_event.is_set():
                        break
                    if message["type"] != "message":
                        continue
                    try:
                        data = json.loads(message["data"])
                        await self.handle_message(message["channel"], data)
                        self._events_processed += 1
                        self._last_event_type = data.get("event_type", "unknown")
                    except Exception as exc:
                        self._errors += 1
                        logger.error(
                            "agent_message_error",
                            agent=self.name,
                            channel=message["channel"],
                            error=str(exc),
                        )
            finally:
                heartbeat_task.cancel()
                await pubsub.unsubscribe(*self.subscribe_channels)
        else:
            # Timer-only agents (MarketScanner)
            heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            try:
                await self._timer_loop()
            finally:
                heartbeat_task.cancel()

    async def _timer_loop(self) -> None:
        """Override in timer-driven agents (no subscriptions)."""
        while not self._stop_event.is_set():
            await asyncio.sleep(1)

    # ── Heartbeat ──────────────────────────────────────────────────────────

    async def _heartbeat_loop(self) -> None:
        while not self._stop_event.is_set():
            await self._publish_status()
            self._last_heartbeat = datetime.now(timezone.utc)
            await asyncio.sleep(self._heartbeat_interval)

    async def _publish_status(self) -> None:
        status = self.get_status()
        await self.publish(AIChannel.AGENT_STATUS, status.model_dump(mode="json"))

    # ── Helpers ────────────────────────────────────────────────────────────

    async def publish(self, channel: str, payload: dict[str, Any]) -> None:
        redis = await get_redis()
        await redis.publish(channel, json.dumps(payload, default=str))

    async def _emit_event(
        self,
        event_type: str,
        payload: dict[str, Any],
        correlation_id: str,
    ) -> None:
        event = AgentEvent(
            event_id=str(uuid.uuid4()),
            agent_name=self.name,
            event_type=event_type,
            payload=payload,
            correlation_id=correlation_id,
            timestamp=datetime.now(timezone.utc),
        )
        self._last_event_type = event_type
        await self.publish(AIChannel.AGENT_EVENTS, event.model_dump(mode="json"))

        from app.ai.persistence.event_store import event_store
        enqueued = await event_store.save_event(event)
        if not enqueued:
            logger.debug(
                "event_enqueue_dropped",
                agent=self.name,
                event_type=event_type,
            )

    def get_status(self) -> AgentStatus:
        now = datetime.now(timezone.utc)
        age = (now - self._last_heartbeat).total_seconds()
        return AgentStatus(
            agent_name=self.name,
            state=self._state,  # type: ignore[arg-type]
            last_heartbeat=self._last_heartbeat,
            last_event_type=self._last_event_type,
            events_processed=self._events_processed,
            errors=self._errors,
            restart_count=self._restart_count,
            heartbeat_age_seconds=round(age, 1),
        )

    @abstractmethod
    async def handle_message(self, channel: str, data: dict[str, Any]) -> None: ...
