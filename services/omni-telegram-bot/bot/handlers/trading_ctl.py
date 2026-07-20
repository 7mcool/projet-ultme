"""🎮 Trading MANUEL depuis Telegram (toi + ton oncle) — démo, avec double confirmation.

Le moteur automatique n'est pas concerné : il continue d'exécuter seul. Ici, ce sont les
actions HUMAINES sur les trades « à étudier » : ouvrir (SL obligatoire), fermer, modifier
SL/TP, annuler un ordre, prendre / modifier / ignorer un signal du cerveau. Chaque action
passe par un écran de confirmation puis par le pont signé vers l'EA, qui re-vérifie tout
(démo, risque, symbole) avant d'agir.

On trouve aussi ici le rendu lecture seule « 📋 tes trades + ton compte » (/trades), le même
que le rappel matinal automatique du planificateur.
"""
from __future__ import annotations

import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .. import db, human_log, keyboards, mt5_bridge, overrides, signals_index, texts, trades_report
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


class EditSignal(StatesGroup):
    """✏️ Modifier & prendre un signal d'étude : entrée → SL → TP → risque."""
    entry = State()
    sl = State()
    tp = State()
    risk = State()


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
    # AÉRATION 20/07 (« c'est trop collé ») : une ligne vide entre chaque bloc ET entre
    # chaque position/ordre. Aucune donnée n'est modifiée, seulement l'espacement.
    lines = ["🎮 <b>Trading manuel (démo)</b>", ""]
    if not mt5_bridge.positions_fresh(data):
        lines += ["⚠️ Photo des positions PAS FRAÎCHE (EA muet depuis plus de deux minutes) — "
                  "les boutons restent utilisables mais vérifie l'état réel.", ""]
    if data["positions"]:
        lines += ["<b>Positions ouvertes :</b>", ""]
        tags = {"AUTO": "🤖 auto", "MANUEL": "✋ manuel", "LEGACY": "🕰 ancien"}
        for p in data["positions"]:
            snd = "🟢 ACHAT" if p["dir"] == "BUY" else "🔴 VENTE"
            org = tags.get(p.get("origin", "?"), "")
            lines.append(
                f"• #{p['ticket']} {texts.esc(p['symbol'])} {snd} {p['lot']} lot · "
                f"entrée {p['entry']} · SL {p['sl']} · TP {p['tp']} · P&L {p['profit']}$"
                + (f" · {org}" if org else "")
            )
            lines.append("")
        if any(p.get("origin") == "AUTO" for p in data["positions"]):
            lines += ["<i>🤖 auto = position du moteur automatique : la fermer à la main "
                      "impacte sa mesure (l'EA te le confirmera).</i>", ""]
    else:
        lines += ["Aucune position ouverte.", ""]
    if data["pendings"]:
        lines += ["<b>Ordres en attente :</b>", ""]
        for o in data["pendings"]:
            lines.append(
                f"• #{o['ticket']} {texts.esc(o['symbol'])} {texts.esc(o['type'])} {o['lot']} lot "
                f"@ {o['price']} · SL {o['sl']} · TP {o['tp']}"
            )
            lines.append("")
    else:
        lines += ["Aucun ordre en attente.", ""]
    lines.append("Touche une action ci-dessous. Chaque action demandera une CONFIRMATION.")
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
    kb = _actions_kb(data)
    # Le rendu AÉRÉ est plus long : avec beaucoup de positions il peut dépasser la limite
    # Telegram (~4096). On découpe donc systématiquement, les boutons sous le dernier morceau.
    chunks = texts.split_message(_fmt_positions(data))
    if isinstance(cq_or_msg, CallbackQuery):
        if len(chunks) == 1:
            await safe_edit(cq_or_msg, chunks[0], kb)
        else:
            for i, chunk in enumerate(chunks):
                await cq_or_msg.message.answer(
                    chunk, reply_markup=kb if i == len(chunks) - 1 else None)
        await cq_or_msg.answer()
    else:
        for i, chunk in enumerate(chunks):
            await cq_or_msg.answer(chunk, reply_markup=kb if i == len(chunks) - 1 else None)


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


# --- 📋 « Tes trades + ton compte » : le même rendu que le rappel matinal, à la demande -----

async def _send_trades_report(target) -> None:
    text = await trades_report.compose()
    chunks = texts.split_message(text)
    for i, chunk in enumerate(chunks):
        last = (i == len(chunks) - 1)
        await target.answer(chunk, reply_markup=keyboards.back_menu() if last else None)


@router.message(Command("trades"))
async def cmd_trades(message: Message, state: FSMContext) -> None:
    await state.clear()
    await _send_trades_report(message)


@router.callback_query(F.data == "view:trades")
async def cb_trades(cq: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cq.answer()
    await _send_trades_report(cq.message)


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
    default_r = float(overrides.bot_get("manual_risk_default", 0.5))
    b = InlineKeyboardBuilder()
    for r in ("0.25", "0.5", "1.0"):
        star = " ⭐" if float(r) == default_r else ""
        b.button(text=f"✅ Prendre à {r}% de risque{star}",
                 callback_data=f"tgl:{symbol}:{side}:{r}:{entry}:{sl}")
    # « Laisser passer » = un VRAI refus tracé (avant : simple rafraîchissement, la mesure
    # ne voyait donc jamais les signaux que tu écartes — c'est pourtant une information).
    b.button(text="🚫 Laisser passer", callback_data=f"tgi:{symbol}")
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
    try:                                   # fix revue : un callback tronqué levait une exception
        _, symbol, side, risk, entry, sl = cq.data.split(":", 5)
        float(risk), float(entry), float(sl)
    except ValueError:
        await cq.answer("Plan illisible (bouton trop ancien). Relance depuis /trading.",
                        show_alert=True)
        return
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


# === 🔔 SIGNAUX D'ÉTUDE : ✋ prendre tel quel / ✏️ modifier & prendre / 🚫 ignorer ===========
#
# CES BOUTONS N'ATTENDENT JAMAIS L'HUMAIN CÔTÉ SYSTÈME. Le moteur automatique exécute (ou
# n'exécute pas) ses setups tout seul, sans validation de personne : ne rien cliquer ne bloque
# RIEN et ne retarde RIEN. Ici, c'est TA prise manuelle — un flux séparé, tracé à part
# (HUMAN_DECISIONS.jsonl) pour que la mesure apprenne ce que l'humain ajoute ou coûte.
#
# Le plan complet vit dans le registre SIGNALS_INDEX.json écrit par le cerveau (lecture seule) :
# le callback ne porte qu'un jeton de 10 caractères — budget Telegram de 64 octets oblige.

def _px(value) -> str:
    """Prix en texte sûr (ni notation exponentielle, ni arrondi destructeur type %g)."""
    try:
        s = f"{float(value):.5f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return "0"
    return s or "0"


def _plan_lines(sig: dict) -> str:
    stars = "⭐" * int(sig.get("stars") or 0)
    tp_txt = _px(sig["tp"]) if sig.get("tp") else "1R automatique (règle mesurée)"
    auto = ("🤖 Ce setup part AUSSI en automatique : le prendre ici AJOUTE une position "
            "(risque doublé sur la même idée)." if sig.get("auto") else
            "👤 Ce setup n'est PAS pris par le moteur automatique.")
    return (f"• {texts.esc(sig['symbol'])} <b>{sig['side']}</b> "
            f"{texts.esc(sig.get('tf') or '')} {texts.esc(sig.get('kind') or '')} {stars}\n"
            f"• Entrée du plan : <b>{_px(sig['entry'])}</b>\n"
            f"• Stop (SL) : <b>{_px(sig['sl'])}</b>\n"
            f"• Objectif (TP) : <b>{tp_txt}</b>\n"
            f"<i>{auto}</i>")


async def _signal_or_alert(cq: CallbackQuery, token: str) -> dict | None:
    """Le plan lu à chaud dans le registre, ou une alerte honnête si on ne le connaît plus."""
    sig = signals_index.get_signal(token)
    if sig is None:
        await cq.answer("Ce signal n'est plus dans le registre du cerveau (fenêtre 48 h) — "
                        "impossible de le rejouer à l'aveugle. Utilise /trading.", show_alert=True)
    return sig


def _parse_price(raw: str, keep: float) -> float | None:
    """Saisie texte : virgule acceptée, « 0 » = garder la valeur du plan, négatif refusé."""
    try:
        v = float(str(raw).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    if v < 0:
        return None
    return keep if v == 0 else v


async def _submit_plan(cq: CallbackQuery, sig: dict, plan: dict, decision: str) -> None:
    """Envoie le plan au pont (action LIMIT, p3 = sl:entry:tp), annonce le verdict, TRACE tout."""
    p3 = f"{_px(plan['sl'])}:{_px(plan['entry'])}:{_px(plan['tp'])}"
    await safe_edit(cq, "⏳ Ordre envoyé à l'EA, j'attends sa réponse…", None)
    await cq.answer()
    try:
        status, detail = await mt5_bridge.submit(
            cq.from_user.id, "LIMIT", sig["symbol"], sig["side"], str(plan["risk"]), p3)
    except mt5_bridge.BridgeError as exc:
        status, detail = "REFUSÉ", str(exc)
    human_log.record(                       # fail-safe : ne casse jamais l'interaction
        cq.from_user.id, sig.get("token", ""), sig.get("zone_id", ""), sig["symbol"], decision,
        plan=plan, orig={"entry": sig["entry"], "sl": sig["sl"], "tp": sig["tp"]},
        result=f"{status} {detail}".strip(),
    )
    try:
        await db.log_action(cq.from_user.id, f"signal_{decision.lower()}",
                            f"{sig['symbol']} {sig['side']} {p3} risque={plan['risk']} → {status}")
    except Exception:                       # noqa: BLE001 — la base ne doit rien bloquer
        pass
    icon = "✅" if status == "OK" else "🚫"
    await cq.message.answer(
        f"{icon} <b>{texts.esc(status)}</b> — {texts.esc(detail or 'ordre traité')}",
        reply_markup=_menu(),
    )


# --- ✋ Prendre tel quel --------------------------------------------------------------------

@router.callback_query(F.data.startswith("sg:"))
async def cb_signal_action(cq: CallbackQuery, state: FSMContext) -> None:
    if not is_trader(cq.from_user.id):
        await cq.answer("Action réservée aux comptes autorisés à trader.", show_alert=True)
        return
    try:
        _, token, action = cq.data.split(":", 2)
    except ValueError:
        await cq.answer("Bouton illisible.", show_alert=True)
        return
    if action == "skip":
        # Ignorer ne demande RIEN à l'EA : reste possible même pont coupé (et ça se trace).
        await _do_ignore(cq, signals_index.get_signal(token), token)
        return
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    sig = await _signal_or_alert(cq, token)
    if sig is None:
        return
    if action == "take":
        default_r = float(overrides.bot_get("manual_risk_default", 0.5))
        b = InlineKeyboardBuilder()
        for r in ("0.25", "0.5", "1.0"):
            star = " ⭐" if float(r) == default_r else ""
            b.button(text=f"✅ Prendre à {r}% de risque{star}", callback_data=f"sgr:{token}:{r}")
        b.button(text="🚫 Ignorer", callback_data=f"sg:{token}:skip")
        b.adjust(1)
        await cq.message.answer(
            "✋ <b>Prendre CE plan tel quel (démo)</b>\n\n" + _plan_lines(sig) + "\n\n"
            "L'EA choisira le TYPE d'ordre selon où est le prix : <b>LIMITE</b> si le prix doit "
            "revenir à l'entrée, <b>STOP</b> s'il ne l'a pas encore atteinte — le verdict te dira "
            "lequel a été posé.\nChoisis ton risque :",
            reply_markup=b.as_markup(),
        )
        await cq.answer()
    elif action == "edit":
        await state.set_state(EditSignal.entry)
        await state.update_data(token=token, entry=sig["entry"], sl=sig["sl"],
                                tp=sig["tp"], risk=float(overrides.bot_get("manual_risk_default", 0.5)))
        await cq.message.answer(
            "✏️ <b>Modifier &amp; prendre</b>\n\n" + _plan_lines(sig) + "\n\n"
            f"Écris ta nouvelle <b>ENTRÉE</b>, ou <code>0</code> pour garder "
            f"{_px(sig['entry'])} :",
            reply_markup=_abort_kb(),
        )
        await cq.answer()
    else:
        await cq.answer("Action inconnue.", show_alert=True)


@router.callback_query(F.data.startswith("sgr:"))
async def cb_signal_take_go(cq: CallbackQuery) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    try:
        _, token, risk = cq.data.split(":", 2)
        risk_f = float(risk)
    except ValueError:
        await cq.answer("Bouton illisible.", show_alert=True)
        return
    sig = await _signal_or_alert(cq, token)     # relu à chaud : le plan a pu bouger/disparaître
    if sig is None:
        return
    plan = {"entry": sig["entry"], "sl": sig["sl"], "tp": sig["tp"], "risk": risk_f}
    await _submit_plan(cq, sig, plan, "TAKEN")


# --- ✏️ Modifier & prendre : ENTRÉE → SL → TP → RISQUE (0 = garder la valeur du plan) -------

@router.message(EditSignal.entry, F.text & ~F.text.startswith("/"))
async def msg_sig_entry(message: Message, state: FSMContext) -> None:
    if _deny(message.from_user.id):          # re-vérifié à CHAQUE étape (droits/pont peuvent tomber)
        await state.clear()
        return
    data = await state.get_data()
    value = _parse_price(message.text, data.get("entry"))
    if value is None or value <= 0:
        await message.answer("Prix invalide. Donne un prix, ou 0 pour garder celui du plan.")
        return
    await state.update_data(entry=value)
    await state.set_state(EditSignal.sl)
    await message.answer(
        f"Écris ton <b>STOP (SL)</b>, ou <code>0</code> pour garder {_px(data.get('sl'))} :",
        reply_markup=_abort_kb())


@router.message(EditSignal.sl, F.text & ~F.text.startswith("/"))
async def msg_sig_sl(message: Message, state: FSMContext) -> None:
    if _deny(message.from_user.id):
        await state.clear()
        return
    data = await state.get_data()
    value = _parse_price(message.text, data.get("sl"))
    if value is None or value <= 0:
        await message.answer("Stop invalide. Donne un prix, ou 0 pour garder celui du plan.")
        return
    await state.update_data(sl=value)
    await state.set_state(EditSignal.tp)
    keep = _px(data.get("tp")) if data.get("tp") else "le TP 1R de l'EA"
    await message.answer(
        f"Écris ton <b>OBJECTIF (TP)</b>, ou <code>0</code> pour garder {keep} :",
        reply_markup=_abort_kb())


@router.message(EditSignal.tp, F.text & ~F.text.startswith("/"))
async def msg_sig_tp(message: Message, state: FSMContext) -> None:
    if _deny(message.from_user.id):
        await state.clear()
        return
    data = await state.get_data()
    value = _parse_price(message.text, data.get("tp") or 0.0)
    if value is None:
        await message.answer("Objectif invalide. Donne un prix, ou 0 pour garder celui du plan.")
        return
    await state.update_data(tp=value)
    await state.set_state(EditSignal.risk)
    await message.answer(
        f"Écris ton <b>RISQUE</b> en % du compte (max {mt5_bridge.MAX_RISK_PCT}%), "
        f"ou <code>0</code> pour garder {data.get('risk')}% :",
        reply_markup=_abort_kb())


@router.message(EditSignal.risk, F.text & ~F.text.startswith("/"))
async def msg_sig_risk(message: Message, state: FSMContext) -> None:
    if _deny(message.from_user.id):
        await state.clear()
        return
    data = await state.get_data()
    value = _parse_price(message.text, data.get("risk"))
    if value is None or not (0 < value <= mt5_bridge.MAX_RISK_PCT):
        await message.answer(f"Risque invalide : un nombre entre 0 et {mt5_bridge.MAX_RISK_PCT}, "
                             "ou 0 pour garder le défaut.")
        return
    await state.update_data(risk=value)
    # On QUITTE l'état de saisie mais on GARDE les données (le plan vit dans state, jamais
    # dans le callback : budget 64 octets). La confirmation périme en 5 min comme ailleurs.
    await state.set_state(None)
    token = data.get("token", "")
    sig = signals_index.get_signal(token)
    if sig is None:
        await state.clear()
        await message.answer("Ce signal n'est plus dans le registre du cerveau — prise annulée.",
                             reply_markup=_menu())
        return
    tp_before = _px(sig["tp"]) if sig.get("tp") else "1R auto"
    tp_after = _px(data.get("tp")) if data.get("tp") else "1R auto"
    b = InlineKeyboardBuilder()
    b.button(text="✅ CONFIRMER ma version", callback_data=f"sgd:{token}:{int(time.time())}")
    b.button(text="🚫 Annuler", callback_data="tg:abort")
    b.adjust(1)
    await message.answer(
        "⚠️ <b>Confirmation — AVANT / APRÈS</b>\n\n"
        f"<b>{texts.esc(sig['symbol'])} {sig['side']}</b> (démo)\n\n"
        f"<b>Plan d'origine (cerveau)</b>\n"
        f"• Entrée {_px(sig['entry'])} · SL {_px(sig['sl'])} · TP {tp_before}\n\n"
        f"<b>Ton plan</b>\n"
        f"• Entrée {_px(data.get('entry'))} · SL {_px(data.get('sl'))} · TP {tp_after}\n"
        f"• Risque {value}% du compte\n\n"
        "<i>Ta version est tracée telle quelle : la mesure comparera ce que l'humain change "
        "au plan d'origine.</i>\n\nConfirmer ?",
        reply_markup=b.as_markup(),
    )


@router.callback_query(F.data.startswith("sgd:"))
async def cb_signal_edit_go(cq: CallbackQuery, state: FSMContext) -> None:
    denial = _deny(cq.from_user.id)
    if denial:
        await cq.answer(denial, show_alert=True)
        return
    try:
        _, token, ts = cq.data.split(":", 2)
    except ValueError:
        await cq.answer("Bouton illisible.", show_alert=True)
        return
    if _stale(ts):
        await state.clear()
        await cq.answer("Cette confirmation a expiré (plus de 5 min) — le prix a pu bouger. "
                        "Reprends la saisie.", show_alert=True)
        return
    data = await state.get_data()
    if data.get("token") != token or data.get("entry") is None:
        await cq.answer("Ta saisie n'est plus en mémoire (bot redémarré ou autre action "
                        "entamée). Recommence avec ✏️.", show_alert=True)
        return
    sig = await _signal_or_alert(cq, token)
    if sig is None:
        await state.clear()
        return
    plan = {"entry": data["entry"], "sl": data["sl"],
            "tp": data.get("tp") or 0.0, "risk": data.get("risk")}
    await state.clear()
    await _submit_plan(cq, sig, plan, "MODIFIED")


# --- 🚫 Ignorer : le refus aussi est une information à mesurer ------------------------------

async def _do_ignore(cq: CallbackQuery, sig: dict | None, token: str, symbol: str = "") -> None:
    try:                                     # on retire les boutons : le signal est classé
        await cq.message.edit_reply_markup(reply_markup=None)
    except Exception:                        # noqa: BLE001 — message trop ancien/déjà nettoyé
        pass
    sym = (sig or {}).get("symbol") or symbol
    human_log.record(cq.from_user.id, token, (sig or {}).get("zone_id", ""), sym, "IGNORED",
                     orig={"entry": (sig or {}).get("entry"), "sl": (sig or {}).get("sl"),
                           "tp": (sig or {}).get("tp")})
    try:
        await db.log_action(cq.from_user.id, "signal_ignored", f"{sym} token={token}")
    except Exception:                        # noqa: BLE001
        pass
    await cq.answer("🚫 Signal ignoré — c'est noté (ta décision compte dans la mesure).")


@router.callback_query(F.data.startswith("tgi:"))
async def cb_legacy_ignore(cq: CallbackQuery) -> None:
    """« 🚫 Laisser passer » de l'ancien flux tgs:/tgl: — désormais un VRAI refus tracé."""
    if not is_trader(cq.from_user.id):
        await cq.answer("Action réservée aux comptes autorisés à trader.", show_alert=True)
        return
    symbol = cq.data.split(":", 1)[1] if ":" in cq.data else ""
    await _do_ignore(cq, None, "", symbol)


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
