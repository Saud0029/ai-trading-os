from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import select

from app.backtest.comparison import compare_runs
from app.backtest.data.seeder import seed_range
from app.backtest.data.store import detect_gaps, fetch_bars
from app.backtest.runner import cancel_run, start_run
from app.backtest.schemas import BacktestConfig, BacktestMetrics
from app.core.database import SessionLocal
from app.models.backtest_run import BacktestRun

router = APIRouter(prefix="/backtest", tags=["backtest"])


# ── Run management ─────────────────────────────────────────────────────────

@router.post("/runs", status_code=202)
async def create_run(config: BacktestConfig) -> dict[str, str]:
    """Start a new backtest run. Returns run_id immediately; run executes as background task."""
    run_id = await start_run(config)
    return {"run_id": run_id}


@router.get("/runs")
async def list_runs(
    run_type: str | None = Query(None),
    strategy: str | None = Query(None),
    tags: str | None = Query(None, description="Comma-separated tag filter"),
    sort_by: str = Query("created_at"),
    sort_dir: str = Query("desc"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[dict[str, Any]]:
    """List backtest runs with optional filtering and sorting."""
    async with SessionLocal() as session:
        stmt = select(BacktestRun)
        if run_type:
            stmt = stmt.where(BacktestRun.run_type == run_type)
        if strategy:
            stmt = stmt.where(BacktestRun.config["strategy"].astext == strategy)
        if tags:
            tag_list = [t.strip() for t in tags.split(",")]
            for tag in tag_list:
                stmt = stmt.where(BacktestRun.tags.contains([tag]))

        sort_col = getattr(BacktestRun, sort_by, BacktestRun.created_at)
        if sort_dir == "asc":
            stmt = stmt.order_by(sort_col.asc())
        else:
            stmt = stmt.order_by(sort_col.desc())

        stmt = stmt.offset(offset).limit(limit)
        result = await session.execute(stmt)
        runs = result.scalars().all()

    return [_run_summary(r) for r in runs]


@router.get("/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, Any]:
    """Full run detail — config, metrics, equity curve, status."""
    async with SessionLocal() as session:
        run = await session.get(BacktestRun, uuid.UUID(run_id))
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return _run_detail(run)


@router.get("/runs/{run_id}/trades")
async def get_run_trades(
    run_id: str,
    side: str | None = Query(None),
    outcome: str | None = Query(None, description="win | loss"),
    sort_by: str = Query("entry_time"),
    sort_dir: str = Query("asc"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> list[dict[str, Any]]:
    """Trade replay list, paginated and filterable."""
    async with SessionLocal() as session:
        run = await session.get(BacktestRun, uuid.UUID(run_id))
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    trades: list[dict[str, Any]] = run.trades or []

    if side:
        trades = [t for t in trades if t.get("side") == side]
    if outcome == "win":
        trades = [t for t in trades if t.get("is_winner")]
    elif outcome == "loss":
        trades = [t for t in trades if not t.get("is_winner")]

    # Sort
    reverse = sort_dir == "desc"
    trades = sorted(trades, key=lambda t: t.get(sort_by, ""), reverse=reverse)

    return trades[offset : offset + limit]


@router.post("/runs/{run_id}/cancel")
async def cancel_backtest_run(run_id: str) -> dict[str, Any]:
    """Cancel a pending or running backtest run."""
    cancelled = await cancel_run(run_id)
    return {"run_id": run_id, "cancelled": cancelled}


@router.delete("/runs/{run_id}", status_code=204)
async def delete_run(run_id: str) -> Response:
    """Delete a run and all its associated data."""
    async with SessionLocal() as session:
        run = await session.get(BacktestRun, uuid.UUID(run_id))
        if not run:
            raise HTTPException(status_code=404, detail="Run not found")
        await session.delete(run)
        await session.commit()
    return Response(status_code=204)


# ── Comparison ─────────────────────────────────────────────────────────────

@router.post("/compare")
async def compare_backtest_runs(body: dict[str, str]) -> dict[str, Any]:
    """Compare two runs. Body: {"run_id_a": "...", "run_id_b": "..."}"""
    run_id_a = body.get("run_id_a")
    run_id_b = body.get("run_id_b")
    if not run_id_a or not run_id_b:
        raise HTTPException(status_code=422, detail="run_id_a and run_id_b required")

    async with SessionLocal() as session:
        run_a = await session.get(BacktestRun, uuid.UUID(run_id_a))
        run_b = await session.get(BacktestRun, uuid.UUID(run_id_b))

    if not run_a:
        raise HTTPException(status_code=404, detail=f"Run {run_id_a} not found")
    if not run_b:
        raise HTTPException(status_code=404, detail=f"Run {run_id_b} not found")
    if not run_a.metrics or not run_b.metrics:
        raise HTTPException(status_code=409, detail="Both runs must be completed to compare")

    metrics_a = BacktestMetrics(**run_a.metrics)
    metrics_b = BacktestMetrics(**run_b.metrics)

    result = compare_runs(
        run_id_a=run_id_a,
        run_id_b=run_id_b,
        metrics_a=metrics_a,
        metrics_b=metrics_b,
        equity_curve_a=run_a.equity_curve or [],
        equity_curve_b=run_b.equity_curve or [],
        config_a=run_a.config or {},
        config_b=run_b.config or {},
    )

    return {
        "run_id_a": result.run_id_a,
        "run_id_b": result.run_id_b,
        "deltas": [
            {
                "metric": d.metric,
                "value_a": d.value_a,
                "value_b": d.value_b,
                "delta": d.delta,
                "winner": d.winner,
                "lower_is_better": d.lower_is_better,
            }
            for d in result.deltas
        ],
        "equity_curve_a": result.equity_curve_a,
        "equity_curve_b": result.equity_curve_b,
        "drawdown_curve_a": result.drawdown_curve_a,
        "drawdown_curve_b": result.drawdown_curve_b,
        "config_diff": result.config_diff,
    }


# ── OHLCV data management ──────────────────────────────────────────────────

@router.get("/ohlcv/status")
async def get_ohlcv_status(
    symbol: str = Query(...),
    timeframe: str = Query(...),
    start: str = Query(...),
    end: str = Query(...),
) -> dict[str, Any]:
    """Return OHLCV coverage summary for a symbol/timeframe/range."""
    from datetime import datetime, timezone
    start_dt = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
    end_dt = datetime.fromisoformat(end).replace(tzinfo=timezone.utc)

    bars = await fetch_bars(symbol, timeframe, start_dt, end_dt)
    gaps = await detect_gaps(symbol, timeframe, start_dt, end_dt)

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "start": start,
        "end": end,
        "total_bars": len(bars),
        "gaps": [{"start": g.start.isoformat(), "end": g.end.isoformat()} for g in gaps],
        "has_full_coverage": len(gaps) == 0,
        "coverage_pct": _coverage_pct(bars, gaps, start_dt, end_dt, timeframe),
    }


@router.post("/ohlcv/seed")
async def seed_ohlcv(body: dict[str, str]) -> dict[str, Any]:
    """Manually seed OHLCV data for a symbol/timeframe/range."""
    from datetime import datetime, timezone
    symbol = body.get("symbol", "")
    timeframe = body.get("timeframe", "1h")
    start_str = body.get("start", "")
    end_str = body.get("end", "")

    if not all([symbol, start_str, end_str]):
        raise HTTPException(status_code=422, detail="symbol, start, end required")

    start_dt = datetime.fromisoformat(start_str).replace(tzinfo=timezone.utc)
    end_dt = datetime.fromisoformat(end_str).replace(tzinfo=timezone.utc)

    count = await seed_range(symbol, timeframe, start_dt, end_dt)
    return {"symbol": symbol, "timeframe": timeframe, "bars_written": count}


# ── Helpers ────────────────────────────────────────────────────────────────

def _run_summary(run: BacktestRun) -> dict[str, Any]:
    metrics = run.metrics or {}
    return {
        "id": str(run.id),
        "run_name": run.run_name,
        "tags": run.tags or [],
        "run_type": run.run_type,
        "status": run.status,
        "strategy": (run.config or {}).get("strategy"),
        "net_return_pct": metrics.get("net_return_pct"),
        "sharpe_ratio": metrics.get("sharpe_ratio"),
        "win_rate_pct": metrics.get("win_rate_pct"),
        "max_drawdown_pct": metrics.get("max_drawdown_pct"),
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
    }


def _run_detail(run: BacktestRun) -> dict[str, Any]:
    return {
        "id": str(run.id),
        "run_name": run.run_name,
        "tags": run.tags or [],
        "run_type": run.run_type,
        "status": run.status,
        "config": run.config,
        "run_version": run.run_version,
        "metrics": run.metrics,
        "equity_curve": run.equity_curve or [],
        "sweep_results": run.sweep_results or [],
        "walk_forward_windows": run.walk_forward_windows or [],
        "error": run.error,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
    }


def _coverage_pct(bars: list, gaps: list, start: Any, end: Any, timeframe: str) -> float:
    from app.backtest.data.store import _timeframe_to_seconds
    total_seconds = (end - start).total_seconds()
    interval_seconds = _timeframe_to_seconds(timeframe)
    expected_bars = total_seconds / interval_seconds if interval_seconds > 0 else 1
    if expected_bars <= 0:
        return 100.0
    return min(100.0, len(bars) / expected_bars * 100)
