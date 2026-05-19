from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.backtest.schemas import BacktestMetrics, EquityPoint


@dataclass
class MetricDelta:
    metric: str
    value_a: float | None
    value_b: float | None
    delta: float | None         # B - A
    winner: str | None          # "a" | "b" | "tie"
    lower_is_better: bool = False


@dataclass
class ComparisonResult:
    run_id_a: str
    run_id_b: str
    deltas: list[MetricDelta]
    equity_curve_a: list[dict[str, Any]]
    equity_curve_b: list[dict[str, Any]]
    drawdown_curve_a: list[dict[str, Any]]
    drawdown_curve_b: list[dict[str, Any]]
    config_diff: dict[str, dict[str, Any]]   # {field: {"a": val_a, "b": val_b}}


def compare_runs(
    run_id_a: str,
    run_id_b: str,
    metrics_a: BacktestMetrics,
    metrics_b: BacktestMetrics,
    equity_curve_a: list[dict[str, Any]],
    equity_curve_b: list[dict[str, Any]],
    config_a: dict[str, Any],
    config_b: dict[str, Any],
) -> ComparisonResult:
    """
    Pure computation — no DB access. Returns comparison of two runs.
    """
    deltas = _compute_deltas(metrics_a, metrics_b)

    # Extract drawdown curves from equity curves
    drawdown_a = [{"ts": p["ts"], "drawdown_pct": p.get("drawdown_pct", 0.0)} for p in equity_curve_a]
    drawdown_b = [{"ts": p["ts"], "drawdown_pct": p.get("drawdown_pct", 0.0)} for p in equity_curve_b]

    config_diff = _compute_config_diff(config_a, config_b)

    return ComparisonResult(
        run_id_a=run_id_a,
        run_id_b=run_id_b,
        deltas=deltas,
        equity_curve_a=equity_curve_a,
        equity_curve_b=equity_curve_b,
        drawdown_curve_a=drawdown_a,
        drawdown_curve_b=drawdown_b,
        config_diff=config_diff,
    )


def _compute_deltas(a: BacktestMetrics, b: BacktestMetrics) -> list[MetricDelta]:
    fields = [
        ("net_return_pct", False),
        ("sharpe_ratio", False),
        ("sortino_ratio", False),
        ("calmar_ratio", False),
        ("max_drawdown_pct", True),    # lower is better
        ("win_rate_pct", False),
        ("profit_factor", False),
        ("total_trades", False),
        ("avg_trade", False),
        ("largest_win", False),
        ("largest_loss", True),        # lower magnitude loss is better
        ("recovery_factor", False),
    ]

    deltas = []
    for field_name, lower_is_better in fields:
        val_a = getattr(a, field_name, None)
        val_b = getattr(b, field_name, None)

        if val_a is None or val_b is None:
            delta = None
            winner = None
        else:
            val_a = float(val_a)
            val_b = float(val_b)
            delta = val_b - val_a
            if abs(delta) < 1e-9:
                winner = "tie"
            elif lower_is_better:
                winner = "b" if val_b < val_a else "a"
            else:
                winner = "b" if val_b > val_a else "a"

        deltas.append(MetricDelta(
            metric=field_name,
            value_a=val_a,
            value_b=val_b,
            delta=delta,
            winner=winner,
            lower_is_better=lower_is_better,
        ))

    return deltas


def _compute_config_diff(config_a: dict[str, Any], config_b: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return only the fields that differ between two configs."""
    diff = {}
    all_keys = set(config_a) | set(config_b)
    # Skip non-reproducibility fields
    skip = {"run_name", "tags", "priority", "max_runtime_minutes"}
    for key in all_keys:
        if key in skip:
            continue
        va = config_a.get(key)
        vb = config_b.get(key)
        if va != vb:
            diff[key] = {"a": va, "b": vb}
    return diff
