from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.ai.persistence.decision_store import DecisionFilter, decision_store
from app.ai.persistence.event_store import event_store
from app.ai.persistence.learning_store import learning_store

router = APIRouter(prefix="/ai", tags=["ai"])


# ── Decisions ──────────────────────────────────────────────────────────────


@router.get("/decisions")
async def list_decisions(
    symbol: Optional[str] = Query(None),
    strategy: Optional[str] = Query(None),
    provider: Optional[str] = Query(None),
    recommendation: Optional[str] = Query(None),
    from_ts: Optional[datetime] = Query(None),
    to_ts: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
) -> dict[str, Any]:
    if from_ts and to_ts and from_ts > to_ts:
        raise HTTPException(status_code=422, detail="from_ts must be before to_ts")
    filters = DecisionFilter(
        symbol=symbol,
        strategy=strategy,
        provider=provider,
        recommendation=recommendation,
        from_ts=from_ts,
        to_ts=to_ts,
    )
    items, total = await decision_store.get_recent(filters, page, page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/decisions/{decision_id}")
async def get_decision(decision_id: str) -> dict[str, Any]:
    row = await decision_store.get_by_id(decision_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    return row


# ── Agent status ───────────────────────────────────────────────────────────


@router.get("/agents/status")
async def agents_status() -> dict[str, Any]:
    from app.ai.manager import agent_manager

    statuses = agent_manager.get_all_statuses()
    watchdog_healthy = all(
        s.heartbeat_age_seconds < 45 for s in statuses if s.state != "stopped"
    )
    return {
        "agents": [s.model_dump() for s in statuses],
        "watchdog_healthy": watchdog_healthy,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


# ── Market conditions ──────────────────────────────────────────────────────


@router.get("/market-conditions")
async def market_conditions(
    symbol: str = Query("BTC/USDT"),
    limit: int = Query(20, ge=1, le=100),
) -> list[dict[str, Any]]:
    return await learning_store.get_market_conditions(symbol, limit)


# ── Lessons ────────────────────────────────────────────────────────────────


@router.get("/lessons")
async def list_lessons(limit: int = Query(50, ge=1, le=200)) -> list[dict[str, Any]]:
    lessons = await learning_store.get_lessons(limit)
    return [l.model_dump(mode="json") for l in lessons]


# ── Event replay ───────────────────────────────────────────────────────────


@router.get("/events/replay")
async def replay_events(
    from_ts: datetime = Query(...),
    to_ts: datetime = Query(...),
    agent: Optional[str] = Query(None),
) -> list[dict[str, Any]]:
    if from_ts > to_ts:
        raise HTTPException(status_code=422, detail="from_ts must be before to_ts")
    events = await event_store.replay(from_ts, to_ts, agent)
    return [e.model_dump(mode="json") for e in events]


# ── Cleanup ────────────────────────────────────────────────────────────────


class CleanupRequest(BaseModel):
    retention_days: int
    confirm: bool


@router.post("/events/cleanup")
async def cleanup_events(body: CleanupRequest) -> dict[str, Any]:
    if not body.confirm:
        raise HTTPException(
            status_code=422,
            detail="confirm must be true to proceed with destructive cleanup",
        )
    if body.retention_days < 1:
        raise HTTPException(status_code=422, detail="retention_days must be >= 1")
    deleted = await event_store.cleanup(body.retention_days)
    return {"deleted": deleted, "retention_days": body.retention_days}
