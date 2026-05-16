"""Tests for rule_gate validation logic."""
import uuid
from datetime import datetime, timezone

from app.ai.rule_gate import MIN_CONFIDENCE, validate
from app.ai.schemas.analysis import AIAnalysis, AnalysisContext, MarketCondition


def _analysis(
    recommendation: str = "proceed",
    confidence: float = 0.75,
    flags: list[str] | None = None,
) -> AIAnalysis:
    return AIAnalysis(
        decision_id=str(uuid.uuid4()),
        recommendation=recommendation,  # type: ignore[arg-type]
        confidence_score=confidence,
        reasoning="test",
        risk_flags=flags or [],
        provider="stub",
        latency_ms=1.0,
        timestamp=datetime.now(timezone.utc),
    )


def _ctx(symbol: str = "BTC/USDT", direction: str = "buy") -> AnalysisContext:
    return AnalysisContext(
        symbol=symbol,
        timeframe="1h",
        market_condition=MarketCondition(
            symbol=symbol,
            trend="bullish",
            volatility="medium",
            momentum=0.3,
            volume_profile="above_avg",
            timestamp=datetime.now(timezone.utc),
        ),
        strategy_name="rsi",
        signal_direction=direction,  # type: ignore[arg-type]
        indicator_snapshot={"rsi": 55.0},
    )


def test_valid_proceed_passes() -> None:
    result = validate(_analysis("proceed", 0.75), _ctx())
    assert result.passed
    assert result.reason == "All rule gate checks passed"


def test_hold_recommendation_fails() -> None:
    result = validate(_analysis("hold"), _ctx())
    assert not result.passed
    assert "hold" in result.reason


def test_reject_recommendation_fails() -> None:
    result = validate(_analysis("reject"), _ctx())
    assert not result.passed


def test_low_confidence_fails() -> None:
    result = validate(_analysis("proceed", confidence=MIN_CONFIDENCE - 0.01), _ctx())
    assert not result.passed
    assert "Confidence" in result.reason


def test_exact_min_confidence_fails() -> None:
    result = validate(_analysis("proceed", confidence=MIN_CONFIDENCE - 0.001), _ctx())
    assert not result.passed


def test_unknown_symbol_fails() -> None:
    result = validate(_analysis("proceed", 0.75), _ctx(symbol="SHIB/USDT"))
    assert not result.passed
    assert "SHIB/USDT" in result.reason


def test_blocking_flag_overbought_fails() -> None:
    result = validate(_analysis("proceed", 0.75, flags=["overbought"]), _ctx())
    assert not result.passed
    assert "overbought" in result.reason


def test_blocking_flag_counter_trend_fails() -> None:
    result = validate(_analysis("proceed", 0.75, flags=["counter_trend"]), _ctx())
    assert not result.passed


def test_non_blocking_flag_passes() -> None:
    result = validate(_analysis("proceed", 0.75, flags=["minor_divergence"]), _ctx())
    assert result.passed


def test_gate_version_present() -> None:
    result = validate(_analysis("proceed", 0.75), _ctx())
    assert result.gate_version == "1.0"
