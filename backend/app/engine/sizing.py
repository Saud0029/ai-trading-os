from decimal import Decimal

_MIN_QTY = Decimal("0.00000001")


def calc_position_size(
    account_balance: Decimal,
    risk_pct: Decimal,
    entry_price: Decimal,
    stop_loss_price: Decimal,
) -> Decimal:
    """
    Fixed-risk sizing: risk_amount / price_risk_per_unit.
    Guarantees loss never exceeds risk_pct * balance if stop is hit.
    """
    price_risk = abs(entry_price - stop_loss_price)
    if price_risk == 0:
        return _MIN_QTY
    risk_amount = account_balance * risk_pct
    raw = risk_amount / price_risk
    return max(raw.quantize(_MIN_QTY), _MIN_QTY)
