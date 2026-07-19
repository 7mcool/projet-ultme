"""Envoi d'alertes Telegram (facultatif). Aucune cle/token n'apparait dans les logs."""
from __future__ import annotations

import logging

import httpx

from .config import settings

log = logging.getLogger("orderflow.telegram")


async def send(text: str) -> None:
    token = settings.crypto_telegram_bot_token
    chats = settings.crypto_telegram_chat_id
    if not token or not chats:
        return
    async with httpx.AsyncClient(timeout=15) as c:
        for chat in chats.replace(";", ",").split(","):
            chat = chat.strip()
            if not chat:
                continue
            try:
                await c.post(
                    f"https://api.telegram.org/bot{token}/sendMessage",
                    data={"chat_id": chat, "text": text, "parse_mode": "HTML"},
                )
            except httpx.HTTPError as e:
                log.warning("Telegram envoi echoue: %s", type(e).__name__)
