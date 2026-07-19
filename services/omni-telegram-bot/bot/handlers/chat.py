"""Discussion avec DeepSeek : mode conversation + actions guidees (résumé, analyse, explications)."""
from __future__ import annotations

import asyncio

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import db, deepseek, keyboards, texts, trading
from .common import safe_edit

router = Router()


class Chat(StatesGroup):
    active = State()


async def _history_messages(user_id: int, extra_system: str | None = None) -> list[dict]:
    u = await db.get_user(user_id)
    style = u.style if u else "normal"
    role = u.ai_role if u else "assistant"
    lang = u.lang if u else "fr"
    limit = (u.max_context if u else 12) * 2
    sys = deepseek.build_system_prompt(role, style, lang)
    if extra_system:
        sys = sys + "\n" + extra_system
    msgs: list[dict] = [{"role": "system", "content": sys}]
    if u is None or u.history_enabled:
        conv = await db.active_conversation(user_id)
        for m in await db.recent_messages(conv.id, limit):
            if m.role in ("user", "assistant"):
                msgs.append({"role": m.role, "content": m.content})
    return msgs


async def _run_ai(message: Message, user_text: str, *, extra_system: str | None = None, remember: bool = True) -> None:
    await message.bot.send_chat_action(message.chat.id, "typing")
    # Contexte live OMNI injecte a CHAQUE tour : l'IA doit toujours "voir" l'etat du systeme,
    # pas seulement quand on clique sur un bouton. C'est ce qui la rend integree, pas externe.
    # Borne dure : si le snapshot traine (DB lente), on degrade sur le dernier connu et on ne
    # bloque jamais la reponse de l'IA.
    try:
        live = await asyncio.wait_for(trading.live_snapshot(), timeout=5.0)
    except Exception:  # timeout ou erreur : jamais bloquer le chat, on ressert le dernier connu
        live = trading.cached_snapshot() or ""
    blocks = [b for b in (live, extra_system) if b]
    merged_system = "\n\n".join(blocks) if blocks else None
    msgs = await _history_messages(message.from_user.id, merged_system)
    msgs.append({"role": "user", "content": user_text})
    try:
        answer = await deepseek.ask(msgs)
    except deepseek.DeepSeekError as e:
        await db.log_error("deepseek", str(e))
        await message.answer(f"⚠️ {texts.esc(str(e))}", reply_markup=keyboards.chat_menu())
        return
    if remember:
        conv = await db.active_conversation(message.from_user.id)
        await db.add_message(conv.id, "user", user_text)
        await db.add_message(conv.id, "assistant", answer)
        await db.bump_message_count(message.from_user.id)
    parts = texts.split_message(answer)
    for i, part in enumerate(parts):
        markup = keyboards.chat_reply() if i == len(parts) - 1 else None
        try:
            await message.answer(texts.md_to_html(part), reply_markup=markup)
        except TelegramBadRequest:
            # repli : si le HTML converti deplait a Telegram, on envoie en texte brut
            await message.answer(part, parse_mode=None, reply_markup=markup)


@router.callback_query(F.data == "menu:chat")
async def open_chat(cq: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Chat.active)
    await safe_edit(
        cq,
        "💬 <b>Mode discussion</b>\nEnvoie-moi ton message, je le transmets à l'IA.\n\n" + texts.AI_DISCLAIMER,
        keyboards.chat_menu(),
    )
    await cq.answer()


@router.message(Command("chat"))
async def cmd_chat(message: Message, state: FSMContext) -> None:
    await state.set_state(Chat.active)
    await message.answer("💬 Mode discussion activé. Envoie ton message.", reply_markup=keyboards.chat_menu())


@router.callback_query(F.data == "chat:new")
async def chat_new(cq: CallbackQuery, state: FSMContext) -> None:
    await db.new_conversation(cq.from_user.id)
    await state.set_state(Chat.active)
    await safe_edit(cq, "🧠 Nouvelle conversation. Envoie ton message.", keyboards.chat_menu())
    await cq.answer("Nouvelle conversation")


@router.message(Command("reset"))
async def cmd_reset(message: Message, state: FSMContext) -> None:
    await db.new_conversation(message.from_user.id)
    await state.set_state(Chat.active)
    await message.answer("🧠 Nouvelle conversation démarrée.")


@router.callback_query(F.data == "chat:clear")
async def chat_clear(cq: CallbackQuery) -> None:
    await db.new_conversation(cq.from_user.id)
    await safe_edit(cq, "🗑️ Conversation effacée. Tu peux repartir de zéro.", keyboards.chat_menu())
    await cq.answer("Effacé")


@router.callback_query(F.data == "chat:summary")
async def chat_summary(cq: CallbackQuery, state: FSMContext) -> None:
    await cq.answer("Je prépare le résumé…")
    await state.set_state(Chat.active)
    await _run_ai(
        cq.message,
        "Résume ma journée de trading en français simple, sans jargon, à partir de l'ÉTAT LIVE OMNI "
        "que tu vois : ce qui s'est passé, les points d'attention, et une suggestion prudente.",
        remember=False,
    )


@router.callback_query(F.data == "chat:analyze")
async def chat_analyze(cq: CallbackQuery, state: FSMContext) -> None:
    await cq.answer("J'analyse…")
    await state.set_state(Chat.active)
    await _run_ai(
        cq.message,
        "Analyse objectivement les résultats récents de l'ÉTAT LIVE OMNI (forces, faiblesses, risques). "
        "Ne promets aucun gain, reste dans l'ancrage honnête (PF plafonne ~1.16).",
        remember=False,
    )


@router.callback_query(F.data == "chat:explain_shadow")
async def chat_explain_shadow(cq: CallbackQuery, state: FSMContext) -> None:
    await cq.answer("Je regarde le rapport…")
    await state.set_state(Chat.active)
    from ..voice import build_shadow_report  # import local : évite le cycle chat↔voice
    report = build_shadow_report(await trading.shadow_snapshot())
    await _run_ai(
        cq.message,
        "Voici mon rapport de mesure Shadow. Commente-le pour moi comme un coach patient : "
        "qu'est-ce qui compte vraiment là-dedans, qu'est-ce qui est bon signe ou mauvais signe, "
        "et qu'est-ce que je dois simplement laisser tourner ? Français simple, pas de jargon, "
        "aucune promesse de gain.\n\n" + report,
        remember=False,
    )


@router.callback_query(F.data == "chat:explain_trade")
async def chat_explain_trade(cq: CallbackQuery, state: FSMContext) -> None:
    await cq.answer()
    await state.set_state(Chat.active)
    closes = await trading.recent_closes(1) if trading.available() else []
    if not closes:
        await safe_edit(cq, "Aucun trade récent à expliquer (ou base trading non connectée).", keyboards.chat_menu())
        return
    c = closes[0]
    await _run_ai(
        cq.message,
        f"Explique simplement ce trade fermé : {c['symbol']} résultat {c['profit']} $ "
        f"(sortie {c.get('exit_reason') or '—'}). Que s'est-il probablement passé et quelle leçon en tirer ?",
        remember=False,
    )


@router.callback_query(F.data == "chat:explain_reject")
async def chat_explain_reject(cq: CallbackQuery, state: FSMContext) -> None:
    await cq.answer()
    await state.set_state(Chat.active)
    sigs = await trading.signals(15) if trading.available() else []
    rejected = [s for s in sigs if (s["reason"] or "").startswith("BLOCK_") or s["reason"] == "NO_SIGNAL"]
    if not rejected:
        await safe_edit(cq, "Aucun signal refusé récent (ou base trading non connectée).", keyboards.chat_menu())
        return
    r = rejected[0]
    await _run_ai(
        cq.message,
        f"Explique en français simple pourquoi ce signal n'a pas été pris : "
        f"{r['symbol']} {r.get('dir') or ''}, raison technique « {trading.reason_fr(r['reason'])} ». "
        f"Est-ce un comportement normal de prudence ?",
        remember=False,
    )


@router.message(Chat.active, F.text & ~F.text.startswith("/"))
async def on_chat_message(message: Message) -> None:
    await _run_ai(message, message.text)
