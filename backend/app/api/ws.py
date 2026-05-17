import json
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.logging import logger
from app.engine.events import EventType, TradingEvent, event_bus

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.append(ws)
        logger.info("ws_connected", total=len(self._connections))

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.remove(ws)
        logger.info("ws_disconnected", total=len(self._connections))

    async def broadcast(self, payload: dict[str, Any]) -> None:
        data = json.dumps(payload)
        dead: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections.remove(ws)

    @property
    def connection_count(self) -> int:
        return len(self._connections)


manager = ConnectionManager()


async def _broadcast_trading_event(event: TradingEvent) -> None:
    await manager.broadcast(
        {
            "event": event.event_type.value,
            "data": event.data,
            "ts": event.timestamp.isoformat(),
        }
    )


def setup_event_broadcasting() -> None:
    for event_type in EventType:
        event_bus.subscribe(event_type, _broadcast_trading_event)


async def broadcast_ai_channels() -> None:
    """Subscribe to Redis AI channels and forward events to WebSocket clients."""
    import asyncio
    import json

    from app.ai.events import AIChannel
    from app.core.redis import get_redis

    redis = await get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(AIChannel.AGENT_EVENTS, AIChannel.AGENT_STATUS)
    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            try:
                data = json.loads(message["data"])
                await manager.broadcast(
                    {"event": message["channel"], "data": data, "ts": data.get("timestamp", "")}
                )
            except Exception:
                pass
    except asyncio.CancelledError:
        pass
    finally:
        await pubsub.unsubscribe(AIChannel.AGENT_EVENTS, AIChannel.AGENT_STATUS)


async def broadcast_integration_channels() -> None:
    """Subscribe to Redis integration channels and forward to WebSocket clients."""
    import asyncio
    import json

    from app.core.redis import get_redis
    from app.integrations.events import IntegrationChannel

    channels = (
        IntegrationChannel.CONNECTION_STATUS,
        IntegrationChannel.INTEGRATION_EVENTS,
        IntegrationChannel.MARKET_TICK,
        IntegrationChannel.TRADINGVIEW_ALERT,
    )

    redis = await get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(*channels)
    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            try:
                data = json.loads(message["data"])
                await manager.broadcast(
                    {"event": message["channel"], "data": data, "ts": data.get("timestamp", "")}
                )
            except Exception:
                pass
    except asyncio.CancelledError:
        pass
    finally:
        await pubsub.unsubscribe(*channels)


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            await websocket.send_text(raw)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
