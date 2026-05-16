from decimal import Decimal

from app.engine.pnl import calc_avg_entry, calc_realized_pnl, calc_unrealized_pnl


def test_long_unrealized_profit() -> None:
    assert calc_unrealized_pnl("long", Decimal("1"), Decimal("100"), Decimal("110")) == Decimal("10")


def test_long_unrealized_loss() -> None:
    assert calc_unrealized_pnl("long", Decimal("1"), Decimal("100"), Decimal("90")) == Decimal("-10")


def test_short_unrealized_profit() -> None:
    assert calc_unrealized_pnl("short", Decimal("1"), Decimal("100"), Decimal("90")) == Decimal("10")


def test_short_unrealized_loss() -> None:
    assert calc_unrealized_pnl("short", Decimal("1"), Decimal("100"), Decimal("110")) == Decimal("-10")


def test_realized_long_profit() -> None:
    pnl = calc_realized_pnl("long", Decimal("1"), Decimal("100"), Decimal("110"), Decimal("0.20"))
    assert pnl == Decimal("9.80")


def test_realized_long_loss() -> None:
    pnl = calc_realized_pnl("long", Decimal("1"), Decimal("100"), Decimal("90"), Decimal("0.19"))
    assert pnl == Decimal("-10.19")


def test_realized_short_profit() -> None:
    pnl = calc_realized_pnl("short", Decimal("1"), Decimal("100"), Decimal("90"), Decimal("0.19"))
    assert pnl == Decimal("9.81")


def test_avg_entry_two_equal_lots() -> None:
    avg = calc_avg_entry(Decimal("1"), Decimal("100"), Decimal("1"), Decimal("100"))
    assert avg == Decimal("100")


def test_avg_entry_two_different_lots() -> None:
    avg = calc_avg_entry(Decimal("1"), Decimal("100"), Decimal("1"), Decimal("120"))
    assert avg == Decimal("110")
