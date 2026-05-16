from __future__ import annotations

import uuid
from typing import Any

from app.ai.agents.base import BaseAgent
from app.ai.events import AIChannel
from app.ai.persistence.decision_store import decision_store
from app.ai.providers.stub import stub_provider
from app.ai.rule_gate import validate as rule_gate_validate
from app.ai.schemas.analysis import AIAnalysis, AnalysisContext, MarketCondition
from app.core.logging import logger
from app.strategies.base import StrategyConfig
from app.strategies.market_data import generate_candles
from app.strategies.registry import all_registered

_TIMEFRAME = "1h"
_DEFAULT_STRATEGIES = ["rsi", "ema_crossover", "macd"]


class StrategyAgent(BaseAgent):
    name = "strategy"
    subscribe_channels = [AIChannel.MARKET_CONDITIONS]

    def __init__(self) -> None:
        super().__init__()
        self._strategy_instances: dict[str, Any] = {}

    async def handle_message(self, channel: str, data: dict[str, Any]) -> None:
        correlation_id = data.get("correlation_id", str(uuid.uuid4()))
        try:
            condition = MarketCondition(**{k: v for k, v in data.items() if k != "correlation_id"})
        except Exception:
            return

        symbol = condition.symbol
        candles = generate_candles(symbol, count=100, timeframe_minutes=60)
        registered = all_registered()

        for strategy_name in _DEFAULT_STRATEGIES:
            if strategy_name not in registered:
                continue

            strategy = self._get_or_create(strategy_name, symbol)
            try:
                signal = strategy.analyze(candles)
            except Exception as exc:
                logger.warning("strategy_analyze_error", strategy=strategy_name, error=str(exc))
                continue

            if signal.action not in ("buy", "sell"):
                continue

            indicator_snapshot = {
                k: float(v) if hasattr(v, "__float__") else v
                for k, v in signal.metadata.items()
                if isinstance(v, (int, float))
            }
            indicator_snapshot.setdefault("rsi", 50.0)

            context = AnalysisContext(
                symbol=symbol,
                timeframe=_TIMEFRAME,
                market_condition=condition,
                strategy_name=strategy_name,
                signal_direction=signal.action,  # type: ignore[arg-type]
                indicator_snapshot=indicator_snapshot,
            )

            analysis: AIAnalysis = await stub_provider.analyze(context)
            gate = rule_gate_validate(analysis, context)

            await decision_store.save(
                analysis=analysis,
                context=context,
                correlation_id=correlation_id,
                rule_gate_passed=gate.passed,
                risk_engine_passed=None,
                executed=False,
            )

            await self._emit_event(
                "signal_analyzed",
                {
                    "symbol": symbol,
                    "strategy": strategy_name,
                    "recommendation": analysis.recommendation,
                    "confidence": analysis.confidence_score,
                    "gate_passed": gate.passed,
                },
                correlation_id=correlation_id,
            )

            if gate.passed:
                payload = {
                    "correlation_id": correlation_id,
                    "decision_id": analysis.decision_id,
                    "symbol": symbol,
                    "strategy_name": strategy_name,
                    "direction": signal.action,
                    "confidence_score": analysis.confidence_score,
                    "entry_price": str(signal.entry_price or 0),
                    "stop_loss": str(signal.stop_loss or 0),
                    "context": context.model_dump(mode="json"),
                    "analysis": analysis.model_dump(mode="json"),
                }
                await self.publish(AIChannel.SIGNALS, payload)

    def _get_or_create(self, strategy_name: str, symbol: str) -> Any:
        key = f"{strategy_name}:{symbol}"
        if key not in self._strategy_instances:
            cls = all_registered()[strategy_name]
            config = StrategyConfig(
                strategy_id=f"ai_{strategy_name}_{symbol.replace('/', '_')}",
                impl=strategy_name,
                symbol=symbol,
                timeframe=_TIMEFRAME,
            )
            inst = cls(config)
            inst.start()
            self._strategy_instances[key] = inst
        return self._strategy_instances[key]
