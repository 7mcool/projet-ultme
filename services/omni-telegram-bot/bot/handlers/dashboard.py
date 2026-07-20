"""Vues LECTURE SEULE : tableau de bord, shadow, sources, positions, historique, signaux, système."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from .. import keyboards, texts, trading
from ..voice import build_shadow_report
from .common import safe_edit

router = Router()

SOURCE_LABELS = {
    "tc": "Trading Central",
    "tv": "TradingView",
    "macro_risk": "Macro",
    "ai_risk": "IA par paire",
    "news": "News",
    "dxy": "Dollar",
}


def render_sources(rows: list[dict]) -> str:
    """Rendu partagé commande /sources + bouton menu (santé des flux par symbole)."""
    if not rows:
        return (
            "Aucun état de source récent n'est encore capturé. "
            "Les prochaines décisions Shadow rempliront cette vue."
        )
    lines = ["<b>🩺 Santé des sources par symbole</b>"]
    for row in rows:
        sources = row.get("sources") or {}
        states = []
        for key, label in SOURCE_LABELS.items():
            value = sources.get(key) or {}
            states.append(f"{label}: {value.get('status', 'absent')}")
        lines.append(
            f"\n<b>{texts.esc(row['symbol'])}</b> · {_fmt_dt(row.get('created_at'))}\n" + " · ".join(states)
        )
    return "\n".join(lines)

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


@router.callback_query(F.data == "view:sources")
async def cb_sources(cq: CallbackQuery) -> None:
    if not trading.available():
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    rows = await trading.source_health()
    await safe_edit(cq, render_sources(rows), keyboards.back_menu())
    await cq.answer()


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
    lines = ["<b>📈 Dernières entrées (récentes)</b>\n"]
    for r in rows:
        snd = "ACHAT 🔼" if (r["dir"] or "").upper() == "BUY" else "VENTE 🔽"
        lines.append(
            f"• {texts.esc(r['symbol'])} {snd} · entrée {r['entry']} · SL {r['sl']} · TP {r['tp']} "
            f"· {r['lot']} lot · {r['risk_pct']}%"
        )
    lines.append("\n<i>Vue indicative (journal). Les positions vraiment ouvertes en direct viendront via le pont MT5.</i>")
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
    lines = ["<b>📋 Derniers trades fermés</b>\n"]
    for r in rows:
        icon = "✅" if (r["profit"] or 0) > 0 else ("❌" if (r["profit"] or 0) < 0 else "➖")
        lines.append(f"{icon} {texts.esc(r['symbol'])} · {r['profit']} $ · {_fmt_dt2(r['dt'])}")
    await safe_edit(cq, "\n".join(lines), keyboards.back_menu())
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
    lines = ["<b>🔔 Signaux récents (statut + raison)</b>\n"]
    for r in rows:
        lines.append(
            f"• {texts.esc(r['symbol'])} {r.get('dir') or ''} — {texts.esc(trading.reason_fr(r['reason']))}"
        )
    await safe_edit(cq, "\n".join(lines), keyboards.back_menu())
    await cq.answer()


@router.callback_query(F.data == "view:system")
async def cb_system(cq: CallbackQuery) -> None:
    s = await trading.system()
    if s is None:
        await safe_edit(cq, NOT_CONNECTED, keyboards.back_menu())
        await cq.answer()
        return
    lines = ["<b>🖥️ État du système (24 h)</b>\n", f"Dernière donnée reçue : {_fmt_dt(s['last_ingest'])}\n"]
    for c in s["counts"]:
        lines.append(f"• {texts.esc(trading.reason_fr(c['reason']))} : {c['n']}")
    await safe_edit(cq, "\n".join(lines), keyboards.back_menu())
    await cq.answer()


def _fmt_dt2(v) -> str:
    # dt est un texte "YYYY.MM.DD HH:MM" cote journal OMNI
    s = str(v) if v else "?"
    return s[5:] if len(s) >= 16 else s
