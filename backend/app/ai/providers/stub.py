"""Deterministic stub provider — zero API cost, no network calls."""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

from app.ai.providers.base import AIProvider
from app.ai.schemas.analysis import AIAnalysis, AnalysisContext


class StubProvider(AIProvider):
    @property
    def provider_name(self) -> str:
        return "stub"

    async def analyze(self, context: AnalysisContext) -> AIAnalysis:
        start = time.monotonic()

        rsi = context.indicator_snapshot.get("rsi", 50.0)
        ema_diff = context.indicator_snapshot.get("ema_diff", 0.0)
        mc = context.market_condition
        direction = context.signal_direction

        risk_flags: list[str] = []
        recommendation: str
        confidence: float

        # Overbought sell signal or overbought + bearish trend on buy → reject
        if rsi > 70 and (mc.trend == "bearish" or direction == "buy"):
            recommendation = "reject"
            confidence = 0.85
            risk_flags.append("overbought")

        # Oversold buy signal or oversold + bullish trend on sell → reject
        elif rsi < 30 and (mc.trend == "bullish" or direction == "sell"):
            recommendation = "reject"
            confidence = 0.82
            risk_flags.append("oversold_counter_signal")

        # Strong bullish confirmation
        elif (
            mc.momentum > 0.3
            and mc.trend == "bullish"
            and mc.volume_profile == "above_avg"
            and direction == "buy"
            and ema_diff > 0
        ):
            recommendation = "proceed"
            confidence = 0.78

        # Strong bearish confirmation
        elif (
            mc.momentum < -0.3
            and mc.trend == "bearish"
            and mc.volume_profile == "above_avg"
            and direction == "sell"
            and ema_diff < 0
        ):
            recommendation = "proceed"
            confidence = 0.75

        # High volatility → caution
        elif mc.volatility == "high":
            recommendation = "hold"
            confidence = 0.62
            risk_flags.append("high_volatility")

        # Sideways market → hold
        elif mc.trend == "sideways":
            recommendation = "hold"
            confidence = 0.60
            risk_flags.append("sideways_market")

        # Counter-trend signal → reject
        elif direction == "buy" and mc.trend == "bearish":
            recommendation = "reject"
            confidence = 0.70
            risk_flags.append("counter_trend")
        elif direction == "sell" and mc.trend == "bullish":
            recommendation = "reject"
            confidence = 0.70
            risk_flags.append("counter_trend")

        # Default: hold with low confidence
        else:
            recommendation = "hold"
            confidence = 0.55

        latency = (time.monotonic() - start) * 1000

        reasoning = self._build_reasoning(recommendation, mc.trend, mc.volatility, rsi, risk_flags)

        return AIAnalysis(
            decision_id=str(uuid.uuid4()),
            recommendation=recommendation,  # type: ignore[arg-type]
            confidence_score=round(confidence, 4),
            reasoning=reasoning,
            risk_flags=risk_flags,
            provider=self.provider_name,
            latency_ms=round(latency, 3),
            timestamp=datetime.now(timezone.utc),
            metadata={"stub_version": "1.0"},
        )

    def _build_reasoning(
        self,
        rec: str,
        trend: str,
        volatility: str,
        rsi: float,
        flags: list[str],
    ) -> str:
        parts = [f"Trend={trend}", f"volatility={volatility}", f"RSI={rsi:.1f}"]
        if flags:
            parts.append(f"flags={','.join(flags)}")
        return f"StubProvider [{rec.upper()}]: {' | '.join(parts)}"


stub_provider = StubProvider()
