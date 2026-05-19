from __future__ import annotations

from app.backtest.schemas import BacktestMetrics

_DEFAULT_WEIGHTS = {
    "sharpe_ratio": 0.30,
    "profit_factor": 0.25,
    "max_drawdown_pct": 0.20,   # lower is better
    "win_rate_pct": 0.15,
    "net_return_pct": 0.10,
}


def rank_results(
    metrics_list: list[dict | BacktestMetrics],
    weights: dict[str, float] | None = None,
) -> list[int]:
    """
    Rank a list of BacktestMetrics (or dicts) by composite weighted score.
    Returns a list of indices sorted best-first.

    For max_drawdown_pct, lower is better — score is inverted.
    """
    if not metrics_list:
        return []

    w = weights or _DEFAULT_WEIGHTS

    # Normalize to dicts
    items: list[dict] = [
        m.model_dump() if isinstance(m, BacktestMetrics) else m
        for m in metrics_list
    ]

    metrics_keys = ["sharpe_ratio", "profit_factor", "max_drawdown_pct", "win_rate_pct", "net_return_pct"]

    # Extract raw values
    raw: dict[str, list[float]] = {}
    for key in metrics_keys:
        raw[key] = [float(item.get(key, 0) or 0) for item in items]

    # Normalize each metric to [0, 1]
    normalized: dict[str, list[float]] = {}
    for key in metrics_keys:
        vals = raw[key]
        mn, mx = min(vals), max(vals)
        if mx == mn:
            normalized[key] = [0.5] * len(vals)
        else:
            normalized[key] = [(v - mn) / (mx - mn) for v in vals]

    # Compute composite scores
    scores = []
    for i in range(len(items)):
        score = 0.0
        for key in metrics_keys:
            norm_val = normalized[key][i]
            if key == "max_drawdown_pct":
                norm_val = 1.0 - norm_val   # invert: lower drawdown = higher score
            score += w.get(key, 0.0) * norm_val
        scores.append(score)

    # Return indices sorted by score descending
    return sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
