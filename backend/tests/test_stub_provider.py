"""Tests for StubProvider deterministic logic."""
import pytest
from datetime import datetime, timezone

from app.ai.providers.stub import StubProvider
from app.ai.schemas.analysis import AnalysisContext, MarketCondition


def _ctx(
    trend: str = "bullish",
    volatility: str = "medium",
    momentum: float = 0.3,
    volume_profile: str = "above_avg",
    direction: str = "buy",
    rsi: float = 55.0,
    ema_diff: float = 0.5,
) -> AnalysisContext:
    return AnalysisContext(
        symbol="BTC/USDT",
        timeframe="1h",
        market_condition=MarketCondition(
            symbol="BTC/USDT",
            trend=trend,  # type: ignore[arg-type]
            volatility=volatility,  # type: ignore[arg-type]
            momentum=momentum,
            volume_profile=volume_profile,  # type: ignore[arg-type]
            timestamp=datetime.now(timezone.utc),
        ),
        strategy_name="rsi",
        signal_direction=direction,  # type: ignore[arg-type]
        indicator_snapshot={"rsi": rsi, "ema_diff": ema_diff},
    )


@pytest.mark.asyncio
async def test_overbought_bearish_buy_rejected() -> None:
    provider = StubProvider()
    result = await provider.analyze(_ctx(trend="bearish", rsi=75.0, direction="buy"))
    assert result.recommendation == "reject"
    assert "overbought" in result.risk_flags
    assert result.confidence_score >= 0.8


@pytest.mark.asyncio
async def test_strong_bullish_buy_proceeds() -> None:
    provider = StubProvider()
    result = await provider.analyze(
        _ctx(trend="bullish", momentum=0.5, volume_profile="above_avg", rsi=55.0, ema_diff=0.9, direction="buy")
    )
    assert result.recommendation == "proceed"
    assert result.confidence_score >= 0.7


@pytest.mark.asyncio
async def test_sideways_market_holds() -> None:
    provider = StubProvider()
    result = await provider.analyze(_ctx(trend="sideways", rsi=50.0, momentum=0.0))
    assert result.recommendation == "hold"
    assert "sideways_market" in result.risk_flags


@pytest.mark.asyncio
async def test_high_volatility_holds() -> None:
    provider = StubProvider()
    result = await provider.analyze(_ctx(trend="bullish", volatility="high", rsi=52.0))
    assert result.recommendation == "hold"
    assert "high_volatility" in result.risk_flags


@pytest.mark.asyncio
async def test_counter_trend_rejected() -> None:
    provider = StubProvider()
    result = await provider.analyze(_ctx(trend="bearish", rsi=50.0, direction="buy", momentum=-0.1))
    assert result.recommendation == "reject"
    assert "counter_trend" in result.risk_flags


@pytest.mark.asyncio
async def test_analysis_has_unique_decision_id() -> None:
    provider = StubProvider()
    r1 = await provider.analyze(_ctx())
    r2 = await provider.analyze(_ctx())
    assert r1.decision_id != r2.decision_id


@pytest.mark.asyncio
async def test_provider_name_is_stub() -> None:
    provider = StubProvider()
    result = await provider.analyze(_ctx())
    assert result.provider == "stub"


@pytest.mark.asyncio
async def test_latency_ms_is_positive() -> None:
    provider = StubProvider()
    result = await provider.analyze(_ctx())
    assert result.latency_ms >= 0


@pytest.mark.asyncio
async def test_metadata_contains_stub_version() -> None:
    provider = StubProvider()
    result = await provider.analyze(_ctx())
    assert result.metadata.get("stub_version") == "1.0"
