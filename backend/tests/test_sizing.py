from decimal import Decimal

from app.engine.sizing import calc_position_size


def test_basic_sizing() -> None:
    qty = calc_position_size(
        account_balance=Decimal("10000"),
        risk_pct=Decimal("0.02"),
        entry_price=Decimal("50000"),
        stop_loss_price=Decimal("49000"),
    )
    # risk = 200 / 1000 = 0.2
    assert qty == Decimal("0.20000000")


def test_short_side_sizing() -> None:
    qty = calc_position_size(
        account_balance=Decimal("10000"),
        risk_pct=Decimal("0.01"),
        entry_price=Decimal("2000"),
        stop_loss_price=Decimal("2100"),
    )
    # risk = 100 / 100 = 1.0
    assert qty == Decimal("1.00000000")


def test_zero_price_risk_returns_minimum() -> None:
    qty = calc_position_size(
        account_balance=Decimal("10000"),
        risk_pct=Decimal("0.02"),
        entry_price=Decimal("50000"),
        stop_loss_price=Decimal("50000"),
    )
    assert qty > 0
