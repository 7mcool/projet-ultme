"""Préférences utilisateur : langue, style, rôle IA, contexte, historique, suppression données."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from .. import db, keyboards, texts
from .common import safe_edit

router = Router()

LANGS = [("Français", "fr"), ("English", "en")]
STYLES = [("Court", "court"), ("Normal", "normal"), ("Détaillé", "detaille")]
ROLES = [
    ("Assistant général", "assistant"),
    ("Développeur", "developpeur"),
    ("Professeur", "professeur"),
    ("Analyste", "analyste"),
]
CTX = [("6 messages", "6"), ("12 messages", "12"), ("20 messages", "20")]


async def _show_settings(target, uid: int) -> None:
    u = await db.get_user(uid)
    txt = (
        "<b>⚙️ Paramètres</b>\n\n"
        f"Langue : <b>{u.lang if u else 'fr'}</b>\n"
        f"Style : <b>{u.style if u else 'normal'}</b>\n"
        f"Rôle IA : <b>{texts.esc(u.ai_role if u else 'assistant')}</b>\n"
        f"Contexte gardé : <b>{u.max_context if u else 12}</b> messages\n"
        f"Historique : <b>{'activé' if (u.history_enabled if u else True) else 'désactivé'}</b>\n\n"
        "Choisis ce que tu veux modifier :"
    )
    if isinstance(target, CallbackQuery):
        await safe_edit(target, txt, keyboards.settings_menu())
    else:
        await target.answer(txt, reply_markup=keyboards.settings_menu())


@router.message(Command("settings"))
async def cmd_settings(message: Message) -> None:
    await db.get_or_create_user(message.from_user)
    await _show_settings(message, message.from_user.id)


@router.callback_query(F.data == "menu:settings")
async def cb_settings(cq: CallbackQuery) -> None:
    await _show_settings(cq, cq.from_user.id)
    await cq.answer()


@router.callback_query(F.data == "set:lang")
async def set_lang(cq: CallbackQuery) -> None:
    await safe_edit(cq, "🗣️ Choisis la langue :", keyboards.choice_menu("setv:lang", LANGS))
    await cq.answer()


@router.callback_query(F.data == "set:style")
async def set_style(cq: CallbackQuery) -> None:
    await safe_edit(cq, "✍️ Choisis le style de réponse :", keyboards.choice_menu("setv:style", STYLES))
    await cq.answer()


@router.callback_query(F.data == "set:role")
async def set_role(cq: CallbackQuery) -> None:
    await safe_edit(cq, "🎭 Choisis le rôle de l'IA :", keyboards.choice_menu("setv:role", ROLES))
    await cq.answer()


@router.callback_query(F.data == "set:ctx")
async def set_ctx(cq: CallbackQuery) -> None:
    await safe_edit(cq, "🧩 Nombre de messages gardés en contexte :", keyboards.choice_menu("setv:ctx", CTX))
    await cq.answer()


@router.callback_query(F.data == "set:history")
async def set_history(cq: CallbackQuery) -> None:
    u = await db.get_user(cq.from_user.id)
    new = not (u.history_enabled if u else True)
    await db.update_user(cq.from_user.id, history_enabled=new)
    await cq.answer("Historique " + ("activé" if new else "désactivé"))
    await _show_settings(cq, cq.from_user.id)


@router.callback_query(F.data == "set:wipe")
async def set_wipe(cq: CallbackQuery) -> None:
    await safe_edit(
        cq,
        "🗑️ Confirmer la suppression de <b>toutes</b> tes conversations ?",
        keyboards.choice_menu("wipe", [("Oui, tout supprimer", "yes")], back="menu:settings"),
    )
    await cq.answer()


@router.callback_query(F.data == "wipe:yes")
async def wipe_yes(cq: CallbackQuery) -> None:
    await db.clear_history(cq.from_user.id)
    await db.log_action(cq.from_user.id, "wipe_history")
    await safe_edit(cq, "✅ Toutes tes conversations ont été supprimées.", keyboards.back_menu())
    await cq.answer("Supprimé")


@router.callback_query(F.data.startswith("setv:"))
async def apply_value(cq: CallbackQuery) -> None:
    _, field, value = cq.data.split(":", 2)
    field_map = {"lang": "lang", "style": "style", "role": "ai_role", "ctx": "max_context"}
    col = field_map.get(field)
    if not col:
        await cq.answer("Inconnu")
        return
    val = int(value) if field == "ctx" else value
    await db.update_user(cq.from_user.id, **{col: val})
    await cq.answer("✅ Enregistré")
    await _show_settings(cq, cq.from_user.id)
