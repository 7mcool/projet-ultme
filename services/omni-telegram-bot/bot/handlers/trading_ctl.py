"""🎮 Trading MANUEL depuis Telegram (toi + ton oncle) — démo, avec double confirmation.

Le moteur automatique n'est pas concerné : il continue d'exécuter seul. Ici, ce sont les
actions HUMAINES sur les trades « à étudier » : ouvrir (SL obligatoire), fermer, modifier
SL/TP, annuler un ordre. Chaque action passe par un écran de confirmation puis par le pont
signé vers l'EA, qui re-vérifie tout (démo, risque, symbole) avant d'agir.
"""
from __future__ import annotations

import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .. import keyboards, mt5_bridge, texts
from ..config import settings
from .common import safe_edit

router = Router()

_CONFIRM_TTL_S = 300   # un bouton de confirmation périme en 5 min (anti vieux-clic dangereux)


def _stale(ts_raw: str) -> bool:
    try:
        return time.time() - int(ts_raw) > _CONFIRM_TTL_S
    except (TypeError, ValueError):
        return True


class ManualTrade(StatesGroup):
    risk = State()
    sl = State()


class ModifyTrade(StatesGroup):
    sl = State()
    tp = State()


def is_trader(uid: int) -> bool:
    return uid in settings.trader_ids


def _deny(uid: int) -> str | None:
    if not is_trader(uid):
        return ("Cette action est réservée aux comptes autorisés à trader. "
                "Demande à l'administrateur de t'ajouter dans TELEGRAM_TRADER_IDS.")
    if not mt5_bridge.enabled():
        return ("Le pont de commande est désactivé (interrupteur TG_CMD_ON ou secret manquant). "
                "Aucune action manuelle n'est possible pour l'instant.")
    return None


def _menu() -> object:
    b = InlineKeyboardBuilder()
    b.button(text="🔄 Actualiser", callback_data="tg:refresh")
    b.button(text="➕ Prendre une position", callback_data="tg:open")
    b.button(text="⬅️ Retour", callback_data="menu:main")
    b.adjust(2, 1)
    return b.as_markup()


def _fmt_positions(data: dict) -> str:
    lines = ["🎮 <b>Trading manuel (démo)</b>\n"]
    if not mt5_bridge.positions_fresh(data):
        lines.append("⚠️ Photo des positions PAS FRAÎCHE (EA muet depuis plus de deux minutes) — "
                     "les boutons restent utilisables mais vérifie l'état réel.")
    if data["positions"]:
        lines.append("<b>Positions ouvertes :</b>")
        tags = {"AUTO": "🤖 auto", "MANUEL": "✋ manuel", "LEGACY": "🕰 ancien"}
        for p in data["positions"]:
            snd = "🟢 ACHAT" if p["dir"] == "BUY" else "🔴 VENTE"
            org = tags.get(p.get("origin", "?"), "")
            lines.append(
                f"• #{p['ticket']} {texts.esc(p['symbol'])} {snd} {p['lot']} lot · "
                f"entrée {p['entry']} · SL {p['sl']} · TP {p['tp']} · P&L {p['profit']}$"
                + (f" · {org}" if org else "")
            )
        if any(p.get("origin") == "AUTO" for p in data["positions"]):
            lines.append("<i>🤖 auto = position du moteur automatique : la fermer à la main "
                         "impacte sa mesure (l'EA te le confirmera).</i>")
    else:
        lines.append("Aucune position ouverte.")
    if data["pendings"]:
        lines.append("\n<b>Ordres en attente :</b>")
        for o in data["pendings"]:
            lines.append(
                f"• #{o['ticket']} {texts.esc(o['symbol'])} {texts.esc(o['type'])} {o['lot']} lot "
                f"@ {o['price']} · SL {o['sl']} · TP {o['tp']}"
            )
    else:
        lines.append("\nAucun ordre en attente.")
    lines.append("\nTouche une action ci-dessous. Chaque action demandera une CONFIRMATION.")
    return "\n".join(lines)


def _actions_kb(data: dict) -> object:
    b = InlineKeyboardBuilder()
    for p in data["positions"][:8]:
        b.button(text=f"❌ Fermer #{p['ticket']} {p['symbol']}",
                 callback_data=f"tg:ask:CLOSE:{p['symbol']}:{p['ticket']}")
        b.button(text=f"✏️ SL/TP #{p['ticket']} {p['symbol']}",
                 callback_data=f"tg:mod:{p['symbol']}:{p['ticket']}")
    for o in data["pendings"][:8]:
        b.button(text=f"🗑 Annuler #{o['ticket']} {o['symbol']}",
                 callback_data=f"tg:ask:CANCEL:{o['symbol']}:{o['ticket']}")
    b.button(text="🔄 Actualiser", callback_data="tg:refresh")
    b.button(text="➕ Prendre une position", callback_data="tg:open")
    b.button(text="⬅️ Retour", callback_data="menu:main")
    b.adjust(1)
    return b.as_markup()


async def _show(cq_or_msg, uid: int) -> None:
    denial = _deny(uid)
    if denial:
        if isinstance(cq_or_msg, CallbackQuery):
            await safe_edit(cq_or_msg, texts.esc(denial), keyboards.back_menu())
            await cq_or_msg.answer()
        else:
            await cq_or_msg.answer(texts.esc(denial), reply_markup=keyboards.back_menu())
        return
    data = mt5_bridge.read_positions()
    text = _fmt_positions(data)
    kb = _actions_kb(data)
    if isinstance(cq_or_msg, CallbackQuery):
        await safe_edit(cq_or_msg, text, kb)
        await cq_or_msg.answer()
    else:
        await cq_or_msg.answer(text, reply_markup=kb)


@router.message(Command("trading"))
async def cmd_trading(message: Message, state: FSMContext) -> None:
    await state.clear()                    # sortie propre d'une saisie abandonnée (fix revue)
    await _show(message, message.from_user.id)


@router.callback_query(F.data == "menu:trading")
async def cb_trading(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await _show(cq, cq.from_user.id)


@router.callback_query(F.data == "tg:refresh")
async def cb_refresh(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await _show(cq, cq.from_user.id)


# --- Confirmation en deux temps pour CLOSE / CANCEL --------------------------------------

@router.callback_query(F.data.startswith("tg:ask:"))
async def cb_ask(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    _, _, action, symbol, ticket = cq.data.split(":", 4)
    label = "FERMER la position" if action == "CLOSE" else "ANNULER l'ordre"
    b = InlineKeyboardBuilder()
    b.button(text=f"✅ Oui, {label.split()[0].lower()}",
             callback_data=f"tg:do:{action}:{symbol}:{ticket}:{int(time.time())}")
    b.button(text="🚫 Non, retour", callback_data="tg:refresh")
    b.adjust(1)
    await safe_edit(
        cq,
        f"⚠️ <b>Confirmation</b>\n\nTu vas {label} <b>#{texts.esc(ticket)}</b> "
        f"sur <b>{texts.esc(symbol)}</b> (compte démo).\n\nConfirmer ?",
        b.as_markup(),
    )
    await cq.answer()


@router.callback_query(F.data.startswith("tg:do:"))
async def cb_do(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    _, _, action, symbol, ticket, ts = cq.data.split(":", 5)
    if _stale(ts):
        await cq.answer("Cette confirmation a expiré (plus de 5 min). Relance l'action.", show_alert=True)
        await _show(cq, cq.from_user.id)
        return
    await safe_edit(cq, "⏳ Commande envoyée à l'EA, j'attends sa réponse…", None)
    await cq.answer()
    try:
        status, detail = await mt5_bridge.submit(cq.from_user.id, action, symbol, ticket)
    except mt5_bridge.BridgeError as exc:
        await cq.message.answer(f"🚫 {texts.esc(str(exc))}", reply_markup=_menu())
        return
    icon = "✅" if status == "OK" else "🚫"
    await cq.message.answer(
        f"{icon} <b>{texts.esc(status)}</b> — {texts.esc(detail or action)}",
        reply_markup=_menu(),
    )


# --- ✋ Prendre CE plan : bouton posé SOUS chaque message de signal --------------------------
# callback "tgs:SYM:direction:entry:sl" (émis par le cerveau, même bot). Pas de péremption UI :
# le plan est le plan — l'EA refusera si le prix a déjà dépassé l'entrée (limite impossible).

@router.callback_query(F.data.startswith("tgs:"))
async def cb_take_signal(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    try:
        _, symbol, direction, entry, sl = cq.data.split(":", 4)
        side = "BUY" if direction == "long" else "SELL"
        float(entry), float(sl)
    except ValueError:
        await cq.answer("Plan illisible.", show_alert=True)
        return
    from .. import overrides
    default_r = float(overrides.bot_get("manual_risk_default", 0.5))
    b = InlineKeyboardBuilder()
    for r in ("0.25", "0.5", "1.0"):
        star = " ⭐" if float(r) == default_r else ""
        b.button(text=f"✅ Prendre à {r}% de risque{star}",
                 callback_data=f"tgl:{symbol}:{side}:{r}:{entry}:{sl}")
    b.button(text="🚫 Laisser passer", callback_data="tg:refresh")
    b.adjust(1)
    await cq.message.answer(
        "✋ <b>Prendre CE plan (démo)</b>\n\n"
        f"• {texts.esc(symbol)} <b>{side}</b>\n"
        f"• Entrée du plan : <b>{texts.esc(entry)}</b>\n"
        f"• Stop (SL) : <b>{texts.esc(sl)}</b>\n"
        f"• TP : 1R automatique (règle mesurée)\n\n"
        "L'EA choisira le TYPE d'ordre selon où est le prix : <b>LIMITE</b> si le prix doit "
        "revenir à l'entrée (repli), <b>STOP</b> s'il ne l'a pas encore atteinte (cassure) — "
        "le verdict te dira lequel a été posé.\n"
        "Choisis ton risque — l'EA re-validera tout (démo, garde-fous compte) :",
        reply_markup=b.as_markup(),
    )
    await cq.answer()


@router.callback_query(F.data.startswith("tgl:"))
async def cb_take_signal_go(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    _, symbol, side, risk, entry, sl = cq.data.split(":", 5)
    await safe_edit(cq, "⏳ Ordre limite envoyé à l'EA, j'attends sa réponse…", None)
    await cq.answer()
    try:
        status, detail = await mt5_bridge.submit(
            cq.from_user.id, "LIMIT", symbol, side, risk, f"{sl}:{entry}")
    except mt5_bridge.BridgeError as exc:
        await cq.message.answer(f"🚫 {texts.esc(str(exc))}", reply_markup=_menu())
        return
    icon = "✅" if status == "OK" else "🚫"
    await cq.message.answer(
        f"{icon} <b>{texts.esc(status)}</b> — {texts.esc(detail or 'ordre traité')}",
        reply_markup=_menu(),
    )


# --- ✏️ Modifier SL/TP d'une position (0 = garder la valeur actuelle) -----------------------

@router.callback_query(F.data.startswith("tg:mod:"))
async def cb_mod(cq: CallbackQuery, state: FSMContext) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    _, _, symbol, ticket = cq.data.split(":", 3)
    await state.set_state(ModifyTrade.sl)
    await state.update_data(symbol=symbol, ticket=ticket)
    await safe_edit(
        cq,
        f"✏️ <b>Modifier #{texts.esc(ticket)} {texts.esc(symbol)}</b>\n\n"
        "Écris le NOUVEAU prix du STOP (SL), ou <code>0</code> pour le garder tel quel :",
        _abort_kb(),
    )
    await cq.answer()


@router.message(ModifyTrade.sl, F.text & ~F.text.startswith("/"))
async def msg_mod_sl(message: Message, state: FSMContext) -> None:
    if _deny(message.from_user.id):
        await state.clear()
        return
    try:
        slp = float(message.text.strip().replace(",", "."))
        assert slp >= 0
    except (ValueError, AssertionError):
        await message.answer("Valeur invalide. Un prix, ou 0 pour garder le SL actuel.")
        return
    await state.update_data(sl=str(slp))
    await state.set_state(ModifyTrade.tp)
    await message.answer(
        "Écris le NOUVEAU prix de l'OBJECTIF (TP), ou <code>0</code> pour le garder :",
        reply_markup=_abort_kb(),
    )


@router.message(ModifyTrade.tp, F.text & ~F.text.startswith("/"))
async def msg_mod_tp(message: Message, state: FSMContext) -> None:
    if _deny(message.from_user.id):
        await state.clear()
        return
    try:
        tpp = float(message.text.strip().replace(",", "."))
        assert tpp >= 0
    except (ValueError, AssertionError):
        await message.answer("Valeur invalide. Un prix, ou 0 pour garder le TP actuel.")
        return
    data = await state.get_data()
    await state.clear()
    symbol, ticket, slp = data["symbol"], data["ticket"], data["sl"]
    b = InlineKeyboardBuilder()
    b.button(text="✅ CONFIRMER la modification",
             callback_data=f"tg:domod:{symbol}:{ticket}:{slp}:{tpp}:{int(time.time())}")
    b.button(text="🚫 Annuler", callback_data="tg:refresh")
    b.adjust(1)
    await message.answer(
        "⚠️ <b>Confirmation</b>\n\n"
        f"Modifier <b>#{texts.esc(ticket)} {texts.esc(symbol)}</b> :\n"
        f"• SL : {'garder actuel' if float(slp) == 0 else slp}\n"
        f"• TP : {'garder actuel' if tpp == 0 else tpp}\n\nConfirmer ?",
        reply_markup=b.as_markup(),
    )


@router.callback_query(F.data.startswith("tg:domod:"))
async def cb_domod(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    _, _, symbol, ticket, slp, tpp, ts = cq.data.split(":", 6)
    if _stale(ts):
        await cq.answer("Cette confirmation a expiré (plus de 5 min). Relance l'action.", show_alert=True)
        await _show(cq, cq.from_user.id)
        return
    await safe_edit(cq, "⏳ Modification envoyée à l'EA…", None)
    await cq.answer()
    try:
        status, detail = await mt5_bridge.submit(cq.from_user.id, "MODIFY", symbol, ticket, slp, tpp)
    except mt5_bridge.BridgeError as exc:
        await cq.message.answer(f"🚫 {texts.esc(str(exc))}", reply_markup=_menu())
        return
    icon = "✅" if status == "OK" else "🚫"
    await cq.message.answer(
        f"{icon} <b>{texts.esc(status)}</b> — {texts.esc(detail or 'modification traitée')}",
        reply_markup=_menu(),
    )


# --- Prise de position manuelle (symbol → sens → risque → SL → confirmation) -------------

_OPEN_SYMBOLS = ["EURUSDm", "GBPUSDm", "USDJPYm", "XAUUSDm", "BTCUSDm", "ETHUSDm",
                 "USTECm", "US500m", "AUDUSDm", "NZDUSDm", "USDCADm", "USDCHFm"]


@router.callback_query(F.data == "tg:open")
async def cb_open(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    b = InlineKeyboardBuilder()
    for s in _OPEN_SYMBOLS:
        b.button(text=s.rstrip("m"), callback_data=f"tg:sym:{s}")
    b.button(text="⬅️ Retour", callback_data="tg:refresh")
    b.adjust(3)
    await safe_edit(cq, "➕ <b>Prendre une position (démo)</b>\n\nChoisis l'instrument :", b.as_markup())
    await cq.answer()


@router.callback_query(F.data == "tg:abort")
async def cb_abort(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cq.answer("Saisie annulée")
    await _show(cq, cq.from_user.id)


@router.callback_query(F.data.startswith("tg:sym:"))
async def cb_sym(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    symbol = cq.data.split(":", 2)[2]
    b = InlineKeyboardBuilder()
    b.button(text="🟢 ACHAT (BUY)", callback_data=f"tg:dir:{symbol}:BUY")
    b.button(text="🔴 VENTE (SELL)", callback_data=f"tg:dir:{symbol}:SELL")
    b.button(text="⬅️ Retour", callback_data="tg:open")
    b.adjust(2, 1)
    await safe_edit(cq, f"Instrument : <b>{texts.esc(symbol)}</b>\nSens ?", b.as_markup())
    await cq.answer()


def _abort_kb() -> object:
    b = InlineKeyboardBuilder()
    b.button(text="🚫 Annuler la saisie", callback_data="tg:abort")
    return b.as_markup()


@router.callback_query(F.data.startswith("tg:dir:"))
async def cb_dir(cq: CallbackQuery, state: FSMContext) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    _, _, symbol, direction = cq.data.split(":", 3)
    await state.set_state(ManualTrade.risk)
    await state.update_data(symbol=symbol, direction=direction)
    await safe_edit(
        cq,
        f"<b>{texts.esc(symbol)} · {direction}</b>\n\n"
        f"Écris le RISQUE en % du compte (maximum {mt5_bridge.MAX_RISK_PCT}%).\n"
        "Exemple : <code>0.5</code>",
        _abort_kb(),
    )
    await cq.answer()


@router.message(ManualTrade.risk, F.text & ~F.text.startswith("/"))
async def msg_risk(message: Message, state: FSMContext) -> None:
    if _deny(message.from_user.id):
        await state.clear()
        return
    try:
        risk = float(message.text.strip().replace(",", "."))
        assert 0 < risk <= mt5_bridge.MAX_RISK_PCT
    except (ValueError, AssertionError):
        await message.answer(f"Risque invalide. Donne un nombre entre 0 et {mt5_bridge.MAX_RISK_PCT}. "
                             "Exemple : 0.5")
        return
    await state.update_data(risk=str(risk))
    await state.set_state(ManualTrade.sl)
    await message.answer(
        "Écris maintenant le PRIX du STOP (SL) — obligatoire, aucun trade sans stop.\n"
        "Exemple : <code>64100.5</code>",
        reply_markup=_abort_kb(),
    )


@router.message(ManualTrade.sl, F.text & ~F.text.startswith("/"))
async def msg_sl(message: Message, state: FSMContext) -> None:
    if _deny(message.from_user.id):
        await state.clear()
        return
    try:
        slp = float(message.text.strip().replace(",", "."))
        assert slp > 0
    except (ValueError, AssertionError):
        await message.answer("SL invalide. Donne le prix du stop, exemple : 64100.5")
        return
    data = await state.get_data()
    await state.clear()
    symbol, direction, risk = data["symbol"], data["direction"], data["risk"]
    b = InlineKeyboardBuilder()
    b.button(text="✅ CONFIRMER l'ouverture",
             callback_data=f"tg:doopen:{symbol}:{direction}:{risk}:{slp}:{int(time.time())}")
    b.button(text="🚫 Annuler", callback_data="tg:refresh")
    b.adjust(1)
    await message.answer(
        "⚠️ <b>Confirmation finale</b>\n\n"
        f"Ouvrir <b>{texts.esc(symbol)} {direction}</b> au marché (démo)\n"
        f"• Risque : <b>{risk}%</b> du compte (l'EA calcule le lot)\n"
        f"• Stop (SL) : <b>{slp}</b>\n"
        f"• TP : 1R automatique (règle mesurée)\n\nConfirmer ?",
        reply_markup=b.as_markup(),
    )


@router.callback_query(F.data.startswith("tg:doopen:"))
async def cb_doopen(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    _, _, symbol, direction, risk, slp, ts = cq.data.split(":", 6)
    if _stale(ts):
        await cq.answer("Cette confirmation a expiré (plus de 5 min). Reprends la saisie — "
                        "le prix a pu bouger.", show_alert=True)
        await _show(cq, cq.from_user.id)
        return
    await safe_edit(cq, "⏳ Ordre envoyé à l'EA, j'attends sa réponse…", None)
    await cq.answer()
    try:
        status, detail = await mt5_bridge.submit(cq.from_user.id, "OPEN", symbol, direction, risk, slp)
    except mt5_bridge.BridgeError as exc:
        await cq.message.answer(f"🚫 {texts.esc(str(exc))}", reply_markup=_menu())
        return
    icon = "✅" if status == "OK" else "🚫"
    await cq.message.answer(
        f"{icon} <b>{texts.esc(status)}</b> — {texts.esc(detail or 'ordre traité')}",
        reply_markup=_menu(),
    )
