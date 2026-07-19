"""Panneau d'administration (réservé aux ADMIN). Lecture seule pour l'instant."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from .. import db, deepseek, keyboards, texts
from .common import safe_edit

router = Router()


async def _guard(cq: CallbackQuery, is_admin: bool) -> bool:
    if not is_admin:
        await cq.answer("Réservé à l'administrateur.", show_alert=True)
        return False
    return True


@router.callback_query(F.data == "menu:admin")
async def cb_admin(cq: CallbackQuery, is_admin: bool = False) -> None:
    if not await _guard(cq, is_admin):
        return
    await safe_edit(cq, "<b>🔐 Administration</b>\nLecture seule (les actions sensibles viendront après validation).",
                    keyboards.admin_menu())
    await cq.answer()


@router.callback_query(F.data == "adm:stats")
async def adm_stats(cq: CallbackQuery, is_admin: bool = False) -> None:
    if not await _guard(cq, is_admin):
        return
    s = await db.admin_stats()
    txt = (
        "<b>📊 Statistiques du bot</b>\n\n"
        f"Utilisateurs : <b>{s['users']}</b> (dont {s['blocked']} bloqués)\n"
        f"Actifs aujourd'hui : <b>{s['active_today']}</b>\n"
        f"Messages envoyés (cumul) : <b>{s['messages']}</b>\n\n"
        "<i>Consommation API : estimée à ~{est} appels DeepSeek (1 par message).</i>".format(est=s["messages"])
    )
    await safe_edit(cq, txt, keyboards.admin_menu())
    await cq.answer()


@router.callback_query(F.data == "adm:errors")
async def adm_errors(cq: CallbackQuery, is_admin: bool = False) -> None:
    if not await _guard(cq, is_admin):
        return
    errs = await db.recent_errors(8)
    if not errs:
        await safe_edit(cq, "✅ Aucune erreur récente.", keyboards.admin_menu())
        await cq.answer()
        return
    lines = ["<b>🐞 Erreurs récentes</b>\n"]
    for e in errs:
        when = e.created_at.strftime("%d/%m %H:%M") if e.created_at else "?"
        lines.append(f"• [{when}] {texts.esc(e.where)} — {texts.esc(e.detail[:120])}")
    await safe_edit(cq, "\n".join(lines), keyboards.admin_menu())
    await cq.answer()


@router.callback_query(F.data == "adm:ping")
async def adm_ping(cq: CallbackQuery, is_admin: bool = False) -> None:
    if not await _guard(cq, is_admin):
        return
    await cq.answer("Test en cours…")
    ok, msg = await deepseek.healthcheck()
    status = "✅ DeepSeek répond" if ok else "⚠️ DeepSeek indisponible"
    await safe_edit(cq, f"<b>🧪 Test DeepSeek</b>\n{status}\n<code>{texts.esc(msg[:200])}</code>",
                    keyboards.admin_menu())
