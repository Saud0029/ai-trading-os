import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.strategies.base import Candle

_INITIAL_PRICES: dict[str, float] = {
    "BTC/USDT": 65000.0,
    "ETH/USDT": 3500.0,
    "BNB/USDT": 600.0,
    "SOL/USDT": 170.0,
}
_DEFAULT_PRICE = 1000.0


def generate_candles(
    symbol: str,
    count: int = 100,
    timeframe_minutes: int = 60,
    seed: int | None = None,
) -> list[Candle]:
    """Generate simulated OHLCV candles using a geometric random walk."""
    rng = random.Random(seed)
    price = _INITIAL_PRICES.get(symbol, _DEFAULT_PRICE)
    now = datetime.now(timezone.utc)
    candles: list[Candle] = []

    for i in range(count):
        ts = now - timedelta(minutes=timeframe_minutes * (count - i))
        pct = rng.gauss(0.0002, 0.008)
        open_ = price
        close = max(price * (1 + pct), 0.01)
        wick_up = abs(rng.gauss(0, 0.003))
        wick_dn = abs(rng.gauss(0, 0.003))
        high = max(open_, close) * (1 + wick_up)
        low = min(open_, close) * (1 - wick_dn)
        volume = Decimal(str(round(rng.uniform(5, 150), 4)))

        candles.append(
            Candle(
                timestamp=ts,
                open=Decimal(str(round(open_, 8))),
                high=Decimal(str(round(high, 8))),
                low=Decimal(str(round(low, 8))),
                close=Decimal(str(round(close, 8))),
                volume=volume,
            )
        )
        price = close

    return candles
