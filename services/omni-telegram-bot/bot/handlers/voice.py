"""Commande et bouton du résumé vocal OMNI."""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from ..voice import send_summary

router = Router()


@router.message(Command("vocal"))
async def cmd_voice(message: Message) -> None:
    await send_summary(message)


@router.callback_query(F.data == "view:voice")
async def cb_voice(cq: CallbackQuery) -> None:
    await cq.answer("Préparation du résumé vocal…")
    await send_summary(cq.message)
