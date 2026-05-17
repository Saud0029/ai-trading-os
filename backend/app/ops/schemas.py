from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, model_validator


class SystemMetrics(BaseModel):
    cpu_percent: float
    memory_percent: float
    memory_used_mb: float
    memory_total_mb: float
    disk_percent: float
    disk_used_gb: float
    disk_total_gb: float
    timestamp: datetime


class OpsServiceStatus(BaseModel):
    name: str
    status: Literal["ok", "degraded", "error", "unknown"]
    latency_ms: float | None = None
    error: str | None = None
    last_checked: datetime


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Alert(BaseModel):
    id: str
    severity: AlertSeverity
    title: str
    message: str
    source: str
    fired_at: datetime
    resolved_at: datetime | None = None
    acknowledged: bool = False


class AlertsResponse(BaseModel):
    alerts: list[Alert]
    total: int
    checked_at: datetime

    @model_validator(mode="after")
    def check_total(self) -> "AlertsResponse":
        if self.total != len(self.alerts):
            raise ValueError(f"total ({self.total}) must equal len(alerts) ({len(self.alerts)})")
        return self


class LogEntry(BaseModel):
    timestamp: datetime
    level: str
    logger: str
    message: str
    extra: dict[str, Any] = {}


class LogsResponse(BaseModel):
    entries: list[LogEntry]
    total_buffered: int
    buffer_capacity: int


class DetailedHealthResponse(BaseModel):
    status: Literal["healthy", "degraded", "unhealthy"]
    environment: str
    services: list[OpsServiceStatus]
    metrics: SystemMetrics
    active_alerts: int
    checked_at: datetime
