import math
from decimal import Decimal
from typing import Optional

from app.schemas.portfolio import PerformanceAnalytics


def _returns(equity_curve: list[float]) -> list[float]:
    return [
        (equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1]
        for i in range(1, len(equity_curve))
        if equity_curve[i - 1] != 0
    ]


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _std(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = _mean(values)
    variance = sum((v - m) ** 2 for v in values) / (len(values) - 1)
    return math.sqrt(variance)


def sharpe_ratio(equity_curve: list[float]) -> Optional[float]:
    rets = _returns(equity_curve)
    if len(rets) < 2:
        return None
    std = _std(rets)
    if std == 0:
        return None
    return round(_mean(rets) / std * math.sqrt(252), 4)


def sortino_ratio(equity_curve: list[float]) -> Optional[float]:
    rets = _returns(equity_curve)
    if len(rets) < 2:
        return None
    downside = [r for r in rets if r < 0]
    if not downside:
        return None
    downside_variance = sum(r ** 2 for r in downside) / len(downside)
    downside_std = math.sqrt(downside_variance)
    if downside_std == 0:
        return None
    return round(_mean(rets) / downside_std * math.sqrt(252), 4)


def max_drawdown_pct(equity_curve: list[float]) -> float:
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    max_dd = 0.0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        if peak > 0:
            dd = (peak - eq) / peak
            if dd > max_dd:
                max_dd = dd
    return round(max_dd, 6)


def cagr(equity_curve: list[float], days_elapsed: float) -> Optional[float]:
    if days_elapsed < 2 or len(equity_curve) < 2:
        return None
    initial = equity_curve[0]
    final = equity_curve[-1]
    if initial <= 0:
        return None
    return round((final / initial) ** (365.0 / days_elapsed) - 1, 6)


def calmar_ratio(equity_curve: list[float], days_elapsed: float) -> Optional[float]:
    c = cagr(equity_curve, days_elapsed)
    mdd = max_drawdown_pct(equity_curve)
    if c is None or mdd == 0:
        return None
    return round(c / mdd, 4)


def profit_factor(pnl_values: list[float]) -> Optional[float]:
    wins = sum(p for p in pnl_values if p > 0)
    losses = abs(sum(p for p in pnl_values if p < 0))
    if losses == 0:
        return None
    return round(wins / losses, 4)


def expectancy(pnl_values: list[float]) -> Optional[float]:
    if not pnl_values:
        return None
    wins = [p for p in pnl_values if p > 0]
    losses = [p for p in pnl_values if p < 0]
    win_rate = len(wins) / len(pnl_values)
    avg_win = sum(wins) / len(wins) if wins else 0.0
    avg_loss = sum(losses) / len(losses) if losses else 0.0
    return round(win_rate * avg_win + (1 - win_rate) * avg_loss, 4)


def recovery_factor(pnl_values: list[float], equity_curve: list[float]) -> Optional[float]:
    if not equity_curve:
        return None
    mdd_pct = max_drawdown_pct(equity_curve)
    if mdd_pct == 0:
        return None
    peak = max(equity_curve)
    mdd_usd = peak * mdd_pct
    if mdd_usd == 0:
        return None
    total_profit = sum(pnl_values)
    return round(total_profit / mdd_usd, 4)


def compute_performance(
    equity_curve: list[float],
    pnl_values: list[float],
    days_elapsed: float,
    window: str,
) -> PerformanceAnalytics:
    mdd = max_drawdown_pct(equity_curve)
    _exp = expectancy(pnl_values)
    return PerformanceAnalytics(
        sharpe_ratio=sharpe_ratio(equity_curve),
        sortino_ratio=sortino_ratio(equity_curve),
        calmar_ratio=calmar_ratio(equity_curve, days_elapsed),
        profit_factor=profit_factor(pnl_values),
        expectancy=Decimal(str(_exp)) if _exp is not None else None,
        max_drawdown_pct=mdd,
        recovery_factor=recovery_factor(pnl_values, equity_curve),
        cagr=cagr(equity_curve, days_elapsed),
        window=window,
    )
