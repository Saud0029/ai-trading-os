from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.ai.schemas.analysis import MarketCondition


class TradeOutcome(BaseModel):
    decision_id: str
    correlation_id: str
    symbol: str
    strategy_name: str
    direction: str
    confidence_score: float
    pnl_realized: float
    outcome: Literal["win", "loss", "breakeven"]
    market_condition_at_entry: MarketCondition
    timestamp: datetime


class Lesson(BaseModel):
    lesson_id: str
    correlation_id: str
    pattern: str
    occurrences: int
    avg_pnl_impact: float
    last_seen_at: datetime
    created_at: datetime
