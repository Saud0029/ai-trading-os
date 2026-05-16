from decimal import Decimal

import pytest

import app.strategies  # noqa: F401
from app.strategies.base import Candle, Signal, StrategyConfig, StrategyState
from app.strategies.impls.rsi import RSIStrategy


def _cfg() -> StrategyConfig:
    return StrategyConfig(strategy_id="m_test", impl="rsi", symbol="BTC/USDT")


def _strategy() -> RSIStrategy:
    s = RSIStrategy(_cfg())
    s.start()
    return s


def test_initial_metrics_are_zero() -> None:
    s = _strategy()
    assert s.win_rate == 0.0
    assert s.profit_factor == 0.0
    assert s._total_trades == 0
    assert s._total_pnl == Decimal("0")


def test_win_rate_all_wins() -> None:
    s = _strategy()
    for _ in range(4):
        s.record_trade(Decimal("10"))
    assert s.win_rate == 1.0
    assert s._wins == 4


def test_win_rate_mixed() -> None:
    s = _strategy()
    s.record_trade(Decimal("10"))
    s.record_trade(Decimal("-5"))
    s.record_trade(Decimal("10"))
    assert s.win_rate == pytest.approx(2 / 3, rel=1e-4)


def test_profit_factor_all_wins() -> None:
    s = _strategy()
    s.record_trade(Decimal("50"))
    s.record_trade(Decimal("30"))
    assert s.profit_factor == float("inf")


def test_profit_factor_mixed() -> None:
    s = _strategy()
    s.record_trade(Decimal("60"))
    s.record_trade(Decimal("-20"))
    assert s.profit_factor == pytest.approx(3.0, rel=1e-4)


def test_max_drawdown_calculated() -> None:
    s = _strategy()
    s.record_trade(Decimal("100"))   # peak = 100
    s.record_trade(Decimal("-40"))   # trough = 60, dd = 40/100 = 0.4
    s.record_trade(Decimal("10"))
    assert float(s._max_drawdown) == pytest.approx(0.4, rel=1e-4)


def test_no_drawdown_on_pure_profit() -> None:
    s = _strategy()
    for _ in range(5):
        s.record_trade(Decimal("10"))
    assert s._max_drawdown == Decimal("0")


def test_sharpe_positive_for_consistent_profits() -> None:
    s = _strategy()
    for _ in range(10):
        s.record_trade(Decimal("5"))
    # All returns identical → std = 0 → sharpe = 0 (edge case)
    assert s.sharpe_ratio == 0.0


def test_sharpe_positive_for_varied_profits() -> None:
    s = _strategy()
    returns = [Decimal("10"), Decimal("8"), Decimal("12"), Decimal("9"), Decimal("11")]
    for r in returns:
        s.record_trade(r)
    assert s.sharpe_ratio > 0


def test_avg_trade() -> None:
    s = _strategy()
    s.record_trade(Decimal("30"))
    s.record_trade(Decimal("-10"))
    assert s.avg_trade == Decimal("10")


def test_get_metrics_structure() -> None:
    s = _strategy()
    s.record_trade(Decimal("20"))
    metrics = s.get_metrics()
    for key in (
        "strategy_id", "impl", "symbol", "state", "total_trades",
        "win_rate", "total_profit", "max_drawdown", "profit_factor",
        "sharpe_ratio", "avg_trade",
    ):
        assert key in metrics, f"'{key}' missing from metrics"
