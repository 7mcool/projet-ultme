"""Garde-fous compte de la charte, appliqués par le CODE avant tout NOUVEL ordre (jamais pour fermer).

Réutilise la fonction du cerveau OMNI (orderflow.strategy.risk_guards.evaluate) — source de vérité unique.
Comme l'EA (garde-fous calculés sur SES seuls trades), le P&L du jour est celui de l'agent, pas celui du
compte partagé avec l'EA OMNI et le manuel. Un arrêt journalier (−2 % / +1 %) reste verrouillé jusqu'au
lendemain. Coupables seulement par l'utilisateur (AI_AGENT_GUARDS=0) ; STOP et CLOSE_ALL.txt s'appliquent
toujours.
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

# Raisons qui doivent aussi annuler les ordres en attente de l'agent (un ordre limite ne doit pas
# devenir une nouvelle entrée après un arrêt).
HALT_PREFIXES = ("STOP", "CLOSE_ALL", "BLOCK_DAILY_LOSS", "BLOCK_DAILY_TARGET", "BLOCK_LOSS_STREAK")


def close_all_requested(s: Settings) -> bool:
    """Arrêt d'urgence existant du projet : Common/Files/CLOSE_ALL.txt contenant 1 (« ferme tout, n'ouvre rien »)."""
    try:
        with open(f"{s.common_files}/CLOSE_ALL.txt", encoding="utf-8-sig", errors="ignore") as f:
            return f.read().strip().startswith("1")
    except OSError:
        return False


def _floating(positions: list[dict]) -> float:
    return sum(float(p.get("profit") or 0.0) + float(p.get("swap") or 0.0) for p in positions)


def roll_day(mem: Memory, equity: float, positions: list[dict] | None = None) -> dict:
    """Mémorise l'equity et le flottant de l'agent au début du jour UTC ; efface l'arrêt de la veille.
    Le flottant de départ sert à ne compter que le P&L fait AUJOURD'HUI par les positions de la veille."""
    st = mem.state()
    today = utc_day()
    if st.get("day") != today:
        st.update(day=today, day_start_equity=equity, day_start_floating=_floating(positions or []),
                  new_orders_hour={}, halted_day=None, halted_reason=None)
        mem.save_state(st)
    return st


def own_day_pnl(mem: Memory, positions: list[dict]) -> float:
    """P&L du jour de l'agent seul : clôturé aujourd'hui + flottant actuel − flottant au début du jour."""
    today = utc_day()
    closed = sum(float(t.get("pnl_usd") or 0.0) for t in mem.trades().values()
                 if t.get("status") == "closed" and str(t.get("closed_at", "")).startswith(today))
    start_floating = float(mem.state().get("day_start_floating") or 0.0)
    return closed + _floating(positions) - start_floating


def consec_losses_today(mem: Memory) -> int:
    today = utc_day()
    closed = sorted((t for t in mem.trades().values() if t.get("status") == "closed"
                     and str(t.get("closed_at", "")).startswith(today)), key=lambda t: t["closed_at"])
    n = 0
    for t in closed:
        n = n + 1 if t.get("pnl_usd", 0) < 0 else 0
    return n


def entry_block(s: Settings, mem: Memory, acct: dict, hour_key: str) -> str:
    """Raison de blocage d'une NOUVELLE entrée ('' = autorisé). `acct` = réponse 'account' du pont."""
    if s.stop_file.exists():
        return "STOP : fichier d'arrêt présent (kill-switch utilisateur)"
    if close_all_requested(s):
        return "CLOSE_ALL : arrêt d'urgence (CLOSE_ALL.txt=1), aucune entrée"
    if not s.guards:
        return ""
    equity = float(acct["account"]["equity"])
    positions, orders = acct.get("positions", []), acct.get("orders", [])
    st = roll_day(mem, equity, positions)
    if st.get("halted_day") == utc_day() and st.get("halted_reason"):
        return f"{st['halted_reason']} (verrouillé jusqu'à demain)"
    n_open = len(positions) + len(orders)
    start = float(st.get("day_start_equity", equity))
    agent_equity = start + own_day_pnl(mem, positions)
    state = AcctState(equity=agent_equity, day_start_equity=start, consec_losses=consec_losses_today(mem),
                      open_positions=n_open,
                      cluster_positions_hour=int(st.get("new_orders_hour", {}).get(hour_key, 0)))
    _, reason = evaluate(state, s.daily_stop_pct, s.daily_target_pct, s.loss_streak_max, 2)
    if reason in ("BLOCK_DAILY_LOSS", "BLOCK_DAILY_TARGET"):
        st = mem.state()
        st.update(halted_day=utc_day(), halted_reason=reason)
        mem.save_state(st)
    if reason:                                   # un arrêt prime sur le plafond de positions
        return reason
    if n_open >= s.max_open:
        return f"BLOCK_MAX_OPEN : {n_open} positions/ordres ouverts (max {s.max_open})"
    return ""


def count_new_order(mem: Memory, hour_key: str) -> None:
    st = mem.state()
    hours = st.get("new_orders_hour", {})
    st["new_orders_hour"] = {hour_key: hours.get(hour_key, 0) + 1}
    mem.save_state(st)
