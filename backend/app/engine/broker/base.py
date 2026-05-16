from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class OrderRequest:
    symbol: str
    side: str          # "long" | "short"
    quantity: Decimal
    fill_price: Decimal
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    strategy_id: Optional[str] = None


@dataclass
class FillResult:
    order_id: str
    symbol: str
    side: str
    filled_quantity: Decimal
    fill_price: Decimal
    commission: Decimal
    success: bool
    error: Optional[str] = None


class BaseBroker(ABC):
    @abstractmethod
    async def submit_order(self, request: OrderRequest) -> FillResult: ...

    @abstractmethod
    async def close_position(
        self, symbol: str, quantity: Decimal, current_price: Decimal
    ) -> FillResult: ...
