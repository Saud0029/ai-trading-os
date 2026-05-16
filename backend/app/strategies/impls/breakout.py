from app.strategies.base import BaseStrategy, Candle, Signal, StrategyConfig
from app.strategies.registry import register


@register
class BreakoutStrategy(BaseStrategy):
    NAME = "breakout"
    VERSION = "1.0.0"

    def analyze(self, candles: list[Candle]) -> Signal:
        period: int = self.config.params.get("period", 20)

        if len(candles) < period + 1:
            return Signal(action="hold", symbol=self.config.symbol)

        lookback = candles[-(period + 1) : -1]
        current = candles[-1]

        highest = max(c.high for c in lookback)
        lowest = min(c.low for c in lookback)

        meta = {"high": str(highest), "low": str(lowest), "close": str(current.close)}

        if current.close > highest:
            return Signal(
                action="buy",
                symbol=self.config.symbol,
                confidence=0.8,
                metadata=meta,
            )
        if current.close < lowest:
            return Signal(
                action="sell",
                symbol=self.config.symbol,
                confidence=0.8,
                metadata=meta,
            )
        return Signal(action="hold", symbol=self.config.symbol, metadata=meta)
