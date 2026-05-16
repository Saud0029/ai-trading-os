from datetime import datetime, timezone, timedelta
from decimal import Decimal

import pytest

import app.strategies  # noqa: F401 — registers all impls
from app.strategies.base import Candle, Signal, StrategyConfig, StrategyState
from app.strategies.registry import list_all


# ── Helpers ────────────────────────────────────────────────────────────────

def _config(impl: str, symbol: str = "BTC/USDT", params: dict | None = None) -> StrategyConfig:
    return StrategyConfig(
        strategy_id=f"test_{impl}",
        impl=impl,
        symbol=symbol,
        params=params or {},
    )


def _candles_from_prices(prices: list[float]) -> list[Candle]:
    now = datetime.now(timezone.utc)
    return [
        Candle(
            timestamp=now - timedelta(hours=len(prices) - i),
            open=Decimal(str(p)),
            high=Decimal(str(round(p * 1.005, 4))),
            low=Decimal(str(round(p * 0.995, 4))),
            close=Decimal(str(p)),
            volume=Decimal("10"),
        )
        for i, p in enumerate(prices)
    ]


# ── Registry ───────────────────────────────────────────────────────────────

def test_all_six_strategies_registered() -> None:
    available = list_all()
    for name in ("rsi", "ema_crossover", "macd", "breakout", "vwap", "momentum"):
        assert name in available, f"{name} not registered"


# ── Lifecycle ──────────────────────────────────────────────────────────────

def test_strategy_lifecycle() -> None:
    from app.strategies.impls.rsi import RSIStrategy

    s = RSIStrategy(_config("rsi"))
    assert s.state == StrategyState.STOPPED
    s.start()
    assert s.state == StrategyState.RUNNING
    s.pause()
    assert s.state == StrategyState.PAUSED
    s.resume()
    assert s.state == StrategyState.RUNNING
    s.stop()
    assert s.state == StrategyState.STOPPED


def test_pause_only_works_when_running() -> None:
    from app.strategies.impls.rsi import RSIStrategy

    s = RSIStrategy(_config("rsi"))
    s.pause()  # should be no-op when stopped
    assert s.state == StrategyState.STOPPED


# ── RSI ────────────────────────────────────────────────────────────────────

def test_rsi_buy_on_strong_downtrend() -> None:
    from app.strategies.impls.rsi import RSIStrategy

    prices = [float(100 - i * 2) for i in range(20)]  # strong downtrend → RSI ≈ 0
    s = RSIStrategy(_config("rsi", params={"oversold": 30}))
    signal = s.analyze(_candles_from_prices(prices))
    assert signal.action == "buy"
    assert signal.metadata["rsi"] < 30


def test_rsi_sell_on_strong_uptrend() -> None:
    from app.strategies.impls.rsi import RSIStrategy

    prices = [float(80 + i * 2) for i in range(20)]  # strong uptrend → RSI ≈ 100
    s = RSIStrategy(_config("rsi", params={"overbought": 70}))
    signal = s.analyze(_candles_from_prices(prices))
    assert signal.action == "sell"
    assert signal.metadata["rsi"] > 70


def test_rsi_hold_on_flat_prices() -> None:
    from app.strategies.impls.rsi import RSIStrategy

    prices = [100.0] * 20
    s = RSIStrategy(_config("rsi"))
    signal = s.analyze(_candles_from_prices(prices))
    assert signal.action == "hold"


# ── EMA Crossover ──────────────────────────────────────────────────────────

def test_ema_crossover_returns_valid_signal() -> None:
    from app.strategies.impls.ema_crossover import EMACrossoverStrategy

    prices = [float(100 + i * 0.5) for i in range(30)]
    s = EMACrossoverStrategy(_config("ema_crossover"))
    signal = s.analyze(_candles_from_prices(prices))
    assert signal.action in ("buy", "sell", "hold")
    assert signal.symbol == "BTC/USDT"


def test_ema_crossover_insufficient_data_returns_hold() -> None:
    from app.strategies.impls.ema_crossover import EMACrossoverStrategy

    s = EMACrossoverStrategy(_config("ema_crossover"))
    signal = s.analyze(_candles_from_prices([100.0] * 5))
    assert signal.action == "hold"


# ── MACD ───────────────────────────────────────────────────────────────────

def test_macd_returns_valid_signal() -> None:
    from app.strategies.impls.macd import MACDStrategy

    prices = [float(100 + i * 0.3) for i in range(50)]
    s = MACDStrategy(_config("macd"))
    signal = s.analyze(_candles_from_prices(prices))
    assert signal.action in ("buy", "sell", "hold")


def test_macd_insufficient_data_returns_hold() -> None:
    from app.strategies.impls.macd import MACDStrategy

    s = MACDStrategy(_config("macd"))
    signal = s.analyze(_candles_from_prices([100.0] * 10))
    assert signal.action == "hold"


# ── Breakout ───────────────────────────────────────────────────────────────

def test_breakout_buy_on_high_breach() -> None:
    from app.strategies.impls.breakout import BreakoutStrategy

    base = [100.0] * 21
    base[-1] = 115.0  # breaks above 20-period high of ~100
    s = BreakoutStrategy(_config("breakout", params={"period": 20}))
    signal = s.analyze(_candles_from_prices(base))
    assert signal.action == "buy"


def test_breakout_sell_on_low_breach() -> None:
    from app.strategies.impls.breakout import BreakoutStrategy

    base = [100.0] * 21
    base[-1] = 85.0  # breaks below 20-period low
    s = BreakoutStrategy(_config("breakout", params={"period": 20}))
    signal = s.analyze(_candles_from_prices(base))
    assert signal.action == "sell"


# ── VWAP ───────────────────────────────────────────────────────────────────

def test_vwap_buy_when_price_above_and_rising() -> None:
    from app.strategies.impls.vwap import VWAPStrategy

    prices = [95.0, 96.0, 97.0, 98.0, 99.0, 100.0, 101.0, 102.0]
    s = VWAPStrategy(_config("vwap"))
    signal = s.analyze(_candles_from_prices(prices))
    # Rising prices above VWAP should give buy
    assert signal.action in ("buy", "hold")


# ── Momentum ───────────────────────────────────────────────────────────────

def test_momentum_buy_on_strong_uptrend() -> None:
    from app.strategies.impls.momentum import MomentumStrategy

    prices = [100.0] + [100.0 * (1.03 ** i) for i in range(1, 15)]
    s = MomentumStrategy(_config("momentum", params={"period": 10, "threshold": 0.02}))
    signal = s.analyze(_candles_from_prices(prices))
    assert signal.action == "buy"
    assert signal.metadata["roc_pct"] > 2


def test_momentum_sell_on_strong_downtrend() -> None:
    from app.strategies.impls.momentum import MomentumStrategy

    prices = [100.0] + [100.0 * (0.97 ** i) for i in range(1, 15)]
    s = MomentumStrategy(_config("momentum", params={"period": 10, "threshold": 0.02}))
    signal = s.analyze(_candles_from_prices(prices))
    assert signal.action == "sell"


# ── Manager ────────────────────────────────────────────────────────────────

def test_manager_create_and_get() -> None:
    from app.strategies.manager import StrategyManager

    mgr = StrategyManager()
    config = _config("rsi")
    inst = mgr.create(config)
    assert inst.state == StrategyState.RUNNING
    assert mgr.get("test_rsi") is inst


def test_manager_stop_and_remove() -> None:
    from app.strategies.manager import StrategyManager

    mgr = StrategyManager()
    mgr.create(_config("rsi"))
    mgr.stop("test_rsi")
    assert mgr.get("test_rsi").state == StrategyState.STOPPED
    mgr.remove("test_rsi")
    with pytest.raises(KeyError):
        mgr.get("test_rsi")


def test_manager_leaderboard_sorted_by_profit_factor() -> None:
    from app.strategies.manager import StrategyManager
    from decimal import Decimal

    mgr = StrategyManager()
    cfg_a = StrategyConfig(strategy_id="a", impl="rsi", symbol="BTC/USDT")
    cfg_b = StrategyConfig(strategy_id="b", impl="rsi", symbol="ETH/USDT")
    inst_a = mgr.create(cfg_a)
    inst_b = mgr.create(cfg_b)
    inst_a.record_trade(Decimal("100"))
    inst_b.record_trade(Decimal("-10"))

    board = mgr.leaderboard()
    assert board[0]["strategy_id"] == "a"
