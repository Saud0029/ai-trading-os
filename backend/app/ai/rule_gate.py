"""Rule gate: validates AI analysis before it reaches the risk engine.

This is a hard constraint layer. AI analysis passes through here only.
AI cannot bypass it, and the risk engine is never called without this gate passing.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.ai.schemas.analysis import AIAnalysis, AnalysisContext

GATE_VERSION = "1.0"
MIN_CONFIDENCE = 0.50
ALLOWED_SYMBOLS = {
    "BTC/USDT",
    "ETH/USDT",
    "BNB/USDT",
    "SOL/USDT",
    "ADA/USDT",
    "XRP/USDT",
    "DOGE/USDT",
    "MATIC/USDT",
}
BLOCKING_FLAGS = {"overbought", "oversold_counter_signal", "counter_trend"}


@dataclass
class RuleGateResult:
    passed: bool
    reason: str
    gate_version: str = GATE_VERSION


def validate(analysis: AIAnalysis, context: AnalysisContext) -> RuleGateResult:
    """Returns RuleGateResult. Only passed=True allows proceeding to risk engine."""

    if analysis.recommendation != "proceed":
        return RuleGateResult(
            passed=False,
            reason=f"AI recommendation is '{analysis.recommendation}', not 'proceed'",
        )

    if analysis.confidence_score < MIN_CONFIDENCE:
        return RuleGateResult(
            passed=False,
            reason=f"Confidence {analysis.confidence_score:.2f} below minimum {MIN_CONFIDENCE}",
        )

    if context.symbol not in ALLOWED_SYMBOLS:
        return RuleGateResult(
            passed=False,
            reason=f"Symbol '{context.symbol}' not in allowed list",
        )

    blocking = set(analysis.risk_flags) & BLOCKING_FLAGS
    if blocking:
        return RuleGateResult(
            passed=False,
            reason=f"Blocking risk flags present: {', '.join(sorted(blocking))}",
        )

    if context.signal_direction not in ("buy", "sell"):
        return RuleGateResult(
            passed=False,
            reason=f"Invalid signal direction: '{context.signal_direction}'",
        )

    return RuleGateResult(passed=True, reason="All rule gate checks passed")
