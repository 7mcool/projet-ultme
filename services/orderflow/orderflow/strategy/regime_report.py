"""Bilan TREND vs RANGE (mesure shadow) → Telegram.

Compare, sur N heures, l'espérance/PF/win% du moteur TREND (setups réels, avec le biais) et du moteur RANGE
(contrefactuels de mean-reversion aux bords du range, tag RANGE_SHADOW), tous deux RÉSOLUS par le cron.
Ancrage honnête : n'impose rien. Dit l'échantillon (n) et ce qui reste NON résolu — 48h de forward = mince.

Usage : python -m orderflow.strategy.regime_report [heures]   (défaut 48)
Ou émis automatiquement par le runner via STRATEGY_REGIME_REPORT_HOURS.
"""
from __future__ import annotations

import asyncio
import logging
import sys

from ..storage import Storage
from . import notify as notify_mod

log = logging.getLogger("orderflow.strategy.regime_report")


def _fmt_pf(pf) -> str:
    if pf is None:
        return "—"
    return "∞" if pf == float("inf") else f"{pf:.2f}"


def _line(name: str, e: dict | None) -> str:
    if not e or not e.get("n"):
        return f"• <b>{name}</b> : aucun setup résolu"
    return (f"• <b>{name}</b> : n={e['n']} · win {e.get('win_pct', 0)}% · "
            f"esp {e.get('expectancy_r', 0):+.3f}R · PF {_fmt_pf(e.get('pf'))} · totR {round(e.get('total_r') or 0, 2)}")


def format_bilan(st: dict) -> str:
    """Message Telegram du bilan trend vs range (dict de storage.regime_shadow_stats)."""
    if st.get("schema_error"):
        return "⚠️ Bilan régime IMPOSSIBLE : schéma Postgres dégradé (mesure suspendue)."
    eng = st.get("engines", {})
    trend, rng = eng.get("trend"), eng.get("range")
    pend = st.get("pending", {})
    hours = st.get("hours", 48)
    lines = [f"📊 <b>Bilan TREND vs RANGE</b> (shadow, {hours}h)",
             _line("TREND (avec le biais)", trend),
             _line("RANGE (mean-reversion bords)", rng)]
    # Lecture honnête : verdict prudent, jamais une promotion automatique.
    if trend and rng and trend.get("n") and rng.get("n"):
        dt_e = (rng.get("expectancy_r") or 0) - (trend.get("expectancy_r") or 0)
        verdict = ("le moteur RANGE fait MIEUX que trend sur cette fenêtre" if dt_e > 0.05
                   else "le moteur RANGE fait MOINS BIEN que trend" if dt_e < -0.05
                   else "trend et range se valent (écart faible)")
        # {hours} et PAS « 48h » en dur : la fenêtre est paramétrable (run(hours)/argv/env). Un verdict qui
        # annonce 48h alors que l'en-tête dit autre chose se contredit — inacceptable pour un module d'ancrage honnête.
        lines.append(f"→ {verdict}. Échantillon {hours}h = MINCE : ne rien promouvoir sans plus de données.")
    else:
        lines.append("→ Échantillon insuffisant pour conclure (peu/pas de setups remplis+résolus).")
    rp, tp = pend.get("range_pending", 0), pend.get("trend_pending", 0)
    lines.append(f"<i>En attente de résolution : range={rp}, trend={tp}.</i>")
    return "\n".join(lines)


async def run(hours: int = 48) -> None:
    storage = Storage()
    await storage.connect()
    if storage.pool is None:
        log.info("regime_report : Postgres désactivé — rien à faire.")
        return
    st = await storage.regime_shadow_stats(hours)
    if st is None:
        log.info("regime_report : aucune donnée.")
        return
    await notify_mod.send(format_bilan(st))
    log.info("bilan régime envoyé (%dh)", hours)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    h = int(sys.argv[1]) if len(sys.argv) > 1 else 48
    asyncio.run(run(h))
