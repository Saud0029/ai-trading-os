"""Tests for the backtest metrics computation."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.backtest.engine import EngineResult
from app.backtest.metrics import (
    _annualized_sharpe,
    _annualized_sortino,
    _compute_cagr,
    _compute_max_drawdown_duration,
    compute_metrics,
)
from app.backtest.schemas import BacktestConfig, EquityPoint, TradeRecord


def _make_config(**overrides) -> BacktestConfig:
    defaults = {
        "symbol": "BTCUSDT",
        "timeframe": "1h",
        "start_date": datetime(2023, 1, 1, tzinfo=timezone.utc),
        "end_date": datetime(2024, 1, 1, tzinfo=timezone.utc),  # 1 year
        "strategy": "rsi",
        "initial_capital": 10_000.0,
    }
    defaults.update(overrides)
    return BacktestConfig(**defaults)


def _make_trade(pnl: float, is_winner: bool | None = None) -> TradeRecord:
    return TradeRecord(
        entry_time=datetime(2023, 6, 1, tzinfo=timezone.utc),
        exit_time=datetime(2023, 6, 2, tzinfo=timezone.utc),
        symbol="BTCUSDT",
        side="long",
        fill_price=50_000.0,
        exit_price=50_000.0 + pnl * 10,
        size=0.1,
        pnl=pnl,
        commission=1.0,
        slippage_applied=0.5,
        is_winner=pnl > 0 if is_winner is None else is_winner,
    )


def _make_equity_curve(equities: list[float]) -> list[EquityPoint]:
    peak = 0.0
    points = []
    for i, eq in enumerate(equities):
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak * 100 if peak > 0 else 0.0
        ts = datetime(2023, 1, i + 1, tzinfo=timezone.utc)
        points.append(EquityPoint(ts=ts, equity=eq, drawdown_pct=dd))
    return points


class TestComputeMetrics:
    def test_no_trades_returns_zero_metrics(self):
        result = EngineResult(trades=[], equity_curve=_make_equity_curve([10_000.0]))
        config = _make_config()
        metrics = compute_metrics(result, config)
        assert metrics.total_trades == 0
        assert metrics.net_return_pct == 0.0
        assert metrics.win_rate_pct == 0.0

    def test_net_return_pct_positive(self):
        result = EngineResult(
            trades=[_make_trade(1000.0)],
            equity_curve=_make_equity_curve([10_000.0, 11_000.0]),
        )
        config = _make_config()
        metrics = compute_metrics(result, config)
        assert metrics.net_return_pct == pytest.approx(10.0, rel=0.01)

    def test_win_rate_fifty_percent(self):
        trades = [_make_trade(100.0), _make_trade(-100.0)]
        result = EngineResult(trades=trades, equity_curve=_make_equity_curve([10_000.0]))
        config = _make_config()
        metrics = compute_metrics(result, config)
        assert metrics.win_rate_pct == pytest.approx(50.0)

    def test_profit_factor_gt_one_with_winners(self):
        trades = [_make_trade(200.0), _make_trade(-100.0)]
        result = EngineResult(trades=trades, equity_curve=_make_equity_curve([10_000.0]))
        config = _make_config()
        metrics = compute_metrics(result, config)
        assert metrics.profit_factor == pytest.approx(2.0)

    def test_cagr_none_for_short_period(self):
        config = _make_config(
            start_date=datetime(2024, 1, 1, tzinfo=timezone.utc),
            end_date=datetime(2024, 6, 1, tzinfo=timezone.utc),  # < 1 year
        )
        result = EngineResult(trades=[], equity_curve=_make_equity_curve([10_000.0]))
        metrics = compute_metrics(result, config)
        assert metrics.cagr is None

    def test_max_drawdown_pct_correct(self):
        equities = [10_000.0, 12_000.0, 8_000.0, 9_000.0]
        result = EngineResult(trades=[], equity_curve=_make_equity_curve(equities))
        config = _make_config()
        metrics = compute_metrics(result, config)
        # Max drawdown: 12000 -> 8000 = 33.33%
        assert metrics.max_drawdown_pct == pytest.approx(33.33, abs=0.1)


class TestSharpe:
    def test_zero_std_returns_zero(self):
        returns = [0.01, 0.01, 0.01]
        assert _annualized_sharpe(returns, 8760) == 0.0

    def test_positive_returns_positive_sharpe(self):
        returns = [0.01, 0.02, 0.01, 0.015]
        sharpe = _annualized_sharpe(returns, 8760)
        assert sharpe > 0

    def test_insufficient_data_returns_zero(self):
        assert _annualized_sharpe([], 8760) == 0.0
        assert _annualized_sharpe([0.01], 8760) == 0.0


class TestCagr:
    def test_cagr_one_year_doubling(self):
        cagr = _compute_cagr(10_000.0, 20_000.0,
                              datetime(2023, 1, 1, tzinfo=timezone.utc),
                              datetime(2024, 1, 1, tzinfo=timezone.utc))
        assert cagr == pytest.approx(100.0, rel=0.01)

    def test_cagr_none_short_period(self):
        result = _compute_cagr(10_000.0, 11_000.0,
                               datetime(2024, 1, 1, tzinfo=timezone.utc),
                               datetime(2024, 6, 1, tzinfo=timezone.utc))
        assert result is None


class TestDrawdownDuration:
    def test_no_drawdown(self):
        curve = _make_equity_curve([10_000.0, 11_000.0, 12_000.0])
        assert _compute_max_drawdown_duration(curve) == 0

    def test_drawdown_duration_counts_bars(self):
        # Peak at bar 2 (12k), bars 3/4/5 all below peak → 3 drawdown bars
        curve = _make_equity_curve([10_000.0, 12_000.0, 11_000.0, 10_500.0, 11_500.0])
        duration = _compute_max_drawdown_duration(curve)
        assert duration == 3  # bars 3, 4, 5 are all below the 12k peak
