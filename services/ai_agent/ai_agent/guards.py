"""Garde-fous compte de la charte, appliqués par le CODE avant tout NOUVEL ordre (jamais pour fermer).

Réutilise la fonction du cerveau OMNI (orderflow.strategy.risk_guards.evaluate) — source de vérité unique.
Coupables seulement par l'utilisateur (AI_AGENT_GUARDS=0). Le fichier STOP coupe toute nouvelle entrée.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ORDERFLOW = Path(__file__).resolve().parents[2] / "orderflow"
if str(_ORDERFLOW) not in sys.path:
    sys.path.insert(0, str(_ORDERFLOW))
from orderflow.strategy.risk_guards import AcctState, evaluate  # noqa: E402

from .config import Settings  # noqa: E402
from .memory import Memory, utc_day  # noqa: E402


def roll_day(mem: Memory, equity: float) -> dict:
    """Mémorise l'equity du début de jour UTC (base des stops/objectifs journaliers)."""
    st = mem.state()
    today = utc_day()
    if st.get("day") != today:
        st.update(day=today, day_start_equity=equity, cost_usd_today=0.0, new_orders_hour={})
        mem.save_state(st)
    return st


def consec_losses_today(mem: Memory) -> int:
    today = utc_day()
    closed = sorted((t for t in mem.trades().values() if t.get("status") == "closed"
                     and str(t.get("closed_at", "")).startswith(today)), key=lambda t: t["closed_at"])
    n = 0
    for t in closed:
        n = n + 1 if t.get("pnl_usd", 0) < 0 else 0
    return n


def entry_block(s: Settings, mem: Memory, equity: float, n_open_own: int, hour_key: str) -> str:
    """Raison de blocage d'une NOUVELLE entrée ('' = autorisé)."""
    if s.stop_file.exists():
        return "STOP : fichier d'arrêt présent (kill-switch utilisateur)"
    if not s.guards:
        return ""
    st = roll_day(mem, equity)
    if n_open_own >= s.max_open:
        return f"BLOCK_MAX_OPEN : {n_open_own} positions/ordres ouverts (max {s.max_open})"
    acct = AcctState(equity=equity, day_start_equity=float(st.get("day_start_equity", equity)),
                     consec_losses=consec_losses_today(mem), open_positions=n_open_own,
                     cluster_positions_hour=int(st.get("new_orders_hour", {}).get(hour_key, 0)))
    _, reason = evaluate(acct, s.daily_stop_pct, s.daily_target_pct, s.loss_streak_max, 2)
    return reason


def count_new_order(mem: Memory, hour_key: str) -> None:
    st = mem.state()
    hours = st.get("new_orders_hour", {})
    hours = {hour_key: hours.get(hour_key, 0) + 1}
    st["new_orders_hour"] = hours
    mem.save_state(st)
