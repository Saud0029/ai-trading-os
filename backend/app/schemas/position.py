import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class PositionOut(BaseModel):
    id: uuid.UUID
    symbol: str
    side: str
    quantity: Decimal
    avg_entry_price: Decimal
    current_price: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    mode: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
