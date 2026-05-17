from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.portfolio.time_windows import TimeWindow
from app.schemas.portfolio import (
    DrawdownReport,
    DrawdownSummary,
    ExposureReport,
    PerformanceAnalytics,
    PortfolioOverview,
    TradeStatistics,
)


def _empty_drawdown_summary() -> DrawdownSummary:
    return DrawdownSummary(
        max_drawdown_pct=0.0,
        max_drawdown_usd=Decimal("0"),
        current_drawdown_pct=0.0,
        current_drawdown_usd=Decimal("0"),
        drawdown_duration_bars=0,
    )


def _empty_stats(window: str = "all") -> TradeStatistics:
    return TradeStatistics(
        total_trades=0, winning_trades=0, losing_trades=0,
        win_rate=0.0, max_consecutive_wins=0, max_consecutive_losses=0,
        window=window,
    )


def _empty_overview(window: str = "all") -> PortfolioOverview:
    return PortfolioOverview(
        equity=Decimal("10000"), account_balance=Decimal("10000"),
        unrealized_pnl=Decimal("0"), realized_pnl=Decimal("0"),
        total_pnl=Decimal("0"), open_position_count=0, total_trade_count=0,
        performance=PerformanceAnalytics(window=window),
        drawdown=_empty_drawdown_summary(),
        stats=_empty_stats(window),
        allocation=[], constraint_violations=[],
        window=window, computed_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def client():
    return TestClient(app)


@patch("app.api.portfolio.portfolio_manager")
def test_overview_200(mock_mgr, client):
    mock_mgr.get_overview = AsyncMock(return_value=_empty_overview())
    r = client.get("/api/portfolio/overview")
    assert r.status_code == 200
    data = r.json()
    assert "equity" in data
    assert "performance" in data
    assert "drawdown" in data


@patch("app.api.portfolio.portfolio_manager")
def test_analytics_200(mock_mgr, client):
    mock_mgr.get_analytics = AsyncMock(return_value=PerformanceAnalytics(window="all"))
    r = client.get("/api/portfolio/analytics")
    assert r.status_code == 200
    data = r.json()
    assert "sharpe_ratio" in data


@patch("app.api.portfolio.portfolio_manager")
def test_drawdown_200(mock_mgr, client):
    mock_mgr.get_drawdown_report = AsyncMock(
        return_value=DrawdownReport(summary=_empty_drawdown_summary(), curve=[], window="all")
    )
    r = client.get("/api/portfolio/drawdown")
    assert r.status_code == 200
    assert "summary" in r.json()


@patch("app.api.portfolio.portfolio_manager")
def test_allocation_200(mock_mgr, client):
    mock_mgr.get_allocation = AsyncMock(return_value=[])
    r = client.get("/api/portfolio/allocation")
    assert r.status_code == 200
    assert r.json() == []


@patch("app.api.portfolio.portfolio_manager")
def test_strategy_comparison_200(mock_mgr, client):
    mock_mgr.get_strategy_comparison = AsyncMock(return_value=[])
    r = client.get("/api/portfolio/strategies/comparison")
    assert r.status_code == 200
    assert r.json() == []


@patch("app.api.portfolio.portfolio_manager")
def test_stats_200(mock_mgr, client):
    mock_mgr.get_stats = AsyncMock(return_value=_empty_stats())
    r = client.get("/api/portfolio/stats")
    assert r.status_code == 200
    assert "total_trades" in r.json()


@patch("app.api.portfolio.portfolio_manager")
def test_exposure_200(mock_mgr, client):
    mock_mgr.get_exposure_report = AsyncMock(
        return_value=ExposureReport(
            by_symbol=[], by_strategy=[], by_sector=[], constraint_violations=[]
        )
    )
    r = client.get("/api/portfolio/exposure")
    assert r.status_code == 200
    assert "by_symbol" in r.json()


@patch("app.api.portfolio.portfolio_manager")
def test_window_param_passed(mock_mgr, client):
    mock_mgr.get_analytics = AsyncMock(return_value=PerformanceAnalytics(window="weekly"))
    r = client.get("/api/portfolio/analytics?window=weekly")
    assert r.status_code == 200
    mock_mgr.get_analytics.assert_called_once_with(TimeWindow.WEEKLY)
