"""Point d'entrée du bot (mode polling)."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from . import scheduler
from .config import settings
from .db import init_db
from .handlers import register_all
from .security import AccessMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
log = logging.getLogger("omni.bot")


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Démarrer le bot"),
            BotCommand(command="menu", description="Menu principal"),
            BotCommand(command="status", description="État OMNI sur 24 h"),
            BotCommand(command="shadow", description="Bilan Shadow complet"),
            BotCommand(command="verdicts", description="Verdict de chaque famille Shadow"),
            BotCommand(command="sources", description="Santé TC, IA, news et macro"),
            BotCommand(command="signaux", description="Derniers signaux"),
            BotCommand(command="positions", description="Dernières entrées journalisées"),
            BotCommand(command="historique", description="Derniers trades fermés"),
            BotCommand(command="trading", description="🎮 Trading manuel (démo, traders)"),
            BotCommand(command="trades", description="📋 Mes trades + mon compte"),
            BotCommand(command="vocal", description="Brief vocal du jour (sans chiffres)"),
            BotCommand(command="remarque", description="📝 Envoyer une remarque à l'assistant"),
            BotCommand(command="remarques", description="📝 Mes remarques et leur statut"),
            BotCommand(command="chat", description="Discuter avec l'IA"),
            BotCommand(command="reset", description="Nouvelle conversation"),
            BotCommand(command="settings", description="Mes préférences"),
            BotCommand(command="help", description="Aide"),
        ]
    )


async def main() -> None:
    if not settings.telegram_bot_token:
        raise SystemExit("TELEGRAM_BOT_TOKEN manquant. Renseigne le .env.")
    if not settings.allowed_ids:
        log.warning(
            "Aucun ID autorisé (TELEGRAM_ADMIN_IDS / TELEGRAM_READONLY_IDS vides). "
            "Le bot refusera tout le monde tant que tu n'as pas ajouté ton ID."
        )

    await init_db()

    bot = Bot(
        settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.middleware(AccessMiddleware())
    dp.callback_query.middleware(AccessMiddleware())
    register_all(dp)
    await set_commands(bot)

    log.info("OMNI Telegram bot démarré (polling). Environnement=%s", settings.environment)
    brief_task = asyncio.create_task(scheduler.run(bot))   # briefs vocaux planifiés
    # Rappel écrit « tes trades + ton compte » : boucle SÉPARÉE (créneau et marqueur à part).
    trades_task = asyncio.create_task(scheduler.run_trades_report(bot))
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        brief_task.cancel()
        trades_task.cancel()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
