"""⚙️ Réglages SYSTÈME depuis Telegram (ADMIN seulement) — l'autonomie sans l'assistant.

Quatre familles, trois mécanismes :
- Interrupteurs (exécution, v1, pont, arrêt d'urgence) → action SET du pont SIGNÉ (même
  sécurité que le trading manuel : signature, anti-rejeu, verrou démo, double confirmation).
- Risque & plafonds → BRAIN_OVERRIDES.json (le cerveau le relit à chaud, bornes strictes).
- 📡 Envoi des signaux (fenêtres, plafond par fenêtre, seuil de qualité, silence) → idem.
- Briefs vocaux / voix / rappel trades → overrides bot persistés, appliqués immédiatement.
Chaque changement est notifié en clair (traçabilité).

TOUT réglage chiffré ou horaire a, en plus des raccourcis, un bouton ✍️ « Saisir ma valeur »
qui ouvre une saisie texte bornée (demande utilisateur du 20/07 : « je veux SAISIR MES MODIFS…
être INDÉPENDANT »). La description, les bornes et la validation vivent dans bot/settings_ui.py
— module pur, testé sans aiogram ; ici on ne fait qu'afficher et acheminer.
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

from .. import gate_view, keyboards, mt5_bridge, overrides, settings_ui, texts
from ..config import settings
from .common import safe_edit

router = Router()


class EmergencyStop(StatesGroup):
    confirm = State()


class FreeValue(StatesGroup):
    """✍️ Saisie LIBRE d'un réglage : l'utilisateur tape sa valeur, on valide, on écrit."""
    value = State()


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
    b.button(text="📡 Envoi des signaux", callback_data="sys:signals")
    b.button(text="⚖️ Le juge de la mesure", callback_data="sys:gate")
    b.button(text="⚖️ Juger maintenant", callback_data="sys:gatenow")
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
        f"• 📡 Envoi des signaux : {texts.esc(settings_ui.format_value('strategy_signal_windows'))} "
        f"UTC · {texts.esc(settings_ui.format_value('strategy_signal_max_per_window'))} par fenêtre\n\n"
        f"• ⚖️ Juge de la mesure : {texts.esc(gate_view.summary_line())}\n\n"
        "Chaque bascule passe par le pont signé et te sera confirmée.\n"
        "<i>Dans chaque rubrique, ✍️ « Saisir ma valeur » te laisse écrire toi-même.</i>"
    )
    if isinstance(target, CallbackQuery):
        await safe_edit(target, txt, _menu())
        await target.answer()
    else:
        await target.answer(txt, reply_markup=_menu())


@router.message(Command("systeme"))
async def cmd_system(message: Message, state: FSMContext) -> None:
    await state.clear()          # sortie propre d'une saisie abandonnée (même patron que /trading)
    await _show_root(message, message.from_user.id)


@router.callback_query(F.data == "menu:system")
async def cb_system(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await _show_root(cq, cq.from_user.id)


# --- 🔌 Interrupteurs (pont signé) ----------------------------------------------------------

_SWITCH_FR = {
    "ZONE_LIVE": ("Exécution automatique", "l'EA pose les ordres des zones armées (démo)"),
    "LEGACY_OFF": ("Archivage v1", "1 = la v1 reste en observation pure (recommandé)"),
    "TG_CMD_ON": ("Pont manuel Telegram", "⚠️ le couper coupe AUSSI ce panneau — retour serveur obligatoire"),
    # Les cours : « arrêter la séance après 3 pertes consécutives ». La séance repart d'elle-même
    # le lendemain ; ce bouton permet de reprendre AVANT, en connaissance de cause.
    "SESSION_RESUME": ("Reprendre la séance", "après 3 pertes d'affilée le moteur s'arrête — 1 = reprendre maintenant"),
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


# --- Écrans de réglages : raccourcis EN BOUTONS + ✍️ SAISIE LIBRE pour chaque valeur --------
#
# Aucun réglage n'est « à prendre ou à laisser » : à côté des raccourcis, chaque réglage a son
# bouton ✍️ qui ouvre une saisie texte bornée (demande 20/07 : « je veux être INDÉPENDANT »).
# Les callbacks ne portent qu'un CODE court et un INDEX de raccourci (budget 64 octets).

def _group_kb(group: str, head: tuple = ()) -> object:
    b = InlineKeyboardBuilder()
    sizes: list[int] = []
    for text, data in head:                 # actions immédiates de la rubrique, en tête
        b.button(text=text, callback_data=data)
        sizes.append(1)
    for key in settings_ui.GROUPS[group].keys:
        spec = settings_ui.SPECS[key]
        for i in range(len(spec.presets)):
            b.button(text=settings_ui.preset_label(key, i),
                     callback_data=f"sysp:{spec.code}:{i}")
        b.button(text=f"✍️ Saisir ma valeur — {spec.short}", callback_data=f"sysi:{spec.code}")
        sizes += [1] * (len(spec.presets) + 1)
    b.button(text="⬅️ Retour", callback_data="menu:system")
    sizes.append(1)
    b.adjust(*sizes)
    return b.as_markup()


_RISK_NOTE = ("<i>Le plafond « à réduire progressivement quand tout ira bien » — ta décision "
              "consignée.</i>")

# Rubrique → callback de son écran (retour après une saisie libre).
_GROUP_CB = {"risk": "sys:risk", "signals": "sys:signals", "gate": "sys:gate",
             "voice": "sys:voice"}

# Boutons d'ACTION propres à une rubrique (au-dessus des réglages).
_GROUP_HEAD = {"gate": (("⚖️ Juger maintenant", "sys:gatenow"),)}


async def _show_group(cq: CallbackQuery, group: str, extra: str = "") -> None:
    await safe_edit(cq, settings_ui.render_group(group, extra),
                    _group_kb(group, _GROUP_HEAD.get(group, ())))


# --- 🛡️ Risque & plafonds (BRAIN_OVERRIDES, relu à chaud par le cerveau) -------------------

@router.callback_query(F.data == "sys:risk")
async def cb_risk(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    await _show_group(cq, "risk", _RISK_NOTE)
    await cq.answer()


# --- 📡 Envoi des signaux (contrat cerveau : fenêtres, plafond, qualité, silence) -----------

@router.callback_query(F.data == "sys:signals")
async def cb_signals(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    await _show_group(cq, "signals")
    await cq.answer()


# --- ⚖️ Le juge de la mesure (réglages G3 + convocation G2) --------------------------------

@router.callback_query(F.data == "sys:gate")
async def cb_gate(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    await _show_group(cq, "gate", f"• État : {texts.esc(gate_view.summary_line())}")
    await cq.answer()


@router.callback_query(F.data == "sys:gatenow")
async def cb_gate_now(cq: CallbackQuery) -> None:
    """Convocation immédiate (contrat G2) : un drapeau, aucune décision prise ici."""
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    ok, msg = gate_view.request_gate_now()          # ne lève jamais : (ok, message)
    await cq.answer("⚖️ Demande envoyée" if ok else "🚫 Demande impossible", show_alert=not ok)
    b = InlineKeyboardBuilder()
    b.button(text="⚖️ Le juge de la mesure", callback_data="sys:gate")
    b.button(text="⚙️ Réglages système", callback_data="menu:system")
    b.adjust(1)
    await cq.message.answer(msg, reply_markup=b.as_markup())


# --- 🎙️ Briefs & voix ----------------------------------------------------------------------

@router.callback_query(F.data == "sys:voice")
async def cb_voice_cfg(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    await _show_voice(cq)
    await cq.answer()


async def _show_voice(cq: CallbackQuery) -> None:
    """Rendu SEUL (sans accuser réception) : réutilisable après une saisie déjà acquittée."""
    enabled = overrides.bot_get("voice_brief_enabled", settings.voice_brief_enabled)
    ai_on = overrides.bot_get("voice_ai_narrative", settings.voice_ai_narrative)
    voice = overrides.bot_get("voice_tts_voice", settings.voice_tts_voice)
    tr_on = overrides.bot_get("trades_report_enabled", settings.trades_report_enabled)
    b = InlineKeyboardBuilder()
    b.button(text=("🔕 Couper les briefs auto" if enabled else "🔔 Activer les briefs auto"),
             callback_data=f"sysv:bot:voice_brief_enabled:{'false' if enabled else 'true'}")
    b.button(text="Voix : Vivienne (recommandée)",
             callback_data="sysv:bot:voice_tts_voice:fr-FR-VivienneMultilingualNeural")
    b.button(text="Voix : Denise", callback_data="sysv:bot:voice_tts_voice:fr-FR-DeniseNeural")
    b.button(text=("Brief IA : couper" if ai_on else "Brief IA : activer"),
             callback_data=f"sysv:bot:voice_ai_narrative:{'false' if ai_on else 'true'}")
    # 📋 Rappel écrit « trades + compte » : créneau INDÉPENDANT du brief vocal.
    b.button(text=("🔕 Couper le rappel trades" if tr_on else "🔔 Activer le rappel trades"),
             callback_data=f"sysv:bot:trades_report_enabled:{'false' if tr_on else 'true'}")
    sizes = [1, 2, 1, 1]
    # Heures (briefs + rappel) : raccourcis ET saisie libre, comme partout ailleurs.
    for key in settings_ui.GROUPS["voice"].keys:
        spec = settings_ui.SPECS[key]
        for i, val in enumerate(spec.presets):
            b.button(text=f"{spec.short} : {val.replace(',', ' · ')}",
                     callback_data=f"sysp:{spec.code}:{i}")   # heures : lisibles telles quelles
        b.button(text=f"✍️ Saisir mes heures — {spec.short}", callback_data=f"sysi:{spec.code}")
        sizes += [1] * (len(spec.presets) + 1)
    b.button(text="⬅️ Retour", callback_data="menu:system")
    sizes.append(1)
    b.adjust(*sizes)
    voice_name = voice.split("-")[-1].replace("MultilingualNeural", "").replace("Neural", "")
    extra = (
        f"• Briefs automatiques : {'🟢 activés' if enabled else '🔴 coupés'}\n"
        f"• Voix : {texts.esc(voice_name)}\n"
        f"• Brief rédigé par l'IA : {'🟢 oui' if ai_on else '🔴 non (texte type)'}\n"
        f"• 📋 Rappel « trades + compte » : {'🟢 activé' if tr_on else '🔴 coupé'} "
        f"<i>(créneau séparé du vocal)</i>"
    )
    await safe_edit(cq, settings_ui.render_group("voice", extra), b.as_markup())


# --- ✍️ SAISIE LIBRE : raccourci (sysp:) ou valeur tapée à la main (sysi: → FSM) ------------

def _abort_kb() -> object:
    b = InlineKeyboardBuilder()
    b.button(text="🚫 Annuler la saisie", callback_data="sysi:cancel")
    return b.as_markup()


async def _back_to_group(cq: CallbackQuery, group: str) -> None:
    """Retour à l'écran d'origine. On NE ré-accuse PAS réception : cq.answer() a déjà été
    appelé par l'action, et Telegram refuse la seconde réponse au même callback."""
    if group == "voice":
        await _show_voice(cq)
        return
    group = group if group in settings_ui.GROUPS else "risk"
    extra = ""
    if group == "risk":
        extra = _RISK_NOTE
    elif group == "gate":
        extra = f"• État : {texts.esc(gate_view.summary_line())}"
    await _show_group(cq, group, extra)


@router.callback_query(F.data.startswith("sysp:"))
async def cb_preset(cq: CallbackQuery) -> None:
    """Raccourci : le callback ne porte qu'un code + un index, la valeur vient des SPECS."""
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    try:
        _, code, index = cq.data.split(":", 2)
    except ValueError:
        await cq.answer("Bouton illisible.", show_alert=True)
        return
    key = settings_ui.by_code(code)
    raw = settings_ui.preset(key, index) if key else None
    if raw is None:
        await cq.answer("Ce raccourci n'existe plus.", show_alert=True)
        return
    try:
        settings_ui.set_from_text(key, raw)
    except (ValueError, OSError) as exc:
        await cq.answer(f"Refusé : {exc}", show_alert=True)
        return
    await cq.answer("✅ Appliqué")
    await _back_to_group(cq, settings_ui.group_of(key))


@router.callback_query(F.data == "sysi:cancel")
async def cb_input_cancel(cq: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    data = await state.get_data()
    await state.clear()
    await cq.answer("Saisie annulée — rien n'a été modifié.")
    key = data.get("sysi_key")
    await _back_to_group(cq, settings_ui.group_of(key) if key in settings_ui.SPECS else "risk")


@router.callback_query(F.data.startswith("sysi:"))
async def cb_input_open(cq: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    key = settings_ui.by_code(cq.data.split(":", 1)[1])
    if key is None:
        await cq.answer("Réglage inconnu.", show_alert=True)
        return
    await state.set_state(FreeValue.value)
    await state.update_data(sysi_key=key)
    await cq.message.answer(settings_ui.prompt(key), reply_markup=_abort_kb())
    await cq.answer()


@router.message(FreeValue.value, F.text & ~F.text.startswith("/"))
async def msg_free_value(message: Message, state: FSMContext) -> None:
    # Droits RE-VÉRIFIÉS à la saisie : ils ont pu tomber depuis l'ouverture de l'écran.
    if not _is_admin(message.from_user.id):
        await state.clear()
        return
    data = await state.get_data()
    key = data.get("sysi_key")
    if key not in settings_ui.SPECS:
        await state.clear()
        await message.answer("Saisie perdue (bot redémarré). Rouvre ⚙️ Réglages système.",
                             reply_markup=_menu())
        return
    spec = settings_ui.SPECS[key]
    try:
        value = settings_ui.set_from_text(key, message.text)
    except ValueError as exc:
        # Refus = on RESTE dans la saisie, rien n'est écrit, les bornes sont rappelées.
        await message.answer(
            f"🚫 {texts.esc(str(exc))}\n\n"
            f"Réessaie (exemple : <code>{texts.esc(spec.example)}</code>), "
            "ou touche « 🚫 Annuler la saisie ».",
            reply_markup=_abort_kb())
        return
    except OSError as exc:
        await state.clear()
        await message.answer(f"🚫 Écriture impossible : {texts.esc(str(exc))}",
                             reply_markup=_menu())
        return
    await state.clear()
    where = ("le cerveau l'applique au cycle suivant (≤ 1 min)" if spec.store == "brain"
             else "appliqué immédiatement")
    group = settings_ui.group_of(key)
    b = InlineKeyboardBuilder()
    b.button(text="⬅️ Revoir la rubrique", callback_data=_GROUP_CB[group])
    b.button(text="⚙️ Réglages système", callback_data="menu:system")
    b.adjust(1)
    await message.answer(
        f"✅ <b>{spec.label}</b> = "
        f"<code>{texts.esc(str(value))}{spec.unit}</code>\n"
        f"<i>Ta valeur, {where}.</i>",
        reply_markup=b.as_markup())


# --- Application générique des valeurs sysv:{store}:{clé}:{valeur} --------------------------
# (interrupteurs booléens et voix ; les réglages chiffrés/horaires passent par sysp:/sysi:)

def _cast(store: str, key: str, raw: str):
    if raw in ("true", "false"):
        return raw == "true"
    if key in settings_ui.SPECS:            # même validation que la saisie libre
        return settings_ui.parse(key, raw)
    bounds = overrides.BOT_BOUNDS if store == "bot" else overrides.BRAIN_BOUNDS
    rule = bounds.get(key)
    if isinstance(rule, tuple):
        return int(raw) if key in overrides.INT_KEYS else float(raw)
    return raw


@router.callback_query(F.data.startswith("sysv:"))
async def cb_apply(cq: CallbackQuery) -> None:
    if not _is_admin(cq.from_user.id):
        await cq.answer("Réservé admin.", show_alert=True)
        return
    try:
        _, store, key, raw = cq.data.split(":", 3)
    except ValueError:
        await cq.answer("Bouton illisible.", show_alert=True)
        return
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
    if key in settings_ui.SPECS:
        await _back_to_group(cq, settings_ui.group_of(key))
    elif key.startswith("voice") or key.startswith("trades_report"):
        await _show_voice(cq)                # pas de second cq.answer() (Telegram le refuse)
    else:
        await _show_group(cq, "risk", _RISK_NOTE)
