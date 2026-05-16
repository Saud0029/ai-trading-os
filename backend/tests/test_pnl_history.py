from decimal import Decimal

from app.schemas.pnl import DailyPnLPoint, EquityPoint, PnLHistoryResponse


def test_equity_point_schema() -> None:
    pt = EquityPoint(
        timestamp="2024-01-15T10:00:00+00:00",
        equity=Decimal("102500.00"),
        cumulative_pnl=Decimal("2500.00"),
    )
    assert pt.equity == Decimal("102500.00")
    assert pt.cumulative_pnl == Decimal("2500.00")
    assert pt.timestamp == "2024-01-15T10:00:00+00:00"


def test_daily_pnl_point_schema() -> None:
    pt = DailyPnLPoint(date="2024-01-15", pnl=Decimal("350.50"), trade_count=4)
    assert pt.pnl == Decimal("350.50")
    assert pt.trade_count == 4
    assert pt.date == "2024-01-15"


def test_daily_pnl_point_negative() -> None:
    pt = DailyPnLPoint(date="2024-01-16", pnl=Decimal("-120.00"), trade_count=2)
    assert pt.pnl < Decimal("0")


def test_pnl_history_response_empty_trades() -> None:
    balance = Decimal("100000.00")
    response = PnLHistoryResponse(
        equity_curve=[
            EquityPoint(
                timestamp="2024-01-15T10:00:00+00:00",
                equity=balance,
                cumulative_pnl=Decimal("0"),
            )
        ],
        daily_pnl=[],
        initial_balance=balance,
    )
    assert len(response.equity_curve) == 1
    assert len(response.daily_pnl) == 0
    assert response.initial_balance == balance
    assert response.equity_curve[0].cumulative_pnl == Decimal("0")


def test_pnl_history_response_with_trades() -> None:
    initial = Decimal("100000.00")
    response = PnLHistoryResponse(
        equity_curve=[
            EquityPoint(
                timestamp="2024-01-15T10:00:00+00:00",
                equity=Decimal("101200.00"),
                cumulative_pnl=Decimal("1200.00"),
            ),
            EquityPoint(
                timestamp="2024-01-15T14:30:00+00:00",
                equity=Decimal("102500.00"),
                cumulative_pnl=Decimal("2500.00"),
            ),
        ],
        daily_pnl=[
            DailyPnLPoint(date="2024-01-15", pnl=Decimal("2500.00"), trade_count=2)
        ],
        initial_balance=initial,
    )
    assert len(response.equity_curve) == 2
    assert len(response.daily_pnl) == 1
    assert response.equity_curve[-1].equity == Decimal("102500.00")
    assert response.equity_curve[-1].cumulative_pnl == Decimal("2500.00")
    assert response.daily_pnl[0].trade_count == 2


def test_equity_curve_monotonically_increasing_on_profits() -> None:
    initial = Decimal("100000.00")
    trades_pnl = [Decimal("500"), Decimal("300"), Decimal("800")]
    running = initial
    points = []
    for i, pnl in enumerate(trades_pnl):
        running += pnl
        points.append(
            EquityPoint(
                timestamp=f"2024-01-1{i + 5}T10:00:00+00:00",
                equity=running,
                cumulative_pnl=running - initial,
            )
        )
    equities = [float(p.equity) for p in points]
    assert equities == sorted(equities), "equity should increase on all-profit sequence"


def test_cumulative_pnl_equals_equity_minus_initial() -> None:
    initial = Decimal("100000.00")
    equity = Decimal("103750.00")
    pt = EquityPoint(
        timestamp="2024-01-20T10:00:00+00:00",
        equity=equity,
        cumulative_pnl=equity - initial,
    )
    assert pt.cumulative_pnl == Decimal("3750.00")
