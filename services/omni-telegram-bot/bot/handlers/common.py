"""Menu principal, /start, /menu, /help, profil."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db, keyboards, texts

router = Router()


@router.message(Command("history"))
async def cmd_history(message: Message) -> None:
    convs = await db.list_conversations(message.from_user.id, 10)
    if not convs:
        await message.answer("Tu n'as pas encore de conversation. Utilise 💬 pour commencer.")
        return
    lines = ["<b>📜 Tes dernières conversations</b>\n"]
    for c in convs:
        when = c.created_at.strftime("%d/%m %H:%M") if c.created_at else "?"
        tag = " (active)" if c.active else ""
        lines.append(f"• #{c.id} — {when}{tag}")
    lines.append("\n/reset pour repartir sur une nouvelle conversation.")
    await message.answer("\n".join(lines), reply_markup=keyboards.back_menu())


async def safe_edit(cq: CallbackQuery, text: str, markup=None) -> None:
    try:
        await cq.message.edit_text(text, reply_markup=markup)
    except Exception:
        await cq.message.answer(text, reply_markup=markup)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, is_admin: bool = False) -> None:
    # Demande utilisateur 20/07 : /start présente d'abord les COMMANDES /… (comme /help),
    # les boutons du menu restent accessibles dessous.
    await state.clear()
    await db.get_or_create_user(message.from_user)
    await message.answer(texts.WELCOME + "\n\n" + texts.HELP,
                        reply_markup=keyboards.main_menu(is_admin))


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext, is_admin: bool = False) -> None:
    await state.clear()
    await db.get_or_create_user(message.from_user)
    await message.answer("Menu principal :", reply_markup=keyboards.main_menu(is_admin))


@router.callback_query(F.data == "menu:main")
async def cb_main(cq: CallbackQuery, state: FSMContext, is_admin: bool = False) -> None:
    await state.clear()
    await safe_edit(cq, "Menu principal :", keyboards.main_menu(is_admin))
    await cq.answer()


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(texts.HELP, reply_markup=keyboards.back_menu())


@router.callback_query(F.data == "view:help")
async def cb_help(cq: CallbackQuery) -> None:
    await safe_edit(cq, texts.HELP, keyboards.back_menu())
    await cq.answer()


@router.callback_query(F.data == "view:profile")
async def cb_profile(cq: CallbackQuery, role: str = "none") -> None:
    u = await db.get_user(cq.from_user.id)
    if u is None:
        u = await db.get_or_create_user(cq.from_user)
    created = u.created_at.strftime("%d/%m/%Y") if u.created_at else "?"
    last = u.last_active.strftime("%d/%m/%Y %H:%M") if u.last_active else "?"
    txt = (
        "<b>👤 Mon profil</b>\n\n"
        f"Nom : {texts.esc(u.first_name)}\n"
        f"Identifiant : <code>{u.telegram_id}</code>\n"
        f"Rôle : <b>{role}</b>\n"
        f"Inscrit le : {created}\n"
        f"Dernière activité : {last}\n"
        f"Messages envoyés : {u.messages_count}\n\n"
        f"<b>Préférences</b>\n"
        f"Langue : {u.lang} · Style : {u.style}\n"
        f"Rôle IA : {texts.esc(u.ai_role)}\n"
        f"Contexte gardé : {u.max_context} messages · Historique : {'oui' if u.history_enabled else 'non'}"
    )
    await safe_edit(cq, txt, keyboards.back_menu())
    await cq.answer()
