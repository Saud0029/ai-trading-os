from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel


class MarketCondition(BaseModel):
    symbol: str
    trend: Literal["bullish", "bearish", "sideways"]
    volatility: Literal["low", "medium", "high"]
    momentum: float  # -1.0 to 1.0
    volume_profile: Literal["above_avg", "average", "below_avg"]
    timestamp: datetime


class AnalysisContext(BaseModel):
    symbol: str
    timeframe: str
    market_condition: MarketCondition
    strategy_name: str
    signal_direction: Literal["buy", "sell"]
    indicator_snapshot: dict[str, float]


class AIAnalysis(BaseModel):
    decision_id: str
    recommendation: Literal["proceed", "hold", "reject"]
    confidence_score: float  # 0.0–1.0
    reasoning: str
    risk_flags: list[str]
    provider: str  # "stub" | "claude" | "openai"
    latency_ms: float
    timestamp: datetime
    metadata: dict[str, Any] = {}
