from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, Float, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.declarative_base import Base
from app.models.base import TimestampMixin


class AIDecision(Base, TimestampMixin):
    __tablename__ = "ai_decisions"

    decision_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    correlation_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    strategy_name: Mapped[str] = mapped_column(String(50), nullable=False)
    signal_direction: Mapped[str] = mapped_column(String(10), nullable=False)
    recommendation: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    risk_flags: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, default=list)
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    ai_metadata: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    market_condition: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    indicator_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    rule_gate_passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    risk_engine_passed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    executed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
