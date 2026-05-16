from decimal import Decimal

import pytest

from app.engine.broker.base import OrderRequest
from app.engine.broker.paper import COMMISSION_RATE, PaperBroker


@pytest.mark.asyncio
async def test_fill_returns_success() -> None:
    broker = PaperBroker()
    fill = await broker.submit_order(
        OrderRequest(symbol="BTC/USDT", side="long", quantity=Decimal("0.1"), fill_price=Decimal("50000"))
    )
    assert fill.success
    assert fill.fill_price == Decimal("50000")
    assert fill.filled_quantity == Decimal("0.1")


@pytest.mark.asyncio
async def test_commission_calculation() -> None:
    broker = PaperBroker()
    fill = await broker.submit_order(
        OrderRequest(symbol="ETH/USDT", side="long", quantity=Decimal("1"), fill_price=Decimal("2000"))
    )
    expected = (Decimal("2000") * Decimal("1") * COMMISSION_RATE).quantize(Decimal("0.00000001"))
    assert fill.commission == expected


@pytest.mark.asyncio
async def test_close_position() -> None:
    broker = PaperBroker()
    fill = await broker.close_position("BTC/USDT", Decimal("0.1"), Decimal("51000"))
    assert fill.success
    assert fill.fill_price == Decimal("51000")
    assert fill.commission > 0


@pytest.mark.asyncio
async def test_order_id_is_unique() -> None:
    broker = PaperBroker()
    req = OrderRequest(symbol="BTC/USDT", side="long", quantity=Decimal("1"), fill_price=Decimal("50000"))
    f1 = await broker.submit_order(req)
    f2 = await broker.submit_order(req)
    assert f1.order_id != f2.order_id
