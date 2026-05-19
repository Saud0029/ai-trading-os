from __future__ import annotations

import re
from collections import deque
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, TypedDict

from app.strategies.base import Candle

_HISTORY_SIZE = 200

_SYMBOL_MAP: dict[str, str] = {
    "BTCUSDT": "BTC/USDT",
    "ETHUSDT": "ETH/USDT",
    "BNBUSDT": "BNB/USDT",
    "SOLUSDT": "SOL/USDT",
}

_QUOTE_RE = re.compile(r'^([A-Z]{2,10})(USDT|BUSD|BTC|ETH|BNB)$')


def normalize_symbol(raw: str) -> str:
    upper = raw.upper()
    if upper in _SYMBOL_MAP:
        return _SYMBOL_MAP[upper]
    m = _QUOTE_RE.match(upper)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    return raw


class _OpenBar(TypedDict):
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    minute: datetime


class CandleBuilder:
    def __init__(self) -> None:
        self._candles: dict[str, deque[Candle]] = {}
        self._current: dict[str, _OpenBar] = {}

    def update(self, symbol_raw: str, price: float, timestamp: datetime) -> Optional[Candle]:
        symbol = normalize_symbol(symbol_raw)
        price_d = Decimal(str(round(price, 8)))
        ts = timestamp if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)
        minute = ts.replace(second=0, microsecond=0)

        current = self._current.get(symbol)

        if current is None:
            self._current[symbol] = {
                "open": price_d, "high": price_d,
                "low": price_d, "close": price_d, "minute": minute,
            }
            return None

        if minute < current["minute"]:  # discard stale ticks
            return None

        if minute != current["minute"]:
            closed = Candle(
                timestamp=current["minute"],
                open=current["open"],
                high=current["high"],
                low=current["low"],
                close=current["close"],
                volume=Decimal("0"),  # miniTicker stream has no per-tick volume
            )
            if symbol not in self._candles:
                self._candles[symbol] = deque(maxlen=_HISTORY_SIZE)
            self._candles[symbol].append(closed)
            self._current[symbol] = {
                "open": price_d, "high": price_d,
                "low": price_d, "close": price_d, "minute": minute,
            }
            return closed

        current["high"] = max(current["high"], price_d)
        current["low"] = min(current["low"], price_d)
        current["close"] = price_d
        return None

    def get_candles(self, symbol: str, count: int = _HISTORY_SIZE) -> list[Candle]:
        if count <= 0:
            return []
        hist = self._candles.get(symbol)
        if not hist:
            return []
        data = list(hist)
        return data[-count:] if len(data) > count else data

    def latest_price(self, symbol: str) -> Optional[Decimal]:
        current = self._current.get(symbol)
        return current["close"] if current else None


candle_builder = CandleBuilder()
