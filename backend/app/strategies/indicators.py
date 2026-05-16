from decimal import Decimal


def ema_series(values: list[Decimal], period: int) -> list[float]:
    """Exponential moving average over a Decimal price series."""
    if len(values) < period:
        return []
    k = 2.0 / (period + 1)
    result: list[float] = [float(values[0])]
    for v in values[1:]:
        result.append(float(v) * k + result[-1] * (1.0 - k))
    return result


def sma_series(values: list[Decimal], period: int) -> list[float]:
    """Simple moving average."""
    if len(values) < period:
        return []
    return [
        sum(float(v) for v in values[i : i + period]) / period
        for i in range(len(values) - period + 1)
    ]


def rsi(closes: list[Decimal], period: int = 14) -> float:
    """Wilder RSI — returns value in [0, 100]."""
    if len(closes) < period + 1:
        return 50.0
    changes = [float(closes[i] - closes[i - 1]) for i in range(1, len(closes))]
    recent = changes[-period:]
    gains = [c for c in recent if c > 0]
    losses = [abs(c) for c in recent if c < 0]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))
