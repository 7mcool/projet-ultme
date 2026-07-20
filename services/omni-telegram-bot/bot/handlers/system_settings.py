"""⚙️ Réglages SYSTÈME depuis Telegram (ADMIN seulement) — l'autonomie sans l'assistant.

Trois familles, trois mécanismes :
- Interrupteurs (exécution, v1, pont, arrêt d'urgence) → action SET du pont SIGNÉ (même
  sécurité que le trading manuel : signature, anti-rejeu, verrou démo, double confirmation).
- Risque & plafonds → BRAIN_OVERRIDES.json (le cerveau le relit à chaud, bornes strictes).
- Briefs vocaux / voix → overrides bot persistés, appliqués immédiatement.
Chaque changement est notifié en clair (traçabilité).
"""
from __future__ import annotations

import os
import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .. import keyboards, mt5_bridge, overrides, texts
from ..config import settings
from .common import safe_edit

router = Router()


class EmergencyStop(StatesGroup):
    confirm = State()


def _is_admin(uid: int) -> bool:
    return uid in settings.admin_ids


def _switch_state(name: str) -> str:
    """État actuel d'un interrupteur (lecture :ro du volume — fiable, temps réel)."""
    try:
        with open(os.path.join(settings.mt5_files_dir, name + ".txt"), "r",
                  encoding="utf-8", errors="ignore") as f:
            return "🟢 ACTIVÉ" if f.read().strip().split("|", 1)[0] == "1" else "🔴 coupé"
    except OSError:
        return "🔴 coupé (absent)"


def _menu() -> object:
    b = InlineKeyboardBuilder()
    b.button(text="🔌 Interrupteurs", callback_data="sys:switches")
    b.button(text="🛡️ Risque & plafonds", callback_data="sys:risk")
    b.button(text="🎙️ Briefs & voix", callback_data="sys:voice")
    b.button(text="⬅️ Retour", callback_data="menu:main")
    b.adjust(1)
    return b.as_markup()


async def _show_root(target, uid: int) -> None:
    if not _is_admin(uid):
        msg = "⚙️ Réglages système : réservé aux administrateurs."
        if isinstance(target, CallbackQuery):
            await target.answer(msg, show_alert=True)
        else:
            await target.answer(msg)
        return
    txt = (
        "⚙️ <b>Réglages système</b>\n\n"
        f"• Exécution auto (ZONE_LIVE) : {_switch_state('ZONE_LIVE')}\n"
        f"• v1 archivée (LEGACY_OFF) : {_switch_state('LEGACY_OFF')}\n"
        f"• Pont manuel (TG_CMD_ON) : {_switch_state('TG_CMD_ON')}\n"
        f"• Arrêt d'urgence (CLOSE_ALL) : {_switch_state('CLOSE_ALL')}\n\n"
        "Chaque bascule passe par le pont signé et te sera confirmée."
    )
    if isinstance(target, CallbackQuery):
        await safe_edit(target, txt, _menu())
        await target.answer()
    else:
        await target.answer(txt, reply_markup=_menu())


@router.message(Command("systeme"))
async def cmd_system(message: Message) -> None:
    await _show_root(message, message.from_user.id)


@router.callback_query(F.data == "menu:system")
async def cb_system(cq: CallbackQuery) -> None:
    await _show_root(cq, cq.from_user.id)


# --- 🔌 Interrupteurs (pont signé) ----------------------------------------------------------

_SWITCH_FR = {
    "ZONE_LIVE": ("Exécution automatique", "l'EA pose les ordres des zones armées (démo)"),
    "LEGACY_OFF": ("Archivage v1", "1 = la v1 reste en observation pure (recommandé)"),
    "TG_CMD_ON": ("Pont manuel Telegram", "⚠️ le couper coupe AUSSI ce panneau — retour serveur obligatoire"),
}


@router.callback_query(F.data == "sys:switches")
async def cb_switches(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    b = InlineKeyboardBuilder()
    for name in _SWITCH_FR:
        b.button(text=f"{_SWITCH_FR[name][0]} → basculer", callback_data=f"sys:ask:{name}")
    b.button(text="🛑 ARRÊT D'URGENCE (tout fermer)", callback_data="sys:estop")
    b.button(text="⬅️ Retour", callback_data="menu:system")
    b.adjust(1)
    lines = ["🔌 <b>Interrupteurs</b>\n"]
    for name, (label, desc) in _SWITCH_FR.items():
        lines.append(f"• {label} : {_switch_state(name)}\n   <i>{desc}</i>")
    await safe_edit(cq, "\n".join(lines), b.as_markup())
    await cq.answer()


@router.callback_query(F.data.startswith("sys:ask:"))
async def cb_switch_ask(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    name = cq.data.split(":", 2)[2]
    if name not in _SWITCH_FR:
        await cq.answer("Interrupteur inconnu.", show_alert=True)
        return
    current_on = _switch_state(name).startswith("🟢")
    new_val = "0" if current_on else "1"
    label = _SWITCH_FR[name][0]
    b = InlineKeyboardBuilder()
    b.button(text=f"✅ Oui, passer à {'ACTIVÉ' if new_val == '1' else 'COUPÉ'}",
             callback_data=f"sys:do:{name}:{new_val}:{int(time.time())}")
    b.button(text="🚫 Annuler", callback_data="sys:switches")
    b.adjust(1)
    await safe_edit(
        cq,
        f"⚠️ <b>Confirmation</b>\n\n{label} est actuellement "
        f"{'🟢 ACTIVÉ' if current_on else '🔴 coupé'}.\n"
        f"Le passer à <b>{'ACTIVÉ' if new_val == '1' else 'COUPÉ'}</b> ?\n\n"
        f"<i>{_SWITCH_FR[name][1]}</i>",
        b.as_markup(),
    )
    await cq.answer()


@router.callback_query(F.data.startswith("sys:do:"))
async def cb_switch_do(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    _, _, name, val, ts = cq.data.split(":", 4)
    if time.time() - int(ts) > 300:
        await cq.answer("Confirmation expirée (5 min). Relance.", show_alert=True)
        return
    await safe_edit(cq, "⏳ Bascule envoyée au pont signé…", None)
    await cq.answer()
    try:
        status, detail = await mt5_bridge.submit(cq.from_user.id, "SET", name, val)
    except mt5_bridge.BridgeError as exc:
        await cq.message.answer(f"🚫 {texts.esc(str(exc))}", reply_markup=_menu())
        return
    icon = "✅" if status == "OK" else "🚫"
    await cq.message.answer(
        f"{icon} <b>{texts.esc(status)}</b> — {texts.esc(detail or name)}\n"
        f"<i>Réglage modifié par toi, tracé dans le journal.</i>",
        reply_markup=_menu(),
    )


# --- 🛑 Arrêt d'urgence : confirmation renforcée (taper STOP) -------------------------------

@router.callback_query(F.data == "sys:estop")
async def cb_estop(cq: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    await state.set_state(EmergencyStop.confirm)
    await safe_edit(
        cq,
        "🛑 <b>ARRÊT D'URGENCE</b>\n\n"
        "Ferme TOUTES les positions (auto + manuelles), supprime les ordres en attente, "
        "et bloque toute nouvelle prise tant que l'interrupteur reste actif.\n\n"
        "Pour confirmer, écris exactement : <code>STOP</code>",
        None,
    )
    await cq.answer()


@router.message(EmergencyStop.confirm, F.text)
async def msg_estop(message: Message, state: FSMContext) -> None:
    await state.clear()
    if not _is_admin(message.from_user.id):
        return
    if message.text.strip().upper() != "STOP":
        await message.answer("Annulé (il fallait écrire STOP).", reply_markup=_menu())
        return
    try:
        status, detail = await mt5_bridge.submit(message.from_user.id, "SET", "CLOSE_ALL", "1")
    except mt5_bridge.BridgeError as exc:
        await message.answer(f"🚫 {texts.esc(str(exc))}", reply_markup=_menu())
        return
    icon = "🛑" if status == "OK" else "🚫"
    await message.answer(
        f"{icon} <b>{texts.esc(status)}</b> — {texts.esc(detail)}\n"
        "Pour ré-autoriser le trading : Interrupteurs → Arrêt d'urgence → repasser à 0.",
        reply_markup=_menu(),
    )


# --- 🛡️ Risque & plafonds (BRAIN_OVERRIDES, relu à chaud par le cerveau) -------------------

@router.callback_query(F.data == "sys:risk")
async def cb_risk(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    cur = overrides.brain_all()
    b = InlineKeyboardBuilder()
    for v in ("2", "4", "6", "10"):
        b.button(text=f"Positions max : {v}", callback_data=f"sysv:brain:strategy_cluster_max_positions:{v}")
    for v in ("4", "6", "10"):
        b.button(text=f"Plafond risque : {v}%", callback_data=f"sysv:brain:strategy_max_aggregate_r:{v}")
    for v in ("0.25", "0.5", "1.0"):
        b.button(text=f"Risque manuel défaut : {v}%", callback_data=f"sysv:bot:manual_risk_default:{v}")
    b.button(text="⬅️ Retour", callback_data="menu:system")
    b.adjust(2, 2, 3, 3, 1)
    await safe_edit(
        cq,
        "🛡️ <b>Risque & plafonds</b>\n\n"
        f"• Positions simultanées max (remplies) : <b>{cur.get('strategy_cluster_max_positions', 'défaut (4)')}</b>\n"
        f"• Plafond de risque total rempli : <b>{cur.get('strategy_max_aggregate_r', 'défaut (10)')}%</b>\n"
        f"• Risque par défaut des prises manuelles : <b>{overrides.bot_get('manual_risk_default', 0.5)}%</b>\n\n"
        "<i>Appliqué à chaud par le cerveau au cycle suivant (≤ 1 min). Le plafond « à réduire "
        "progressivement quand tout ira bien » — ta décision consignée.</i>",
        b.as_markup(),
    )
    await cq.answer()


# --- 🎙️ Briefs & voix ----------------------------------------------------------------------

@router.callback_query(F.data == "sys:voice")
async def cb_voice_cfg(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    hours = overrides.bot_get("voice_brief_hours", settings.voice_brief_hours)
    enabled = overrides.bot_get("voice_brief_enabled", settings.voice_brief_enabled)
    ai_on = overrides.bot_get("voice_ai_narrative", settings.voice_ai_narrative)
    voice = overrides.bot_get("voice_tts_voice", settings.voice_tts_voice)
    tr_hours = overrides.bot_get("trades_report_hours", settings.trades_report_hours)
    tr_on = overrides.bot_get("trades_report_enabled", settings.trades_report_enabled)
    b = InlineKeyboardBuilder()
    b.button(text=("🔕 Couper les briefs auto" if enabled else "🔔 Activer les briefs auto"),
             callback_data=f"sysv:bot:voice_brief_enabled:{'false' if enabled else 'true'}")
    for h in ("07:00,13:00,20:00", "07:00,20:00", "08:00,13:00,20:00"):
        b.button(text=f"Heures : {h.replace(',', ' · ')}", callback_data=f"sysv:bot:voice_brief_hours:{h}")
    b.button(text="Voix : Vivienne (recommandée)",
             callback_data="sysv:bot:voice_tts_voice:fr-FR-VivienneMultilingualNeural")
    b.button(text="Voix : Denise", callback_data="sysv:bot:voice_tts_voice:fr-FR-DeniseNeural")
    b.button(text=("Brief IA : couper" if ai_on else "Brief IA : activer"),
             callback_data=f"sysv:bot:voice_ai_narrative:{'false' if ai_on else 'true'}")
    # 📋 Rappel écrit « trades + compte » : créneau INDÉPENDANT du brief vocal.
    b.button(text=("🔕 Couper le rappel trades" if tr_on else "🔔 Activer le rappel trades"),
             callback_data=f"sysv:bot:trades_report_enabled:{'false' if tr_on else 'true'}")
    for h in ("07:00", "06:30", "07:00,20:00"):
        b.button(text=f"Rappel trades : {h.replace(',', ' · ')}",
                 callback_data=f"sysv:bot:trades_report_hours:{h}")
    b.button(text="⬅️ Retour", callback_data="menu:system")
    b.adjust(1, 1, 1, 1, 2, 1, 1, 1, 1, 1)
    await safe_edit(
        cq,
        "🎙️ <b>Briefs & voix</b>\n\n"
        f"• Briefs automatiques : {'🟢 activés' if enabled else '🔴 coupés'} · heures {texts.esc(hours)}\n"
        f"• Voix : {texts.esc(voice.split('-')[-1].replace('MultilingualNeural', '').replace('Neural', ''))}\n"
        f"• Brief rédigé par l'IA : {'🟢 oui' if ai_on else '🔴 non (texte type)'}\n"
        f"• 📋 Rappel « trades + compte » : {'🟢 activé' if tr_on else '🔴 coupé'} · "
        f"heures {texts.esc(tr_hours)} <i>(créneau séparé du vocal)</i>\n\n"
        "<i>Appliqué immédiatement, sans redémarrage.</i>",
        b.as_markup(),
    )
    await cq.answer()


# --- Application générique des valeurs sysv:{store}:{clé}:{valeur} --------------------------

def _cast(store: str, key: str, raw: str):
    if raw in ("true", "false"):
        return raw == "true"
    bounds = overrides.BOT_BOUNDS if store == "bot" else overrides.BRAIN_BOUNDS
    rule = bounds.get(key)
    if isinstance(rule, tuple):
        return int(raw) if key == "strategy_cluster_max_positions" else float(raw)
    return raw


@router.callback_query(F.data.startswith("sysv:"))
async def cb_apply(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    _, store, key, raw = cq.data.split(":", 3)
    try:
        value = _cast(store, key, raw)
        if store == "bot":
            overrides.bot_set(key, value)
        else:
            overrides.brain_set(key, value)
    except (ValueError, OSError) as exc:
        await cq.answer(f"Refusé : {exc}", show_alert=True)
        return
    await cq.answer("✅ Appliqué")
    if key.startswith("voice") or key.startswith("trades_report"):
        await cb_voice_cfg(cq)
    else:
        await cb_risk(cq)
