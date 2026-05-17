"""TradingView webhook integration.

This is a passive integration — it receives HTTP webhooks from TradingView
rather than opening an outbound connection.  The integration is always in
CONNECTED state once started; the API router calls process_alert() directly.
"""
from __future__ import annotations

import asyncio

from app.core.logging import logger
from app.integrations.base import BaseIntegration
from app.integrations.events import IntegrationChannel
from app.integrations.schemas import ConnectionState


class TradingViewIntegration(BaseIntegration):
    name = "tradingview"
    integration_type = "webhook"

    async def on_connect(self) -> None:
        # Webhook receiver — no outbound connection needed
        self._state = ConnectionState.CONNECTED

    async def run(self) -> None:
        # Keep running until stopped; alerts arrive via process_alert()
        while not self._stop_event.is_set():
            await asyncio.sleep(5)

    async def process_alert(self, payload: dict) -> None:
        """Called by the API layer when a valid TradingView webhook arrives."""
        await self.publish(IntegrationChannel.TRADINGVIEW_ALERT, payload)
        self._record_event()
        logger.info(
            "tradingview_alert_received",
            symbol=payload.get("symbol"),
            action=payload.get("action"),
        )
