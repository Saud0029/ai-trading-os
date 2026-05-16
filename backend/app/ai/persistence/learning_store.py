from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import desc, select

from app.ai.schemas.analysis import MarketCondition
from app.ai.schemas.learning import Lesson, TradeOutcome
from app.core.database import SessionLocal
from app.models.ai_lesson import AILesson


class LearningStore:
    async def record_outcome(self, outcome: TradeOutcome) -> None:
        pattern = self._derive_pattern(outcome)
        await self.upsert_lesson(pattern, outcome.pnl_realized, outcome.correlation_id)

    async def upsert_lesson(
        self, pattern: str, pnl_impact: float, correlation_id: str
    ) -> None:
        now = datetime.now(timezone.utc)
        async with SessionLocal() as db:
            result = await db.scalars(
                select(AILesson).where(AILesson.pattern == pattern)
            )
            existing = result.first()
            if existing:
                n = existing.occurrences
                existing.avg_pnl_impact = (existing.avg_pnl_impact * n + pnl_impact) / (n + 1)
                existing.occurrences = n + 1
                existing.last_seen_at = now
                existing.correlation_id = correlation_id
            else:
                db.add(
                    AILesson(
                        lesson_id=str(uuid.uuid4()),
                        correlation_id=correlation_id,
                        pattern=pattern,
                        occurrences=1,
                        avg_pnl_impact=pnl_impact,
                        last_seen_at=now,
                        created_at=now,
                    )
                )
            await db.commit()

    async def get_lessons(self, limit: int = 50) -> list[Lesson]:
        async with SessionLocal() as db:
            rows = list(
                (
                    await db.scalars(
                        select(AILesson)
                        .order_by(desc(AILesson.last_seen_at))
                        .limit(limit)
                    )
                ).all()
            )
            return [self._to_lesson(r) for r in rows]

    async def get_market_conditions(
        self, symbol: str, limit: int = 100
    ) -> list[dict[str, Any]]:
        async with SessionLocal() as db:
            from sqlalchemy import text

            rows = await db.execute(
                text(
                    "SELECT market_condition FROM ai_decisions "
                    "WHERE symbol = :sym ORDER BY ai_timestamp DESC LIMIT :lim"
                ),
                {"sym": symbol, "lim": limit},
            )
            return [r[0] for r in rows.fetchall()]

    def _derive_pattern(self, outcome: TradeOutcome) -> str:
        mc = outcome.market_condition_at_entry
        return (
            f"{mc.trend}+{mc.volatility}+{outcome.direction}"
            f"+conf>{outcome.confidence_score:.1f}+{outcome.outcome}"
        )

    def _to_lesson(self, row: AILesson) -> Lesson:
        return Lesson(
            lesson_id=row.lesson_id,
            correlation_id=row.correlation_id,
            pattern=row.pattern,
            occurrences=row.occurrences,
            avg_pnl_impact=row.avg_pnl_impact,
            last_seen_at=row.last_seen_at,
            created_at=row.created_at,
        )


learning_store = LearningStore()
