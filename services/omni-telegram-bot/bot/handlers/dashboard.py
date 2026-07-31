"""Vues LECTURE SEULE : tableau de bord, shadow, sources, positions, historique, signaux, système."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from .. import gate_view, keyboards, sources_index, texts, trading
from ..voice import build_shadow_report
from .common import safe_edit

router = Router()


async def build_sources_view(can_refresh: bool = False) -> str:
    """Rendu partagé /sources + bouton menu.

    Le relevé FICHIER du cerveau (SOURCES_STATUS.json) fait foi : il est frais même
    quand aucun signal n'a été produit. La base n'est interrogée QUE s'il manque —
    c'est ce qui rendait la vue vide en permanence avant le 20/07.
    """
    index = sources_index.load()
    rows: list[dict] = []
    if not index and trading.available():
        rows = await trading.source_health()
    return sources_index.render(index, rows, can_refresh=can_refresh)


NOT_CONNECTED = (
    "🔌 La base de trading n'est pas connectée.\n"
    "Renseigne <code>TRADING_DATABASE_URL</code> dans le .env pour activer cette vue.\n\n"
    "En attendant, tu reçois déjà les notifications OMNI et tu peux discuter avec l'IA."
)


def _fmt_dt(v) -> str:
    try:
        return v.strftime("%d/%m %H:%M")
    except Exception:
        return str(v) if v else "?"


@router.callback_query(F.data == "view:dashboard")
async def cb_dashboard(cq: CallbackQuery) -> None:
    d = await trading.dashboard()
    if d is None:
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    wr = f"{round(100*d['wins']/d['closed'])}%" if d["closed"] else "—"
    txt = (
        "<b>📊 Tableau de bord — OMNI (démo)</b>\n\n"
        f"Résultat cumulé (toutes stratégies) : <b>{d['cumulative']} $</b>\n"
        f"Sur 24 h : <b>{d['pnl24']} $</b>\n"
        f"Trades 24 h : {d['entered']} ouverts · {d['closed']} fermés · {wr} gagnés\n"
        f"Dernière mise à jour : {_fmt_dt(d['last_ingest'])}\n\n"
        "<i>Le solde exact et les positions en direct arrivent avec le pont MT5 (à venir).</i>"
    )
    await safe_edit(cq, txt, keyboards.back_menu())
    await cq.answer()


@router.callback_query(F.data == "view:shadow")
async def cb_shadow(cq: CallbackQuery) -> None:
    snapshot = await trading.shadow_snapshot()
    if snapshot is None and not trading.available():
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    await safe_edit(cq, texts.esc(build_shadow_report(snapshot)), keyboards.shadow_menu())
    await cq.answer()


@router.callback_query(F.data == "view:modules")
async def cb_modules(cq: CallbackQuery) -> None:
    from ..modules_report import render_modules
    snap = await trading.modules_snapshot()
    if snap is None:
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    await safe_edit(cq, texts.esc(render_modules(snap)), keyboards.shadow_menu())
    await cq.answer()


@router.callback_query(F.data == "view:verdicts")
async def cb_verdicts(cq: CallbackQuery) -> None:
    chunks = texts.split_message(gate_view.render_verdicts())
    await safe_edit(
        cq,
        texts.esc(chunks[0]),
        keyboards.shadow_menu() if len(chunks) == 1 else None,
    )
    for index, chunk in enumerate(chunks[1:], start=1):
        await cq.message.answer(
            texts.esc(chunk),
            reply_markup=keyboards.shadow_menu() if index == len(chunks) - 1 else None,
        )
    await cq.answer()


@router.callback_query(F.data == "view:sources")
async def cb_sources(cq: CallbackQuery, is_admin: bool = False) -> None:
    # Plus de garde « base non connectée » : le relevé du cerveau est un FICHIER,
    # la vue doit répondre même sans Postgres.
    await safe_edit(cq, await build_sources_view(is_admin), keyboards.sources_menu(is_admin))
    await cq.answer()


@router.callback_query(F.data == "src:tc_refresh")
async def cb_tc_refresh(cq: CallbackQuery, is_admin: bool = False) -> None:
    """Contrat K3 : on pose un drapeau, le veilleur du PC fait le reste. Jamais d'exception."""
    if not is_admin:
        await cq.answer("Réservé aux administrateurs.", show_alert=True)
        return
    ok, msg = sources_index.request_tc_refresh()
    await safe_edit(cq, msg, keyboards.sources_back())
    await cq.answer("Demande envoyée" if ok else "Échec de l'écriture", show_alert=not ok)


@router.callback_query(F.data == "view:positions")
async def cb_positions(cq: CallbackQuery) -> None:
    if not trading.available():
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    rows = await trading.recent_entries(8)
    if not rows:
        await safe_edit(cq, "Aucune entrée récente.", keyboards.back_menu())
        await cq.answer()
        return
    # AÉRATION 20/07 : une ligne vide entre chaque entrée (« c'est trop collé »).
    lines = ["<b>📈 Dernières entrées (récentes)</b>", ""]
    for r in rows:
        snd = "ACHAT 🔼" if (r["dir"] or "").upper() == "BUY" else "VENTE 🔽"
        lines.append(
            f"• {texts.esc(r['symbol'])} {snd} · entrée {r['entry']} · SL {r['sl']} · TP {r['tp']} "
            f"· {r['lot']} lot · {r['risk_pct']}%"
        )
        lines.append("")
    lines.append("<i>Vue indicative (journal). Les positions vraiment ouvertes en direct viendront via le pont MT5.</i>")
    await safe_edit(cq, "\n".join(lines), keyboards.back_menu())
    await cq.answer()


@router.callback_query(F.data == "view:history")
async def cb_history(cq: CallbackQuery) -> None:
    if not trading.available():
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    rows = await trading.recent_closes(10)
    if not rows:
        await safe_edit(cq, "Aucun trade fermé récent.", keyboards.back_menu())
        await cq.answer()
        return
    lines = ["<b>📋 Derniers trades fermés</b>", ""]
    for r in rows:
        icon = "✅" if (r["profit"] or 0) > 0 else ("❌" if (r["profit"] or 0) < 0 else "➖")
        lines.append(f"{icon} {texts.esc(r['symbol'])} · {r['profit']} $ · {_fmt_dt2(r['dt'])}")
        lines.append("")
    await safe_edit(cq, "\n".join(lines).rstrip(), keyboards.back_menu())
    await cq.answer()


@router.callback_query(F.data == "view:signals")
async def cb_signals(cq: CallbackQuery) -> None:
    if not trading.available():
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    rows = await trading.signals(12)
    if not rows:
        await safe_edit(cq, "Aucun signal récent.", keyboards.back_menu())
        await cq.answer()
        return
    lines = ["<b>🔔 Signaux récents (statut + raison)</b>", ""]
    for r in rows:
        lines.append(
            f"• {texts.esc(r['symbol'])} {r.get('dir') or ''} — {texts.esc(trading.reason_fr(r['reason']))}"
        )
        lines.append("")
    await safe_edit(cq, "\n".join(lines).rstrip(), keyboards.back_menu())
    await cq.answer()


def render_system(data: dict) -> str:
    """Rendu de l'état 24 h, AÉRÉ, partagé /status et le bouton 🖥️ État du système.

    Les trois horizons (contrat K5) sont annoncés ici : l'utilisateur doit voir d'un coup
    d'œil que le système ne tourne pas sur une seule unité de temps.
    """
    lines = [
        "🖥️ <b>État du système — 24 heures</b>",
        "",
        f"Dernière donnée reçue : {_fmt_dt(data.get('last_ingest'))}",
        "",
        texts.HORIZONS,
        "",
        "<b>Ce que le moteur a fait ou refusé</b>",
        "",
    ]
    counts = list(data.get("counts") or [])
    if counts:
        # AÉRATION 20/07 : une ligne vide entre chaque motif — la liste se lit d'un coup d'œil.
        for c in counts:
            lines.append(f"• {texts.esc(trading.reason_fr(c['reason']))} : {c['n']}")
            lines.append("")
    else:
        lines += ["• Rien de journalisé sur les dernières 24 h.", ""]
    lines.append("<i>Un refus n'est pas une panne : c'est un garde-fou qui a fait son travail.</i>")
    return "\n".join(lines)


@router.callback_query(F.data == "view:system")
async def cb_system(cq: CallbackQuery) -> None:
    s = await trading.system()
    if s is None:
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    await safe_edit(cq, render_system(s), keyboards.back_menu())
    await cq.answer()


def _fmt_dt2(v) -> str:
    # dt est un texte "YYYY.MM.DD HH:MM" cote journal OMNI
    s = str(v) if v else "?"
    return s[5:] if len(s) >= 16 else s
