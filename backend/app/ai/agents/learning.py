from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.ai.agents.base import BaseAgent
from app.ai.events import AIChannel
from app.ai.persistence.learning_store import learning_store
from app.ai.schemas.analysis import MarketCondition
from app.ai.schemas.learning import TradeOutcome


class LearningAgent(BaseAgent):
    name = "learning"
    subscribe_channels = [AIChannel.TRADE_OUTCOMES, AIChannel.RISK_REJECTED]

    async def handle_message(self, channel: str, data: dict[str, Any]) -> None:
        correlation_id = data.get("correlation_id", "unknown")

        if channel == AIChannel.TRADE_OUTCOMES:
            await self._handle_outcome(data, correlation_id)
        elif channel == AIChannel.RISK_REJECTED:
            await self._handle_rejection(data, correlation_id)

    async def _handle_outcome(self, data: dict[str, Any], correlation_id: str) -> None:
        raw_mc = data.get("market_condition_at_entry", {})
        try:
            mc = MarketCondition(**raw_mc)
        except Exception:
            mc = MarketCondition(
                symbol=data.get("symbol", "UNKNOWN"),
                trend="sideways",
                volatility="medium",
                momentum=0.0,
                volume_profile="average",
                timestamp=datetime.now(timezone.utc),
            )

        outcome = TradeOutcome(
            decision_id=data.get("decision_id", ""),
            correlation_id=correlation_id,
            symbol=data.get("symbol", "UNKNOWN"),
            strategy_name=data.get("strategy_name", "unknown"),
            direction=data.get("direction", "buy"),
            confidence_score=float(data.get("confidence_score", 0.5)),
            pnl_realized=float(data.get("pnl_realized", 0.0)),
            outcome=data.get("outcome", "breakeven"),  # type: ignore[arg-type]
            market_condition_at_entry=mc,
            timestamp=datetime.now(timezone.utc),
        )

        await learning_store.record_outcome(outcome)

        await self._emit_event(
            "lesson_recorded",
            {
                "symbol": outcome.symbol,
                "outcome": outcome.outcome,
                "pnl": outcome.pnl_realized,
            },
            correlation_id=correlation_id,
        )

    async def _handle_rejection(self, data: dict[str, Any], correlation_id: str) -> None:
        symbol = data.get("symbol", "UNKNOWN")
        reason = data.get("risk_reason", "unknown")
        strategy = data.get("strategy_name", "unknown")
        pattern = f"risk_rejected|{symbol}|{strategy}|{reason[:40]}"

        await learning_store.upsert_lesson(pattern, 0.0, correlation_id)

        await self._emit_event(
            "rejection_learned",
            {"symbol": symbol, "reason": reason},
            correlation_id=correlation_id,
        )
