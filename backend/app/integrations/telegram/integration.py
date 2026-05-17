"""Telegram bot integration.

Uses the Telegram Bot HTTP API via httpx (long-polling).
Requires TELEGRAM_BOT_TOKEN in .env.  TELEGRAM_CHAT_ID enables push
notifications to a specific chat/channel.

Supported commands:
  /status  — current system status
  /help    — list commands
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Optional

import httpx

from app.core.config import settings
from app.core.logging import logger
from app.integrations.base import BaseIntegration
from app.integrations.events import IntegrationChannel

_API = "https://api.telegram.org/bot{token}/{method}"


def _url(method: str) -> str:
    return _API.format(token=settings.TELEGRAM_BOT_TOKEN, method=method)


class TelegramIntegration(BaseIntegration):
    name = "telegram"
    integration_type = "messaging"

    def __init__(self) -> None:
        super().__init__()
        self._offset: int = 0
        self._bot_username: Optional[str] = None

    def is_configured(self) -> bool:
        return bool(settings.TELEGRAM_BOT_TOKEN)

    # ── Connection ──────────────────────────────────────────────────────────

    async def on_connect(self) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(_url("getMe"))
            resp.raise_for_status()
            data = resp.json()
            if not data.get("ok"):
                raise RuntimeError(
                    f"Telegram getMe failed: {data.get('description', 'unknown')}"
                )
            self._bot_username = data["result"].get("username")
            logger.info("telegram_bot_ok", username=self._bot_username)

    # ── Poll loop ────────────────────────────────────────────────────────────

    async def run(self) -> None:
        while not self._stop_event.is_set():
            try:
                await self._poll_once()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.warning("telegram_poll_error", error=str(exc))
                await asyncio.sleep(5)

    async def _poll_once(self) -> None:
        params: dict = {
            "offset": self._offset,
            "timeout": 25,
            "allowed_updates": ["message"],
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(_url("getUpdates"), params=params)
            if resp.status_code != 200:
                return
            data = resp.json()
            if not data.get("ok"):
                return
            for update in data.get("result", []):
                self._offset = update["update_id"] + 1
                await self._handle_update(update)
                self._record_event()

    async def _handle_update(self, update: dict) -> None:
        message = update.get("message", {})
        if not message:
            return
        text = message.get("text", "").strip()
        chat_id = str(message.get("chat", {}).get("id", ""))

        await self.publish(
            IntegrationChannel.TELEGRAM_COMMAND,
            {
                "chat_id": chat_id,
                "text": text,
                "update_id": update["update_id"],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

        if text.startswith("/status"):
            await self.send_message(chat_id, "<b>AI Trading OS</b>\nStatus: online")
        elif text.startswith("/help"):
            await self.send_message(
                chat_id,
                "/status — system status\n/help — this message",
            )

    # ── Outbound notifications ───────────────────────────────────────────────

    async def send_message(self, chat_id: str, text: str) -> None:
        if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
            return
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(
                    _url("sendMessage"),
                    json={
                        "chat_id": chat_id,
                        "text": text,
                        "parse_mode": "HTML",
                    },
                )
        except Exception as exc:
            logger.warning("telegram_send_error", chat_id=chat_id, error=str(exc))

    async def notify(self, text: str) -> None:
        """Send notification to the configured default chat."""
        if settings.TELEGRAM_CHAT_ID:
            await self.send_message(settings.TELEGRAM_CHAT_ID, text)
