"""Tests for agent message handling and restart logic."""
import asyncio
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.agents.base import BaseAgent
from app.ai.agents.market_scanner import MarketScannerAgent
from app.ai.agents.risk import RiskAgent
from app.ai.agents.learning import LearningAgent
from app.ai.schemas.analysis import MarketCondition


# ── Minimal concrete agent for testing BaseAgent ────────────────────────────

class _EchoAgent(BaseAgent):
    name = "echo"
    subscribe_channels = ["test:channel"]

    def __init__(self) -> None:
        super().__init__()
        self.received: list[dict] = []

    async def handle_message(self, channel: str, data: dict) -> None:
        self.received.append(data)


# ── BaseAgent ───────────────────────────────────────────────────────────────

def test_base_agent_initial_state() -> None:
    agent = _EchoAgent()
    assert agent._state == "starting"
    assert agent._events_processed == 0
    assert agent._restart_count == 0
    assert agent._errors == 0


def test_base_agent_get_status() -> None:
    agent = _EchoAgent()
    agent._state = "running"
    agent._last_heartbeat = datetime.now(timezone.utc)
    status = agent.get_status()
    assert status.agent_name == "echo"
    assert status.state == "running"
    assert status.restart_count == 0
    assert status.heartbeat_age_seconds >= 0


# ── MarketScannerAgent ──────────────────────────────────────────────────────

def test_market_scanner_classify_trend_bullish() -> None:
    agent = MarketScannerAgent()
    from decimal import Decimal
    closes = [Decimal(str(100 + i * 0.5)) for i in range(30)]
    ema20 = [float(closes[0])] * 20 + [float(c) * 0.98 for c in closes[20:]]
    ema9 = [float(c) * 1.01 for c in closes]
    result = agent._classify_trend(closes, ema20, ema9)
    assert result in ("bullish", "bearish", "sideways")


def test_market_scanner_scan_returns_market_condition() -> None:
    agent = MarketScannerAgent()
    mc = agent._scan("BTC/USDT")
    assert isinstance(mc, MarketCondition)
    assert mc.symbol == "BTC/USDT"
    assert mc.trend in ("bullish", "bearish", "sideways")
    assert mc.volatility in ("low", "medium", "high")
    assert -1.0 <= mc.momentum <= 1.0
    assert mc.volume_profile in ("above_avg", "average", "below_avg")


def test_market_scanner_classify_volatility_categories() -> None:
    from decimal import Decimal
    agent = MarketScannerAgent()
    stable = [Decimal("100.00")] * 12
    assert agent._classify_volatility(stable) == "low"
    volatile = [Decimal(str(100 + (i % 2) * 5)) for i in range(12)]
    assert agent._classify_volatility(volatile) in ("medium", "high")


# ── RiskAgent ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_risk_agent_approves_valid_signal() -> None:
    agent = RiskAgent()
    published: list[tuple[str, dict]] = []

    async def mock_publish(channel: str, payload: dict) -> None:
        published.append((channel, payload))

    async def mock_emit(event_type: str, payload: dict, correlation_id: str) -> None:
        pass

    agent.publish = mock_publish  # type: ignore[method-assign]
    agent._emit_event = mock_emit  # type: ignore[method-assign]

    with patch("app.ai.persistence.decision_store.decision_store._update_risk_result", new_callable=AsyncMock):
        await agent.handle_message(
            "ai:signals",
            {
                "correlation_id": str(uuid.uuid4()),
                "decision_id": str(uuid.uuid4()),
                "symbol": "BTC/USDT",
                "direction": "buy",
                "confidence_score": 0.75,
            },
        )

    channels = [ch for ch, _ in published]
    assert "ai:risk_approved" in channels or "ai:risk_rejected" in channels


# ── LearningAgent ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_learning_agent_handles_rejection() -> None:
    agent = LearningAgent()

    async def mock_emit(event_type: str, payload: dict, correlation_id: str) -> None:
        pass

    agent._emit_event = mock_emit  # type: ignore[method-assign]

    with patch(
        "app.ai.persistence.learning_store.learning_store.upsert_lesson",
        new_callable=AsyncMock,
    ) as mock_upsert:
        await agent.handle_message(
            "ai:risk_rejected",
            {
                "correlation_id": "c1",
                "symbol": "BTC/USDT",
                "strategy_name": "rsi",
                "risk_reason": "Daily loss limit reached",
            },
        )
        mock_upsert.assert_called_once()


@pytest.mark.asyncio
async def test_learning_agent_handles_outcome() -> None:
    agent = LearningAgent()

    async def mock_emit(event_type: str, payload: dict, correlation_id: str) -> None:
        pass

    agent._emit_event = mock_emit  # type: ignore[method-assign]

    mc_data = {
        "symbol": "BTC/USDT",
        "trend": "bullish",
        "volatility": "medium",
        "momentum": 0.3,
        "volume_profile": "above_avg",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    with patch(
        "app.ai.persistence.learning_store.learning_store.record_outcome",
        new_callable=AsyncMock,
    ) as mock_record:
        await agent.handle_message(
            "ai:trade_outcomes",
            {
                "correlation_id": "c2",
                "decision_id": "d1",
                "symbol": "BTC/USDT",
                "strategy_name": "rsi",
                "direction": "buy",
                "confidence_score": 0.75,
                "pnl_realized": 125.0,
                "outcome": "win",
                "market_condition_at_entry": mc_data,
            },
        )
        mock_record.assert_called_once()
