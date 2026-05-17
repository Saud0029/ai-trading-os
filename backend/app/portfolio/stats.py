from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Optional

from app.schemas.portfolio import TradeStatistics


@dataclass
class ClosedTradeData:
    realized_pnl: float
    hold_duration_hours: float


def _max_consecutive(
    trades: list[ClosedTradeData], condition: Callable[[ClosedTradeData], bool]
) -> int:
    max_streak = current = 0
    for t in trades:
        if condition(t):
            current += 1
            if current > max_streak:
                max_streak = current
        else:
            current = 0
    return max_streak


def compute_trade_stats(trades: list[ClosedTradeData], window: str) -> TradeStatistics:
    if not trades:
        return TradeStatistics(
            total_trades=0, winning_trades=0, losing_trades=0,
            win_rate=0.0, avg_win_usd=None, avg_loss_usd=None,
            largest_win_usd=None, largest_loss_usd=None,
            max_consecutive_wins=0, max_consecutive_losses=0,
            avg_hold_duration_hours=None, window=window,
        )

    wins = [t for t in trades if t.realized_pnl > 0]
    losses = [t for t in trades if t.realized_pnl < 0]

    def _dec2(val: float) -> Decimal:
        return Decimal(str(round(val, 2)))

    return TradeStatistics(
        total_trades=len(trades),
        winning_trades=len(wins),
        losing_trades=len(losses),
        win_rate=round(len(wins) / len(trades), 4),
        avg_win_usd=_dec2(sum(t.realized_pnl for t in wins) / len(wins)) if wins else None,
        avg_loss_usd=_dec2(sum(t.realized_pnl for t in losses) / len(losses)) if losses else None,
        largest_win_usd=_dec2(max(t.realized_pnl for t in wins)) if wins else None,
        largest_loss_usd=_dec2(min(t.realized_pnl for t in losses)) if losses else None,
        max_consecutive_wins=_max_consecutive(trades, lambda t: t.realized_pnl > 0),
        max_consecutive_losses=_max_consecutive(trades, lambda t: t.realized_pnl < 0),
        avg_hold_duration_hours=round(
            sum(t.hold_duration_hours for t in trades) / len(trades), 2
        ),
        window=window,
    )
