from __future__ import annotations

import math
from datetime import datetime, timezone

from app.backtest.engine import EngineResult
from app.backtest.schemas import BacktestConfig, BacktestMetrics

_TIMEFRAME_BARS_PER_YEAR = {
    "1m": 525_600,
    "5m": 105_120,
    "15m": 35_040,
    "1h": 8_760,
    "4h": 2_190,
    "1d": 365,
}


def compute_metrics(result: EngineResult, config: BacktestConfig) -> BacktestMetrics:
    """Compute all performance metrics from a completed engine result."""
    trades = result.trades
    equity_curve = result.equity_curve
    initial_capital = config.initial_capital

    final_equity = equity_curve[-1].equity if equity_curve else initial_capital
    total_trades = len(trades)

    # Return series
    returns = [t.pnl / initial_capital for t in trades]

    # Net return
    net_return_pct = (final_equity - initial_capital) / initial_capital * 100

    # Win stats
    winning_trades = [t for t in trades if t.pnl > 0]
    losing_trades = [t for t in trades if t.pnl <= 0]
    win_rate_pct = len(winning_trades) / total_trades * 100 if total_trades > 0 else 0.0

    gross_profit = sum(t.pnl for t in winning_trades)
    gross_loss = abs(sum(t.pnl for t in losing_trades))
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (float("inf") if gross_profit > 0 else 0.0)

    avg_trade = sum(t.pnl for t in trades) / total_trades if total_trades > 0 else 0.0
    largest_win = max((t.pnl for t in trades), default=0.0)
    largest_loss = min((t.pnl for t in trades), default=0.0)

    # Drawdown from equity curve
    max_drawdown_pct = max((p.drawdown_pct for p in equity_curve), default=0.0)

    # Drawdown duration
    max_dd_duration = _compute_max_drawdown_duration(equity_curve)

    # Sharpe (annualized)
    bars_per_year = _TIMEFRAME_BARS_PER_YEAR.get(config.timeframe, 8760)
    sharpe = _annualized_sharpe(returns, bars_per_year)
    sortino = _annualized_sortino(returns, bars_per_year)

    # CAGR — None when the backtest window is shorter than one year
    cagr = _compute_cagr(initial_capital, final_equity, config.start_date, config.end_date)

    # Calmar uses cagr; fall back to 0.0 when cagr is unavailable
    cagr_for_calmar = cagr if cagr is not None else 0.0
    calmar = (cagr_for_calmar / max_drawdown_pct) if max_drawdown_pct > 0 else 0.0

    # Recovery factor
    recovery_factor = (net_return_pct / max_drawdown_pct) if max_drawdown_pct > 0 else 0.0

    return BacktestMetrics(
        net_return_pct=round(net_return_pct, 4),
        sharpe_ratio=round(sharpe, 4),
        sortino_ratio=round(sortino, 4),
        calmar_ratio=round(calmar, 4),
        max_drawdown_pct=round(max_drawdown_pct, 4),
        max_drawdown_duration_bars=max_dd_duration,
        win_rate_pct=round(win_rate_pct, 4),
        profit_factor=round(min(profit_factor, 9999.0), 4),
        total_trades=total_trades,
        avg_trade=round(avg_trade, 4),
        largest_win=round(largest_win, 4),
        largest_loss=round(largest_loss, 4),
        recovery_factor=round(recovery_factor, 4),
        cagr=round(cagr, 4) if cagr is not None else None,
        initial_capital=initial_capital,
        final_equity=round(final_equity, 4),
    )


def _annualized_sharpe(returns: list[float], bars_per_year: int) -> float:
    if len(returns) < 2:
        return 0.0
    n = len(returns)
    mean = sum(returns) / n
    variance = sum((r - mean) ** 2 for r in returns) / (n - 1)
    std = math.sqrt(variance)
    if std == 0:
        return 0.0
    return (mean / std) * math.sqrt(bars_per_year)


def _annualized_sortino(returns: list[float], bars_per_year: int) -> float:
    if len(returns) < 2:
        return 0.0
    n = len(returns)
    mean = sum(returns) / n
    downside = [r for r in returns if r < 0]
    if not downside:
        return float("inf") if mean > 0 else 0.0
    downside_variance = sum(r ** 2 for r in downside) / len(downside)
    downside_std = math.sqrt(downside_variance)
    if downside_std == 0:
        return 0.0
    return (mean / downside_std) * math.sqrt(bars_per_year)


def _compute_cagr(
    initial_capital: float,
    final_equity: float,
    start_date: datetime,
    end_date: datetime,
) -> float | None:
    years = (end_date - start_date).total_seconds() / (365.25 * 86400)
    if years < 0.5 or initial_capital <= 0:
        return None
    return ((final_equity / initial_capital) ** (1 / years) - 1) * 100


def _compute_max_drawdown_duration(equity_curve: list) -> int:
    """Return the maximum number of bars spent in drawdown."""
    if not equity_curve:
        return 0
    max_duration = 0
    current_duration = 0
    for point in equity_curve:
        if point.drawdown_pct > 0:
            current_duration += 1
            max_duration = max(max_duration, current_duration)
        else:
            current_duration = 0
    return max_duration
