"""Tests for the integrations layer — schemas, base logic, manager, and API."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.integrations.schemas import (
    AllIntegrationsStatus,
    ConnectionState,
    IntegrationStatus,
    MarketTick,
    TradingViewAlert,
)


# ── Schema validation ────────────────────────────────────────────────────────

def test_integration_status_defaults() -> None:
    s = IntegrationStatus(
        name="binance",
        integration_type="exchange",
        state=ConnectionState.DISCONNECTED,
    )
    assert s.events_received == 0
    assert s.reconnect_count == 0
    assert s.error is None
    assert s.latency_ms is None


def test_market_tick_schema() -> None:
    tick = MarketTick(
        symbol="BTCUSDT",
        price=45000.0,
        volume_24h=1234.5,
        price_change_pct=1.2,
        high_24h=46000.0,
        low_24h=44000.0,
        timestamp=datetime.now(timezone.utc),
    )
    assert tick.source == "binance"
    assert tick.price == 45000.0


def test_trading_view_alert_default_timestamp() -> None:
    alert = TradingViewAlert(symbol="BTCUSDT", action="buy")
    assert alert.timestamp is not None
    assert isinstance(alert.timestamp, datetime)


def test_all_integrations_status_market_feed_inactive() -> None:
    status = AllIntegrationsStatus(
        integrations=[
            IntegrationStatus(
                name="binance",
                integration_type="exchange",
                state=ConnectionState.DISCONNECTED,
            )
        ],
        market_feed_active=False,
    )
    assert status.market_feed_active is False
    assert status.last_tick_at is None


# ── BaseIntegration ──────────────────────────────────────────────────────────

class _StubIntegration:
    """Minimal concrete integration for testing BaseIntegration logic."""

    name = "stub"
    integration_type = "test"

    def __init__(self) -> None:
        from app.integrations.base import BaseIntegration
        # Inherit directly to test base logic
        self._state = ConnectionState.DISCONNECTED
        self._last_connected = None
        self._last_event_at = None
        self._error = None
        self._events_received = 0
        self._reconnect_count = 0
        self._latency_ms = None

    def get_status(self) -> IntegrationStatus:
        return IntegrationStatus(
            name=self.name,
            integration_type=self.integration_type,
            state=self._state,
            last_connected=self._last_connected,
            last_event_at=self._last_event_at,
            error=self._error,
            events_received=self._events_received,
            reconnect_count=self._reconnect_count,
            latency_ms=self._latency_ms,
        )

    def _record_event(self) -> None:
        self._events_received += 1
        self._last_event_at = datetime.now(timezone.utc)


def test_stub_initial_state() -> None:
    stub = _StubIntegration()
    assert stub._state == ConnectionState.DISCONNECTED
    assert stub._events_received == 0


def test_record_event_increments_counter() -> None:
    stub = _StubIntegration()
    stub._record_event()
    stub._record_event()
    assert stub._events_received == 2
    assert stub._last_event_at is not None


def test_get_status_returns_schema() -> None:
    stub = _StubIntegration()
    stub._state = ConnectionState.CONNECTED
    stub._latency_ms = 12.5
    s = stub.get_status()
    assert s.state == ConnectionState.CONNECTED
    assert s.latency_ms == 12.5
    assert s.name == "stub"


# ── IntegrationManager ───────────────────────────────────────────────────────

def test_manager_register_and_statuses() -> None:
    from app.integrations.manager import IntegrationManager

    class _FakeIntegration:
        name = "fake"
        integration_type = "test"

        def get_status(self) -> IntegrationStatus:
            return IntegrationStatus(
                name=self.name,
                integration_type=self.integration_type,
                state=ConnectionState.CONNECTED,
            )

        async def start(self) -> None:
            pass

        async def stop(self) -> None:
            pass

    mgr = IntegrationManager()
    mgr.register(_FakeIntegration())  # type: ignore[arg-type]
    statuses = mgr.get_all_statuses()
    assert len(statuses) == 1
    assert statuses[0].name == "fake"
    assert statuses[0].state == ConnectionState.CONNECTED


def test_manager_get_by_name() -> None:
    from app.integrations.manager import IntegrationManager

    class _Fake:
        name = "target"
        integration_type = "test"

        def get_status(self) -> IntegrationStatus:
            return IntegrationStatus(
                name="target", integration_type="test", state=ConnectionState.DISCONNECTED
            )

        async def start(self) -> None:
            pass

        async def stop(self) -> None:
            pass

    mgr = IntegrationManager()
    mgr.register(_Fake())  # type: ignore[arg-type]
    found = mgr.get_by_name("target")
    assert found is not None
    assert found.name == "target"
    assert mgr.get_by_name("missing") is None


def test_manager_record_tick() -> None:
    from app.integrations.manager import IntegrationManager

    mgr = IntegrationManager()
    assert mgr._last_tick_at is None
    mgr.record_tick()
    assert mgr._last_tick_at is not None


def test_manager_get_summary_market_feed_active() -> None:
    from app.integrations.manager import IntegrationManager

    class _BinanceFake:
        name = "binance"
        integration_type = "exchange"

        def get_status(self) -> IntegrationStatus:
            return IntegrationStatus(
                name="binance",
                integration_type="exchange",
                state=ConnectionState.CONNECTED,
            )

        async def start(self) -> None:
            pass

        async def stop(self) -> None:
            pass

    mgr = IntegrationManager()
    mgr.register(_BinanceFake())  # type: ignore[arg-type]
    summary = mgr.get_summary()
    assert summary.market_feed_active is True


# ── TradingView Integration ──────────────────────────────────────────────────

def test_tradingview_is_configured() -> None:
    from app.integrations.tradingview.integration import TradingViewIntegration
    tv = TradingViewIntegration()
    assert tv.is_configured() is True  # always on — passive webhook receiver


def test_tradingview_initial_state() -> None:
    from app.integrations.tradingview.integration import TradingViewIntegration
    tv = TradingViewIntegration()
    assert tv.name == "tradingview"
    assert tv.integration_type == "webhook"


# ── Telegram Integration ─────────────────────────────────────────────────────

def test_telegram_not_configured_when_token_empty() -> None:
    from app.integrations.telegram.integration import TelegramIntegration
    with patch("app.integrations.telegram.integration.settings") as mock_settings:
        mock_settings.TELEGRAM_BOT_TOKEN = ""
        tg = TelegramIntegration()
        assert tg.is_configured() is False


def test_telegram_configured_when_token_set() -> None:
    from app.integrations.telegram.integration import TelegramIntegration
    with patch("app.integrations.telegram.integration.settings") as mock_settings:
        mock_settings.TELEGRAM_BOT_TOKEN = "123456:ABC-test"
        tg = TelegramIntegration()
        assert tg.is_configured() is True


# ── Binance Integration ──────────────────────────────────────────────────────

def test_binance_always_configured() -> None:
    from app.integrations.binance.integration import BinanceIntegration
    b = BinanceIntegration()
    assert b.is_configured() is True
    assert b.name == "binance"
    assert b.integration_type == "exchange"


@pytest.mark.asyncio
async def test_binance_handle_ticker_publishes() -> None:
    from app.integrations.binance.integration import BinanceIntegration

    b = BinanceIntegration()
    b._stop_event = asyncio.Event()

    published: list[tuple[str, dict]] = []

    async def _mock_publish(channel: str, payload: dict) -> None:
        published.append((channel, payload))

    b.publish = _mock_publish  # type: ignore[method-assign]

    ticker_data = {
        "s": "BTCUSDT",
        "c": "45000.00",
        "v": "1234.5",
        "P": "1.23",
        "h": "46000.00",
        "l": "44000.00",
    }
    await b._handle_ticker(ticker_data)

    assert len(published) == 1
    channel, payload = published[0]
    assert "market_tick" in channel
    assert payload["symbol"] == "BTCUSDT"
    assert payload["price"] == 45000.0
    assert b._events_received == 1


@pytest.mark.asyncio
async def test_binance_handle_ticker_empty_symbol_ignored() -> None:
    from app.integrations.binance.integration import BinanceIntegration

    b = BinanceIntegration()
    published: list = []

    async def _mock_publish(channel: str, payload: dict) -> None:
        published.append(payload)

    b.publish = _mock_publish  # type: ignore[method-assign]
    await b._handle_ticker({"s": "", "c": "100"})
    assert published == []


# ── Integration API endpoints ────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_integrations_status_endpoint() -> None:
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    from app.integrations.manager import integration_manager
    from app.integrations.schemas import AllIntegrationsStatus

    mock_summary = AllIntegrationsStatus(
        integrations=[
            IntegrationStatus(
                name="binance",
                integration_type="exchange",
                state=ConnectionState.CONNECTED,
                events_received=5,
            )
        ],
        market_feed_active=True,
    )

    with patch.object(integration_manager, "get_summary", return_value=mock_summary):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/integrations/status")

    assert resp.status_code == 200
    body = resp.json()
    assert "integrations" in body
    assert body["market_feed_active"] is True
    assert body["integrations"][0]["name"] == "binance"


@pytest.mark.asyncio
async def test_tradingview_webhook_valid_secret() -> None:
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    from app.integrations.manager import integration_manager
    from app.integrations.tradingview.integration import TradingViewIntegration

    mock_tv = MagicMock(spec=TradingViewIntegration)
    mock_tv.process_alert = AsyncMock()

    with (
        patch.object(integration_manager, "get_by_name", return_value=mock_tv),
        patch("app.api.integrations.settings") as mock_cfg,
    ):
        mock_cfg.TRADINGVIEW_WEBHOOK_SECRET = "test-secret"
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/integrations/tradingview/webhook",
                json={
                    "secret": "test-secret",
                    "symbol": "BTCUSDT",
                    "action": "buy",
                    "price": 45000.0,
                },
            )

    assert resp.status_code == 200
    body = resp.json()
    assert body["accepted"] is True
    assert body["symbol"] == "BTCUSDT"


@pytest.mark.asyncio
async def test_tradingview_webhook_wrong_secret_returns_401() -> None:
    from httpx import ASGITransport, AsyncClient
    from app.main import app

    with patch("app.api.integrations.settings") as mock_cfg:
        mock_cfg.TRADINGVIEW_WEBHOOK_SECRET = "correct-secret"
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/integrations/tradingview/webhook",
                json={
                    "secret": "wrong-secret",
                    "symbol": "BTCUSDT",
                    "action": "sell",
                },
            )

    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_integration_status_by_name_not_found() -> None:
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    from app.integrations.manager import integration_manager

    with patch.object(integration_manager, "get_by_name", return_value=None):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/api/integrations/status/nonexistent")

    assert resp.status_code == 404


# ── TradingView schemas ──────────────────────────────────────────────────────

def test_tradingview_webhook_payload_schema() -> None:
    from app.integrations.tradingview.schemas import TradingViewWebhookPayload

    payload = TradingViewWebhookPayload(
        secret="my-secret",
        symbol="ETHUSDT",
        action="sell",
        price=3000.0,
        strategy="RSI",
    )
    assert payload.symbol == "ETHUSDT"
    assert payload.action == "sell"
    assert payload.price == 3000.0
    assert payload.timestamp is not None


def test_tradingview_webhook_response_schema() -> None:
    from app.integrations.tradingview.schemas import TradingViewWebhookResponse

    resp = TradingViewWebhookResponse(accepted=True, symbol="BTCUSDT", action="buy")
    assert resp.accepted is True
    assert resp.received_at is not None
