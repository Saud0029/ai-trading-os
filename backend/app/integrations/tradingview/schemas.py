from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


class TradingViewWebhookPayload(BaseModel):
    """Expected JSON body from a TradingView alert webhook.

    TradingView alert message (JSON format):
        {
          "secret": "{{strategy.order.alert_message}}",
          "symbol": "BTCUSDT",
          "action": "buy",
          "price": 45000.00,
          "strategy": "EMA_Crossover",
          "message": "Optional context"
        }
    """

    secret: str
    symbol: str
    action: str  # buy | sell | close | alert
    price: Optional[float] = None
    strategy: Optional[str] = None
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TradingViewWebhookResponse(BaseModel):
    accepted: bool
    symbol: str
    action: str
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
