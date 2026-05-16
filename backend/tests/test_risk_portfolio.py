"""Phase 4 risk engine tests — portfolio calculator and extended checks."""
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from app.engine.risk import (
    MAX_DAILY_LOSS,
    MAX_PORTFOLIO_EXPOSURE,
    MAX_RISK_PER_TRADE,
    MAX_SIMULTANEOUS_TRADES,
    MAX_SYMBOL_EXPOSURE,
    PortfolioRiskCalculator,
    RiskEngine,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_trade(
    symbol: str = "BTC/USDT",
    side: str = "long",
    quantity: Decimal = Decimal("0.1"),
    entry_price: Decimal = Decimal("50000"),
    stop_loss: Decimal | None = Decimal("49000"),
    strategy_id: str | None = "rsi_BTC",
) -> MagicMock:
    t = MagicMock()
    t.symbol = symbol
    t.side = side
    t.quantity = quantity
    t.entry_price = entry_price
    t.stop_loss = stop_loss
    t.strategy_id = strategy_id
    return t


def make_position(
    symbol: str = "BTC/USDT",
    quantity: Decimal = Decimal("0.1"),
    current_price: Decimal = Decimal("50000"),
) -> MagicMock:
    p = MagicMock()
    p.symbol = symbol
    p.quantity = quantity
    p.current_price = current_price
    return p


BALANCE = Decimal("10000")
UNREALIZED = Decimal("0")
DAILY_PNL = Decimal("0")
calc = PortfolioRiskCalculator()


# ── Snapshot basics ───────────────────────────────────────────────────────────

def test_empty_portfolio_gives_max_score() -> None:
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[],
        positions=[],
    )
    assert snap.risk_score == 100
    assert snap.risk_level == "LOW"
    assert snap.open_trade_count == 0
    assert snap.open_risk_amount == Decimal("0")
    assert snap.total_exposure == Decimal("0")
    assert snap.warnings == []
    assert snap.alerts == []


def test_open_risk_calculated_correctly() -> None:
    # long: risk = (entry - sl) * qty = (50000 - 49000) * 0.1 = 100
    trade = make_trade()
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[trade],
        positions=[],
    )
    assert snap.open_risk_amount == Decimal("100")


def test_short_trade_open_risk() -> None:
    # short: risk = (sl - entry) * qty = (51000 - 50000) * 0.1 = 100
    trade = make_trade(side="short", entry_price=Decimal("50000"), stop_loss=Decimal("51000"))
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[trade],
        positions=[],
    )
    assert snap.open_risk_amount == Decimal("100")


def test_trade_without_stop_contributes_zero_open_risk() -> None:
    trade = make_trade(stop_loss=None)
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[trade],
        positions=[],
    )
    assert snap.open_risk_amount == Decimal("0")


def test_symbol_exposure_aggregated() -> None:
    pos = make_position(quantity=Decimal("0.1"), current_price=Decimal("50000"))
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[],
        positions=[pos],
    )
    assert "BTC/USDT" in snap.symbol_exposure
    assert snap.symbol_exposure["BTC/USDT"] == Decimal("5000")
    assert snap.total_exposure == Decimal("5000")


def test_strategy_trade_counts() -> None:
    t1 = make_trade(strategy_id="rsi_BTC")
    t2 = make_trade(strategy_id="rsi_BTC")
    t3 = make_trade(strategy_id="ema_ETH")
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[t1, t2, t3],
        positions=[],
    )
    assert snap.strategy_trade_counts["rsi_BTC"] == 2
    assert snap.strategy_trade_counts["ema_ETH"] == 1


def test_manual_trade_counted_under_manual_key() -> None:
    trade = make_trade(strategy_id=None)
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[trade],
        positions=[],
    )
    assert snap.strategy_trade_counts["_manual"] == 1


# ── Risk score ────────────────────────────────────────────────────────────────

def test_daily_loss_reduces_score() -> None:
    daily_pnl = -(BALANCE * MAX_DAILY_LOSS)
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=daily_pnl,
        open_trades=[],
        positions=[],
    )
    assert snap.risk_score <= 60


def test_max_trades_reduces_score() -> None:
    trades = [make_trade(stop_loss=None) for _ in range(MAX_SIMULTANEOUS_TRADES)]
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=trades,
        positions=[],
    )
    assert snap.risk_score <= 80


def test_risk_level_not_low_when_all_limits_maxed() -> None:
    trades = [make_trade(stop_loss=None) for _ in range(MAX_SIMULTANEOUS_TRADES)]
    daily_pnl = -(BALANCE * MAX_DAILY_LOSS)
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=daily_pnl,
        open_trades=trades,
        positions=[],
    )
    assert snap.risk_level in ("MEDIUM", "HIGH", "CRITICAL")


# ── Warnings and alerts ───────────────────────────────────────────────────────

def test_daily_loss_warning_at_80_pct() -> None:
    daily_pnl = -(BALANCE * Decimal("0.04"))
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=daily_pnl,
        open_trades=[],
        positions=[],
    )
    assert any("daily" in w.lower() for w in snap.warnings)
    assert snap.alerts == []


def test_daily_loss_alert_at_limit() -> None:
    daily_pnl = -(BALANCE * MAX_DAILY_LOSS)
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=daily_pnl,
        open_trades=[],
        positions=[],
    )
    assert any("daily" in a.lower() for a in snap.alerts)


def test_portfolio_exposure_warning() -> None:
    # 65% exposure is > 80% of 80% limit (64%) → warning
    pos = make_position(quantity=Decimal("1"), current_price=Decimal("6500"))
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[],
        positions=[pos],
    )
    assert any("exposure" in w.lower() for w in snap.warnings)


def test_portfolio_exposure_alert() -> None:
    # 85% exposure exceeds 80% portfolio limit → alert
    pos = make_position(quantity=Decimal("1"), current_price=Decimal("8500"))
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[],
        positions=[pos],
    )
    assert any("exposure" in a.lower() for a in snap.alerts)


def test_symbol_exposure_warning() -> None:
    # 25% > 80% of 30% symbol limit (24%) → warning
    pos = make_position(quantity=Decimal("1"), current_price=Decimal("2500"))
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[],
        positions=[pos],
    )
    assert any("BTC/USDT" in w for w in snap.warnings)


def test_symbol_exposure_alert() -> None:
    # 35% exceeds 30% symbol limit → alert
    pos = make_position(quantity=Decimal("1"), current_price=Decimal("3500"))
    snap = calc.compute_snapshot(
        account_balance=BALANCE,
        unrealized_pnl=UNREALIZED,
        daily_pnl=DAILY_PNL,
        open_trades=[],
        positions=[pos],
    )
    assert any("BTC/USDT" in a for a in snap.alerts)


# ── Extended RiskEngine checks ────────────────────────────────────────────────

def test_engine_strategy_limit_blocks_trade() -> None:
    engine = RiskEngine()
    result = engine.check_new_trade(
        BALANCE,
        Decimal("100"),
        Decimal("0"),
        5,
        strategy_open_count=3,
        strategy_max_trades=3,
    )
    assert not result.approved
    assert "strategy max trades" in result.reason.lower()


def test_engine_symbol_exposure_blocks_trade() -> None:
    engine = RiskEngine()
    pos = make_position(quantity=Decimal("1"), current_price=Decimal("3500"))  # 35% of 10k
    result = engine.check_new_trade(
        BALANCE,
        Decimal("100"),
        Decimal("0"),
        1,
        symbol="BTC/USDT",
        positions=[pos],
    )
    assert not result.approved
    assert "symbol exposure" in result.reason.lower()


def test_engine_portfolio_exposure_blocks_trade() -> None:
    engine = RiskEngine()
    pos = make_position(quantity=Decimal("1"), current_price=Decimal("8500"))  # 85% of 10k
    result = engine.check_new_trade(
        BALANCE,
        Decimal("100"),
        Decimal("0"),
        1,
        positions=[pos],
    )
    assert not result.approved
    assert "portfolio exposure" in result.reason.lower()


def test_engine_warnings_collected_on_approved_trade() -> None:
    engine = RiskEngine()
    # 1.7% trade risk > 80% of 2% limit → warning but approved
    result = engine.check_new_trade(
        BALANCE,
        Decimal("170"),
        Decimal("0"),
        1,
    )
    assert result.approved
    assert len(result.warnings) > 0


def test_engine_backward_compatible_no_new_args() -> None:
    engine = RiskEngine()
    result = engine.check_new_trade(BALANCE, Decimal("100"), Decimal("0"), 1)
    assert result.approved
    assert result.warnings == []
