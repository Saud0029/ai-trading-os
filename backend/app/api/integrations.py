from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.integrations.manager import integration_manager
from app.integrations.schemas import AllIntegrationsStatus, IntegrationStatus
from app.integrations.tradingview.schemas import (
    TradingViewWebhookPayload,
    TradingViewWebhookResponse,
)
from app.core.config import settings

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("/status", response_model=AllIntegrationsStatus, summary="All integration statuses")
async def get_all_statuses() -> AllIntegrationsStatus:
    return integration_manager.get_summary()


@router.get(
    "/status/{name}",
    response_model=IntegrationStatus,
    summary="Single integration status",
)
async def get_integration_status(name: str) -> IntegrationStatus:
    integration = integration_manager.get_by_name(name)
    if integration is None:
        raise HTTPException(status_code=404, detail=f"Integration '{name}' not found")
    return integration.get_status()


@router.post(
    "/tradingview/webhook",
    response_model=TradingViewWebhookResponse,
    summary="Receive TradingView alert webhook",
)
async def tradingview_webhook(payload: TradingViewWebhookPayload) -> TradingViewWebhookResponse:
    if settings.TRADINGVIEW_WEBHOOK_SECRET and payload.secret != settings.TRADINGVIEW_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    integration = integration_manager.get_by_name("tradingview")
    if integration is not None:
        from app.integrations.tradingview.integration import TradingViewIntegration
        if isinstance(integration, TradingViewIntegration):
            await integration.process_alert(payload.model_dump(mode="json"))

    return TradingViewWebhookResponse(
        accepted=True,
        symbol=payload.symbol,
        action=payload.action,
        received_at=datetime.now(timezone.utc),
    )


@router.post(
    "/telegram/notify",
    summary="Send a Telegram notification to the configured chat",
)
async def send_telegram_notification(text: str) -> dict:
    integration = integration_manager.get_by_name("telegram")
    if integration is None:
        raise HTTPException(status_code=404, detail="Telegram integration not found")

    from app.integrations.telegram.integration import TelegramIntegration
    if not isinstance(integration, TelegramIntegration):
        raise HTTPException(status_code=500, detail="Unexpected integration type")

    if not integration.is_configured():
        raise HTTPException(status_code=503, detail="Telegram not configured")

    await integration.notify(text)
    return {"sent": True, "text": text}
