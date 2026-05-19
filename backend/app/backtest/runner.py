from __future__ import annotations

import asyncio
import itertools
import json
import uuid
from datetime import datetime, timezone
from typing import Any

import structlog

from app.backtest.data.seeder import seed_range
from app.backtest.data.store import detect_gaps, fetch_bars
from app.backtest.engine import EngineResult, run_portfolio, run_single
from app.backtest.metrics import compute_metrics
from app.backtest.ranker import rank_results
from app.backtest.schemas import BacktestConfig, BacktestMetrics
from app.core.database import SessionLocal
from app.core.redis import get_redis
from app.models.backtest_run import BacktestRun

logger = structlog.get_logger(__name__)

# run_id -> asyncio.Task
_active_tasks: dict[str, asyncio.Task[None]] = {}


async def start_run(config: BacktestConfig) -> str:
    """
    Persist a BacktestRun with status=pending, dispatch background task, return run_id.
    """
    run_id = str(uuid.uuid4())
    run_type = _detect_run_type(config)

    async with SessionLocal() as session:
        run = BacktestRun(
            id=uuid.UUID(run_id),
            run_name=config.run_name,
            tags=config.tags,
            run_type=run_type,
            status="pending",
            config=config.model_dump(mode="json"),
            run_version=config.run_version,
        )
        session.add(run)
        await session.commit()

    logger.info("[BACKTEST] Run created", run_id=run_id, run_type=run_type, symbol=config.symbol, timeframe=config.timeframe)

    task = asyncio.create_task(
        _execute_run(run_id, config, run_type),
        name=f"backtest_{run_id}",
    )
    _active_tasks[run_id] = task
    task.add_done_callback(lambda t: _active_tasks.pop(run_id, None))

    return run_id


async def cancel_run(run_id: str) -> bool:
    """Cancel a running task. Returns True if task was found and cancelled."""
    task = _active_tasks.get(run_id)
    if task and not task.done():
        task.cancel()
        await _update_status(run_id, "cancelled")
        return True
    return False


async def get_active_run_ids() -> list[str]:
    return list(_active_tasks.keys())


# ── Internal execution ─────────────────────────────────────────────────────


async def _execute_run(run_id: str, config: BacktestConfig, run_type: str) -> None:
    timeout_seconds = config.max_runtime_minutes * 60

    async def _inner() -> None:
        await _update_status(run_id, "running")
        await _publish_status(run_id, "running", config.run_name)

        if run_type == "single":
            await _run_single(run_id, config)
        elif run_type == "portfolio":
            await _run_portfolio(run_id, config)
        elif run_type == "sweep":
            await _run_sweep(run_id, config)
        elif run_type == "walk_forward":
            await _run_walk_forward(run_id, config)
        else:
            raise ValueError(f"Unknown run_type: {run_type}")

    try:
        await asyncio.wait_for(_inner(), timeout=timeout_seconds)
    except asyncio.CancelledError:
        logger.info("run cancelled", run_id=run_id)
        await _update_status(run_id, "cancelled")
    except asyncio.TimeoutError:
        logger.warning("run timed out", run_id=run_id, max_runtime_minutes=config.max_runtime_minutes)
        await _update_status(run_id, "failed", error="Run exceeded max_runtime_minutes")
    except Exception as exc:
        logger.exception("run failed", run_id=run_id, error=str(exc))
        await _update_status(run_id, "failed", error=str(exc))


async def _run_single(run_id: str, config: BacktestConfig) -> None:
    strategy_name = config.strategy or (config.strategies[0] if config.strategies else None)
    if not strategy_name:
        raise ValueError("No strategy specified for single run")

    gaps = await detect_gaps(config.symbol, config.timeframe, config.start_date, config.end_date)
    if gaps:
        logger.info("[BACKTEST] Gap detected", run_id=run_id, symbol=config.symbol, gap_count=len(gaps))

    logger.info("[BACKTEST] Starting OHLCV seeding", run_id=run_id, symbol=config.symbol, timeframe=config.timeframe)
    await seed_range(config.symbol, config.timeframe, config.start_date, config.end_date)

    bars = await fetch_bars(config.symbol, config.timeframe, config.start_date, config.end_date)
    logger.info("[BACKTEST] Bars fetched", run_id=run_id, bar_count=len(bars))

    loop = asyncio.get_running_loop()

    def progress_cb(done: int, total: int) -> None:
        asyncio.run_coroutine_threadsafe(
            _publish_progress(
                run_id,
                done / total * 100 if total else 0,
                1,
                1,
                strategy_name,
                None,
            ),
            loop,
        )

    logger.info("[BACKTEST] Starting replay engine", run_id=run_id, strategy=strategy_name, bar_count=len(bars))
    print(f"[BACKTEST] Starting replay engine strategy={strategy_name} bar_count={len(bars)}", flush=True)
    try:
        result: EngineResult = await asyncio.wait_for(
            asyncio.to_thread(
                run_single, bars, config, strategy_name, config.initial_capital, progress_cb
            ),
            timeout=60.0,
        )
    except asyncio.TimeoutError:
        msg = "Replay engine exceeded 60-second timeout"
        logger.error("[BACKTEST] %s", msg, run_id=run_id, strategy=strategy_name)
        print(f"[BACKTEST] ERROR: {msg}", flush=True)
        raise RuntimeError(msg)
    metrics = compute_metrics(result, config)

    await _save_completed(run_id, result, metrics)
    await _publish_completed(run_id, metrics)


async def _run_portfolio(run_id: str, config: BacktestConfig) -> None:
    gaps = await detect_gaps(config.symbol, config.timeframe, config.start_date, config.end_date)
    if gaps:
        logger.info("[BACKTEST] Gap detected", run_id=run_id, symbol=config.symbol, gap_count=len(gaps))

    logger.info("[BACKTEST] Starting OHLCV seeding", run_id=run_id, symbol=config.symbol, timeframe=config.timeframe)
    await seed_range(config.symbol, config.timeframe, config.start_date, config.end_date)

    bars = await fetch_bars(config.symbol, config.timeframe, config.start_date, config.end_date)
    logger.info("[BACKTEST] Bars fetched", run_id=run_id, bar_count=len(bars))

    logger.info("[BACKTEST] Starting replay engine", run_id=run_id, strategies=config.strategies, bar_count=len(bars))
    result: EngineResult = await asyncio.to_thread(run_portfolio, bars, config)
    metrics = compute_metrics(result, config)

    await _save_completed(run_id, result, metrics)
    await _publish_completed(run_id, metrics)


async def _run_sweep(run_id: str, config: BacktestConfig) -> None:
    sweep_cfg = config.sweep_config
    if not sweep_cfg:
        raise ValueError("sweep_config required for sweep run")

    strategy_name = config.strategy or (config.strategies[0] if config.strategies else None)
    if not strategy_name:
        raise ValueError("No strategy specified for sweep run")

    gaps = await detect_gaps(config.symbol, config.timeframe, config.start_date, config.end_date)
    if gaps:
        logger.info("[BACKTEST] Gap detected", run_id=run_id, symbol=config.symbol, gap_count=len(gaps))

    logger.info("[BACKTEST] Starting OHLCV seeding", run_id=run_id, symbol=config.symbol, timeframe=config.timeframe)
    await seed_range(config.symbol, config.timeframe, config.start_date, config.end_date)

    bars = await fetch_bars(config.symbol, config.timeframe, config.start_date, config.end_date)
    logger.info("[BACKTEST] Bars fetched", run_id=run_id, bar_count=len(bars))

    combinations = list(_param_combinations(sweep_cfg.param_grid))
    total = len(combinations)

    sem = asyncio.Semaphore(sweep_cfg.max_concurrent)
    completed_count = 0
    sweep_results: list[dict[str, Any]] = []

    async def run_one(params: dict[str, Any]) -> tuple[dict[str, Any], BacktestMetrics]:
        nonlocal completed_count
        async with sem:
            sub_config = config.model_copy(update={"strategy_params": params})
            result: EngineResult = await asyncio.to_thread(
                run_single, bars, sub_config, strategy_name, config.initial_capital
            )
            metrics = compute_metrics(result, sub_config)
            completed_count += 1
            await _publish_progress(
                run_id,
                completed_count / total * 100,
                completed_count,
                total,
                strategy_name,
                None,
            )
            return params, metrics

    tasks = [run_one(combo) for combo in combinations]
    results = await asyncio.gather(*tasks)

    for params, metrics in results:
        sweep_results.append({"config": params, "metrics": metrics.model_dump()})

    # Rank and find best
    ranked = rank_results([r["metrics"] for r in sweep_results])
    best_idx = ranked[0] if ranked else 0
    best_metrics = BacktestMetrics(**sweep_results[best_idx]["metrics"])

    async with SessionLocal() as session:
        run = await session.get(BacktestRun, uuid.UUID(run_id))
        if run:
            run.status = "completed"
            run.completed_at = datetime.now(timezone.utc)
            run.metrics = best_metrics.model_dump()
            run.sweep_results = sweep_results
            await session.commit()

    await _publish_completed(run_id, best_metrics)


async def _run_walk_forward(run_id: str, config: BacktestConfig) -> None:
    wf_cfg = config.walk_forward_config
    if not wf_cfg:
        raise ValueError("walk_forward_config required for walk_forward run")

    strategy_name = config.strategy or (config.strategies[0] if config.strategies else None)
    if not strategy_name:
        raise ValueError("No strategy specified for walk-forward run")

    gaps = await detect_gaps(config.symbol, config.timeframe, config.start_date, config.end_date)
    if gaps:
        logger.info("[BACKTEST] Gap detected", run_id=run_id, symbol=config.symbol, gap_count=len(gaps))

    logger.info("[BACKTEST] Starting OHLCV seeding", run_id=run_id, symbol=config.symbol, timeframe=config.timeframe)
    await seed_range(config.symbol, config.timeframe, config.start_date, config.end_date)

    total_seconds = (config.end_date - config.start_date).total_seconds()
    window_seconds = total_seconds / wf_cfg.window_count
    walk_windows: list[dict[str, Any]] = []

    for i in range(wf_cfg.window_count):
        window_start = datetime.fromtimestamp(
            config.start_date.timestamp() + i * window_seconds,
            tz=timezone.utc,
        )
        window_end = datetime.fromtimestamp(
            config.start_date.timestamp() + (i + 1) * window_seconds,
            tz=timezone.utc,
        )
        split_point = datetime.fromtimestamp(
            window_start.timestamp()
            + (window_end.timestamp() - window_start.timestamp()) * wf_cfg.in_sample_ratio,
            tz=timezone.utc,
        )

        in_sample_bars = await fetch_bars(
            config.symbol, config.timeframe, window_start, split_point
        )
        out_sample_bars = await fetch_bars(
            config.symbol, config.timeframe, split_point, window_end
        )

        if not in_sample_bars or not out_sample_bars:
            continue

        in_result: EngineResult = await asyncio.to_thread(
            run_single, in_sample_bars, config, strategy_name, config.initial_capital
        )
        in_metrics = compute_metrics(in_result, config)

        out_result: EngineResult = await asyncio.to_thread(
            run_single, out_sample_bars, config, strategy_name, config.initial_capital
        )
        out_metrics = compute_metrics(out_result, config)

        walk_windows.append({
            "window": i + 1,
            "in_sample_start": window_start.isoformat(),
            "in_sample_end": split_point.isoformat(),
            "out_sample_start": split_point.isoformat(),
            "out_sample_end": window_end.isoformat(),
            "in_sample_metrics": in_metrics.model_dump(),
            "out_of_sample_metrics": out_metrics.model_dump(),
        })

        await _publish_progress(
            run_id,
            (i + 1) / wf_cfg.window_count * 100,
            i + 1,
            wf_cfg.window_count,
            strategy_name,
            i + 1,
        )

    last_metrics = (
        BacktestMetrics(**walk_windows[-1]["out_of_sample_metrics"])
        if walk_windows
        else None
    )

    async with SessionLocal() as session:
        run = await session.get(BacktestRun, uuid.UUID(run_id))
        if run:
            run.status = "completed"
            run.completed_at = datetime.now(timezone.utc)
            run.metrics = last_metrics.model_dump() if last_metrics else None
            run.walk_forward_windows = walk_windows
            await session.commit()

    if last_metrics:
        await _publish_completed(run_id, last_metrics)


# ── Helpers ────────────────────────────────────────────────────────────────


def _detect_run_type(config: BacktestConfig) -> str:
    if config.walk_forward_config:
        return "walk_forward"
    if config.sweep_config:
        return "sweep"
    if config.strategies:
        return "portfolio"
    return "single"


def _param_combinations(param_grid: dict[str, list[Any]]) -> list[dict[str, Any]]:
    keys = list(param_grid.keys())
    values = list(param_grid.values())
    result = []
    for combo in itertools.product(*values):
        result.append(dict(zip(keys, combo)))
    return result


async def _update_status(run_id: str, status: str, error: str | None = None) -> None:
    async with SessionLocal() as session:
        run = await session.get(BacktestRun, uuid.UUID(run_id))
        if run:
            run.status = status
            if status == "running":
                run.started_at = datetime.now(timezone.utc)
            if status in ("completed", "failed", "cancelled"):
                run.completed_at = datetime.now(timezone.utc)
            if error:
                run.error = error
            await session.commit()


async def _save_completed(
    run_id: str, result: EngineResult, metrics: BacktestMetrics
) -> None:
    async with SessionLocal() as session:
        run = await session.get(BacktestRun, uuid.UUID(run_id))
        if run:
            run.status = "completed"
            run.completed_at = datetime.now(timezone.utc)
            run.metrics = metrics.model_dump()
            run.equity_curve = [p.model_dump(mode="json") for p in result.equity_curve]
            run.trades = [t.model_dump(mode="json") for t in result.trades]
            await session.commit()


async def _publish_status(
    run_id: str, status: str, run_name: str | None
) -> None:
    try:
        redis = await get_redis()
        await redis.publish(
            "backtest:status",
            json.dumps({"run_id": run_id, "status": status, "run_name": run_name}),
        )
    except Exception as exc:
        logger.warning("failed to publish backtest:status", error=str(exc))


async def _publish_progress(
    run_id: str,
    progress_percent: float,
    completed_runs: int,
    total_runs: int,
    current_strategy: str | None,
    current_window: int | None,
) -> None:
    try:
        redis = await get_redis()
        await redis.publish(
            "backtest:progress",
            json.dumps({
                "run_id": run_id,
                "progress_percent": round(progress_percent, 1),
                "completed_runs": completed_runs,
                "total_runs": total_runs,
                "current_strategy": current_strategy,
                "current_window": current_window,
            }),
        )
    except Exception as exc:
        logger.warning("failed to publish backtest:progress", error=str(exc))


async def _publish_completed(run_id: str, metrics: BacktestMetrics) -> None:
    try:
        redis = await get_redis()
        await redis.publish(
            "backtest:completed",
            json.dumps({
                "run_id": run_id,
                "status": "completed",
                "metrics": metrics.model_dump(),
            }),
        )
    except Exception as exc:
        logger.warning("failed to publish backtest:completed", error=str(exc))
