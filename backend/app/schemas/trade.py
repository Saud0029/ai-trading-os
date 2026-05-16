import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class TradeOpen(BaseModel):
    symbol: str
    side: str
    entry_price: Decimal
    quantity: Optional[Decimal] = None
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    strategy_id: Optional[str] = None


class TradeClose(BaseModel):
    exit_price: Decimal


class TradeOut(BaseModel):
    id: uuid.UUID
    symbol: str
    side: str
    status: str
    entry_price: Decimal
    exit_price: Optional[Decimal]
    quantity: Decimal
    stop_loss: Optional[Decimal]
    take_profit: Optional[Decimal]
    realized_pnl: Optional[Decimal]
    commission: Decimal
    mode: str
    strategy_id: Optional[str]
    opened_at: Optional[datetime]
    closed_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}
