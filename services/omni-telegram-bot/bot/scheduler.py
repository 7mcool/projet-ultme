"""Briefs vocaux AUTOMATIQUES (inspiration ROMÉO : matin / midi / soir, heure du Bénin).

Envoyés à TOUS les comptes autorisés (l'utilisateur et son oncle). Anti-doublon par
(jour, créneau) ; un créneau raté (bot redémarré) est rattrapé dans les dix minutes
qui suivent, jamais des heures plus tard.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import logging

from . import overrides, voice
from .config import settings

log = logging.getLogger("omni.scheduler")

_CATCHUP_MINUTES = 10          # au-delà, le créneau est considéré comme manqué (pas de spam tardif)
_POLL_SECONDS = 30


def parse_hours(raw: str) -> list[tuple[int, int]]:
    """« 07:00,13:00,20:00 » → [(7,0),(13,0),(20,0)] ; entrées invalides ignorées."""
    out: list[tuple[int, int]] = []
    for part in (raw or "").replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            h, _, m = part.partition(":")
            hh, mm = int(h), int(m or 0)
        except ValueError:
            continue
        if 0 <= hh < 24 and 0 <= mm < 60:
            out.append((hh, mm))
    return sorted(set(out))


def due_slot(now_local: dt.datetime, slots: list[tuple[int, int]]) -> tuple[int, int] | None:
    """Le créneau à servir MAINTENANT (dans sa fenêtre de rattrapage), sinon None."""
    minutes_now = now_local.hour * 60 + now_local.minute
    for h, m in slots:
        start = h * 60 + m
        if start <= minutes_now <= start + _CATCHUP_MINUTES:
            return (h, m)
    return None


async def run(bot) -> None:
    log.info(
        "planificateur de briefs démarré (heures/activation relues À CHAQUE tour — "
        "réglables depuis ⚙️ Réglages système) → %d destinataire(s)",
        len(settings.allowed_ids),
    )
    # Anti-doublon PERSISTANT (fix revue : un redémarrage du bot dans la fenêtre de
    # rattrapage renvoyait le brief) : la dernière clé servie survit dans /app/data.
    import json
    marker = "data/brief_last_sent.json"
    sent: set[tuple[str, tuple[int, int]]] = set()
    try:
        with open(marker, "r", encoding="utf-8") as f:
            d0, h0, m0 = json.load(f)
            sent.add((d0, (int(h0), int(m0))))
    except (OSError, ValueError, TypeError):
        pass
    while True:
        try:
            # Relus À CHAQUE tour (fix revue : les créneaux étaient figés au démarrage) —
            # un changement dans ⚙️ Réglages système s'applique sans redémarrage.
            if not overrides.bot_get("voice_brief_enabled", settings.voice_brief_enabled):
                await asyncio.sleep(_POLL_SECONDS)
                continue
            slots = parse_hours(overrides.bot_get("voice_brief_hours", settings.voice_brief_hours))
            now_local = dt.datetime.now(dt.timezone.utc) + dt.timedelta(
                hours=settings.voice_brief_utc_offset)
            slot = due_slot(now_local, slots)
            if slot is not None:
                key = (now_local.date().isoformat(), slot)
                if key not in sent:
                    sent.add(key)
                    try:
                        with open(marker, "w", encoding="utf-8") as f:
                            json.dump([key[0], key[1][0], key[1][1]], f)
                    except OSError:
                        pass
                    label = f"{slot[0]:02d}h{slot[1]:02d}"
                    log.info("brief automatique de %s → envoi", label)
                    for chat_id in sorted(settings.allowed_ids):
                        try:
                            await voice.deliver_brief(
                                bot, chat_id,
                                caption=f"🎙️ Brief OMNI de {label} — détails chiffrés dans /shadow.",
                            )
                        except Exception as exc:  # un destinataire en échec ne bloque pas l'autre
                            log.warning("brief auto vers %s: %s", chat_id, type(exc).__name__)
            if len(sent) > 40:  # purge : on ne garde que les clés du jour même
                today = now_local.date().isoformat()
                sent = {k for k in sent if k[0] == today}
        except Exception as exc:  # le planificateur ne meurt JAMAIS sur une erreur passagère
            log.warning("scheduler: %s", type(exc).__name__)
        await asyncio.sleep(_POLL_SECONDS)
