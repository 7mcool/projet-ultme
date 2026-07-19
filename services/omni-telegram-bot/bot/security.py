"""Controle d'acces (liste blanche + roles) et anti-spam (limitation de debit)."""
from __future__ import annotations

import time
from collections import defaultdict, deque

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message

from .config import settings

_buckets: dict[int, deque] = defaultdict(deque)


def is_admin(uid: int) -> bool:
    return uid in settings.admin_ids


def is_allowed(uid: int) -> bool:
    return uid in settings.allowed_ids


class AccessMiddleware(BaseMiddleware):
    """Bloque les IDs non autorises, applique la limite de requetes, expose le role."""

    async def __call__(self, handler, event, data):
        tg_user = data.get("event_from_user")
        uid = tg_user.id if tg_user else None

        if uid is None or not is_allowed(uid):
            await self._reply(event, "Acces refuse. Ce bot est prive. "
                                     "Transmets ton identifiant Telegram a l'administrateur pour etre autorise.")
            return None

        now = time.time()
        dq = _buckets[uid]
        while dq and now - dq[0] > 60:
            dq.popleft()
        if len(dq) >= settings.rate_limit_per_minute:
            await self._reply(event, "Trop de requetes d'un coup. Patiente une minute, puis reessaie.")
            return None
        dq.append(now)

        data["role"] = settings.role_of(uid)
        data["is_admin"] = is_admin(uid)
        return await handler(event, data)

    @staticmethod
    async def _reply(event, text: str) -> None:
        if isinstance(event, Message):
            await event.answer(text)
        elif isinstance(event, CallbackQuery):
            await event.answer(text, show_alert=True)
