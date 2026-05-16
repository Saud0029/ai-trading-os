from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import desc, select

from app.ai.schemas.analysis import AIAnalysis, AnalysisContext
from app.core.database import SessionLocal
from app.models.ai_decision import AIDecision


@dataclass
class DecisionFilter:
    symbol: Optional[str] = None
    strategy: Optional[str] = None
    provider: Optional[str] = None
    recommendation: Optional[str] = None
    from_ts: Optional[datetime] = None
    to_ts: Optional[datetime] = None


class DecisionStore:
    async def save(
        self,
        analysis: AIAnalysis,
        context: AnalysisContext,
        correlation_id: str,
        rule_gate_passed: bool,
        risk_engine_passed: Optional[bool],
        executed: bool,
    ) -> None:
        async with SessionLocal() as db:
            record = AIDecision(
                decision_id=analysis.decision_id,
                correlation_id=correlation_id,
                symbol=context.symbol,
                strategy_name=context.strategy_name,
                signal_direction=context.signal_direction,
                recommendation=analysis.recommendation,
                confidence_score=analysis.confidence_score,
                reasoning=analysis.reasoning,
                risk_flags=analysis.risk_flags,
                provider=analysis.provider,
                latency_ms=analysis.latency_ms,
                ai_metadata=analysis.metadata,
                market_condition=context.market_condition.model_dump(mode="json"),
                indicator_snapshot=context.indicator_snapshot,
                rule_gate_passed=rule_gate_passed,
                risk_engine_passed=risk_engine_passed,
                executed=executed,
                ai_timestamp=analysis.timestamp,
            )
            db.add(record)
            await db.commit()

    async def get_recent(
        self,
        filters: Optional[DecisionFilter] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[dict[str, Any]], int]:
        async with SessionLocal() as db:
            q = select(AIDecision).order_by(desc(AIDecision.ai_timestamp))

            if filters:
                if filters.symbol:
                    q = q.where(AIDecision.symbol == filters.symbol)
                if filters.strategy:
                    q = q.where(AIDecision.strategy_name == filters.strategy)
                if filters.provider:
                    q = q.where(AIDecision.provider == filters.provider)
                if filters.recommendation:
                    q = q.where(AIDecision.recommendation == filters.recommendation)
                if filters.from_ts:
                    q = q.where(AIDecision.ai_timestamp >= filters.from_ts)
                if filters.to_ts:
                    q = q.where(AIDecision.ai_timestamp <= filters.to_ts)

            count_q = q.with_only_columns(  # type: ignore[call-overload]
                AIDecision.decision_id
            )
            total_result = await db.scalars(count_q)
            total = len(list(total_result.all()))

            q = q.offset((page - 1) * page_size).limit(page_size)
            rows = list((await db.scalars(q)).all())
            return [self._to_dict(r) for r in rows], total

    async def _update_risk_result(
        self, decision_id: str, risk_engine_passed: bool
    ) -> None:
        async with SessionLocal() as db:
            row = await db.get(AIDecision, decision_id)
            if row:
                row.risk_engine_passed = risk_engine_passed
                await db.commit()

    async def mark_executed(self, decision_id: str) -> None:
        async with SessionLocal() as db:
            row = await db.get(AIDecision, decision_id)
            if row:
                row.executed = True
                await db.commit()

    async def get_by_id(self, decision_id: str) -> Optional[dict[str, Any]]:
        async with SessionLocal() as db:
            row = await db.get(AIDecision, decision_id)
            return self._to_dict(row) if row else None

    def _to_dict(self, row: AIDecision) -> dict[str, Any]:
        return {
            "decision_id": row.decision_id,
            "correlation_id": row.correlation_id,
            "symbol": row.symbol,
            "strategy_name": row.strategy_name,
            "signal_direction": row.signal_direction,
            "recommendation": row.recommendation,
            "confidence_score": row.confidence_score,
            "reasoning": row.reasoning,
            "risk_flags": row.risk_flags,
            "provider": row.provider,
            "latency_ms": row.latency_ms,
            "metadata": row.ai_metadata,
            "market_condition": row.market_condition,
            "indicator_snapshot": row.indicator_snapshot,
            "rule_gate_passed": row.rule_gate_passed,
            "risk_engine_passed": row.risk_engine_passed,
            "executed": row.executed,
            "created_at": row.created_at.isoformat(),
        }


decision_store = DecisionStore()
