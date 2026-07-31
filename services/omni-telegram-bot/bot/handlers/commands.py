"""Commandes slash essentielles, toutes strictement en lecture seule."""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from .. import gate_view, keyboards, texts, trading
from ..voice import build_shadow_report
from .dashboard import build_sources_view, render_system

router = Router()


@router.message(Command("status"))
async def cmd_status(message: Message) -> None:
    data = await trading.system()
    if data is None:
        await message.answer("La base de trading n'est pas joignable.")
        return
    await message.answer(render_system(data), reply_markup=keyboards.back_menu())


@router.message(Command("shadow"))
async def cmd_shadow(message: Message) -> None:
    await message.answer(
        texts.esc(build_shadow_report(await trading.shadow_snapshot())),
        reply_markup=keyboards.shadow_menu(),
    )


@router.message(Command("verdicts"))
async def cmd_verdicts(message: Message) -> None:
    chunks = texts.split_message(gate_view.render_verdicts())
    for index, chunk in enumerate(chunks):
        await message.answer(
            texts.esc(chunk),
            reply_markup=keyboards.shadow_menu() if index == len(chunks) - 1 else None,
        )


@router.message(Command("sources"))
async def cmd_sources(message: Message, is_admin: bool = False) -> None:
    await message.answer(await build_sources_view(is_admin),
                         reply_markup=keyboards.sources_menu(is_admin))


@router.message(Command("signaux"))
async def cmd_signals(message: Message) -> None:
    rows = await trading.signals(10)
    if not rows:
        await message.answer("Aucun signal récent.")
        return
    # AÉRATION 20/07 (« c'est trop collé ») : une ligne vide entre chaque signal.
    lines = ["🔔 <b>Signaux récents</b>", ""]
    for row in rows:
        lines.append(
            f"• {texts.esc(row['symbol'])} {texts.esc(row.get('dir') or '')} : "
            f"{texts.esc(trading.reason_fr(row['reason']))}"
        )
        lines.append("")
    await message.answer("\n".join(lines).rstrip(), reply_markup=keyboards.back_menu())


@router.message(Command("positions"))
async def cmd_positions(message: Message) -> None:
    rows = await trading.recent_entries(8)
    if not rows:
        await message.answer("Aucune entrée récente.")
        return
    lines = ["📈 <b>Dernières entrées journalisées</b>", ""]
    for row in rows:
        lines.append(
            f"• {texts.esc(row['symbol'])} {texts.esc(row.get('dir') or '')} · "
            f"entrée {row['entry']} · stop {row['sl']} · objectif {row['tp']}"
        )
        lines.append("")
    await message.answer("\n".join(lines).rstrip(), reply_markup=keyboards.back_menu())


@router.message(Command("historique"))
async def cmd_history_trades(message: Message) -> None:
    rows = await trading.recent_closes(10)
    if not rows:
        await message.answer("Aucun trade fermé récent.")
        return
    lines = ["📋 <b>Derniers trades fermés</b>", ""]
    for row in rows:
        lines.append(
            f"• {texts.esc(row['symbol'])} · {row.get('profit') or 0} $ · "
            f"{texts.esc(row.get('dt') or '?')}"
        )
        lines.append("")
    await message.answer("\n".join(lines).rstrip(), reply_markup=keyboards.back_menu())


# NOTE : /trading est désormais géré par handlers/trading_ctl.py (pont signé + double
# confirmation + rôle trader). L'ancien écran « verrouillé en mode Shadow » est retiré.
