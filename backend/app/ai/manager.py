from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from app.ai.events import AIChannel
from app.ai.schemas.agent import AgentStatus
from app.core.logging import logger

if TYPE_CHECKING:
    from app.ai.agents.base import BaseAgent

HEARTBEAT_STALE_SECONDS = 45.0
WATCHDOG_INTERVAL = 20.0


class AgentManager:
    def __init__(self) -> None:
        self._agents: list[BaseAgent] = []
        self._watchdog_task: asyncio.Task | None = None  # type: ignore[type-arg]

    def register(self, agent: BaseAgent) -> None:
        self._agents.append(agent)

    async def start_all(self) -> None:
        for agent in self._agents:
            await agent.start()
            logger.info("agent_started", agent=agent.name)
        self._watchdog_task = asyncio.create_task(self._watchdog(), name="agent_watchdog")

    async def stop_all(self) -> None:
        if self._watchdog_task and not self._watchdog_task.done():
            self._watchdog_task.cancel()
            try:
                await self._watchdog_task
            except (asyncio.CancelledError, Exception):
                pass
        for agent in reversed(self._agents):
            await agent.stop()
            logger.info("agent_stopped", agent=agent.name)

    def get_all_statuses(self) -> list[AgentStatus]:
        return [a.get_status() for a in self._agents]

    async def _watchdog(self) -> None:
        while True:
            try:
                await asyncio.sleep(WATCHDOG_INTERVAL)
                now = datetime.now(timezone.utc)
                for agent in self._agents:
                    age = (now - agent._last_heartbeat).total_seconds()
                    if age > HEARTBEAT_STALE_SECONDS and agent._state != "stopped":
                        agent._state = "degraded"
                        logger.warning(
                            "agent_stale_heartbeat",
                            agent=agent.name,
                            age_seconds=age,
                        )
                        await agent._emit_event(
                            "agent_health_warning",
                            {"heartbeat_age_seconds": age},
                            correlation_id="watchdog",
                        )
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("watchdog_error", error=str(exc))


def _build_manager() -> AgentManager:
    from app.ai.agents.execution import ExecutionAgent
    from app.ai.agents.learning import LearningAgent
    from app.ai.agents.market_scanner import MarketScannerAgent
    from app.ai.agents.risk import RiskAgent
    from app.ai.agents.strategy import StrategyAgent

    mgr = AgentManager()
    mgr.register(MarketScannerAgent())
    mgr.register(StrategyAgent())
    mgr.register(RiskAgent())
    mgr.register(ExecutionAgent())
    mgr.register(LearningAgent())
    return mgr


agent_manager = _build_manager()
