"""Binance integration — WebSocket market stream + REST health check.

Paper mode: streams real Binance market data (no auth required).
Live mode:  same stream; account operations use authenticated REST via ccxt.

The WebSocket connects to the Binance combined stream endpoint and publishes
MarketTick objects to Redis so the rest of the system can consume live prices.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone

import httpx
from websockets.asyncio.client import ClientConnection, connect as ws_connect

from app.core.config import settings
from app.core.logging import logger
from app.integrations.base import BaseIntegration
from app.integrations.events import IntegrationChannel
from app.integrations.schemas import MarketTick

# Public market data is always streamed from production Binance
_STREAM_WS_BASE = "wss://stream.binance.com:9443/stream"

# REST ping target — testnet in paper mode, production otherwise
_TESTNET_REST = "https://testnet.binance.vision"
_PROD_REST = "https://api.binance.com"

# Symbols to stream (normalised to Binance lowercase format)
_STREAM_SYMBOLS = ["btcusdt", "ethusdt", "bnbusdt", "solusdt"]


class BinanceIntegration(BaseIntegration):
    name = "binance"
    integration_type = "exchange"

    def __init__(self) -> None:
        super().__init__()
        self._ws: ClientConnection | None = None

    # ── Connection ──────────────────────────────────────────────────────────

    async def on_connect(self) -> None:
        rest_base = _TESTNET_REST if settings.BINANCE_TESTNET else _PROD_REST
        t0 = time.perf_counter()
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{rest_base}/api/v3/ping")
            resp.raise_for_status()
        self._latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        logger.info(
            "binance_rest_ok",
            testnet=settings.BINANCE_TESTNET,
            latency_ms=self._latency_ms,
        )

    async def on_disconnect(self) -> None:
        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
            self._ws = None

    # ── Stream loop ─────────────────────────────────────────────────────────

    async def run(self) -> None:
        streams = "/".join(f"{s}@miniTicker" for s in _STREAM_SYMBOLS)
        url = f"{_STREAM_WS_BASE}?streams={streams}"
        logger.info("binance_ws_connecting", symbols=_STREAM_SYMBOLS)

        async with ws_connect(
            url,
            ping_interval=20,
            ping_timeout=20,
            close_timeout=5,
        ) as ws:
            self._ws = ws
            logger.info("binance_ws_connected")
            async for raw in ws:
                if self._stop_event.is_set():
                    break
                try:
                    envelope = json.loads(raw)
                    data = envelope.get("data", envelope)
                    await self._handle_ticker(data)
                except Exception as exc:
                    logger.warning("binance_tick_parse_error", error=str(exc))

    # ── Tick handling ────────────────────────────────────────────────────────

    async def _handle_ticker(self, data: dict) -> None:
        symbol = data.get("s", "")
        if not symbol:
            return

        tick = MarketTick(
            symbol=symbol,
            price=float(data.get("c", 0)),
            volume_24h=float(data.get("v", 0)),
            price_change_pct=float(data.get("P", 0)),
            high_24h=float(data.get("h", 0)),
            low_24h=float(data.get("l", 0)),
            timestamp=datetime.now(timezone.utc),
            source="binance",
        )

        await self.publish(
            IntegrationChannel.MARKET_TICK, tick.model_dump(mode="json")
        )
        self._record_event()

        # Notify manager so it can track last-tick timestamp
        try:
            from app.integrations.manager import integration_manager
            integration_manager.record_tick()
        except Exception:
            pass
