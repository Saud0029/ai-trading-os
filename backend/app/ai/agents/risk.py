from __future__ import annotations

from decimal import Decimal
from typing import Any

from app.ai.agents.base import BaseAgent
from app.ai.events import AIChannel
from app.ai.persistence.decision_store import decision_store
from app.engine.risk import risk_engine

_MOCK_BALANCE = Decimal("100000")
_MOCK_DAILY_LOSS = Decimal("0")
_MOCK_OPEN_TRADES = 0
_MOCK_TRADE_RISK = Decimal("200")


class RiskAgent(BaseAgent):
    name = "risk"
    subscribe_channels = [AIChannel.SIGNALS]

    async def handle_message(self, channel: str, data: dict[str, Any]) -> None:
        correlation_id = data.get("correlation_id", "unknown")
        decision_id = data.get("decision_id", "")
        symbol = data.get("symbol", "")

        result = risk_engine.check_new_trade(
            account_balance=_MOCK_BALANCE,
            trade_risk_amount=_MOCK_TRADE_RISK,
            daily_loss=_MOCK_DAILY_LOSS,
            open_trade_count=_MOCK_OPEN_TRADES,
            symbol=symbol,
        )

        await decision_store._update_risk_result(decision_id, result.approved)

        await self._emit_event(
            "risk_validated",
            {
                "decision_id": decision_id,
                "symbol": symbol,
                "approved": result.approved,
                "reason": result.reason,
            },
            correlation_id=correlation_id,
        )

        if result.approved:
            data["risk_approved"] = True
            data["risk_reason"] = result.reason
            await self.publish(AIChannel.RISK_APPROVED, data)
        else:
            data["risk_approved"] = False
            data["risk_reason"] = result.reason
            await self.publish(AIChannel.RISK_REJECTED, data)
