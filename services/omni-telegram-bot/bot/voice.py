"""Résumé vocal à la demande, strictement en lecture seule."""
from __future__ import annotations

import asyncio
import logging
import os
import tempfile

from aiogram.types import FSInputFile, Message

from . import trading
from .config import settings

log = logging.getLogger("omni.voice")
_voice_lock = asyncio.Lock()


def build_summary(snapshot: dict | None) -> str:
    if not snapshot:
        return (
            "Le résumé vocal ne peut pas lire la base de mesure pour le moment. "
            "Aucune action de trading n'a été lancée."
        )
    total = int(snapshot.get("total") or 0)
    new_24h = int(snapshot.get("new_24h") or 0)
    final = int(snapshot.get("final") or 0)
    waiting = int(snapshot.get("waiting_entry") or 0)
    observing = int(snapshot.get("observing") or 0)
    ai_reviewed = int(snapshot.get("ai_reviewed") or 0)
    resolved = int(snapshot.get("resolved") or 0)
    pf = snapshot.get("profit_factor")
    pf_text = (
        f"Le facteur de profit historique mesuré est {float(pf):.2f}."
        if pf is not None else
        "Le facteur de profit historique n'est pas encore calculable."
    )
    return (
        "Résumé OMNI. Le système reste en mode Shadow, sans ordre automatique. "
        f"{new_24h} nouveaux scénarios ont été enregistrés sur les dernières vingt-quatre heures. "
        f"La nouvelle mesure contient {total} scénarios : {final} ont un résultat définitif, "
        f"{waiting} attendent leur prix d'entrée et {observing} sont encore observés. "
        f"L'analyse structurée par intelligence artificielle a terminé {ai_reviewed} avis. "
        f"L'ancien historique contient {resolved} signaux résolus. {pf_text} "
        "Ces chiffres servent à mesurer, pas à promettre un gain."
    )


async def send_summary(message: Message) -> None:
    snapshot = await trading.voice_snapshot()
    summary = build_summary(snapshot)
    if not settings.voice_tts_enabled:
        await message.answer(summary)
        return

    async with _voice_lock:
        fd, path = tempfile.mkstemp(prefix="omni_voice_", suffix=".mp3")
        os.close(fd)
        try:
            import edge_tts

            await message.bot.send_chat_action(message.chat.id, "record_voice")
            speech = edge_tts.Communicate(
                summary,
                voice=settings.voice_tts_voice,
                rate=settings.voice_tts_rate,
            )
            await speech.save(path)
            if not os.path.getsize(path):
                raise RuntimeError("fichier vocal vide")
            await message.answer_voice(
                FSInputFile(path, filename="resume-omni.mp3"),
                caption="Résumé vocal OMNI, lecture seule.",
            )
        except Exception as exc:
            log.warning("résumé vocal indisponible: %s", type(exc).__name__)
            await message.answer(
                "Le son est temporairement indisponible. Voici le résumé en texte :\n\n" + summary
            )
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
