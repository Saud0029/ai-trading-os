"""Tests for AI API endpoints."""
import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import AsyncMock, patch

from app.main import app


@pytest.mark.asyncio
async def test_agents_status_returns_200() -> None:
    with patch("app.ai.manager.agent_manager") as mock_mgr:
        from app.ai.schemas.agent import AgentStatus
        from datetime import datetime, timezone

        mock_mgr.get_all_statuses.return_value = [
            AgentStatus(
                agent_name="market_scanner",
                state="running",
                last_heartbeat=datetime.now(timezone.utc),
                last_event_type="market_condition_published",
                events_processed=12,
                errors=0,
                restart_count=0,
                heartbeat_age_seconds=5.0,
            )
        ]

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ai/agents/status")

    assert response.status_code == 200
    body = response.json()
    assert "agents" in body
    assert "watchdog_healthy" in body
    assert len(body["agents"]) == 1
    assert body["agents"][0]["agent_name"] == "market_scanner"


@pytest.mark.asyncio
async def test_decisions_returns_200() -> None:
    with patch(
        "app.api.ai.decision_store.get_recent",
        new_callable=AsyncMock,
        return_value=([], 0),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ai/decisions")

    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert body["total"] == 0


@pytest.mark.asyncio
async def test_decisions_invalid_date_range_returns_422() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/ai/decisions?from_ts=2026-05-16T12:00:00Z&to_ts=2026-05-16T10:00:00Z"
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_decision_not_found_returns_404() -> None:
    with patch(
        "app.api.ai.decision_store.get_by_id",
        new_callable=AsyncMock,
        return_value=None,
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ai/decisions/nonexistent-id")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_lessons_returns_200() -> None:
    with patch(
        "app.api.ai.learning_store.get_lessons",
        new_callable=AsyncMock,
        return_value=[],
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/ai/lessons")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_cleanup_requires_confirm_true() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/ai/events/cleanup",
            json={"retention_days": 30, "confirm": False},
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_cleanup_with_confirm_true_succeeds() -> None:
    with patch(
        "app.api.ai.event_store.cleanup",
        new_callable=AsyncMock,
        return_value=42,
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/ai/events/cleanup",
                json={"retention_days": 30, "confirm": True},
            )

    assert response.status_code == 200
    body = response.json()
    assert body["deleted"] == 42
    assert body["retention_days"] == 30


@pytest.mark.asyncio
async def test_replay_invalid_range_returns_422() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/ai/events/replay?from_ts=2026-05-16T12:00:00Z&to_ts=2026-05-16T10:00:00Z"
        )
    assert response.status_code == 422
