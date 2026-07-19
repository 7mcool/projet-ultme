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
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    async with httpx.AsyncClient(timeout=15) as c:
        for chat in chats.replace(";", ",").split(","):
            chat = chat.strip()
            if not chat:
                continue
            try:
                response = await c.post(
                    url, data={"chat_id": chat, "text": text, "parse_mode": "HTML"})
                if response.status_code == 400:
                    log.warning("Telegram refuse le HTML; nouvel essai en texte brut.")
                    response = await c.post(url, data={"chat_id": chat, "text": text})
                response.raise_for_status()
            except httpx.HTTPError as e:
                log.warning("Telegram envoi echoue: %s", type(e).__name__)
