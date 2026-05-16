from app.strategies.base import BaseStrategy, Candle, Signal, StrategyConfig
from app.strategies.indicators import ema_series
from app.strategies.registry import register


@register
class EMACrossoverStrategy(BaseStrategy):
    NAME = "ema_crossover"
    VERSION = "1.0.0"

    def analyze(self, candles: list[Candle]) -> Signal:
        closes = [c.close for c in candles]
        fast: int = self.config.params.get("fast", 9)
        slow: int = self.config.params.get("slow", 21)

        if len(closes) < slow + 2:
            return Signal(action="hold", symbol=self.config.symbol)

        fast_ema = ema_series(closes, fast)
        slow_ema = ema_series(closes, slow)

        if len(fast_ema) < 2 or len(slow_ema) < 2:
            return Signal(action="hold", symbol=self.config.symbol)

        crossed_above = fast_ema[-1] > slow_ema[-1] and fast_ema[-2] <= slow_ema[-2]
        crossed_below = fast_ema[-1] < slow_ema[-1] and fast_ema[-2] >= slow_ema[-2]

        meta = {"fast_ema": round(fast_ema[-1], 4), "slow_ema": round(slow_ema[-1], 4)}

        if crossed_above:
            return Signal(action="buy", symbol=self.config.symbol, metadata=meta)
        if crossed_below:
            return Signal(action="sell", symbol=self.config.symbol, metadata=meta)
        return Signal(action="hold", symbol=self.config.symbol, metadata=meta)
