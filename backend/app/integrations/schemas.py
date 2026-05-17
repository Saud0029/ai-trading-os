from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ConnectionState(str, Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    ERROR = "error"
    DISABLED = "disabled"


class IntegrationStatus(BaseModel):
    name: str
    integration_type: str
    state: ConnectionState
    last_connected: Optional[datetime] = None
    last_event_at: Optional[datetime] = None
    error: Optional[str] = None
    events_received: int = 0
    reconnect_count: int = 0
    latency_ms: Optional[float] = None


class MarketTick(BaseModel):
    symbol: str
    price: float
    volume_24h: float
    price_change_pct: float
    high_24h: float
    low_24h: float
    timestamp: datetime
    source: str = "binance"


class TradingViewAlert(BaseModel):
    symbol: str
    action: str
    price: Optional[float] = None
    strategy: Optional[str] = None
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IntegrationEvent(BaseModel):
    event_id: str
    integration_name: str
    event_type: str
    payload: dict[str, Any]
    timestamp: datetime


class AllIntegrationsStatus(BaseModel):
    integrations: list[IntegrationStatus]
    market_feed_active: bool
    last_tick_at: Optional[datetime] = None
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
