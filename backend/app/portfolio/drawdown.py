from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from app.schemas.portfolio import DrawdownPoint, DrawdownReport, DrawdownSummary


@dataclass
class DrawdownResult:
    max_drawdown_pct: float
    max_drawdown_usd: float
    current_drawdown_pct: float
    current_drawdown_usd: float
    drawdown_duration_bars: int
    curve: list[tuple[str, float, float]] = field(default_factory=list)


def compute_drawdown(equity_curve: list[tuple[str, float]]) -> DrawdownResult:
    if not equity_curve:
        return DrawdownResult(0.0, 0.0, 0.0, 0.0, 0)

    peak = equity_curve[0][1]
    max_dd_pct = 0.0
    max_dd_usd = 0.0
    max_duration = 0
    in_drawdown_since: Optional[int] = None
    curve_points: list[tuple[str, float, float]] = []

    for i, (ts, eq) in enumerate(equity_curve):
        if eq > peak:
            peak = eq
            in_drawdown_since = None

        dd_pct = (peak - eq) / peak if peak > 0 else 0.0
        dd_usd = peak - eq

        if dd_pct > 0:
            if in_drawdown_since is None:
                in_drawdown_since = i
            duration = i - in_drawdown_since + 1
            if duration > max_duration:
                max_duration = duration
        else:
            in_drawdown_since = None

        if dd_pct > max_dd_pct:
            max_dd_pct = dd_pct
            max_dd_usd = dd_usd

        curve_points.append((ts, round(dd_pct, 6), eq))

    last_eq = equity_curve[-1][1]
    current_peak = max(eq for _, eq in equity_curve)
    current_dd_pct = (current_peak - last_eq) / current_peak if current_peak > 0 else 0.0
    current_dd_usd = current_peak - last_eq

    return DrawdownResult(
        max_drawdown_pct=round(max_dd_pct, 6),
        max_drawdown_usd=round(max_dd_usd, 2),
        current_drawdown_pct=round(current_dd_pct, 6),
        current_drawdown_usd=round(current_dd_usd, 2),
        drawdown_duration_bars=max_duration,
        curve=curve_points,
    )


def summary_from_result(result: DrawdownResult) -> DrawdownSummary:
    return DrawdownSummary(
        max_drawdown_pct=result.max_drawdown_pct,
        max_drawdown_usd=Decimal(str(result.max_drawdown_usd)),
        current_drawdown_pct=result.current_drawdown_pct,
        current_drawdown_usd=Decimal(str(result.current_drawdown_usd)),
        drawdown_duration_bars=result.drawdown_duration_bars,
    )


def to_drawdown_report(result: DrawdownResult, window: str) -> DrawdownReport:
    return DrawdownReport(
        summary=summary_from_result(result),
        curve=[
            DrawdownPoint(
                timestamp=ts,
                drawdown_pct=round(dd_pct * 100, 4),
                equity=Decimal(str(eq)),
            )
            for ts, dd_pct, eq in result.curve
        ],
        window=window,
    )
