from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from app.ai.agents.base import BaseAgent
from app.ai.events import AIChannel
from app.ai.schemas.analysis import MarketCondition
from app.strategies.indicators import ema_series, rsi
from app.strategies.market_data import generate_candles

SCAN_INTERVAL = 30.0
WATCHED_SYMBOLS = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT"]


class MarketScannerAgent(BaseAgent):
    name = "market_scanner"
    subscribe_channels: list[str] = []  # timer-driven, no subscriptions

    async def handle_message(self, channel: str, data: dict[str, Any]) -> None:
        pass  # not used — this agent is timer-driven

    async def _timer_loop(self) -> None:
        while not self._stop_event.is_set():
            correlation_id = str(uuid.uuid4())
            for symbol in WATCHED_SYMBOLS:
                try:
                    condition = self._scan(symbol)
                    payload = condition.model_dump(mode="json")
                    payload["correlation_id"] = correlation_id
                    await self.publish(AIChannel.MARKET_CONDITIONS, payload)
                    self._events_processed += 1
                    await self._emit_event(
                        "market_condition_published",
                        {"symbol": symbol, "trend": condition.trend},
                        correlation_id=correlation_id,
                    )
                except Exception as exc:
                    self._errors += 1
                    await self._emit_event(
                        "scan_error",
                        {"symbol": symbol, "error": str(exc)},
                        correlation_id=correlation_id,
                    )

            try:
                await asyncio.wait_for(
                    asyncio.shield(asyncio.sleep(SCAN_INTERVAL)),
                    timeout=SCAN_INTERVAL + 1,
                )
            except (asyncio.TimeoutError, asyncio.CancelledError):
                break

    def _scan(self, symbol: str) -> MarketCondition:
        candles = generate_candles(symbol, count=50, timeframe_minutes=60)
        closes = [c.close for c in candles]
        volumes = [float(c.volume) for c in candles]

        rsi_val = rsi(closes, period=14)
        emas = ema_series(closes, period=20)
        ema_short = ema_series(closes, period=9)

        trend = self._classify_trend(closes, emas, ema_short)
        volatility = self._classify_volatility(closes)
        momentum = round((rsi_val - 50) / 50, 4)  # -1.0 to 1.0
        volume_profile = self._classify_volume(volumes)

        return MarketCondition(
            symbol=symbol,
            trend=trend,
            volatility=volatility,
            momentum=momentum,
            volume_profile=volume_profile,
            timestamp=datetime.now(timezone.utc),
        )

    def _classify_trend(
        self,
        closes: list[Decimal],
        emas_20: list[float],
        emas_9: list[float],
    ) -> str:
        if not emas_20 or not emas_9:
            return "sideways"
        last_close = float(closes[-1])
        last_ema20 = emas_20[-1]
        last_ema9 = emas_9[-1]
        if last_close > last_ema20 and last_ema9 > last_ema20:
            return "bullish"
        if last_close < last_ema20 and last_ema9 < last_ema20:
            return "bearish"
        return "sideways"

    def _classify_volatility(self, closes: list[Decimal]) -> str:
        if len(closes) < 10:
            return "medium"
        recent = [float(c) for c in closes[-10:]]
        avg = sum(recent) / len(recent)
        std = (sum((x - avg) ** 2 for x in recent) / len(recent)) ** 0.5
        pct = std / avg if avg > 0 else 0
        if pct > 0.02:
            return "high"
        if pct < 0.005:
            return "low"
        return "medium"

    def _classify_volume(self, volumes: list[float]) -> str:
        if len(volumes) < 5:
            return "average"
        recent = volumes[-5:]
        historical_avg = sum(volumes[:-5]) / max(len(volumes) - 5, 1)
        recent_avg = sum(recent) / len(recent)
        ratio = recent_avg / historical_avg if historical_avg > 0 else 1.0
        if ratio > 1.3:
            return "above_avg"
        if ratio < 0.7:
            return "below_avg"
        return "average"
