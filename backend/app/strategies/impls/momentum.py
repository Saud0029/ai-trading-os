from app.strategies.base import BaseStrategy, Candle, Signal, StrategyConfig
from app.strategies.registry import register


@register
class MomentumStrategy(BaseStrategy):
    NAME = "momentum"
    VERSION = "1.0.0"

    def analyze(self, candles: list[Candle]) -> Signal:
        period: int = self.config.params.get("period", 10)
        threshold: float = self.config.params.get("threshold", 0.02)

        if len(candles) < period + 1:
            return Signal(action="hold", symbol=self.config.symbol)

        current = float(candles[-1].close)
        past = float(candles[-(period + 1)].close)

        if past == 0:
            return Signal(action="hold", symbol=self.config.symbol)

        roc = (current - past) / past
        confidence = min(abs(roc) / (threshold * 2), 1.0)

        meta = {"roc_pct": round(roc * 100, 3), "period": period}

        if roc > threshold:
            return Signal(
                action="buy",
                symbol=self.config.symbol,
                confidence=confidence,
                metadata=meta,
            )
        if roc < -threshold:
            return Signal(
                action="sell",
                symbol=self.config.symbol,
                confidence=confidence,
                metadata=meta,
            )
        return Signal(action="hold", symbol=self.config.symbol, metadata=meta)
