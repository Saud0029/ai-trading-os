from decimal import Decimal

from app.engine.risk import RiskEngine


def _engine() -> RiskEngine:
    return RiskEngine(
        max_risk_per_trade=Decimal("0.02"),
        max_daily_loss=Decimal("0.05"),
        max_simultaneous_trades=10,
    )


def test_approves_valid_trade() -> None:
    result = _engine().check_new_trade(
        account_balance=Decimal("10000"),
        trade_risk_amount=Decimal("150"),
        daily_loss=Decimal("0"),
        open_trade_count=2,
    )
    assert result.approved


def test_rejects_max_simultaneous_trades() -> None:
    result = _engine().check_new_trade(
        account_balance=Decimal("10000"),
        trade_risk_amount=Decimal("100"),
        daily_loss=Decimal("0"),
        open_trade_count=10,
    )
    assert not result.approved
    assert result.reason is not None
    assert "simultaneous" in result.reason.lower()


def test_rejects_daily_loss_breach() -> None:
    result = _engine().check_new_trade(
        account_balance=Decimal("10000"),
        trade_risk_amount=Decimal("100"),
        daily_loss=Decimal("-500"),
        open_trade_count=1,
    )
    assert not result.approved
    assert result.reason is not None
    assert "daily" in result.reason.lower()


def test_rejects_trade_risk_too_high() -> None:
    result = _engine().check_new_trade(
        account_balance=Decimal("10000"),
        trade_risk_amount=Decimal("300"),
        daily_loss=Decimal("0"),
        open_trade_count=0,
    )
    assert not result.approved
    assert result.reason is not None
    assert "risk" in result.reason.lower()


def test_exactly_at_daily_limit_rejected() -> None:
    result = _engine().check_new_trade(
        account_balance=Decimal("10000"),
        trade_risk_amount=Decimal("100"),
        daily_loss=Decimal("-500"),
        open_trade_count=0,
    )
    assert not result.approved
