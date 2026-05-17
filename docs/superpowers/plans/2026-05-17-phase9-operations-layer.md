# Phase 9 — Deployment & Operations Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a production operations layer: system metrics, health monitoring, alerting, log viewer, backup scripts, production Docker configs, Prometheus+Grafana monitoring stack, and five new dashboard panels (SystemHealth, ResourceMonitor, ServiceStatus, LogsViewer, AlertCenter).

**Architecture:** New `backend/app/ops/` package with schemas, metrics collector (psutil), service manager, alert engine, and log ring buffer. New `/api/ops` router surfaces all ops data as JSON. A `/metrics` Prometheus endpoint is added to `main.py`. Frontend gets five new components under `components/ops/` wired into the existing `infrastructure` dashboard section. Infrastructure gets `docker-compose.prod.yml`, `docker-compose.monitoring.yml`, Prometheus config, Grafana provisioning, and bash backup scripts.

**Tech Stack:** psutil 6.x (system metrics), prometheus-client 0.21.x (metrics exposition), structlog ring buffer (log capture), Prometheus 2.54, Grafana 11.2, Docker Compose overlays, bash scripts.

---

## File Map

**New backend files:**
- `backend/app/ops/__init__.py`
- `backend/app/ops/schemas.py` — Pydantic models for ops layer
- `backend/app/ops/log_buffer.py` — structlog ring buffer processor
- `backend/app/ops/metrics.py` — psutil collector + Prometheus gauges
- `backend/app/ops/service_manager.py` — checks all system services
- `backend/app/ops/alerts.py` — alert rules, AlertStore
- `backend/app/api/ops.py` — `/api/ops/*` router
- `backend/tests/test_ops_metrics.py`
- `backend/tests/test_ops_alerts.py`
- `backend/tests/test_ops_api.py`

**Modified backend files:**
- `backend/requirements.txt` — add psutil, prometheus-client
- `backend/app/core/config.py` — add ENVIRONMENT field
- `backend/app/core/logging.py` — inject ring buffer processor
- `backend/app/api/router.py` — include ops router
- `backend/app/main.py` — add `/metrics` Prometheus endpoint

**New infrastructure files:**
- `docker-compose.prod.yml`
- `docker-compose.monitoring.yml`
- `prometheus/prometheus.yml`
- `prometheus/rules/trading-alerts.yml`
- `grafana/provisioning/datasources/prometheus.yml`
- `grafana/provisioning/dashboards/dashboard.yml`
- `grafana/dashboards/trading-os.json`
- `scripts/backup.sh`
- `scripts/restore.sh`
- `scripts/health-check.sh`

**Modified infra files:**
- `.env.example` — add ENVIRONMENT, GRAFANA_PASSWORD

**New frontend files:**
- `frontend/src/hooks/useSystemMetrics.ts`
- `frontend/src/hooks/useServiceStatus.ts`
- `frontend/src/hooks/useAlerts.ts`
- `frontend/src/hooks/useLogs.ts`
- `frontend/src/components/ops/SystemHealthPanel.tsx`
- `frontend/src/components/ops/ResourceMonitorPanel.tsx`
- `frontend/src/components/ops/ServiceStatusPanel.tsx`
- `frontend/src/components/ops/LogsViewerPanel.tsx`
- `frontend/src/components/ops/AlertCenter.tsx`

**Modified frontend files:**
- `frontend/src/lib/api.ts` — add ops types + api.ops.*
- `frontend/src/pages/Dashboard.tsx` — expand infrastructure section
- `frontend/src/components/layout/Sidebar.tsx` — update version badge

---

## Task 1: Add dependencies and environment profile

**Files:**
- Modify: `backend/requirements.txt`
- Modify: `backend/app/core/config.py`

- [ ] **Step 1: Add psutil and prometheus-client to requirements**

Open `backend/requirements.txt` and append two lines:

```
psutil==6.1.0
prometheus-client==0.21.0
```

Full updated file:

```
fastapi==0.115.0
uvicorn[standard]==0.30.6
pydantic==2.9.2
pydantic-settings==2.5.2
sqlalchemy==2.0.35
asyncpg==0.29.0
alembic==1.13.3
redis==5.1.1
python-dotenv==1.0.1
structlog==24.4.0
websockets==13.1
httpx==0.27.2
ccxt==4.4.16
pytest==8.3.3
pytest-asyncio==0.24.0
ruff==0.6.9
mypy==1.11.2
psutil==6.1.0
prometheus-client==0.21.0
```

- [ ] **Step 2: Add ENVIRONMENT field to Settings**

Replace the contents of `backend/app/core/config.py`:

```python
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Trading OS"
    VERSION: str = "0.1.0"
    MODE: Literal["paper", "live"] = "paper"
    DEBUG: bool = False
    ENVIRONMENT: Literal["dev", "staging", "prod"] = "dev"

    DATABASE_URL: str = "postgresql://trading:trading@localhost:5432/trading"
    REDIS_URL: str = "redis://localhost:6379"

    BINANCE_API_KEY: str = ""
    BINANCE_API_SECRET: str = ""
    BINANCE_TESTNET: bool = True

    AI_API_KEY: str = ""
    AI_MODEL: str = "claude-sonnet-4-6"

    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    TRADINGVIEW_WEBHOOK_SECRET: str = ""

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]


settings = Settings()
```

- [ ] **Step 3: Install in dev environment**

```bash
cd backend && pip install psutil==6.1.0 prometheus-client==0.21.0
```

Expected: Both packages install without error.

- [ ] **Step 4: Commit**

```bash
git add backend/requirements.txt backend/app/core/config.py
git commit -m "feat(ops): add psutil + prometheus-client deps, ENVIRONMENT config field"
```

---

## Task 2: Ops package schemas

**Files:**
- Create: `backend/app/ops/__init__.py`
- Create: `backend/app/ops/schemas.py`

- [ ] **Step 1: Create the package init**

```python
# backend/app/ops/__init__.py
```

(Empty file — just the package marker.)

- [ ] **Step 2: Write schemas**

Create `backend/app/ops/schemas.py`:

```python
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel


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


class LogEntry(BaseModel):
    timestamp: str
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
```

- [ ] **Step 3: Verify import works**

```bash
cd backend && python -c "from app.ops.schemas import SystemMetrics, Alert, DetailedHealthResponse; print('OK')"
```

Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add backend/app/ops/
git commit -m "feat(ops): add ops package and schemas"
```

---

## Task 3: Log ring buffer

**Files:**
- Create: `backend/app/ops/log_buffer.py`
- Modify: `backend/app/core/logging.py`

- [ ] **Step 1: Write the log buffer module**

Create `backend/app/ops/log_buffer.py`:

```python
from __future__ import annotations

from collections import deque
from typing import Any

_buffer: deque[dict[str, Any]] = deque(maxlen=500)


def log_buffer_processor(logger: Any, method: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """structlog processor that copies each log event into the ring buffer."""
    _buffer.append(
        {
            "timestamp": event_dict.get("timestamp", ""),
            "level": event_dict.get("log_level", method),
            "logger": str(logger),
            "message": event_dict.get("event", ""),
            "extra": {
                k: v
                for k, v in event_dict.items()
                if k not in ("log_level", "event", "timestamp")
            },
        }
    )
    return event_dict


def get_recent_logs(limit: int = 100, level: str | None = None) -> list[dict[str, Any]]:
    entries = list(_buffer)
    if level:
        entries = [e for e in entries if e.get("level", "").lower() == level.lower()]
    return entries[-limit:]


def get_buffer_size() -> int:
    return len(_buffer)


def get_buffer_capacity() -> int:
    return _buffer.maxlen or 500
```

- [ ] **Step 2: Inject into structlog pipeline**

Replace `backend/app/core/logging.py`:

```python
import logging
import structlog

from app.ops.log_buffer import log_buffer_processor


def configure_logging(debug: bool = False) -> None:
    log_level = logging.DEBUG if debug else logging.INFO

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        log_buffer_processor,
    ]

    if debug:
        processors = shared_processors + [
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.dev.ConsoleRenderer(),
        ]
    else:
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
    )


logger = structlog.get_logger()
```

- [ ] **Step 3: Verify import chain is clean**

```bash
cd backend && python -c "from app.core.logging import configure_logging; configure_logging(debug=True); print('OK')"
```

Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add backend/app/ops/log_buffer.py backend/app/core/logging.py
git commit -m "feat(ops): add log ring buffer, inject into structlog pipeline"
```

---

## Task 4: System metrics collector

**Files:**
- Create: `backend/app/ops/metrics.py`

- [ ] **Step 1: Write the metrics module**

Create `backend/app/ops/metrics.py`:

```python
from __future__ import annotations

from datetime import datetime, UTC

import psutil
from prometheus_client import Gauge

from app.ops.schemas import SystemMetrics

_cpu_gauge = Gauge("trading_os_cpu_percent", "CPU usage percentage")
_mem_gauge = Gauge("trading_os_memory_percent", "Memory usage percentage")
_disk_gauge = Gauge("trading_os_disk_percent", "Disk usage percentage")
_mem_used_gauge = Gauge("trading_os_memory_used_mb", "Memory used MB")
_mem_total_gauge = Gauge("trading_os_memory_total_mb", "Memory total MB")


def collect_system_metrics() -> SystemMetrics:
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    cpu = psutil.cpu_percent(interval=0.1)

    return SystemMetrics(
        cpu_percent=cpu,
        memory_percent=mem.percent,
        memory_used_mb=round(mem.used / 1024 / 1024, 1),
        memory_total_mb=round(mem.total / 1024 / 1024, 1),
        disk_percent=disk.percent,
        disk_used_gb=round(disk.used / 1024 / 1024 / 1024, 2),
        disk_total_gb=round(disk.total / 1024 / 1024 / 1024, 2),
        timestamp=datetime.now(UTC),
    )


def update_prometheus_gauges(m: SystemMetrics) -> None:
    _cpu_gauge.set(m.cpu_percent)
    _mem_gauge.set(m.memory_percent)
    _disk_gauge.set(m.disk_percent)
    _mem_used_gauge.set(m.memory_used_mb)
    _mem_total_gauge.set(m.memory_total_mb)
```

- [ ] **Step 2: Verify psutil works**

```bash
cd backend && python -c "from app.ops.metrics import collect_system_metrics; m = collect_system_metrics(); print(m.model_dump_json())"
```

Expected: JSON with cpu_percent, memory_percent, disk_percent, etc.

- [ ] **Step 3: Commit**

```bash
git add backend/app/ops/metrics.py
git commit -m "feat(ops): add psutil system metrics collector with Prometheus gauges"
```

---

## Task 5: Service manager

**Files:**
- Create: `backend/app/ops/service_manager.py`

- [ ] **Step 1: Write the service manager**

Create `backend/app/ops/service_manager.py`:

```python
from __future__ import annotations

import asyncio
import time
from datetime import datetime, UTC

from sqlalchemy import text

from app.core.database import engine
from app.core.redis import get_redis
from app.ops.schemas import OpsServiceStatus


async def _check_postgres() -> OpsServiceStatus:
    try:
        t0 = time.perf_counter()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return OpsServiceStatus(
            name="postgres",
            status="ok",
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            last_checked=datetime.now(UTC),
        )
    except Exception as exc:
        return OpsServiceStatus(
            name="postgres",
            status="error",
            error=str(exc),
            last_checked=datetime.now(UTC),
        )


async def _check_redis() -> OpsServiceStatus:
    try:
        t0 = time.perf_counter()
        redis = await get_redis()
        await redis.ping()
        return OpsServiceStatus(
            name="redis",
            status="ok",
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            last_checked=datetime.now(UTC),
        )
    except Exception as exc:
        return OpsServiceStatus(
            name="redis",
            status="error",
            error=str(exc),
            last_checked=datetime.now(UTC),
        )


async def check_all_services() -> list[OpsServiceStatus]:
    results = await asyncio.gather(
        _check_postgres(),
        _check_redis(),
        return_exceptions=False,
    )
    return list(results)
```

- [ ] **Step 2: Verify import**

```bash
cd backend && python -c "from app.ops.service_manager import check_all_services; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/app/ops/service_manager.py
git commit -m "feat(ops): add service manager for postgres/redis health checks"
```

---

## Task 6: Alert engine

**Files:**
- Create: `backend/app/ops/alerts.py`

- [ ] **Step 1: Write the alert engine**

Create `backend/app/ops/alerts.py`:

```python
from __future__ import annotations

import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, UTC
from typing import Callable

from app.ops.schemas import Alert, AlertSeverity, SystemMetrics


@dataclass
class AlertRule:
    name: str
    severity: AlertSeverity
    title: str
    source: str
    check: Callable[[SystemMetrics], tuple[bool, str]]


RULES: list[AlertRule] = [
    AlertRule(
        name="high_cpu",
        severity=AlertSeverity.WARNING,
        title="High CPU Usage",
        source="system",
        check=lambda m: (m.cpu_percent > 80, f"CPU at {m.cpu_percent:.1f}%"),
    ),
    AlertRule(
        name="critical_cpu",
        severity=AlertSeverity.CRITICAL,
        title="Critical CPU Usage",
        source="system",
        check=lambda m: (m.cpu_percent > 95, f"CPU at {m.cpu_percent:.1f}%"),
    ),
    AlertRule(
        name="high_memory",
        severity=AlertSeverity.WARNING,
        title="High Memory Usage",
        source="system",
        check=lambda m: (m.memory_percent > 85, f"Memory at {m.memory_percent:.1f}%"),
    ),
    AlertRule(
        name="critical_memory",
        severity=AlertSeverity.CRITICAL,
        title="Critical Memory Usage",
        source="system",
        check=lambda m: (m.memory_percent > 95, f"Memory at {m.memory_percent:.1f}%"),
    ),
    AlertRule(
        name="high_disk",
        severity=AlertSeverity.CRITICAL,
        title="High Disk Usage",
        source="system",
        check=lambda m: (m.disk_percent > 90, f"Disk at {m.disk_percent:.1f}%"),
    ),
    AlertRule(
        name="disk_warning",
        severity=AlertSeverity.WARNING,
        title="Disk Space Warning",
        source="system",
        check=lambda m: (m.disk_percent > 75, f"Disk at {m.disk_percent:.1f}%"),
    ),
]


class AlertStore:
    def __init__(self) -> None:
        self._active: dict[str, Alert] = {}
        self._history: deque[Alert] = deque(maxlen=200)

    def evaluate(self, metrics: SystemMetrics) -> None:
        for rule in RULES:
            triggered, message = rule.check(metrics)
            if triggered:
                if rule.name not in self._active:
                    alert = Alert(
                        id=str(uuid.uuid4()),
                        severity=rule.severity,
                        title=rule.title,
                        message=message,
                        source=rule.source,
                        fired_at=datetime.now(UTC),
                    )
                    self._active[rule.name] = alert
                    self._history.append(alert)
            else:
                if rule.name in self._active:
                    resolved = self._active.pop(rule.name)
                    resolved.resolved_at = datetime.now(UTC)
                    self._history.append(resolved)

    def get_active(self) -> list[Alert]:
        return list(self._active.values())

    def acknowledge(self, alert_id: str) -> bool:
        for alert in self._active.values():
            if alert.id == alert_id:
                alert.acknowledged = True
                return True
        return False


alert_store = AlertStore()
```

- [ ] **Step 2: Verify import**

```bash
cd backend && python -c "from app.ops.alerts import alert_store, RULES; print(f'OK — {len(RULES)} rules')"
```

Expected: `OK — 6 rules`

- [ ] **Step 3: Commit**

```bash
git add backend/app/ops/alerts.py
git commit -m "feat(ops): add alert engine with CPU/memory/disk rules and AlertStore"
```

---

## Task 7: Ops API router

**Files:**
- Create: `backend/app/api/ops.py`

- [ ] **Step 1: Write the ops router**

Create `backend/app/api/ops.py`:

```python
from __future__ import annotations

from datetime import datetime, UTC
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.config import settings
from app.ops.alerts import alert_store
from app.ops.log_buffer import get_buffer_capacity, get_buffer_size, get_recent_logs
from app.ops.metrics import collect_system_metrics
from app.ops.schemas import (
    Alert,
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
    return collect_system_metrics()


@router.get(
    "/health/detailed",
    response_model=DetailedHealthResponse,
    summary="Detailed health with services and system metrics",
)
async def get_detailed_health() -> DetailedHealthResponse:
    metrics = collect_system_metrics()
    services = await check_all_services()
    alert_store.evaluate(metrics)

    any_error = any(s.status == "error" for s in services)
    any_degraded = any(s.status == "degraded" for s in services)
    overall: str = "unhealthy" if any_error else "degraded" if any_degraded else "healthy"

    return DetailedHealthResponse(
        status=overall,  # type: ignore[arg-type]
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
    metrics = collect_system_metrics()
    alert_store.evaluate(metrics)
    active = alert_store.get_active()
    return AlertsResponse(alerts=active, total=len(active), checked_at=datetime.now(UTC))


@router.delete("/alerts/{alert_id}", status_code=204, summary="Acknowledge an alert")
async def acknowledge_alert(alert_id: str) -> None:
    alert_store.acknowledge(alert_id)


@router.get("/logs", response_model=LogsResponse, summary="Recent log entries from ring buffer")
async def get_logs(
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    level: Annotated[str | None, Query(description="Filter by log level (info, warning, error)")] = None,
) -> LogsResponse:
    raw = get_recent_logs(limit=limit, level=level)
    entries = [LogEntry(**e) for e in raw]
    return LogsResponse(
        entries=entries,
        total_buffered=get_buffer_size(),
        buffer_capacity=get_buffer_capacity(),
    )
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/api/ops.py
git commit -m "feat(ops): add /api/ops router (metrics, health, services, alerts, logs)"
```

---

## Task 8: Wire ops into app

**Files:**
- Modify: `backend/app/api/router.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Add ops router to api_router**

Replace `backend/app/api/router.py`:

```python
from fastapi import APIRouter

from app.api.ai import router as ai_router
from app.api.health import router as health_router
from app.api.integrations import router as integrations_router
from app.api.ops import router as ops_router
from app.api.pnl import router as pnl_router
from app.api.portfolio import router as portfolio_router
from app.api.positions import router as positions_router
from app.api.risk import router as risk_router
from app.api.strategies import router as strategies_router
from app.api.trades import router as trades_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(trades_router)
api_router.include_router(positions_router)
api_router.include_router(pnl_router)
api_router.include_router(portfolio_router)
api_router.include_router(strategies_router)
api_router.include_router(risk_router)
api_router.include_router(ai_router)
api_router.include_router(integrations_router)
api_router.include_router(ops_router)
```

- [ ] **Step 2: Add `/metrics` Prometheus endpoint to main.py**

Replace `backend/app/main.py`:

```python
import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import Response

import app.models  # noqa: F401 — registers all ORM models
import app.strategies  # noqa: F401 — triggers @register decorators
from app.ai.manager import agent_manager
from app.api.router import api_router
from app.api.ws import broadcast_ai_channels, broadcast_integration_channels, router as ws_router, setup_event_broadcasting
from app.core.config import settings
from app.core.database import init_ai_tables, init_db
from app.core.logging import configure_logging, logger
from app.core.redis import close_redis, get_redis
from app.integrations.manager import integration_manager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging(debug=settings.DEBUG)
    setup_event_broadcasting()
    logger.info(
        "startup",
        app=settings.APP_NAME,
        mode=settings.MODE,
        environment=settings.ENVIRONMENT,
        version=settings.VERSION,
    )

    await init_db()
    await init_ai_tables()
    await get_redis()
    await agent_manager.start_all()
    await integration_manager.start_all()

    ai_ws_task = asyncio.create_task(broadcast_ai_channels(), name="ai_ws_bridge")
    int_ws_task = asyncio.create_task(broadcast_integration_channels(), name="int_ws_bridge")

    yield

    for task in (ai_ws_task, int_ws_task):
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    await integration_manager.stop_all()
    await agent_manager.stop_all()
    await close_redis()
    logger.info("shutdown", app=settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
app.include_router(ws_router)


@app.get("/", include_in_schema=False)
async def root() -> dict:
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "mode": settings.MODE,
        "environment": settings.ENVIRONMENT,
        "docs": "/api/docs",
    }


@app.get("/metrics", include_in_schema=False)
async def prometheus_metrics() -> Response:
    from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

    from app.ops.metrics import collect_system_metrics, update_prometheus_gauges

    update_prometheus_gauges(collect_system_metrics())
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

- [ ] **Step 3: Start the dev server and verify new routes appear**

```bash
cd backend && uvicorn app.main:app --reload --port 8000 &
sleep 3
curl -s http://localhost:8000/api/ops/metrics | python -m json.tool
curl -s http://localhost:8000/metrics | head -20
```

Expected: JSON with cpu/memory/disk for first, Prometheus text for second.

- [ ] **Step 4: Kill dev server, commit**

```bash
kill %1 2>/dev/null || true
git add backend/app/api/router.py backend/app/main.py
git commit -m "feat(ops): wire ops router and /metrics Prometheus endpoint into app"
```

---

## Task 9: Tests — ops metrics

**Files:**
- Create: `backend/tests/test_ops_metrics.py`

- [ ] **Step 1: Write metrics unit tests**

Create `backend/tests/test_ops_metrics.py`:

```python
from datetime import datetime, UTC

from app.ops.metrics import collect_system_metrics
from app.ops.schemas import SystemMetrics


def test_collect_returns_system_metrics():
    m = collect_system_metrics()
    assert isinstance(m, SystemMetrics)


def test_cpu_percent_in_valid_range():
    m = collect_system_metrics()
    assert 0.0 <= m.cpu_percent <= 100.0


def test_memory_values_consistent():
    m = collect_system_metrics()
    assert 0.0 <= m.memory_percent <= 100.0
    assert m.memory_used_mb > 0
    assert m.memory_total_mb > 0
    assert m.memory_used_mb <= m.memory_total_mb


def test_disk_values_consistent():
    m = collect_system_metrics()
    assert 0.0 <= m.disk_percent <= 100.0
    assert m.disk_used_gb >= 0
    assert m.disk_total_gb > 0
    assert m.disk_used_gb <= m.disk_total_gb


def test_timestamp_is_recent():
    m = collect_system_metrics()
    age_seconds = (datetime.now(UTC) - m.timestamp).total_seconds()
    assert age_seconds < 5
```

- [ ] **Step 2: Run tests**

```bash
cd backend && pytest tests/test_ops_metrics.py -v
```

Expected: 5 tests pass.

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_ops_metrics.py
git commit -m "test(ops): add system metrics unit tests"
```

---

## Task 10: Tests — alert engine

**Files:**
- Create: `backend/tests/test_ops_alerts.py`

- [ ] **Step 1: Write alert engine tests**

Create `backend/tests/test_ops_alerts.py`:

```python
from datetime import datetime, UTC

from app.ops.alerts import AlertStore
from app.ops.schemas import AlertSeverity, SystemMetrics


def _metrics(**overrides) -> SystemMetrics:
    base = dict(
        cpu_percent=10.0,
        memory_percent=50.0,
        memory_used_mb=4096.0,
        memory_total_mb=8192.0,
        disk_percent=30.0,
        disk_used_gb=50.0,
        disk_total_gb=200.0,
        timestamp=datetime.now(UTC),
    )
    base.update(overrides)
    return SystemMetrics(**base)


def test_no_alerts_under_normal_load():
    store = AlertStore()
    store.evaluate(_metrics())
    assert store.get_active() == []


def test_fires_warning_on_high_cpu():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=85.0))
    titles = [a.title for a in store.get_active()]
    assert "High CPU Usage" in titles


def test_fires_critical_on_very_high_cpu():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=97.0))
    sevs = [a.severity for a in store.get_active()]
    assert AlertSeverity.CRITICAL in sevs


def test_fires_warning_on_high_memory():
    store = AlertStore()
    store.evaluate(_metrics(memory_percent=90.0))
    titles = [a.title for a in store.get_active()]
    assert "High Memory Usage" in titles


def test_fires_critical_on_high_disk():
    store = AlertStore()
    store.evaluate(_metrics(disk_percent=92.0))
    titles = [a.title for a in store.get_active()]
    assert "High Disk Usage" in titles


def test_alert_resolves_when_condition_clears():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=85.0))
    assert any(a.title == "High CPU Usage" for a in store.get_active())
    store.evaluate(_metrics(cpu_percent=10.0))
    assert not any(a.title == "High CPU Usage" for a in store.get_active())


def test_duplicate_rule_does_not_create_duplicate_alert():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=85.0))
    store.evaluate(_metrics(cpu_percent=85.0))
    high_cpu = [a for a in store.get_active() if a.title == "High CPU Usage"]
    assert len(high_cpu) == 1


def test_acknowledge_sets_flag():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=85.0))
    alerts = store.get_active()
    assert len(alerts) > 0
    alert_id = alerts[0].id
    assert store.acknowledge(alert_id) is True
    ack = next(a for a in store.get_active() if a.id == alert_id)
    assert ack.acknowledged is True


def test_acknowledge_returns_false_for_unknown_id():
    store = AlertStore()
    assert store.acknowledge("nonexistent-id") is False
```

- [ ] **Step 2: Run tests**

```bash
cd backend && pytest tests/test_ops_alerts.py -v
```

Expected: 9 tests pass.

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_ops_alerts.py
git commit -m "test(ops): add alert engine unit tests"
```

---

## Task 11: Tests — ops API endpoints

**Files:**
- Create: `backend/tests/test_ops_api.py`

- [ ] **Step 1: Write API tests**

Create `backend/tests/test_ops_api.py`:

```python
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_metrics_returns_200(client: AsyncClient):
    response = await client.get("/api/ops/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "cpu_percent" in data
    assert "memory_percent" in data
    assert "disk_percent" in data
    assert "memory_used_mb" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_cpu_percent_in_range(client: AsyncClient):
    response = await client.get("/api/ops/metrics")
    assert response.status_code == 200
    cpu = response.json()["cpu_percent"]
    assert 0.0 <= cpu <= 100.0


@pytest.mark.asyncio
async def test_get_services_returns_list(client: AsyncClient):
    response = await client.get("/api/ops/services")
    assert response.status_code == 200
    services = response.json()
    assert isinstance(services, list)
    names = [s["name"] for s in services]
    assert "postgres" in names
    assert "redis" in names


@pytest.mark.asyncio
async def test_service_status_has_required_fields(client: AsyncClient):
    response = await client.get("/api/ops/services")
    assert response.status_code == 200
    for svc in response.json():
        assert "name" in svc
        assert "status" in svc
        assert "last_checked" in svc


@pytest.mark.asyncio
async def test_detailed_health_returns_200(client: AsyncClient):
    response = await client.get("/api/ops/health/detailed")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded", "unhealthy")
    assert "services" in data
    assert "metrics" in data
    assert "active_alerts" in data
    assert "environment" in data


@pytest.mark.asyncio
async def test_get_alerts_returns_list(client: AsyncClient):
    response = await client.get("/api/ops/alerts")
    assert response.status_code == 200
    data = response.json()
    assert "alerts" in data
    assert "total" in data
    assert isinstance(data["alerts"], list)


@pytest.mark.asyncio
async def test_acknowledge_nonexistent_alert_returns_204(client: AsyncClient):
    response = await client.delete("/api/ops/alerts/nonexistent-id")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_get_logs_returns_response(client: AsyncClient):
    response = await client.get("/api/ops/logs")
    assert response.status_code == 200
    data = response.json()
    assert "entries" in data
    assert "total_buffered" in data
    assert "buffer_capacity" in data
    assert isinstance(data["entries"], list)


@pytest.mark.asyncio
async def test_get_logs_level_filter(client: AsyncClient):
    response = await client.get("/api/ops/logs?level=info&limit=10")
    assert response.status_code == 200
    data = response.json()
    for entry in data["entries"]:
        assert entry["level"].lower() == "info"


@pytest.mark.asyncio
async def test_prometheus_metrics_endpoint(client: AsyncClient):
    response = await client.get("/metrics")
    assert response.status_code == 200
    assert "trading_os_cpu_percent" in response.text
```

- [ ] **Step 2: Run all ops tests**

```bash
cd backend && pytest tests/test_ops_metrics.py tests/test_ops_alerts.py tests/test_ops_api.py -v
```

Expected: All tests pass (or the API tests skip gracefully if no test client fixture — see note below).

> **Note:** If `client` fixture is not found, check `backend/tests/conftest.py` for the fixture name and update the test accordingly. The fixture is already defined for the existing 21 test files.

- [ ] **Step 3: Run full test suite to check no regressions**

```bash
cd backend && pytest -v
```

Expected: All pre-existing tests continue to pass.

- [ ] **Step 4: Commit**

```bash
git add backend/tests/test_ops_api.py
git commit -m "test(ops): add ops API endpoint integration tests"
```

---

## Task 12: Docker production config

**Files:**
- Create: `docker-compose.prod.yml`

- [ ] **Step 1: Write production docker-compose override**

Create `docker-compose.prod.yml` at the repo root:

```yaml
# Production overrides — use with:
# docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

services:
  backend:
    volumes: []
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
    environment:
      ENVIRONMENT: prod
      DEBUG: "false"
    deploy:
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 256M

  postgres:
    ports: []
    deploy:
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 256M

  redis:
    ports: []
    deploy:
      resources:
        limits:
          memory: 128M
        reservations:
          memory: 64M

  frontend:
    deploy:
      resources:
        limits:
          memory: 64M
```

- [ ] **Step 2: Commit**

```bash
git add docker-compose.prod.yml
git commit -m "feat(ops): add docker-compose.prod.yml production overrides"
```

---

## Task 13: Monitoring stack (Prometheus + Grafana)

**Files:**
- Create: `docker-compose.monitoring.yml`
- Create: `prometheus/prometheus.yml`
- Create: `prometheus/rules/trading-alerts.yml`
- Create: `grafana/provisioning/datasources/prometheus.yml`
- Create: `grafana/provisioning/dashboards/dashboard.yml`
- Create: `grafana/dashboards/trading-os.json`

- [ ] **Step 1: Write docker-compose.monitoring.yml**

Create `docker-compose.monitoring.yml` at repo root:

```yaml
# Monitoring add-on — use with:
# docker-compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.monitoring.yml up -d

services:
  prometheus:
    image: prom/prometheus:v2.54.0
    restart: unless-stopped
    volumes:
      - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./prometheus/rules:/etc/prometheus/rules:ro
      - prometheus_data:/prometheus
    command:
      - --config.file=/etc/prometheus/prometheus.yml
      - --storage.tsdb.path=/prometheus
      - --storage.tsdb.retention.time=30d
      - --web.enable-lifecycle
    ports:
      - "9090:9090"
    networks:
      - default

  grafana:
    image: grafana/grafana:11.2.0
    restart: unless-stopped
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/provisioning:/etc/grafana/provisioning:ro
      - ./grafana/dashboards:/var/lib/grafana/dashboards:ro
    environment:
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD:-admin}
      GF_USERS_ALLOW_SIGN_UP: "false"
      GF_DASHBOARDS_DEFAULT_HOME_DASHBOARD_PATH: /var/lib/grafana/dashboards/trading-os.json
    ports:
      - "3001:3000"
    depends_on:
      - prometheus
    networks:
      - default

volumes:
  prometheus_data:
  grafana_data:
```

- [ ] **Step 2: Write prometheus/prometheus.yml**

```bash
mkdir -p prometheus/rules
```

Create `prometheus/prometheus.yml`:

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    environment: production
    service: trading-os

rule_files:
  - rules/*.yml

scrape_configs:
  - job_name: trading-os-backend
    static_configs:
      - targets:
          - backend:8000
    metrics_path: /metrics
    scrape_interval: 10s
```

- [ ] **Step 3: Write alert rules**

Create `prometheus/rules/trading-alerts.yml`:

```yaml
groups:
  - name: trading-os-system
    rules:
      - alert: HighCPUUsage
        expr: trading_os_cpu_percent > 80
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage on Trading OS"
          description: "CPU has been above 80% for 2 minutes (current: {{ $value }}%)"

      - alert: CriticalCPUUsage
        expr: trading_os_cpu_percent > 95
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Critical CPU usage on Trading OS"
          description: "CPU is at {{ $value }}% — service may be degraded"

      - alert: HighMemoryUsage
        expr: trading_os_memory_percent > 85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage on Trading OS"
          description: "Memory at {{ $value }}% for 5 minutes"

      - alert: HighDiskUsage
        expr: trading_os_disk_percent > 90
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Disk space critical on Trading OS"
          description: "Disk usage is {{ $value }}%"
```

- [ ] **Step 4: Write Grafana datasource provisioning**

```bash
mkdir -p grafana/provisioning/datasources grafana/provisioning/dashboards grafana/dashboards
```

Create `grafana/provisioning/datasources/prometheus.yml`:

```yaml
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: false
```

- [ ] **Step 5: Write Grafana dashboard provisioning**

Create `grafana/provisioning/dashboards/dashboard.yml`:

```yaml
apiVersion: 1

providers:
  - name: trading-os
    folder: Trading OS
    type: file
    disableDeletion: true
    updateIntervalSeconds: 30
    options:
      path: /var/lib/grafana/dashboards
```

- [ ] **Step 6: Write Grafana dashboard JSON**

Create `grafana/dashboards/trading-os.json`:

```json
{
  "__inputs": [],
  "__requires": [],
  "annotations": { "list": [] },
  "description": "AI Trading OS system metrics",
  "editable": true,
  "fiscalYearStartMonth": 0,
  "graphTooltip": 1,
  "id": null,
  "links": [],
  "panels": [
    {
      "collapsed": false,
      "gridPos": { "h": 1, "w": 24, "x": 0, "y": 0 },
      "id": 10,
      "title": "System Resources",
      "type": "row"
    },
    {
      "datasource": { "type": "prometheus", "uid": "prometheus" },
      "fieldConfig": {
        "defaults": {
          "color": { "mode": "thresholds" },
          "mappings": [],
          "max": 100,
          "min": 0,
          "thresholds": {
            "mode": "absolute",
            "steps": [
              { "color": "green", "value": null },
              { "color": "yellow", "value": 70 },
              { "color": "red", "value": 90 }
            ]
          },
          "unit": "percent"
        }
      },
      "gridPos": { "h": 8, "w": 8, "x": 0, "y": 1 },
      "id": 1,
      "options": { "orientation": "auto", "reduceOptions": { "calcs": ["lastNotNull"] }, "showThresholdLabels": false, "showThresholdMarkers": true },
      "title": "CPU Usage",
      "type": "gauge",
      "targets": [
        {
          "datasource": { "type": "prometheus", "uid": "prometheus" },
          "expr": "trading_os_cpu_percent",
          "legendFormat": "CPU %",
          "refId": "A"
        }
      ]
    },
    {
      "datasource": { "type": "prometheus", "uid": "prometheus" },
      "fieldConfig": {
        "defaults": {
          "color": { "mode": "thresholds" },
          "mappings": [],
          "max": 100,
          "min": 0,
          "thresholds": {
            "mode": "absolute",
            "steps": [
              { "color": "green", "value": null },
              { "color": "yellow", "value": 75 },
              { "color": "red", "value": 90 }
            ]
          },
          "unit": "percent"
        }
      },
      "gridPos": { "h": 8, "w": 8, "x": 8, "y": 1 },
      "id": 2,
      "options": { "orientation": "auto", "reduceOptions": { "calcs": ["lastNotNull"] }, "showThresholdLabels": false, "showThresholdMarkers": true },
      "title": "Memory Usage",
      "type": "gauge",
      "targets": [
        {
          "datasource": { "type": "prometheus", "uid": "prometheus" },
          "expr": "trading_os_memory_percent",
          "legendFormat": "Memory %",
          "refId": "A"
        }
      ]
    },
    {
      "datasource": { "type": "prometheus", "uid": "prometheus" },
      "fieldConfig": {
        "defaults": {
          "color": { "mode": "thresholds" },
          "mappings": [],
          "max": 100,
          "min": 0,
          "thresholds": {
            "mode": "absolute",
            "steps": [
              { "color": "green", "value": null },
              { "color": "yellow", "value": 75 },
              { "color": "red", "value": 90 }
            ]
          },
          "unit": "percent"
        }
      },
      "gridPos": { "h": 8, "w": 8, "x": 16, "y": 1 },
      "id": 3,
      "options": { "orientation": "auto", "reduceOptions": { "calcs": ["lastNotNull"] }, "showThresholdLabels": false, "showThresholdMarkers": true },
      "title": "Disk Usage",
      "type": "gauge",
      "targets": [
        {
          "datasource": { "type": "prometheus", "uid": "prometheus" },
          "expr": "trading_os_disk_percent",
          "legendFormat": "Disk %",
          "refId": "A"
        }
      ]
    },
    {
      "datasource": { "type": "prometheus", "uid": "prometheus" },
      "fieldConfig": {
        "defaults": {
          "color": { "mode": "palette-classic" },
          "custom": { "lineWidth": 2, "fillOpacity": 10 },
          "unit": "percent"
        }
      },
      "gridPos": { "h": 8, "w": 24, "x": 0, "y": 9 },
      "id": 4,
      "options": { "legend": { "calcs": ["mean", "max"], "displayMode": "table", "placement": "bottom" }, "tooltip": { "mode": "multi" } },
      "title": "Resource Usage Over Time",
      "type": "timeseries",
      "targets": [
        {
          "datasource": { "type": "prometheus", "uid": "prometheus" },
          "expr": "trading_os_cpu_percent",
          "legendFormat": "CPU %",
          "refId": "A"
        },
        {
          "datasource": { "type": "prometheus", "uid": "prometheus" },
          "expr": "trading_os_memory_percent",
          "legendFormat": "Memory %",
          "refId": "B"
        },
        {
          "datasource": { "type": "prometheus", "uid": "prometheus" },
          "expr": "trading_os_disk_percent",
          "legendFormat": "Disk %",
          "refId": "C"
        }
      ]
    }
  ],
  "refresh": "10s",
  "schemaVersion": 39,
  "tags": ["trading-os", "system"],
  "time": { "from": "now-1h", "to": "now" },
  "timepicker": {},
  "timezone": "browser",
  "title": "AI Trading OS — System",
  "uid": "trading-os-system",
  "version": 1
}
```

- [ ] **Step 7: Commit all monitoring files**

```bash
git add docker-compose.monitoring.yml prometheus/ grafana/
git commit -m "feat(ops): add Prometheus + Grafana monitoring stack"
```

---

## Task 14: Backup and recovery scripts

**Files:**
- Create: `scripts/backup.sh`
- Create: `scripts/restore.sh`
- Create: `scripts/health-check.sh`

- [ ] **Step 1: Create scripts directory and write backup.sh**

```bash
mkdir -p scripts
```

Create `scripts/backup.sh`:

```bash
#!/usr/bin/env bash
# Backup PostgreSQL + Redis to $BACKUP_DIR/<timestamp>/
# Usage: BACKUP_DIR=/backups bash scripts/backup.sh

set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="$BACKUP_DIR/$TIMESTAMP"

POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_USER="${POSTGRES_USER:-trading}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-trading}"
POSTGRES_DB="${POSTGRES_DB:-trading}"
REDIS_HOST="${REDIS_HOST:-localhost}"
REDIS_PORT="${REDIS_PORT:-6379}"

mkdir -p "$BACKUP_PATH"

echo "[backup] Starting backup at $TIMESTAMP"

# PostgreSQL
echo "[backup] Dumping PostgreSQL..."
PGPASSWORD="$POSTGRES_PASSWORD" pg_dump \
  -h "$POSTGRES_HOST" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  --format=custom \
  --file="$BACKUP_PATH/db.dump"
echo "[backup] PostgreSQL dump complete: $BACKUP_PATH/db.dump"

# Redis
echo "[backup] Triggering Redis BGSAVE..."
redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" BGSAVE
sleep 3

# Copy Redis dump if accessible via Docker
REDIS_CONTAINER=$(docker ps --filter "name=redis" --format "{{.ID}}" 2>/dev/null | head -1)
if [ -n "$REDIS_CONTAINER" ]; then
  docker cp "$REDIS_CONTAINER:/data/dump.rdb" "$BACKUP_PATH/redis.rdb" 2>/dev/null && \
    echo "[backup] Redis snapshot: $BACKUP_PATH/redis.rdb" || \
    echo "[backup] Redis RDB copy skipped (not in Docker context)"
else
  echo "[backup] Redis RDB copy skipped (no Docker container found)"
fi

echo "[backup] Done: $BACKUP_PATH"
```

- [ ] **Step 2: Write scripts/restore.sh**

Create `scripts/restore.sh`:

```bash
#!/usr/bin/env bash
# Restore PostgreSQL from a backup directory.
# Usage: bash scripts/restore.sh /path/to/backup/20240101_120000

set -euo pipefail

BACKUP_PATH="${1:?Usage: restore.sh <backup-path>}"

POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_USER="${POSTGRES_USER:-trading}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-trading}"
POSTGRES_DB="${POSTGRES_DB:-trading}"

if [ ! -f "$BACKUP_PATH/db.dump" ]; then
  echo "[restore] ERROR: $BACKUP_PATH/db.dump not found"
  exit 1
fi

echo "[restore] Restoring PostgreSQL from $BACKUP_PATH/db.dump..."
PGPASSWORD="$POSTGRES_PASSWORD" pg_restore \
  -h "$POSTGRES_HOST" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  --clean \
  --if-exists \
  "$BACKUP_PATH/db.dump"

echo "[restore] PostgreSQL restore complete."

if [ -f "$BACKUP_PATH/redis.rdb" ]; then
  echo "[restore] Redis RDB found at $BACKUP_PATH/redis.rdb"
  echo "[restore] To restore Redis: stop redis, replace /data/dump.rdb, restart redis."
else
  echo "[restore] No Redis RDB in backup (skipping)."
fi
```

- [ ] **Step 3: Write scripts/health-check.sh**

Create `scripts/health-check.sh`:

```bash
#!/usr/bin/env bash
# Quick health check — exits 0 if healthy, 1 if degraded.
# Usage: BACKEND_URL=http://localhost:8000 bash scripts/health-check.sh

set -euo pipefail

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"

echo "[health] Checking $BACKEND_URL/api/health ..."
RESPONSE=$(curl -sf --max-time 10 "$BACKEND_URL/api/health" 2>/dev/null) || {
  echo "[health] FAIL — backend unreachable"
  exit 1
}

STATUS=$(echo "$RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('status','unknown'))")

if [ "$STATUS" = "ok" ]; then
  echo "[health] OK — backend is healthy"
  exit 0
else
  echo "[health] DEGRADED — status=$STATUS"
  echo "$RESPONSE" | python3 -m json.tool
  exit 1
fi
```

- [ ] **Step 4: Make scripts executable and commit**

```bash
chmod +x scripts/backup.sh scripts/restore.sh scripts/health-check.sh
git add scripts/
git commit -m "feat(ops): add backup, restore, and health-check shell scripts"
```

---

## Task 15: Update .env.example

**Files:**
- Modify: `.env.example`

- [ ] **Step 1: Add ops variables**

Read the current `.env.example` and append ops-specific variables. Replace the full file:

```
MODE=paper                        # paper | live
ENVIRONMENT=dev                   # dev | staging | prod
DEBUG=false

DATABASE_URL=postgresql://trading:trading@localhost:5432/trading
REDIS_URL=redis://localhost:6379

BINANCE_API_KEY=
BINANCE_API_SECRET=
BINANCE_TESTNET=true

AI_API_KEY=
AI_MODEL=claude-sonnet-4-6

TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

TRADINGVIEW_WEBHOOK_SECRET=

CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# ── Operations / Monitoring ────────────────────────────────────────────────────
GRAFANA_PASSWORD=admin            # Grafana admin password (change in prod)
BACKUP_DIR=./backups              # Directory for database backups
```

- [ ] **Step 2: Commit**

```bash
git add .env.example
git commit -m "feat(ops): update .env.example with ENVIRONMENT and ops vars"
```

---

## Task 16: Frontend API types and client

**Files:**
- Modify: `frontend/src/lib/api.ts`

- [ ] **Step 1: Add ops types and endpoints to api.ts**

Append to `frontend/src/lib/api.ts` — add after the `PortfolioOverview` interface and before `export const api = {`:

```typescript
// ── Ops ────────────────────────────────────────────────────────────────────

export interface SystemMetrics {
  cpu_percent: number
  memory_percent: number
  memory_used_mb: number
  memory_total_mb: number
  disk_percent: number
  disk_used_gb: number
  disk_total_gb: number
  timestamp: string
}

export type OpsServiceStatusValue = 'ok' | 'degraded' | 'error' | 'unknown'

export interface OpsServiceStatus {
  name: string
  status: OpsServiceStatusValue
  latency_ms: number | null
  error: string | null
  last_checked: string
}

export type AlertSeverity = 'info' | 'warning' | 'critical'

export interface Alert {
  id: string
  severity: AlertSeverity
  title: string
  message: string
  source: string
  fired_at: string
  resolved_at: string | null
  acknowledged: boolean
}

export interface AlertsResponse {
  alerts: Alert[]
  total: number
  checked_at: string
}

export interface LogEntry {
  timestamp: string
  level: string
  logger: string
  message: string
  extra: Record<string, unknown>
}

export interface LogsResponse {
  entries: LogEntry[]
  total_buffered: number
  buffer_capacity: number
}

export interface DetailedHealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy'
  environment: string
  services: OpsServiceStatus[]
  metrics: SystemMetrics
  active_alerts: number
  checked_at: string
}
```

Then add `ops` to the `api` object (inside `export const api = { ... }`), right before the closing `}`):

```typescript
  ops: {
    metrics: () => request<SystemMetrics>('/ops/metrics'),
    services: () => request<OpsServiceStatus[]>('/ops/services'),
    alerts: () => request<AlertsResponse>('/ops/alerts'),
    acknowledgeAlert: (id: string) =>
      request<void>(`/ops/alerts/${id}`, { method: 'DELETE' }),
    detailedHealth: () => request<DetailedHealthResponse>('/ops/health/detailed'),
    logs: (params?: { limit?: number; level?: string }) => {
      const q = new URLSearchParams()
      if (params?.limit != null) q.set('limit', String(params.limit))
      if (params?.level) q.set('level', params.level)
      return request<LogsResponse>(`/ops/logs?${q}`)
    },
  },
```

- [ ] **Step 2: Verify TypeScript compiles**

```bash
cd frontend && npm run typecheck
```

Expected: No errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/lib/api.ts
git commit -m "feat(ops): add ops API types and client methods"
```

---

## Task 17: Frontend hooks

**Files:**
- Create: `frontend/src/hooks/useSystemMetrics.ts`
- Create: `frontend/src/hooks/useServiceStatus.ts`
- Create: `frontend/src/hooks/useAlerts.ts`
- Create: `frontend/src/hooks/useLogs.ts`

- [ ] **Step 1: Write useSystemMetrics.ts**

Create `frontend/src/hooks/useSystemMetrics.ts`:

```typescript
import { useCallback, useEffect, useState } from 'react'
import { api, type SystemMetrics } from '@/lib/api'

interface UseSystemMetricsResult {
  data: SystemMetrics | null
  loading: boolean
  error: string | null
  refetch: () => void
}

export function useSystemMetrics(intervalMs = 10_000): UseSystemMetricsResult {
  const [data, setData] = useState<SystemMetrics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refetch = useCallback(async () => {
    try {
      const result = await api.ops.metrics()
      setData(result)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch metrics')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refetch()
    const id = setInterval(refetch, intervalMs)
    return () => clearInterval(id)
  }, [refetch, intervalMs])

  return { data, loading, error, refetch }
}
```

- [ ] **Step 2: Write useServiceStatus.ts**

Create `frontend/src/hooks/useServiceStatus.ts`:

```typescript
import { useCallback, useEffect, useState } from 'react'
import { api, type OpsServiceStatus } from '@/lib/api'

interface UseServiceStatusResult {
  data: OpsServiceStatus[]
  loading: boolean
  error: string | null
  refetch: () => void
}

export function useServiceStatus(intervalMs = 15_000): UseServiceStatusResult {
  const [data, setData] = useState<OpsServiceStatus[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refetch = useCallback(async () => {
    try {
      const result = await api.ops.services()
      setData(result)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch services')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refetch()
    const id = setInterval(refetch, intervalMs)
    return () => clearInterval(id)
  }, [refetch, intervalMs])

  return { data, loading, error, refetch }
}
```

- [ ] **Step 3: Write useAlerts.ts**

Create `frontend/src/hooks/useAlerts.ts`:

```typescript
import { useCallback, useEffect, useState } from 'react'
import { api, type Alert } from '@/lib/api'

interface UseAlertsResult {
  alerts: Alert[]
  loading: boolean
  error: string | null
  acknowledge: (id: string) => Promise<void>
  refetch: () => void
}

export function useAlerts(intervalMs = 15_000): UseAlertsResult {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refetch = useCallback(async () => {
    try {
      const result = await api.ops.alerts()
      setAlerts(result.alerts)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch alerts')
    } finally {
      setLoading(false)
    }
  }, [])

  const acknowledge = useCallback(
    async (id: string) => {
      await api.ops.acknowledgeAlert(id)
      setAlerts((prev) =>
        prev.map((a) => (a.id === id ? { ...a, acknowledged: true } : a)),
      )
    },
    [],
  )

  useEffect(() => {
    refetch()
    const id = setInterval(refetch, intervalMs)
    return () => clearInterval(id)
  }, [refetch, intervalMs])

  return { alerts, loading, error, acknowledge, refetch }
}
```

- [ ] **Step 4: Write useLogs.ts**

Create `frontend/src/hooks/useLogs.ts`:

```typescript
import { useCallback, useEffect, useState } from 'react'
import { api, type LogEntry } from '@/lib/api'

interface UseLogsResult {
  entries: LogEntry[]
  totalBuffered: number
  bufferCapacity: number
  loading: boolean
  error: string | null
  refetch: () => void
}

export function useLogs(
  params?: { limit?: number; level?: string },
  intervalMs = 5_000,
): UseLogsResult {
  const [entries, setEntries] = useState<LogEntry[]>([])
  const [totalBuffered, setTotalBuffered] = useState(0)
  const [bufferCapacity, setBufferCapacity] = useState(500)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refetch = useCallback(async () => {
    try {
      const result = await api.ops.logs(params)
      setEntries(result.entries)
      setTotalBuffered(result.total_buffered)
      setBufferCapacity(result.buffer_capacity)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch logs')
    } finally {
      setLoading(false)
    }
  }, [params?.limit, params?.level])

  useEffect(() => {
    refetch()
    const id = setInterval(refetch, intervalMs)
    return () => clearInterval(id)
  }, [refetch, intervalMs])

  return { entries, totalBuffered, bufferCapacity, loading, error, refetch }
}
```

- [ ] **Step 5: Typecheck**

```bash
cd frontend && npm run typecheck
```

Expected: No errors.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/hooks/useSystemMetrics.ts frontend/src/hooks/useServiceStatus.ts frontend/src/hooks/useAlerts.ts frontend/src/hooks/useLogs.ts
git commit -m "feat(ops): add ops hooks (useSystemMetrics, useServiceStatus, useAlerts, useLogs)"
```

---

## Task 18: SystemHealthPanel component

**Files:**
- Create: `frontend/src/components/ops/SystemHealthPanel.tsx`

- [ ] **Step 1: Write SystemHealthPanel**

Create `frontend/src/components/ops/SystemHealthPanel.tsx`:

```tsx
import { CheckCircle, AlertTriangle, XCircle, Activity } from 'lucide-react'
import type { DetailedHealthResponse } from '@/lib/api'
import { api } from '@/lib/api'
import { useCallback, useEffect, useState } from 'react'

function statusColor(status: string): string {
  if (status === 'healthy' || status === 'ok') return 'text-accent-green'
  if (status === 'degraded') return 'text-yellow-400'
  return 'text-red-400'
}

function StatusIcon({ status }: { status: string }) {
  if (status === 'healthy' || status === 'ok')
    return <CheckCircle size={14} className="text-accent-green" />
  if (status === 'degraded')
    return <AlertTriangle size={14} className="text-yellow-400" />
  return <XCircle size={14} className="text-red-400" />
}

export function SystemHealthPanel() {
  const [data, setData] = useState<DetailedHealthResponse | null>(null)
  const [loading, setLoading] = useState(true)

  const fetch = useCallback(async () => {
    try {
      const result = await api.ops.detailedHealth()
      setData(result)
    } catch {
      // keep stale data
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, 15_000)
    return () => clearInterval(id)
  }, [fetch])

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity size={14} className="text-accent-blue" />
          <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            System Health
          </span>
        </div>
        {data && (
          <span className={`font-mono text-xs font-bold uppercase ${statusColor(data.status)}`}>
            {data.status}
          </span>
        )}
      </div>

      {loading && !data ? (
        <div className="text-slate-600 text-xs font-mono">Loading…</div>
      ) : data ? (
        <div className="space-y-3">
          {/* Environment + alerts summary */}
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-surface-900 rounded-lg p-3">
              <div className="text-slate-500 text-[10px] font-mono uppercase tracking-wider mb-1">
                Environment
              </div>
              <div className="text-slate-200 text-sm font-mono font-semibold capitalize">
                {data.environment}
              </div>
            </div>
            <div className="bg-surface-900 rounded-lg p-3">
              <div className="text-slate-500 text-[10px] font-mono uppercase tracking-wider mb-1">
                Active Alerts
              </div>
              <div
                className={`text-sm font-mono font-semibold ${data.active_alerts > 0 ? 'text-yellow-400' : 'text-accent-green'}`}
              >
                {data.active_alerts}
              </div>
            </div>
          </div>

          {/* Services */}
          <div className="space-y-1.5">
            <div className="text-slate-500 text-[10px] font-mono uppercase tracking-wider">
              Services
            </div>
            {data.services.map((svc) => (
              <div
                key={svc.name}
                className="flex items-center justify-between bg-surface-900 rounded-lg px-3 py-2"
              >
                <div className="flex items-center gap-2">
                  <StatusIcon status={svc.status} />
                  <span className="text-slate-300 text-xs font-mono capitalize">{svc.name}</span>
                </div>
                <div className="flex items-center gap-3">
                  {svc.latency_ms != null && (
                    <span className="text-slate-500 text-[10px] font-mono">
                      {svc.latency_ms}ms
                    </span>
                  )}
                  <span className={`text-[10px] font-mono font-semibold ${statusColor(svc.status)}`}>
                    {svc.status.toUpperCase()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  )
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/ops/
git commit -m "feat(ops): add SystemHealthPanel component"
```

---

## Task 19: ResourceMonitorPanel component

**Files:**
- Create: `frontend/src/components/ops/ResourceMonitorPanel.tsx`

- [ ] **Step 1: Write ResourceMonitorPanel**

Create `frontend/src/components/ops/ResourceMonitorPanel.tsx`:

```tsx
import { Cpu } from 'lucide-react'
import { useSystemMetrics } from '@/hooks/useSystemMetrics'

function BarGauge({
  label,
  value,
  subLabel,
}: {
  label: string
  value: number
  subLabel: string
}) {
  const color =
    value >= 90 ? 'bg-red-500' : value >= 75 ? 'bg-yellow-400' : 'bg-accent-green'

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <span className="text-slate-400 text-[11px] font-mono uppercase tracking-wider">
          {label}
        </span>
        <span
          className={`text-xs font-mono font-bold ${
            value >= 90 ? 'text-red-400' : value >= 75 ? 'text-yellow-400' : 'text-accent-green'
          }`}
        >
          {value.toFixed(1)}%
        </span>
      </div>
      <div className="w-full bg-surface-800 rounded-full h-2 overflow-hidden">
        <div
          className={`${color} h-2 rounded-full transition-all duration-500`}
          style={{ width: `${Math.min(value, 100)}%` }}
        />
      </div>
      <div className="text-slate-600 text-[10px] font-mono">{subLabel}</div>
    </div>
  )
}

export function ResourceMonitorPanel() {
  const { data, loading } = useSystemMetrics(10_000)

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-4">
      <div className="flex items-center gap-2">
        <Cpu size={14} className="text-accent-blue" />
        <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
          Resource Monitor
        </span>
      </div>

      {loading && !data ? (
        <div className="text-slate-600 text-xs font-mono">Loading…</div>
      ) : data ? (
        <div className="space-y-4">
          <BarGauge
            label="CPU"
            value={data.cpu_percent}
            subLabel="Processor load"
          />
          <BarGauge
            label="Memory"
            value={data.memory_percent}
            subLabel={`${data.memory_used_mb.toFixed(0)} MB / ${data.memory_total_mb.toFixed(0)} MB`}
          />
          <BarGauge
            label="Disk"
            value={data.disk_percent}
            subLabel={`${data.disk_used_gb.toFixed(1)} GB / ${data.disk_total_gb.toFixed(1)} GB`}
          />
        </div>
      ) : (
        <div className="text-slate-600 text-xs font-mono">No data</div>
      )}
    </div>
  )
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/ops/ResourceMonitorPanel.tsx
git commit -m "feat(ops): add ResourceMonitorPanel with bar gauges"
```

---

## Task 20: ServiceStatusPanel component

**Files:**
- Create: `frontend/src/components/ops/ServiceStatusPanel.tsx`

- [ ] **Step 1: Write ServiceStatusPanel**

Create `frontend/src/components/ops/ServiceStatusPanel.tsx`:

```tsx
import { Server, CheckCircle, AlertTriangle, XCircle, HelpCircle } from 'lucide-react'
import { useServiceStatus } from '@/hooks/useServiceStatus'
import type { OpsServiceStatusValue } from '@/lib/api'

function StatusIcon({ status }: { status: OpsServiceStatusValue }) {
  switch (status) {
    case 'ok':
      return <CheckCircle size={12} className="text-accent-green flex-shrink-0" />
    case 'degraded':
      return <AlertTriangle size={12} className="text-yellow-400 flex-shrink-0" />
    case 'error':
      return <XCircle size={12} className="text-red-400 flex-shrink-0" />
    default:
      return <HelpCircle size={12} className="text-slate-500 flex-shrink-0" />
  }
}

function statusBadgeClass(status: OpsServiceStatusValue): string {
  switch (status) {
    case 'ok':
      return 'text-accent-green bg-accent-green/10 border-accent-green/20'
    case 'degraded':
      return 'text-yellow-400 bg-yellow-400/10 border-yellow-400/20'
    case 'error':
      return 'text-red-400 bg-red-400/10 border-red-400/20'
    default:
      return 'text-slate-500 bg-slate-500/10 border-slate-500/20'
  }
}

export function ServiceStatusPanel() {
  const { data, loading, error } = useServiceStatus(15_000)

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-4">
      <div className="flex items-center gap-2">
        <Server size={14} className="text-accent-blue" />
        <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
          Service Status
        </span>
      </div>

      {loading && data.length === 0 ? (
        <div className="text-slate-600 text-xs font-mono">Loading…</div>
      ) : error ? (
        <div className="text-red-400 text-xs font-mono">{error}</div>
      ) : (
        <div className="space-y-2">
          {data.map((svc) => (
            <div
              key={svc.name}
              className="flex items-center justify-between bg-surface-900 rounded-lg px-3 py-2.5"
            >
              <div className="flex items-center gap-2 min-w-0">
                <StatusIcon status={svc.status} />
                <span className="text-slate-200 text-xs font-mono font-medium capitalize truncate">
                  {svc.name}
                </span>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                {svc.latency_ms != null && (
                  <span className="text-slate-500 text-[10px] font-mono">
                    {svc.latency_ms}ms
                  </span>
                )}
                <span
                  className={`text-[10px] font-mono font-semibold px-1.5 py-0.5 rounded border ${statusBadgeClass(svc.status)}`}
                >
                  {svc.status.toUpperCase()}
                </span>
              </div>
            </div>
          ))}
          {data.length === 0 && (
            <div className="text-slate-600 text-xs font-mono">No services found</div>
          )}
        </div>
      )}
    </div>
  )
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/ops/ServiceStatusPanel.tsx
git commit -m "feat(ops): add ServiceStatusPanel component"
```

---

## Task 21: LogsViewerPanel component

**Files:**
- Create: `frontend/src/components/ops/LogsViewerPanel.tsx`

- [ ] **Step 1: Write LogsViewerPanel**

Create `frontend/src/components/ops/LogsViewerPanel.tsx`:

```tsx
import { useState } from 'react'
import { FileText, RefreshCw } from 'lucide-react'
import { useLogs } from '@/hooks/useLogs'

const LEVELS = ['all', 'info', 'warning', 'error', 'debug'] as const
type LevelFilter = (typeof LEVELS)[number]

function levelColor(level: string): string {
  const l = level.toLowerCase()
  if (l === 'error' || l === 'critical') return 'text-red-400'
  if (l === 'warning' || l === 'warn') return 'text-yellow-400'
  if (l === 'debug') return 'text-slate-500'
  return 'text-slate-400'
}

export function LogsViewerPanel() {
  const [levelFilter, setLevelFilter] = useState<LevelFilter>('all')
  const params =
    levelFilter === 'all' ? { limit: 100 } : { limit: 100, level: levelFilter }
  const { entries, totalBuffered, bufferCapacity, loading, refetch } = useLogs(params, 5_000)

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FileText size={14} className="text-accent-blue" />
          <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            Log Viewer
          </span>
          <span className="text-slate-600 text-[10px] font-mono">
            {totalBuffered}/{bufferCapacity}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {/* Level filter tabs */}
          <div className="flex items-center gap-1">
            {LEVELS.map((lvl) => (
              <button
                key={lvl}
                onClick={() => setLevelFilter(lvl)}
                className={`text-[10px] font-mono px-2 py-0.5 rounded transition-colors ${
                  levelFilter === lvl
                    ? 'bg-accent-blue/20 text-accent-blue border border-accent-blue/30'
                    : 'text-slate-600 hover:text-slate-400'
                }`}
              >
                {lvl}
              </button>
            ))}
          </div>
          <button
            onClick={refetch}
            className="text-slate-600 hover:text-slate-300 transition-colors"
          >
            <RefreshCw size={12} />
          </button>
        </div>
      </div>

      <div className="bg-surface-950 rounded-lg border border-border-subtle overflow-hidden">
        <div className="max-h-72 overflow-y-auto font-mono text-[11px] divide-y divide-border-subtle/50">
          {loading && entries.length === 0 ? (
            <div className="px-3 py-2 text-slate-600">Loading…</div>
          ) : entries.length === 0 ? (
            <div className="px-3 py-2 text-slate-600">No log entries</div>
          ) : (
            [...entries].reverse().map((entry, idx) => (
              <div key={idx} className="flex gap-2 px-3 py-1.5 hover:bg-surface-900/50">
                <span className="text-slate-600 flex-shrink-0 w-[160px] truncate">
                  {entry.timestamp.slice(0, 19).replace('T', ' ')}
                </span>
                <span
                  className={`flex-shrink-0 w-[55px] font-semibold uppercase ${levelColor(entry.level)}`}
                >
                  {entry.level.slice(0, 5)}
                </span>
                <span className="text-slate-400 truncate">{entry.message}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/ops/LogsViewerPanel.tsx
git commit -m "feat(ops): add LogsViewerPanel with level filter"
```

---

## Task 22: AlertCenter component

**Files:**
- Create: `frontend/src/components/ops/AlertCenter.tsx`

- [ ] **Step 1: Write AlertCenter**

Create `frontend/src/components/ops/AlertCenter.tsx`:

```tsx
import { Bell, CheckCheck, AlertTriangle, AlertOctagon, Info } from 'lucide-react'
import { useAlerts } from '@/hooks/useAlerts'
import type { AlertSeverity } from '@/lib/api'

function SeverityIcon({ severity }: { severity: AlertSeverity }) {
  switch (severity) {
    case 'critical':
      return <AlertOctagon size={13} className="text-red-400 flex-shrink-0" />
    case 'warning':
      return <AlertTriangle size={13} className="text-yellow-400 flex-shrink-0" />
    default:
      return <Info size={13} className="text-accent-blue flex-shrink-0" />
  }
}

function severityBorderClass(severity: AlertSeverity): string {
  switch (severity) {
    case 'critical':
      return 'border-l-red-500'
    case 'warning':
      return 'border-l-yellow-400'
    default:
      return 'border-l-accent-blue'
  }
}

export function AlertCenter() {
  const { alerts, loading, acknowledge } = useAlerts(15_000)

  const unacknowledged = alerts.filter((a) => !a.acknowledged)
  const acknowledged = alerts.filter((a) => a.acknowledged)

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Bell size={14} className="text-accent-blue" />
          <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            Alert Center
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          {unacknowledged.length > 0 && (
            <span className="bg-red-500/20 text-red-400 border border-red-500/30 text-[10px] font-mono font-bold px-1.5 py-0.5 rounded">
              {unacknowledged.length} active
            </span>
          )}
          {alerts.length === 0 && !loading && (
            <span className="text-accent-green text-[10px] font-mono">All clear</span>
          )}
        </div>
      </div>

      {loading && alerts.length === 0 ? (
        <div className="text-slate-600 text-xs font-mono">Loading…</div>
      ) : alerts.length === 0 ? (
        <div className="flex items-center gap-2 bg-accent-green/5 border border-accent-green/20 rounded-lg px-3 py-3">
          <CheckCheck size={14} className="text-accent-green" />
          <span className="text-accent-green text-xs font-mono">No active alerts — system nominal</span>
        </div>
      ) : (
        <div className="space-y-2">
          {unacknowledged.map((alert) => (
            <div
              key={alert.id}
              className={`bg-surface-900 rounded-lg border-l-2 ${severityBorderClass(alert.severity)} px-3 py-2.5 flex items-start justify-between gap-3`}
            >
              <div className="flex items-start gap-2 min-w-0">
                <SeverityIcon severity={alert.severity} />
                <div className="min-w-0">
                  <div className="text-slate-200 text-xs font-mono font-semibold truncate">
                    {alert.title}
                  </div>
                  <div className="text-slate-500 text-[10px] font-mono mt-0.5 truncate">
                    {alert.message}
                  </div>
                  <div className="text-slate-600 text-[10px] font-mono mt-0.5">
                    {new Date(alert.fired_at).toLocaleTimeString()}
                  </div>
                </div>
              </div>
              <button
                onClick={() => acknowledge(alert.id)}
                className="text-slate-600 hover:text-slate-300 transition-colors flex-shrink-0 text-[10px] font-mono border border-border-subtle rounded px-1.5 py-0.5"
              >
                ack
              </button>
            </div>
          ))}
          {acknowledged.length > 0 && (
            <div className="text-slate-600 text-[10px] font-mono pl-1">
              +{acknowledged.length} acknowledged
            </div>
          )}
        </div>
      )}
    </div>
  )
}
```

- [ ] **Step 2: Typecheck**

```bash
cd frontend && npm run typecheck
```

Expected: No errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/ops/AlertCenter.tsx
git commit -m "feat(ops): add AlertCenter component with acknowledge support"
```

---

## Task 23: Dashboard and Sidebar integration

**Files:**
- Modify: `frontend/src/pages/Dashboard.tsx`
- Modify: `frontend/src/components/layout/Sidebar.tsx`

- [ ] **Step 1: Add ops imports to Dashboard.tsx**

At the top of `frontend/src/pages/Dashboard.tsx`, after the existing imports, add:

```tsx
import { AlertCenter } from '@/components/ops/AlertCenter'
import { LogsViewerPanel } from '@/components/ops/LogsViewerPanel'
import { ResourceMonitorPanel } from '@/components/ops/ResourceMonitorPanel'
import { ServiceStatusPanel } from '@/components/ops/ServiceStatusPanel'
import { SystemHealthPanel } from '@/components/ops/SystemHealthPanel'
```

- [ ] **Step 2: Replace the infrastructure section in Dashboard.tsx**

Find the `{section === 'infrastructure' && (` block (lines 532–576) and replace it with:

```tsx
            {/* ── INFRASTRUCTURE ─────────────────────────────────────────── */}
            {section === 'infrastructure' && (
              <>
                {/* Top KPI row */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <KPICard
                    label="System Status"
                    value={health?.status === 'ok' ? 'Healthy' : health?.status ?? '—'}
                    sub={health?.version ?? 'loading…'}
                    trend={health?.status === 'ok' ? 'up' : 'down'}
                  />
                  <KPICard
                    label="PostgreSQL"
                    value={health?.services?.postgres?.status ?? '—'}
                    sub={
                      health?.services?.postgres?.latency_ms != null
                        ? `${health.services.postgres.latency_ms}ms`
                        : undefined
                    }
                    trend={health?.services?.postgres?.status === 'ok' ? 'up' : 'down'}
                  />
                  <KPICard
                    label="Redis"
                    value={health?.services?.redis?.status ?? '—'}
                    sub={
                      health?.services?.redis?.latency_ms != null
                        ? `${health.services.redis.latency_ms}ms`
                        : undefined
                    }
                    trend={health?.services?.redis?.status === 'ok' ? 'up' : 'down'}
                  />
                  <KPICard
                    label="Mode"
                    value={health?.mode?.toUpperCase() ?? '—'}
                    sub={`v${health?.version ?? '—'}`}
                    trend="neutral"
                  />
                </div>

                {/* Health + Resource monitor */}
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-5">
                    <SystemHealthPanel />
                  </div>
                  <div className="col-span-12 lg:col-span-7">
                    <ResourceMonitorPanel />
                  </div>
                </div>

                {/* Service status + Alert center */}
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-5">
                    <ServiceStatusPanel />
                  </div>
                  <div className="col-span-12 lg:col-span-7">
                    <AlertCenter />
                  </div>
                </div>

                {/* Logs viewer */}
                <LogsViewerPanel />

                {/* Activity feed */}
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-6">
                    <ActivityFeed />
                  </div>
                  <div className="col-span-12 lg:col-span-6">
                    <SystemStatusPanel
                      health={health}
                      loading={healthLoading}
                      error={healthError}
                    />
                  </div>
                </div>
              </>
            )}
```

- [ ] **Step 3: Update Sidebar version badge**

In `frontend/src/components/layout/Sidebar.tsx`, find the version line:

```tsx
        <span className="font-mono text-[10px] text-slate-700 block">v8.0.0 · Phase 8</span>
```

Replace with:

```tsx
        <span className="font-mono text-[10px] text-slate-700 block">v9.0.0 · Phase 9</span>
```

- [ ] **Step 4: Typecheck and lint**

```bash
cd frontend && npm run typecheck && npm run lint
```

Expected: No errors.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/pages/Dashboard.tsx frontend/src/components/layout/Sidebar.tsx
git commit -m "feat(ops): integrate ops panels into infrastructure dashboard section"
```

---

## Task 24: Final verification and git commit

- [ ] **Step 1: Run all backend tests**

```bash
cd backend && pytest -v
```

Expected: All tests pass (including the 3 new ops test files).

- [ ] **Step 2: Run frontend typecheck and lint**

```bash
cd frontend && npm run typecheck && npm run lint
```

Expected: No errors.

- [ ] **Step 3: Verify the full file tree for Phase 9 additions**

```bash
# Backend
ls backend/app/ops/
# Expected: __init__.py  alerts.py  log_buffer.py  metrics.py  schemas.py  service_manager.py

ls backend/app/api/ops.py
ls backend/tests/test_ops_metrics.py backend/tests/test_ops_alerts.py backend/tests/test_ops_api.py

# Infrastructure
ls docker-compose.prod.yml docker-compose.monitoring.yml
ls prometheus/prometheus.yml prometheus/rules/trading-alerts.yml
ls grafana/provisioning/datasources/prometheus.yml
ls grafana/provisioning/dashboards/dashboard.yml
ls grafana/dashboards/trading-os.json
ls scripts/backup.sh scripts/restore.sh scripts/health-check.sh

# Frontend
ls frontend/src/components/ops/
# Expected: AlertCenter.tsx  LogsViewerPanel.tsx  ResourceMonitorPanel.tsx  ServiceStatusPanel.tsx  SystemHealthPanel.tsx

ls frontend/src/hooks/useAlerts.ts frontend/src/hooks/useLogs.ts frontend/src/hooks/useServiceStatus.ts frontend/src/hooks/useSystemMetrics.ts
```

- [ ] **Step 4: Create final Phase 9 commit**

```bash
git add -A
git commit -m "Phase 9 complete - operations layer"
```

---

## Self-Review

### Spec coverage check

| Requirement | Task |
|---|---|
| Production configuration system (env profiles) | Task 1 (ENVIRONMENT field), Task 15 (.env.example) |
| Docker production setup | Task 12 (docker-compose.prod.yml) |
| Health monitoring | Task 5 (service_manager), Task 7 (ops API /health/detailed) |
| Metrics collection | Task 4 (metrics.py + psutil), Task 8 (/metrics Prometheus endpoint) |
| System alerts | Task 6 (alerts.py + AlertStore + RULES) |
| Centralized logging | Task 3 (log_buffer.py + structlog integration) |
| Backup and recovery | Task 14 (scripts/backup.sh + restore.sh) |
| Service manager | Task 5 (service_manager.py) |
| Environment profiles (dev/staging/prod) | Task 1 (ENVIRONMENT in Settings), Task 12 + 13 |
| Monitoring stack (Prometheus + Grafana) | Task 13 |
| Dashboard: System health panel | Task 18 (SystemHealthPanel.tsx) |
| Dashboard: Resource monitoring | Task 19 (ResourceMonitorPanel.tsx) |
| Dashboard: Service status panel | Task 20 (ServiceStatusPanel.tsx) |
| Dashboard: Logs viewer | Task 21 (LogsViewerPanel.tsx) |
| Dashboard: Alert center | Task 22 (AlertCenter.tsx) |
| Tests | Tasks 9, 10, 11 |
| Git commit | Task 24 |

### Type consistency check

- `SystemMetrics` defined in `ops/schemas.py` (Task 2) → used in `ops/metrics.py` (Task 4), `api/ops.py` (Task 7), `ops/alerts.py` (Task 6) ✓
- `OpsServiceStatus` defined in `ops/schemas.py` (Task 2) → used in `service_manager.py` (Task 5), `api/ops.py` (Task 7) ✓
- `Alert` defined in `ops/schemas.py` (Task 2) → used in `alerts.py` (Task 6), `api/ops.py` (Task 7) ✓
- `AlertsResponse` defined in `ops/schemas.py` (Task 2) → returned by `GET /api/ops/alerts` (Task 7) ✓
- `DetailedHealthResponse` defined in `ops/schemas.py` (Task 2) → returned by `GET /api/ops/health/detailed` (Task 7) ✓
- Frontend `SystemMetrics`, `OpsServiceStatus`, `Alert`, `AlertSeverity`, `LogEntry`, `LogsResponse`, `DetailedHealthResponse` defined in `api.ts` (Task 16) → consumed by hooks (Task 17) → consumed by components (Tasks 18–22) ✓
- `update_prometheus_gauges` defined in `metrics.py` (Task 4) → called in `main.py` (Task 8) ✓
- `alert_store` singleton defined in `alerts.py` (Task 6) → imported in `api/ops.py` (Task 7) ✓
- `log_buffer_processor` defined in `log_buffer.py` (Task 3) → imported in `core/logging.py` (Task 3) ✓

### Placeholder scan

No TBD, TODO, "implement later", or placeholder patterns found. All code blocks contain complete, runnable implementations.
