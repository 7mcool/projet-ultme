"""Commandes slash essentielles, toutes strictement en lecture seule."""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from .. import keyboards, texts, trading
from ..voice import build_summary

router = Router()


def _dt(value) -> str:
    try:
        return value.strftime("%d/%m %H:%M")
    except Exception:
        return str(value) if value else "inconnue"


@router.message(Command("status"))
async def cmd_status(message: Message) -> None:
    data = await trading.system()
    if data is None:
        await message.answer("La base de trading n'est pas joignable.")
        return
    lines = [
        "<b>État OMNI sur 24 heures</b>",
        f"Dernière donnée reçue : {_dt(data['last_ingest'])}",
    ]
    lines.extend(
        f"• {texts.esc(trading.reason_fr(row['reason']))} : {row['n']}"
        for row in data["counts"]
    )
    await message.answer("\n".join(lines), reply_markup=keyboards.back_menu())


@router.message(Command("shadow"))
async def cmd_shadow(message: Message) -> None:
    await message.answer(
        texts.esc(build_summary(await trading.voice_snapshot())),
        reply_markup=keyboards.back_menu(),
    )


@router.message(Command("sources"))
async def cmd_sources(message: Message) -> None:
    rows = await trading.source_health()
    if not rows:
        await message.answer(
            "Aucun état de source récent n'est encore capturé. "
            "Les prochaines décisions Shadow rempliront cette vue."
        )
        return
    labels = {
        "tc": "Trading Central",
        "tv": "TradingView",
        "macro_risk": "Macro",
        "ai_risk": "IA par paire",
        "news": "News",
        "dxy": "Dollar",
    }
    lines = ["<b>Santé des sources par symbole</b>"]
    for row in rows:
        sources = row.get("sources") or {}
        states = []
        for key, label in labels.items():
            value = sources.get(key) or {}
            states.append(f"{label}: {value.get('status', 'absent')}")
        lines.append(f"\n<b>{texts.esc(row['symbol'])}</b> · {_dt(row['created_at'])}\n" + " · ".join(states))
    await message.answer("\n".join(lines), reply_markup=keyboards.back_menu())


@router.message(Command("signaux"))
async def cmd_signals(message: Message) -> None:
    rows = await trading.signals(10)
    if not rows:
        await message.answer("Aucun signal récent.")
        return
    lines = ["<b>Signaux récents</b>"]
    for row in rows:
        lines.append(
            f"• {texts.esc(row['symbol'])} {texts.esc(row.get('dir') or '')} : "
            f"{texts.esc(trading.reason_fr(row['reason']))}"
        )
    await message.answer("\n".join(lines), reply_markup=keyboards.back_menu())


@router.message(Command("positions"))
async def cmd_positions(message: Message) -> None:
    rows = await trading.recent_entries(8)
    if not rows:
        await message.answer("Aucune entrée récente.")
        return
    lines = ["<b>Dernières entrées journalisées</b>"]
    for row in rows:
        lines.append(
            f"• {texts.esc(row['symbol'])} {texts.esc(row.get('dir') or '')} · "
            f"entrée {row['entry']} · stop {row['sl']} · objectif {row['tp']}"
        )
    await message.answer("\n".join(lines), reply_markup=keyboards.back_menu())


@router.message(Command("historique"))
async def cmd_history_trades(message: Message) -> None:
    rows = await trading.recent_closes(10)
    if not rows:
        await message.answer("Aucun trade fermé récent.")
        return
    lines = ["<b>Derniers trades fermés</b>"]
    for row in rows:
        lines.append(
            f"• {texts.esc(row['symbol'])} · {row.get('profit') or 0} $ · "
            f"{texts.esc(row.get('dt') or '?')}"
        )
    await message.answer("\n".join(lines), reply_markup=keyboards.back_menu())


@router.message(Command("trading"))
async def cmd_trading(message: Message, is_admin: bool = False) -> None:
    if not is_admin:
        await message.answer("Commande réservée aux administrateurs.")
        return
    await message.answer(
        "<b>Contrôle des trades</b>\n\n"
        "Options prévues : ouvrir, fermer et modifier une position.\n"
        "État actuel : <b>verrouillé en mode Shadow</b>.\n\n"
        "Aucune commande n'est envoyée à MT5 tant que le pont signé, la limitation au compte démo "
        "et la double confirmation ne sont pas installés. Ce verrou évite qu'un message incomplet "
        "ou usurpé devienne un ordre.",
        reply_markup=keyboards.back_menu(),
    )
