from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import structlog

from app.backtest.clock import SimulatedClock

logger = structlog.get_logger(__name__)
from app.backtest.schemas import (
    BacktestConfig,
    BacktestMetrics,
    EquityPoint,
    OHLCVBar,
    TradeRecord,
)
from app.strategies.base import Candle, Signal, StrategyConfig
from app.strategies.registry import get as get_strategy
import app.strategies  # noqa: F401 — triggers registry population


@dataclass
class _OpenPosition:
    strategy_id: str
    side: str
    fill_price: float
    size: float
    entry_time: datetime
    commission: float
    slippage_applied: float


@dataclass
class EngineResult:
    trades: list[TradeRecord] = field(default_factory=list)
    equity_curve: list[EquityPoint] = field(default_factory=list)
    metrics: BacktestMetrics | None = None


def run_single(
    bars: list[OHLCVBar],
    config: BacktestConfig,
    strategy_name: str,
    initial_capital: float,
    progress_callback: Any = None,   # optional: called with (bars_done, total_bars)
) -> EngineResult:
    """
    Synchronous candle replay for a single strategy.
    All heavy computation is CPU-bound so kept synchronous for use in asyncio.to_thread().
    """
    rng = random.Random(config.random_seed)
    clock = SimulatedClock(bars[0].open_time if bars else datetime.now(timezone.utc))

    # Instantiate strategy
    strategy_cls = get_strategy(strategy_name)
    strategy_config = StrategyConfig(
        strategy_id=f"backtest_{strategy_name}",
        impl=strategy_name,
        symbol=config.symbol,
        timeframe=config.timeframe,
        params=config.strategy_params,
    )
    strategy = strategy_cls(strategy_config)
    strategy.start()

    candle_window: deque[Candle] = deque(maxlen=200)
    equity = initial_capital
    open_position: _OpenPosition | None = None
    trades: list[TradeRecord] = []
    equity_curve: list[EquityPoint] = []
    peak_equity = equity
    max_drawdown_pct = 0.0
    max_drawdown_duration = 0
    current_drawdown_start = None

    # Session timezone
    tz = _parse_tz(config.timezone)

    total_bars = len(bars)
    print(
        f"[BACKTEST] run_single: entering bar loop"
        f" strategy={strategy_name} total_bars={total_bars}",
        flush=True,
    )
    for bar_index, bar in enumerate(bars):
        if bar_index % 100 == 0:
            # Mark-to-market: include open position value so progress reflects true equity
            mark_eq = equity + (open_position.size * bar.close if open_position is not None else 0.0)
            msg = (
                f"[BACKTEST] Replay progress"
                f" current_bar={bar_index}"
                f" total_bars={total_bars}"
                f" trades={len(trades)}"
                f" equity={round(mark_eq, 2)}"
            )
            print(msg, flush=True)
            logger.info(
                "[BACKTEST] Replay progress",
                current_bar=bar_index,
                total_bars=total_bars,
                trades=len(trades),
                equity=round(mark_eq, 2),
            )
            if progress_callback:
                progress_callback(bar_index, total_bars)

        clock.advance(bar)
        candle = Candle(
            timestamp=bar.open_time,
            open=Decimal(str(bar.open)),
            high=Decimal(str(bar.high)),
            low=Decimal(str(bar.low)),
            close=Decimal(str(bar.close)),
            volume=Decimal(str(bar.volume)),
        )
        candle_window.append(candle)

        # Warmup: feed candles but skip signals
        if bar_index < config.warmup_bars:
            continue

        # Session filter
        if not _in_session(bar.open_time, config.session_start, config.session_end, tz):
            continue

        # Get signal from strategy
        try:
            signal: Signal = strategy.analyze(list(candle_window))
        except Exception:
            continue

        if signal.action == "hold":
            pass
        elif signal.action == "buy" and open_position is None:
            # Size: use 95% of equity (leave room for commission)
            size = (equity * 0.95) / bar.close
            fill_price, size, commission = _simulate_fill(
                action="buy",
                close=bar.close,
                volume=bar.volume,
                size=size,
                config=config,
                rng=rng,
            )
            if fill_price > 0 and size > 0:
                cost = fill_price * size + commission
                equity -= cost
                open_position = _OpenPosition(
                    strategy_id=strategy_config.strategy_id,
                    side="long",
                    fill_price=fill_price,
                    size=size,
                    entry_time=bar.open_time,
                    commission=commission,
                    slippage_applied=abs(fill_price - bar.close),
                )
        elif signal.action == "sell" and open_position is not None:
            fill_price, size, commission = _simulate_fill(
                action="sell",
                close=bar.close,
                volume=bar.volume,
                size=open_position.size,
                config=config,
                rng=rng,
            )
            proceeds = fill_price * size - commission
            pnl = proceeds - (open_position.fill_price * open_position.size + open_position.commission)
            # Return exactly what the sale produced; entry cost was already deducted at buy time.
            # Previous formula added entry_fill*size + pnl = proceeds - entry_commission,
            # which double-charged the entry commission on every exit.
            equity += proceeds
            trade = TradeRecord(
                entry_time=open_position.entry_time,
                exit_time=bar.open_time,
                symbol=config.symbol,
                side=open_position.side,
                fill_price=open_position.fill_price,
                exit_price=fill_price,
                size=open_position.size,
                pnl=pnl,
                commission=commission + open_position.commission,
                slippage_applied=open_position.slippage_applied + abs(fill_price - bar.close),
                is_winner=pnl > 0,
            )
            trades.append(trade)
            open_position = None

        # Track equity curve and drawdown
        mark_equity = equity
        if open_position is not None:
            mark_equity += open_position.size * bar.close

        equity_curve.append(EquityPoint(ts=bar.open_time, equity=mark_equity, drawdown_pct=0.0))

        if mark_equity > peak_equity:
            peak_equity = mark_equity
            current_drawdown_start = None
        else:
            dd_pct = (peak_equity - mark_equity) / peak_equity * 100 if peak_equity > 0 else 0.0
            if dd_pct > max_drawdown_pct:
                max_drawdown_pct = dd_pct
            if current_drawdown_start is None:
                current_drawdown_start = bar_index
            duration = bar_index - current_drawdown_start
            if duration > max_drawdown_duration:
                max_drawdown_duration = duration
            if equity_curve:
                equity_curve[-1] = EquityPoint(ts=bar.open_time, equity=mark_equity, drawdown_pct=dd_pct)

    # Mark-to-market before forced close so the log reflects true portfolio value
    final_mark_eq = equity + (open_position.size * bars[-1].close if open_position is not None and bars else 0.0)
    print(
        f"[BACKTEST] Replay complete"
        f" total_bars={len(bars)}"
        f" trades={len(trades)}"
        f" final_equity={round(final_mark_eq, 2)}",
        flush=True,
    )
    logger.info(
        "[BACKTEST] Replay complete",
        total_bars=len(bars),
        trades=len(trades),
        final_equity=round(final_mark_eq, 2),
    )

    # Close any open position at last bar price
    if open_position is not None and bars:
        last_bar = bars[-1]
        pnl = (last_bar.close - open_position.fill_price) * open_position.size - open_position.commission
        # Return market value of the position; entry cost was already deducted at buy time.
        equity += last_bar.close * open_position.size
        trades.append(TradeRecord(
            entry_time=open_position.entry_time,
            exit_time=last_bar.open_time,
            symbol=config.symbol,
            side=open_position.side,
            fill_price=open_position.fill_price,
            exit_price=last_bar.close,
            size=open_position.size,
            pnl=pnl,
            commission=open_position.commission,
            slippage_applied=open_position.slippage_applied,
            is_winner=pnl > 0,
        ))

    result = EngineResult(trades=trades, equity_curve=equity_curve)
    return result


def run_portfolio(
    bars: list[OHLCVBar],
    config: BacktestConfig,
    progress_callback: Any = None,
) -> EngineResult:
    """
    Run N strategy instances on the same bar stream.
    Capital per strategy from config.capital_per_strategy.
    """
    strategy_names = config.strategies
    combined_trades: list[TradeRecord] = []
    combined_equity_curve: list[EquityPoint] = []

    # Run each strategy independently
    per_strategy_results = []
    for strategy_name in strategy_names:
        capital = config.capital_per_strategy.get(strategy_name, config.initial_capital / max(len(strategy_names), 1))
        result = run_single(bars, config, strategy_name, capital, progress_callback)
        per_strategy_results.append(result)
        combined_trades.extend(result.trades)

    # Merge equity curves by timestamp alignment
    if per_strategy_results and per_strategy_results[0].equity_curve:
        for i, pt in enumerate(per_strategy_results[0].equity_curve):
            total_equity = sum(
                r.equity_curve[i].equity if i < len(r.equity_curve) else 0.0
                for r in per_strategy_results
            )
            combined_equity_curve.append(EquityPoint(ts=pt.ts, equity=total_equity, drawdown_pct=0.0))

        # Recalculate drawdown on combined curve
        peak = 0.0
        for i, pt in enumerate(combined_equity_curve):
            if pt.equity > peak:
                peak = pt.equity
            dd = (peak - pt.equity) / peak * 100 if peak > 0 else 0.0
            combined_equity_curve[i] = EquityPoint(ts=pt.ts, equity=pt.equity, drawdown_pct=dd)

    return EngineResult(trades=combined_trades, equity_curve=combined_equity_curve)


def _simulate_fill(
    action: str,
    close: float,
    volume: float,
    size: float,
    config: BacktestConfig,
    rng: random.Random,
) -> tuple[float, float, float]:
    """Return (fill_price, size, commission)."""
    if action == "buy":
        fill_price = close * (1 + config.spread_bps / 10_000)
        fill_price += fill_price * config.slippage_bps / 10_000
    else:
        fill_price = close * (1 - config.spread_bps / 10_000)
        fill_price -= fill_price * config.slippage_bps / 10_000

    if config.partial_fill_enabled:
        size *= rng.uniform(0.6, 1.0)

    if config.market_impact_enabled and volume > 0:
        order_value = fill_price * size
        impact_factor = order_value / (volume * close)
        if action == "buy":
            fill_price *= (1 + impact_factor * 0.1)
        else:
            fill_price *= (1 - impact_factor * 0.1)

    commission = fill_price * size * config.commission_percent / 100
    return fill_price, size, commission


def _in_session(
    open_time: datetime,
    session_start: str | None,
    session_end: str | None,
    tz: Any,
) -> bool:
    """Return True if bar is within trading session (or no session filter configured)."""
    if not session_start or not session_end:
        return True
    local_time = open_time.astimezone(tz)
    start_h, start_m = map(int, session_start.split(":"))
    end_h, end_m = map(int, session_end.split(":"))
    bar_minutes = local_time.hour * 60 + local_time.minute
    start_minutes = start_h * 60 + start_m
    end_minutes = end_h * 60 + end_m
    return start_minutes <= bar_minutes < end_minutes


def _parse_tz(timezone_str: str) -> Any:
    try:
        return ZoneInfo(timezone_str)
    except (ZoneInfoNotFoundError, KeyError):
        return timezone.utc
