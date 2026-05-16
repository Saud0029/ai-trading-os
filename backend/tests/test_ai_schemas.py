"""Tests for AI schema validation and serialization."""
from datetime import datetime, timezone

from app.ai.schemas.analysis import AIAnalysis, AnalysisContext, MarketCondition
from app.ai.schemas.agent import AgentStatus
from app.ai.schemas.events import AgentEvent
from app.ai.schemas.learning import Lesson, TradeOutcome


def _mc(symbol: str = "BTC/USDT") -> MarketCondition:
    return MarketCondition(
        symbol=symbol,
        trend="bullish",
        volatility="medium",
        momentum=0.4,
        volume_profile="above_avg",
        timestamp=datetime.now(timezone.utc),
    )


def test_market_condition_validates_trend() -> None:
    mc = _mc()
    assert mc.trend == "bullish"
    assert -1.0 <= mc.momentum <= 1.0


def test_analysis_context_roundtrip() -> None:
    ctx = AnalysisContext(
        symbol="ETH/USDT",
        timeframe="1h",
        market_condition=_mc("ETH/USDT"),
        strategy_name="rsi",
        signal_direction="buy",
        indicator_snapshot={"rsi": 62.3, "ema_diff": 0.8},
    )
    dumped = ctx.model_dump(mode="json")
    restored = AnalysisContext(**dumped)
    assert restored.symbol == "ETH/USDT"
    assert restored.indicator_snapshot["rsi"] == 62.3


def test_ai_analysis_has_decision_id() -> None:
    import uuid
    did = str(uuid.uuid4())
    analysis = AIAnalysis(
        decision_id=did,
        recommendation="proceed",
        confidence_score=0.78,
        reasoning="test",
        risk_flags=[],
        provider="stub",
        latency_ms=1.2,
        timestamp=datetime.now(timezone.utc),
    )
    assert analysis.decision_id == did
    assert analysis.metadata == {}


def test_ai_analysis_metadata_defaults_empty() -> None:
    analysis = AIAnalysis(
        decision_id="x",
        recommendation="hold",
        confidence_score=0.55,
        reasoning="test",
        risk_flags=["high_volatility"],
        provider="stub",
        latency_ms=0.5,
        timestamp=datetime.now(timezone.utc),
    )
    assert isinstance(analysis.metadata, dict)
    assert len(analysis.metadata) == 0


def test_agent_event_payload_is_typed_dict() -> None:
    event = AgentEvent(
        event_id="e1",
        agent_name="market_scanner",
        event_type="market_condition_published",
        payload={"symbol": "BTC/USDT", "trend": "bullish"},
        correlation_id="corr-1",
        timestamp=datetime.now(timezone.utc),
    )
    assert isinstance(event.payload, dict)
    assert event.payload["symbol"] == "BTC/USDT"


def test_agent_status_heartbeat_age() -> None:
    status = AgentStatus(
        agent_name="risk",
        state="running",
        last_heartbeat=datetime.now(timezone.utc),
        last_event_type="risk_validated",
        events_processed=42,
        errors=0,
        restart_count=0,
        heartbeat_age_seconds=3.5,
    )
    assert status.heartbeat_age_seconds == 3.5
    assert status.restart_count == 0


def test_trade_outcome_serializes() -> None:
    outcome = TradeOutcome(
        decision_id="d1",
        correlation_id="c1",
        symbol="BTC/USDT",
        strategy_name="rsi",
        direction="buy",
        confidence_score=0.78,
        pnl_realized=125.50,
        outcome="win",
        market_condition_at_entry=_mc(),
        timestamp=datetime.now(timezone.utc),
    )
    d = outcome.model_dump(mode="json")
    assert d["outcome"] == "win"
    assert d["pnl_realized"] == 125.50
