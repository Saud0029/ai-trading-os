"""Tests for the backtesting engine (no DB or network required)."""
from __future__ import annotations

import random
from datetime import datetime, timezone

import pytest

import app.strategies  # noqa: F401 — populates registry
from app.backtest.engine import (
    EngineResult,
    _in_session,
    _simulate_fill,
    run_single,
)
from app.backtest.schemas import BacktestConfig, OHLCVBar


def _make_config(**overrides) -> BacktestConfig:
    defaults = {
        "symbol": "BTCUSDT",
        "timeframe": "1h",
        "start_date": datetime(2024, 1, 1, tzinfo=timezone.utc),
        "end_date": datetime(2024, 2, 1, tzinfo=timezone.utc),
        "strategy": "rsi",
        "initial_capital": 10_000.0,
        "warmup_bars": 5,
    }
    defaults.update(overrides)
    return BacktestConfig(**defaults)


def _make_bars(n: int = 100, base_price: float = 50_000.0) -> list[OHLCVBar]:
    bars = []
    for i in range(n):
        ts = datetime(2024, 1, 1, tzinfo=timezone.utc).replace(hour=i % 24, minute=0)
        # Alternate price slightly so RSI can generate signals
        price = base_price + (i % 10 - 5) * 100
        bars.append(OHLCVBar(
            symbol="BTCUSDT",
            timeframe="1h",
            open_time=ts,
            open=price,
            high=price * 1.001,
            low=price * 0.999,
            close=price,
            volume=100.0,
        ))
    return bars


class TestSimulateFill:
    def test_buy_adds_spread_and_slippage(self):
        config = _make_config(spread_bps=10.0, slippage_bps=5.0, commission_percent=0.1)
        rng = random.Random(42)
        fill_price, size, commission = _simulate_fill("buy", 100.0, 1000.0, 1.0, config, rng)
        assert fill_price > 100.0   # spread + slippage applied
        assert commission > 0.0

    def test_sell_subtracts_spread_and_slippage(self):
        config = _make_config(spread_bps=10.0, slippage_bps=5.0, commission_percent=0.1)
        rng = random.Random(42)
        fill_price_buy, _, _ = _simulate_fill("buy", 100.0, 1000.0, 1.0, config, rng)
        fill_price_sell, _, _ = _simulate_fill("sell", 100.0, 1000.0, 1.0, config, rng)
        assert fill_price_sell < fill_price_buy  # sell price is lower than buy price

    def test_partial_fill_reduces_size(self):
        config = _make_config(partial_fill_enabled=True)
        rng = random.Random(42)
        _, filled_size, _ = _simulate_fill("buy", 100.0, 1000.0, 1.0, config, rng)
        assert filled_size < 1.0

    def test_no_partial_fill_keeps_size(self):
        config = _make_config(partial_fill_enabled=False)
        rng = random.Random(42)
        _, filled_size, _ = _simulate_fill("buy", 100.0, 1000.0, 1.0, config, rng)
        assert filled_size == pytest.approx(1.0, rel=1e-6)

    def test_commission_formula(self):
        config = _make_config(spread_bps=0.0, slippage_bps=0.0, commission_percent=1.0)
        rng = random.Random(42)
        fill_price, size, commission = _simulate_fill("buy", 100.0, 1000.0, 1.0, config, rng)
        expected_commission = fill_price * size * 1.0 / 100
        assert commission == pytest.approx(expected_commission, rel=1e-9)


class TestSessionFilter:
    def test_bar_within_session(self):
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("UTC")
        open_time = datetime(2024, 1, 1, 10, 0, tzinfo=timezone.utc)  # 10:00 UTC
        assert _in_session(open_time, "09:30", "16:00", tz) is True

    def test_bar_outside_session(self):
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("UTC")
        open_time = datetime(2024, 1, 1, 17, 0, tzinfo=timezone.utc)  # 17:00 UTC
        assert _in_session(open_time, "09:30", "16:00", tz) is False

    def test_no_session_filter_always_true(self):
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("UTC")
        open_time = datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc)
        assert _in_session(open_time, None, None, tz) is True


class TestRunSingle:
    def test_returns_engine_result(self):
        config = _make_config()
        bars = _make_bars(60)
        result = run_single(bars, config, "rsi", 10_000.0)
        assert isinstance(result, EngineResult)
        assert isinstance(result.equity_curve, list)
        assert isinstance(result.trades, list)

    def test_warmup_respected(self):
        config = _make_config(warmup_bars=50)
        bars = _make_bars(60)
        result = run_single(bars, config, "rsi", 10_000.0)
        # Only 10 bars after warmup — may have 0 trades
        assert len(result.equity_curve) <= 10

    def test_equity_curve_has_drawdown(self):
        config = _make_config(warmup_bars=5)
        bars = _make_bars(100)
        result = run_single(bars, config, "rsi", 10_000.0)
        for pt in result.equity_curve:
            assert pt.drawdown_pct >= 0.0

    def test_reproducible_with_same_seed(self):
        config_a = _make_config(random_seed=42, partial_fill_enabled=True)
        config_b = _make_config(random_seed=42, partial_fill_enabled=True)
        bars = _make_bars(100)
        result_a = run_single(bars, config_a, "rsi", 10_000.0)
        result_b = run_single(bars, config_b, "rsi", 10_000.0)
        assert len(result_a.trades) == len(result_b.trades)

    def test_different_seeds_can_differ(self):
        config_a = _make_config(random_seed=1, partial_fill_enabled=True)
        config_b = _make_config(random_seed=999, partial_fill_enabled=True)
        bars = _make_bars(100)
        result_a = run_single(bars, config_a, "rsi", 10_000.0)
        result_b = run_single(bars, config_b, "rsi", 10_000.0)
        # With partial fills and different seeds, trade sizes may differ
        # Just verify both run without error
        assert result_a is not None
        assert result_b is not None
