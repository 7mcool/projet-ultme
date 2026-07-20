"""Enregistrement de tous les routers de handlers."""
from aiogram import Dispatcher

from . import (admin, chat, commands, common, dashboard, remarks, settings,
               system_settings, trading_ctl, voice)


def register_all(dp: Dispatcher) -> None:
    # common en dernier pour ne pas capter les messages texte du mode chat ;
    # trading_ctl AVANT commands (il possède désormais /trading) et avant chat
    # (ses états FSM consomment les saisies risque/SL) ; remarks avant chat pour
    # la même raison (l'état « écris ta remarque… » doit capter le texte).
    dp.include_router(dashboard.router)
    dp.include_router(settings.router)
    dp.include_router(admin.router)
    dp.include_router(voice.router)
    dp.include_router(system_settings.router)
    dp.include_router(trading_ctl.router)
    dp.include_router(remarks.router)
    dp.include_router(commands.router)
    dp.include_router(chat.router)
    dp.include_router(common.router)
