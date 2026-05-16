from decimal import Decimal

from app.strategies.base import BaseStrategy, Candle, Signal, StrategyConfig
from app.strategies.registry import register


@register
class VWAPStrategy(BaseStrategy):
    NAME = "vwap"
    VERSION = "1.0.0"

    def analyze(self, candles: list[Candle]) -> Signal:
        if len(candles) < 2:
            return Signal(action="hold", symbol=self.config.symbol)

        total_pv = sum(
            (c.high + c.low + c.close) / Decimal("3") * c.volume for c in candles
        )
        total_vol = sum(c.volume for c in candles)
        vwap = total_pv / total_vol if total_vol > 0 else candles[-1].close

        current = candles[-1].close
        prev = candles[-2].close

        above_and_rising = current > vwap and current > prev
        below_and_falling = current < vwap and current < prev

        meta = {
            "vwap": str(vwap.quantize(Decimal("0.01"))),
            "price": str(current),
        }

        if above_and_rising:
            return Signal(action="buy", symbol=self.config.symbol, metadata=meta)
        if below_and_falling:
            return Signal(action="sell", symbol=self.config.symbol, metadata=meta)
        return Signal(action="hold", symbol=self.config.symbol, metadata=meta)
