import uuid
from decimal import Decimal

from app.engine.broker.base import BaseBroker, FillResult, OrderRequest

COMMISSION_RATE = Decimal("0.001")  # 0.1% taker fee


class PaperBroker(BaseBroker):
    """Simulates immediate fills at the given price. No exchange connection."""

    async def submit_order(self, request: OrderRequest) -> FillResult:
        commission = (request.fill_price * request.quantity * COMMISSION_RATE).quantize(
            Decimal("0.00000001")
        )
        return FillResult(
            order_id=str(uuid.uuid4()),
            symbol=request.symbol,
            side=request.side,
            filled_quantity=request.quantity,
            fill_price=request.fill_price,
            commission=commission,
            success=True,
        )

    async def close_position(
        self, symbol: str, quantity: Decimal, current_price: Decimal
    ) -> FillResult:
        commission = (current_price * quantity * COMMISSION_RATE).quantize(
            Decimal("0.00000001")
        )
        return FillResult(
            order_id=str(uuid.uuid4()),
            symbol=symbol,
            side="close",
            filled_quantity=quantity,
            fill_price=current_price,
            commission=commission,
            success=True,
        )
