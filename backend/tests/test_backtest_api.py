"""Tests for the backtest REST API — uses httpx AsyncClient, no real DB."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_create_run_returns_202_and_run_id():
    payload = {
        "symbol": "BTCUSDT",
        "timeframe": "1h",
        "start_date": "2024-01-01T00:00:00Z",
        "end_date": "2024-02-01T00:00:00Z",
        "strategy": "rsi",
    }
    with patch("app.api.backtest.start_run", new=AsyncMock(return_value=str(uuid.uuid4()))):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/api/backtest/runs", json=payload)
    assert resp.status_code == 202
    data = resp.json()
    assert "run_id" in data


@pytest.mark.asyncio
async def test_create_run_missing_symbol_returns_422():
    payload = {
        "timeframe": "1h",
        "start_date": "2024-01-01T00:00:00Z",
        "end_date": "2024-02-01T00:00:00Z",
    }
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/backtest/runs", json=payload)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_get_nonexistent_run_returns_404():
    with patch("app.api.backtest.SessionLocal") as mock_session_cls:
        mock_session = AsyncMock()
        mock_session.get = AsyncMock(return_value=None)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)
        mock_session_cls.return_value = mock_session
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get(f"/api/backtest/runs/{uuid.uuid4()}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_ohlcv_status_endpoint_exists():
    with (
        patch("app.api.backtest.fetch_bars", new=AsyncMock(return_value=[])),
        patch("app.api.backtest.detect_gaps", new=AsyncMock(return_value=[])),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get(
                "/api/backtest/ohlcv/status",
                params={
                    "symbol": "BTCUSDT",
                    "timeframe": "1h",
                    "start": "2024-01-01T00:00:00",
                    "end": "2024-02-01T00:00:00",
                },
            )
    assert resp.status_code == 200
    data = resp.json()
    assert "total_bars" in data
    assert "has_full_coverage" in data


@pytest.mark.asyncio
async def test_ohlcv_status_missing_params_returns_422():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/backtest/ohlcv/status")
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_ohlcv_status_full_coverage_when_no_gaps():
    with (
        patch("app.api.backtest.fetch_bars", new=AsyncMock(return_value=["bar"])),
        patch("app.api.backtest.detect_gaps", new=AsyncMock(return_value=[])),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get(
                "/api/backtest/ohlcv/status",
                params={
                    "symbol": "BTCUSDT",
                    "timeframe": "1h",
                    "start": "2024-01-01T00:00:00",
                    "end": "2024-02-01T00:00:00",
                },
            )
    assert resp.status_code == 200
    data = resp.json()
    assert data["has_full_coverage"] is True
    assert data["gaps"] == []
