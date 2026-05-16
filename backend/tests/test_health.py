import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import AsyncMock, patch

from app.main import app


@pytest.mark.asyncio
async def test_health_returns_200() -> None:
    with (
        patch("app.api.health._check_postgres", new_callable=AsyncMock) as mock_pg,
        patch("app.api.health._check_redis", new_callable=AsyncMock) as mock_redis,
    ):
        from app.api.health import ServiceStatus
        mock_pg.return_value = ServiceStatus(status="ok", latency_ms=1.0)
        mock_redis.return_value = ServiceStatus(status="ok", latency_ms=0.5)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["mode"] in ("paper", "live")
    assert "postgres" in body["services"]
    assert "redis" in body["services"]


@pytest.mark.asyncio
async def test_health_degraded_when_service_down() -> None:
    with (
        patch("app.api.health._check_postgres", new_callable=AsyncMock) as mock_pg,
        patch("app.api.health._check_redis", new_callable=AsyncMock) as mock_redis,
    ):
        from app.api.health import ServiceStatus
        mock_pg.return_value = ServiceStatus(status="error", error="connection refused")
        mock_redis.return_value = ServiceStatus(status="ok", latency_ms=0.5)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
