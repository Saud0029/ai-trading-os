from app.strategies.base import BaseStrategy, Candle, Signal, StrategyConfig
from app.strategies.indicators import rsi as calc_rsi
from app.strategies.registry import register


@register
class RSIStrategy(BaseStrategy):
    NAME = "rsi"
    VERSION = "1.0.0"

    def analyze(self, candles: list[Candle]) -> Signal:
        closes = [c.close for c in candles]
        period: int = self.config.params.get("period", 14)
        overbought: float = self.config.params.get("overbought", 70.0)
        oversold: float = self.config.params.get("oversold", 30.0)

        value = calc_rsi(closes, period)

        if value < oversold:
            return Signal(
                action="buy",
                symbol=self.config.symbol,
                confidence=round((oversold - value) / oversold, 3),
                metadata={"rsi": round(value, 2)},
            )
        if value > overbought:
            return Signal(
                action="sell",
                symbol=self.config.symbol,
                confidence=round((value - overbought) / (100 - overbought), 3),
                metadata={"rsi": round(value, 2)},
            )
        return Signal(action="hold", symbol=self.config.symbol, metadata={"rsi": round(value, 2)})
