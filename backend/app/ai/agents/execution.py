from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Any

from app.ai.agents.base import BaseAgent
from app.ai.events import AIChannel
from app.ai.persistence.decision_store import decision_store
from app.ai.schemas.learning import TradeOutcome
from app.ai.schemas.analysis import MarketCondition
from app.core.logging import logger


class ExecutionAgent(BaseAgent):
    name = "execution"
    subscribe_channels = [AIChannel.RISK_APPROVED]

    async def handle_message(self, channel: str, data: dict[str, Any]) -> None:
        correlation_id = data.get("correlation_id", "unknown")
        decision_id = data.get("decision_id", "")
        symbol = data.get("symbol", "")
        direction = data.get("direction", "buy")
        confidence = float(data.get("confidence_score", 0.5))

        # Simulate paper execution — AI cannot trigger real orders
        simulated_pnl = self._simulate_pnl(confidence, direction)
        outcome = "win" if simulated_pnl > 0 else ("loss" if simulated_pnl < 0 else "breakeven")

        await decision_store.mark_executed(decision_id)

        logger.info(
            "paper_execution_simulated",
            symbol=symbol,
            direction=direction,
            pnl=simulated_pnl,
            decision_id=decision_id,
        )

        await self._emit_event(
            "trade_simulated",
            {
                "decision_id": decision_id,
                "symbol": symbol,
                "direction": direction,
                "simulated_pnl": simulated_pnl,
                "outcome": outcome,
            },
            correlation_id=correlation_id,
        )

        raw_ctx = data.get("context", {})
        raw_mc = raw_ctx.get("market_condition", {})
        try:
            mc = MarketCondition(**raw_mc)
        except Exception:
            mc = MarketCondition(
                symbol=symbol,
                trend="sideways",
                volatility="medium",
                momentum=0.0,
                volume_profile="average",
                timestamp=datetime.now(timezone.utc),
            )

        trade_outcome = TradeOutcome(
            decision_id=decision_id,
            correlation_id=correlation_id,
            symbol=symbol,
            strategy_name=data.get("strategy_name", "unknown"),
            direction=direction,
            confidence_score=confidence,
            pnl_realized=simulated_pnl,
            outcome=outcome,  # type: ignore[arg-type]
            market_condition_at_entry=mc,
            timestamp=datetime.now(timezone.utc),
        )
        await self.publish(AIChannel.TRADE_OUTCOMES, trade_outcome.model_dump(mode="json"))

    def _simulate_pnl(self, confidence: float, direction: str) -> float:
        base = random.uniform(-150, 250)
        # Higher confidence → bias toward positive
        bias = (confidence - 0.5) * 200
        return round(base + bias, 2)
