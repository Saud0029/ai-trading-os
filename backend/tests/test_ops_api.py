import pytest
from datetime import datetime, UTC
from httpx import ASGITransport, AsyncClient
from unittest.mock import patch, AsyncMock

from app.main import app
from app.ops.schemas import OpsServiceStatus, SystemMetrics


def _mock_metrics() -> SystemMetrics:
    return SystemMetrics(
        cpu_percent=25.0,
        memory_percent=60.0,
        memory_used_mb=4096.0,
        memory_total_mb=8192.0,
        disk_percent=40.0,
        disk_used_gb=80.0,
        disk_total_gb=200.0,
        timestamp=datetime.now(UTC),
    )


def _mock_services() -> list[OpsServiceStatus]:
    return [
        OpsServiceStatus(name="postgres", status="ok", latency_ms=1.5, last_checked=datetime.now(UTC)),
        OpsServiceStatus(name="redis", status="ok", latency_ms=0.8, last_checked=datetime.now(UTC)),
    ]


@pytest.mark.asyncio
async def test_get_metrics_returns_200():
    with patch("app.api.ops.collect_system_metrics", return_value=_mock_metrics()):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ops/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "cpu_percent" in data
    assert "memory_percent" in data
    assert "disk_percent" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_cpu_percent_in_range():
    with patch("app.api.ops.collect_system_metrics", return_value=_mock_metrics()):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ops/metrics")
    cpu = response.json()["cpu_percent"]
    assert 0.0 <= cpu <= 100.0


@pytest.mark.asyncio
async def test_get_services_returns_list():
    with patch("app.api.ops.check_all_services", new_callable=AsyncMock, return_value=_mock_services()):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ops/services")
    assert response.status_code == 200
    services = response.json()
    assert isinstance(services, list)
    names = [s["name"] for s in services]
    assert "postgres" in names
    assert "redis" in names


@pytest.mark.asyncio
async def test_service_status_has_required_fields():
    with patch("app.api.ops.check_all_services", new_callable=AsyncMock, return_value=_mock_services()):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ops/services")
    for svc in response.json():
        assert "name" in svc
        assert "status" in svc
        assert "last_checked" in svc


@pytest.mark.asyncio
async def test_detailed_health_returns_200():
    with (
        patch("app.api.ops.collect_system_metrics", return_value=_mock_metrics()),
        patch("app.api.ops.check_all_services", new_callable=AsyncMock, return_value=_mock_services()),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ops/health/detailed")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded", "unhealthy")
    assert "services" in data
    assert "metrics" in data
    assert "active_alerts" in data
    assert "environment" in data


@pytest.mark.asyncio
async def test_get_alerts_returns_response():
    with patch("app.api.ops.collect_system_metrics", return_value=_mock_metrics()):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ops/alerts")
    assert response.status_code == 200
    data = response.json()
    assert "alerts" in data
    assert "total" in data
    assert isinstance(data["alerts"], list)


@pytest.mark.asyncio
async def test_acknowledge_nonexistent_alert_returns_404():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.delete("/api/ops/alerts/nonexistent-id")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_logs_returns_response():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/ops/logs")
    assert response.status_code == 200
    data = response.json()
    assert "entries" in data
    assert "total_buffered" in data
    assert "buffer_capacity" in data
    assert isinstance(data["entries"], list)


@pytest.mark.asyncio
async def test_get_logs_level_filter():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/ops/logs?level=info&limit=10")
    assert response.status_code == 200
    data = response.json()
    for entry in data["entries"]:
        assert entry["level"].lower() == "info"
