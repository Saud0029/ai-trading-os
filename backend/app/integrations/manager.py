from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from app.core.logging import logger
from app.integrations.schemas import AllIntegrationsStatus, IntegrationStatus

if TYPE_CHECKING:
    from app.integrations.base import BaseIntegration


class IntegrationManager:
    def __init__(self) -> None:
        self._integrations: list[BaseIntegration] = []
        self._last_tick_at: Optional[datetime] = None

    def register(self, integration: BaseIntegration) -> None:
        self._integrations.append(integration)

    async def start_all(self) -> None:
        for integration in self._integrations:
            await integration.start()
            logger.info("integration_started", integration=integration.name)

    async def stop_all(self) -> None:
        for integration in reversed(self._integrations):
            await integration.stop()
            logger.info("integration_stopped", integration=integration.name)

    def get_all_statuses(self) -> list[IntegrationStatus]:
        return [i.get_status() for i in self._integrations]

    def get_by_name(self, name: str) -> BaseIntegration | None:
        for integration in self._integrations:
            if integration.name == name:
                return integration
        return None

    def record_tick(self) -> None:
        self._last_tick_at = datetime.now(timezone.utc)

    def get_summary(self) -> AllIntegrationsStatus:
        statuses = self.get_all_statuses()
        from app.integrations.schemas import ConnectionState
        binance = next((s for s in statuses if s.name == "binance"), None)
        market_feed_active = (
            binance is not None and binance.state == ConnectionState.CONNECTED
        )
        return AllIntegrationsStatus(
            integrations=statuses,
            market_feed_active=market_feed_active,
            last_tick_at=self._last_tick_at,
            checked_at=datetime.now(timezone.utc),
        )


def _build_manager() -> IntegrationManager:
    from app.integrations.binance.integration import BinanceIntegration
    from app.integrations.telegram.integration import TelegramIntegration
    from app.integrations.tradingview.integration import TradingViewIntegration

    mgr = IntegrationManager()
    mgr.register(BinanceIntegration())
    mgr.register(TradingViewIntegration())
    mgr.register(TelegramIntegration())
    return mgr


integration_manager = _build_manager()
