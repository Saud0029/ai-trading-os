from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response

from app.core.config import settings
from app.ops.alerts import alert_store
from app.ops.log_buffer import get_buffer_capacity, get_buffer_size, get_recent_logs
from app.ops.metrics import collect_system_metrics
from app.ops.schemas import (
    AlertsResponse,
    DetailedHealthResponse,
    LogEntry,
    LogsResponse,
    OpsServiceStatus,
    SystemMetrics,
)
from app.ops.service_manager import check_all_services

router = APIRouter(prefix="/ops", tags=["ops"])


@router.get("/metrics", response_model=SystemMetrics, summary="System resource metrics")
async def get_metrics() -> SystemMetrics:
    return await asyncio.to_thread(collect_system_metrics)


@router.get(
    "/health/detailed",
    response_model=DetailedHealthResponse,
    summary="Detailed health with services and system metrics",
)
async def get_detailed_health() -> DetailedHealthResponse:
    metrics, services = await asyncio.gather(
        asyncio.to_thread(collect_system_metrics),
        check_all_services(),
    )
    alert_store.evaluate(metrics)

    any_error = any(s.status == "error" for s in services)
    any_degraded = any(s.status == "degraded" for s in services)
    overall: Literal["healthy", "degraded", "unhealthy"] = (
        "unhealthy" if any_error else "degraded" if any_degraded else "healthy"
    )

    return DetailedHealthResponse(
        status=overall,
        environment=settings.ENVIRONMENT,
        services=services,
        metrics=metrics,
        active_alerts=len(alert_store.get_active()),
        checked_at=datetime.now(UTC),
    )


@router.get("/services", response_model=list[OpsServiceStatus], summary="All service statuses")
async def get_services() -> list[OpsServiceStatus]:
    return await check_all_services()


@router.get("/alerts", response_model=AlertsResponse, summary="Active system alerts")
async def get_alerts() -> AlertsResponse:
    metrics = await asyncio.to_thread(collect_system_metrics)
    alert_store.evaluate(metrics)
    active = alert_store.get_active()
    return AlertsResponse(alerts=active, total=len(active), checked_at=datetime.now(UTC))


@router.delete("/alerts/{alert_id}", status_code=204, summary="Acknowledge an alert")
async def acknowledge_alert(alert_id: str) -> Response:
    if not alert_store.acknowledge(alert_id):
        raise HTTPException(status_code=404, detail="Alert not found or already resolved")
    return Response(status_code=204)


@router.get("/logs", response_model=LogsResponse, summary="Recent log entries from ring buffer")
async def get_logs(
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    level: Annotated[str | None, Query(description="Filter by log level")] = None,
) -> LogsResponse:
    raw = get_recent_logs(limit=limit, level=level)
    entries = [
        LogEntry(
            timestamp=entry["timestamp"],
            level=entry["level"],
            logger=entry["logger"],
            message=entry["message"],
            extra=entry["extra"],
        )
        for entry in raw
    ]
    return LogsResponse(
        entries=entries,
        total_buffered=get_buffer_size(),
        buffer_capacity=get_buffer_capacity(),
    )
