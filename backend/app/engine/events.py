import asyncio
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Awaitable, Callable


class EventType(str, Enum):
    ORDER_SUBMITTED = "order.submitted"
    ORDER_FILLED = "order.filled"
    ORDER_REJECTED = "order.rejected"
    TRADE_OPENED = "trade.opened"
    TRADE_CLOSED = "trade.closed"
    POSITION_UPDATED = "position.updated"
    RISK_BREACH = "risk.breach"
    STRATEGY_STARTED = "strategy.started"
    STRATEGY_STOPPED = "strategy.stopped"
    STRATEGY_PAUSED = "strategy.paused"
    STRATEGY_SIGNAL = "strategy.signal"
    RISK_WARNING = "risk.warning"
    PNL_UPDATED = "pnl.updated"


@dataclass
class TradingEvent:
    event_type: EventType
    data: dict[str, Any]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))


Handler = Callable[[TradingEvent], Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: EventType, handler: Handler) -> None:
        self._subscribers[event_type.value].append(handler)

    async def publish(self, event: TradingEvent) -> None:
        handlers = self._subscribers.get(event.event_type.value, [])
        if handlers:
            await asyncio.gather(*[h(event) for h in handlers], return_exceptions=True)

    def clear(self) -> None:
        self._subscribers.clear()


event_bus = EventBus()
