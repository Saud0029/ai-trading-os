from decimal import Decimal

from app.portfolio.stats import ClosedTradeData, compute_trade_stats


def _make(pnl: float, hours: float = 1.0) -> ClosedTradeData:
    return ClosedTradeData(realized_pnl=pnl, hold_duration_hours=hours)


def test_empty_returns_zeros():
    stats = compute_trade_stats([], "all")
    assert stats.total_trades == 0
    assert stats.win_rate == 0.0
    assert stats.avg_win_usd is None


def test_all_winners():
    trades = [_make(10.0), _make(20.0), _make(5.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.winning_trades == 3
    assert stats.losing_trades == 0
    assert stats.win_rate == 1.0
    assert stats.avg_win_usd == Decimal("11.67")


def test_all_losers():
    trades = [_make(-10.0), _make(-20.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.winning_trades == 0
    assert stats.win_rate == 0.0
    assert stats.avg_loss_usd == Decimal("-15.00")


def test_mixed_win_rate():
    trades = [_make(10.0), _make(-5.0), _make(8.0), _make(-3.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.win_rate == 0.5
    assert stats.total_trades == 4


def test_largest_win_and_loss():
    trades = [_make(50.0), _make(10.0), _make(-30.0), _make(-5.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.largest_win_usd == Decimal("50.00")
    assert stats.largest_loss_usd == Decimal("-30.00")


def test_max_consecutive_wins():
    trades = [_make(1.0), _make(2.0), _make(3.0), _make(-1.0), _make(1.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.max_consecutive_wins == 3
    assert stats.max_consecutive_losses == 1


def test_max_consecutive_losses():
    trades = [_make(-1.0), _make(-2.0), _make(5.0), _make(-1.0), _make(-2.0), _make(-3.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.max_consecutive_losses == 3


def test_avg_hold_duration():
    trades = [_make(10.0, 2.0), _make(-5.0, 4.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.avg_hold_duration_hours == 3.0


def test_window_stored():
    stats = compute_trade_stats([_make(10.0)], "weekly")
    assert stats.window == "weekly"
