from decimal import Decimal


def calc_unrealized_pnl(
    side: str,
    quantity: Decimal,
    avg_entry_price: Decimal,
    current_price: Decimal,
) -> Decimal:
    if side == "long":
        return (current_price - avg_entry_price) * quantity
    return (avg_entry_price - current_price) * quantity


def calc_realized_pnl(
    side: str,
    quantity: Decimal,
    entry_price: Decimal,
    exit_price: Decimal,
    commission: Decimal,
) -> Decimal:
    gross = (
        (exit_price - entry_price) * quantity
        if side == "long"
        else (entry_price - exit_price) * quantity
    )
    return gross - commission


def calc_avg_entry(
    current_qty: Decimal,
    current_avg: Decimal,
    added_qty: Decimal,
    added_price: Decimal,
) -> Decimal:
    total = current_qty + added_qty
    if total == 0:
        return Decimal("0")
    return (current_qty * current_avg + added_qty * added_price) / total
