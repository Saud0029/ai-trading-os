from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.declarative_base import Base


class AILesson(Base):
    __tablename__ = "ai_lessons"

    lesson_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    correlation_id: Mapped[str] = mapped_column(String(36), nullable=False)
    pattern: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    occurrences: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    avg_pnl_impact: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
