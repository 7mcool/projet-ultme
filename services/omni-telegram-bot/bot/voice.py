"""Brief vocal OMNI : un texte raconté, informatif, SANS AUCUN CHIFFRE — et le rapport Shadow complet.

Décision utilisateur (2026-07-19) : le vocal n'est PAS un tableau de bord lu à voix haute.
C'est un brief qu'on écoute comme une chronique : ce que fait le système, où en est la
mesure, ce qui mérite l'attention. Les chiffres restent dans le rapport TEXTE (/shadow).
Voix féminine (edge-tts, configurable). Strictement en lecture seule.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import logging
import os
import re
import tempfile

from aiogram.types import FSInputFile, Message

from . import deepseek, market_context, overrides, trading
from .config import settings


def _ov(key: str, default):
    """Réglage à chaud (panneau ⚙️ Réglages système) avec repli config."""
    return overrides.bot_get(key, default)

log = logging.getLogger("omni.voice")
_voice_lock = asyncio.Lock()


# ---------------------------------------------------------------------------
# Outils "zéro chiffre"
# ---------------------------------------------------------------------------

def qualitative(n: int) -> str:
    """Convertit un compte en mot qualitatif — le vocal ne prononce jamais un nombre."""
    n = int(n or 0)
    if n <= 0:
        return "aucun"
    if n == 1:
        return "un seul"
    if n <= 3:
        return "quelques"
    if n <= 7:
        return "plusieurs"
    if n <= 19:
        return "de nombreux"
    return "un grand nombre de"


def count_phrase(n: int, singular: str, plural: str) -> str:
    """Expression qualitative grammaticalement correcte (noms masculins) : 'aucun ordre',
    'un seul trade', 'quelques verdicts'…"""
    n = int(n or 0)
    if n <= 0:
        return f"aucun {singular}"
    if n == 1:
        return f"un seul {singular}"
    if n <= 3:
        return f"quelques {plural}"
    if n <= 7:
        return f"plusieurs {plural}"
    if n <= 19:
        return f"de nombreux {plural}"
    return f"un très grand nombre de {plural}"


def has_digits(text: str) -> bool:
    return bool(re.search(r"\d", text or ""))


# ---------------------------------------------------------------------------
# Brief narratif (repli déterministe, sans IA) — AUCUN chiffre
# ---------------------------------------------------------------------------

def build_narrative(snapshot: dict | None, ctx: dict | None = None) -> str:
    """Texte parlé, informatif et fluide, garanti sans chiffres.

    Sert de repli quand l'IA est indisponible — et de filet : si l'IA laisse passer
    un chiffre, c'est CE texte qui part. `ctx` = contexte marché (agenda éco + compte),
    chargé du pont MT5 si non fourni.
    """
    if not snapshot:
        return (
            "Bonjour, ici OMNI. Je ne peux pas consulter la base de mesure pour l'instant, "
            "donc je préfère ne rien affirmer plutôt que d'inventer. Le système reste sous "
            "surveillance et aucune action n'a été lancée sans garde-fou. Je te redonnerai "
            "des nouvelles dès que la lecture sera rétablie."
        )

    waiting = count_phrase(snapshot.get("waiting_entry"), "ordre posé", "ordres posés")
    observing = count_phrase(snapshot.get("observing"), "trade déjà rempli", "trades déjà remplis")
    finals = int(snapshot.get("final") or 0)
    cancelled = int(snapshot.get("cancelled") or 0)
    weekend = dt.datetime.now(dt.timezone.utc).weekday() >= 5

    parts: list[str] = [
        "Bonjour, ici OMNI, ton copilote de trading. Voici le brief du moment.",
        "Le système tourne en démo, armé, avec ses garde-fous actifs : il applique la méthode "
        "des cours, celle des zones — on cartographie à l'avance les endroits intéressants, "
        "on attend que le prix vienne nous chercher, et on laisse chaque trade aller à son "
        "objectif fixe sans y toucher.",
    ]
    if weekend:
        parts.append(
            "Nous sommes le week-end : seules les cryptomonnaies vivent en ce moment. "
            "Les devises, les métaux et les indices dorment jusqu'à la réouverture de "
            "dimanche soir, et le système se réveillera avec eux, tout seul."
        )
    parts.append(
        f"Côté zones, {waiting} attendent patiemment leur prix, "
        f"et la mesure suit {observing} jusqu'à leur dénouement."
    )
    if finals > 0:
        parts.append(
            f"La mesure a déjà rendu {count_phrase(finals, 'verdict définitif', 'verdicts définitifs')} — "
            "chaque résultat, bon ou mauvais, nourrit honnêtement les statistiques ; les détails "
            "chiffrés t'attendent dans le rapport écrit."
        )
    else:
        parts.append(
            "Aucun verdict définitif n'est encore tombé sur cette série : la mesure prend le "
            "temps qu'il faut, c'est normal et c'est voulu."
        )
    if cancelled > 0:
        parts.append(
            f"À noter aussi : {count_phrase(cancelled, 'scénario', 'scénarios')} "
            "n'ont jamais été remplis — le prix n'est pas venu les chercher, et ils ont été "
            "proprement annulés plutôt que forcés."
        )
    if ctx is None:
        ctx = market_context.load_context(settings.mt5_files_dir)
    account_line = market_context.account_story_fr(ctx.get("acct") or {})
    if account_line:
        parts.append(f"Côté compte : {account_line}.")
    news_lines = market_context.summarize_events_fr(ctx.get("events") or [])
    if news_lines:
        parts.append(
            "Sur l'agenda économique à venir : " + " ; ".join(news_lines) + ". "
            "Le kill-switch news surveille ces fenêtres pour réduire la voilure au bon moment."
        )
    parts.append(
        "Rappel d'ancrage, comme toujours : rien ici n'est une promesse de gain. On mesure, "
        "on apprend, et c'est la mesure qui décide de la suite. Bonne journée, et à ta "
        "disposition si tu veux creuser un point avec moi."
    )
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Brief narratif par l'IA (texte plus riche), avec garde anti-chiffres
# ---------------------------------------------------------------------------

async def ai_narrative(snapshot: dict | None, ctx: dict | None = None) -> str | None:
    """Demande à DeepSeek un brief parlé riche SANS chiffres (système + compte + agenda éco +
    actualité + pédagogie). None si indisponible ou non conforme — le template prend le relais."""
    if not _ov("voice_ai_narrative", settings.voice_ai_narrative) or not settings.deepseek_api_key or not snapshot:
        return None
    if ctx is None:
        ctx = market_context.load_context(settings.mt5_files_dir)
    headlines = await trading.recent_headlines(6)

    facts = (
        f"nouveaux scénarios 24h={snapshot.get('new_24h', 0)}, "
        f"ordres en attente de prix={snapshot.get('waiting_entry', 0)}, "
        f"trades remplis en observation={snapshot.get('observing', 0)}, "
        f"résultats définitifs={snapshot.get('final', 0)} "
        f"(objectifs atteints={snapshot.get('tp_hit', 0)}, stops={snapshot.get('sl_hit', 0)}, "
        f"expirés={snapshot.get('expired', 0)}), jamais remplis={snapshot.get('cancelled', 0)}, "
        f"ambigus exclus={snapshot.get('ambiguous', 0)}, "
        f"week-end={'oui' if dt.datetime.now(dt.timezone.utc).weekday() >= 5 else 'non'}"
    )
    acct_line = market_context.account_story_fr(ctx.get("acct") or {})
    events = ctx.get("events") or []
    agenda = " ; ".join(
        f"{e['day_fr']} {e['impact']} {e['currency_fr']}" for e in events[:8]
    ) or "aucun événement économique majeur dans les deux prochains jours"
    titles = " | ".join(
        f"[{h.get('category') or 'news'}] {h.get('headline')}" for h in headlines
    ) or "aucun titre récent capturé"

    prompt = (
        "Écris le brief VOCAL du jour d'OMNI, le copilote de trading de l'utilisateur. "
        "C'est un texte destiné à être ÉCOUTÉ : fluide, chaleureux, vivant, à la première "
        "personne (OMNI parle), entre deux cents et trois cents mots, en français.\n"
        "RÈGLE ABSOLUE : AUCUN chiffre, AUCUN nombre en caractères numériques, AUCUN pourcentage, "
        "AUCUN montant, AUCUNE date chiffrée (les jours en toutes lettres comme « mardi » sont "
        "permis). Convertis toute quantité en mots qualitatifs (aucun, un seul, quelques, "
        "plusieurs, de nombreux). Pas de liste, pas de titre : un texte parlé d'un seul tenant.\n"
        "OBJECTIF : que l'utilisateur APPRENNE des choses importantes qu'il ne savait pas — pas "
        "un inventaire. Pour chaque information, dis POURQUOI c'est important et CE QUE ÇA CHANGE "
        "pour lui. Structure conseillée du récit : l'état du système et du compte ; ce que font "
        "les ordres et trades en ce moment ; l'agenda économique à venir (quelles devises, quels "
        "jours, et en quoi le kill-switch news protège) ; UN fait d'actualité marquant des titres "
        "fournis, traduit en français et relié au trading ; UNE leçon pédagogique de la méthode "
        "des zones (varie chaque jour) ; conclusion d'ancrage honnête : on ne promet rien, la "
        "mesure décide.\n"
        f"Données système à raconter SANS les chiffrer : {facts}\n"
        f"Compte (déjà qualitatif, réutilisable tel quel) : {acct_line or 'non disponible'}\n"
        f"Agenda économique (jour impact devise) : {agenda}\n"
        f"Titres d'actualité récents (souvent en anglais, à traduire) : {titles}"
    )
    try:
        text = await deepseek.ask(
            [
                {"role": "system", "content": deepseek.OMNI_IDENTITY},
                {"role": "user", "content": prompt},
            ],
            timeout=60,
            max_tokens=900,
            temperature=0.7,
        )
    except Exception as exc:  # IA indisponible : le repli template prend le relais
        log.info("brief IA indisponible (%s), repli template", type(exc).__name__)
        return None
    text = (text or "").strip()
    # Garde stricte : un seul chiffre qui fuite et on jette le texte IA (le repli est garanti propre).
    if not text or has_digits(text) or len(text) < 200:
        log.info("brief IA non conforme (chiffres ou trop court), repli template")
        return None
    return text


# ---------------------------------------------------------------------------
# Rapport Shadow COMPLET (texte, avec chiffres) — pour /shadow et le menu
# ---------------------------------------------------------------------------

def build_shadow_report(snapshot: dict | None) -> str:
    """Rapport /shadow en FRANÇAIS HUMAIN (demande utilisateur : « je comprends rien ») :
    chaque notion est expliquée dans la ligne même, pas de jargon nu."""
    if not snapshot:
        return (
            "La base de mesure n'est pas joignable pour le moment. "
            "Aucune action de trading n'a été lancée."
        )
    s = snapshot
    finals = int(s.get("final") or 0)
    tp, sl_, exp = int(s.get("tp_hit") or 0), int(s.get("sl_hit") or 0), int(s.get("expired") or 0)
    sum_r = s.get("sum_r", 0)
    lines = [
        "🌑 LE CARNET DE MESURE — en clair",
        "",
        "Une « idée de trade » = le système a repéré une zone intéressante et note ce que",
        "donnerait le trade, pour apprendre. Voici où en sont ces idées :",
        "",
        f"🆕 Nouvelles idées depuis hier : {s.get('new_24h', 0)}   (total suivi : {s.get('total', 0)})",
        "",
        f"⏳ {s.get('waiting_entry', 0)} attendent le prix — l'ordre est posé DANS la zone ;",
        "    tant que le prix ne vient pas nous chercher, il ne se passe rien (c'est la méthode).",
        "",
        f"👁️ {s.get('observing', 0)} sont en cours — le prix est venu, le trade est ouvert,",
        "    on attend la fin : gagné (objectif touché), perdu (stop touché) ou expiré.",
        "",
    ]
    if finals:
        verdict = "positif" if float(sum_r or 0) > 0 else ("négatif" if float(sum_r or 0) < 0 else "neutre")
        lines += [
            f"✅ {finals} idées sont TERMINÉES : {tp} gagnée(s) · {sl_} perdue(s) · {exp} expirée(s)",
            f"    Bilan de ces idées : {sum_r} R ({verdict}).",
            "    → 1 R = ta mise de risque. Gagner 1 R = gagner ce que tu risquais.",
        ]
    else:
        lines += [
            "✅ Aucune idée terminée pour l'instant sur cette série — la mesure prend son temps,",
            "    c'est normal et c'est voulu.",
        ]
    # AÉRATION 20/07 : une ligne vide entre chaque bloc — le rapport se parcourt des yeux.
    lines += [
        "",
        f"🚫 {s.get('cancelled', 0)} annulée(s) : le prix n'est jamais venu dans la zone.",
        "    On ne court pas après le prix — l'idée est simplement jetée, sans perte.",
        "",
        f"⚠️ {s.get('ambiguous', 0)} écartée(s) : impossible à mesurer proprement",
        "    (le gain ET la perte étaient possibles dans la même bougie) — on préfère",
        "    l'écarter que tricher sur le résultat.",
        "",
        f"🤖 Avis de dosage rendus par l'IA : {s.get('ai_reviewed', 0)}",
        "    (l'IA propose seulement de RÉDUIRE la taille, jamais de choisir un trade).",
    ]
    if s.get("last_resolved"):
        lines += ["",
                  f"🕐 Dernier pointage de la mesure : {s.get('last_resolved'):%d/%m %H:%M} UTC."]
    pf = s.get("profit_factor")
    resolved = s.get("resolved") or 0
    if pf is not None:
        lines += [
            "",
            f"📜 L'ancien système, mesuré sur {resolved} trades : facteur de profit {float(pf):.2f}.",
            "    → au-dessus de 1.00 = gagnant, en dessous = perdant. C'est POUR ÇA qu'on a",
            "    reconstruit sur la méthode des zones : l'ancien flux perdait, la mesure l'a dit.",
        ]
    lines += [
        "",
        "💡 Pourquoi tout mesurer ? Pour ne garder que ce qui marche VRAIMENT, preuve à",
        "l'appui — jamais sur une impression. Ces chiffres mesurent, ils ne promettent rien.",
        "👉 Tape sur « 🧠 Explique-moi » si tu veux que je te commente ce rapport.",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Envoi du brief vocal
# ---------------------------------------------------------------------------

async def make_narrative() -> str:
    """Assemble le brief du moment (IA si possible, sinon template garanti sans chiffres)."""
    snapshot = await trading.shadow_snapshot()
    ctx = market_context.load_context(settings.mt5_files_dir)
    return await ai_narrative(snapshot, ctx) or build_narrative(snapshot, ctx)


async def deliver_brief(bot, chat_id: int, caption: str = "🎙️ Brief OMNI — les chiffres détaillés sont dans /shadow.") -> None:
    """Génère et envoie le brief vocal à un chat donné (à la demande OU planifié).

    Repli honnête : si la synthèse vocale échoue, le texte du brief part quand même."""
    narrative = await make_narrative()
    if not _ov("voice_tts_enabled", settings.voice_tts_enabled):
        await bot.send_message(chat_id, narrative)
        return

    async with _voice_lock:
        fd, path = tempfile.mkstemp(prefix="omni_voice_", suffix=".mp3")
        os.close(fd)
        try:
            import edge_tts

            await bot.send_chat_action(chat_id, "record_voice")
            speech = edge_tts.Communicate(
                narrative,
                voice=_ov("voice_tts_voice", settings.voice_tts_voice),
                rate=settings.voice_tts_rate,
            )
            await speech.save(path)
            if not os.path.getsize(path):
                raise RuntimeError("fichier vocal vide")
            await bot.send_voice(
                chat_id,
                FSInputFile(path, filename="brief-omni.mp3"),
                caption=caption,
            )
        except Exception as exc:
            log.warning("brief vocal indisponible: %s", type(exc).__name__)
            await bot.send_message(
                chat_id,
                "Le son est temporairement indisponible. Voici le brief en texte :\n\n" + narrative,
            )
        finally:
            try:
                os.remove(path)
            except OSError:
                pass


async def send_summary(message: Message) -> None:
    await deliver_brief(message.bot, message.chat.id)
