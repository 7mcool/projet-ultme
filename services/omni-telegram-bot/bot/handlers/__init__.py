"""Enregistrement de tous les routers de handlers."""
from aiogram import Dispatcher

from . import admin, chat, commands, common, dashboard, settings, voice


def register_all(dp: Dispatcher) -> None:
    # common en dernier pour ne pas capter les messages texte du mode chat
    dp.include_router(dashboard.router)
    dp.include_router(settings.router)
    dp.include_router(admin.router)
    dp.include_router(voice.router)
    dp.include_router(commands.router)
    dp.include_router(chat.router)
    dp.include_router(common.router)
