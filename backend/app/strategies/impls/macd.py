from decimal import Decimal

from app.strategies.base import BaseStrategy, Candle, Signal, StrategyConfig
from app.strategies.indicators import ema_series
from app.strategies.registry import register


@register
class MACDStrategy(BaseStrategy):
    NAME = "macd"
    VERSION = "1.0.0"

    def analyze(self, candles: list[Candle]) -> Signal:
        closes = [c.close for c in candles]
        fast: int = self.config.params.get("fast", 12)
        slow: int = self.config.params.get("slow", 26)
        signal_p: int = self.config.params.get("signal", 9)

        if len(closes) < slow + signal_p + 1:
            return Signal(action="hold", symbol=self.config.symbol)

        fast_ema = ema_series(closes, fast)
        slow_ema = ema_series(closes, slow)

        min_len = min(len(fast_ema), len(slow_ema))
        macd_line = [fast_ema[i] - slow_ema[i] for i in range(min_len)]

        macd_decimals = [Decimal(str(v)) for v in macd_line]
        signal_line = ema_series(macd_decimals, signal_p)

        if len(macd_line) < 2 or len(signal_line) < 2:
            return Signal(action="hold", symbol=self.config.symbol)

        bull_cross = macd_line[-1] > signal_line[-1] and macd_line[-2] <= signal_line[-2]
        bear_cross = macd_line[-1] < signal_line[-1] and macd_line[-2] >= signal_line[-2]

        meta = {
            "macd": round(macd_line[-1], 6),
            "signal": round(signal_line[-1], 6),
            "histogram": round(macd_line[-1] - signal_line[-1], 6),
        }

        if bull_cross:
            return Signal(action="buy", symbol=self.config.symbol, metadata=meta)
        if bear_cross:
            return Signal(action="sell", symbol=self.config.symbol, metadata=meta)
        return Signal(action="hold", symbol=self.config.symbol, metadata=meta)
