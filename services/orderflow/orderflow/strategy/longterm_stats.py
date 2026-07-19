"""Agrégats LONG TERME du digest — lecture SEULE sur le pool Postgres (audit COOL #3/#6).

Volontairement DÉCOUPLÉ de storage.py : ces fonctions ne modifient RIEN au schéma ni aux méthodes
existantes (elles ne font que des SELECT). Elles ajoutent au digest ce qui manquait pour piloter le
LONG TERME : drawdown mesuré, répartition des clôtures (TP/SL/autre — discipline dérivée des données),
et la perf MENSUELLE. Le `close_type` est dérivé À LA VOLÉE (exit vs tp/sl) — aucune colonne requise.

Fidèle à la charte : on MESURE, on ne décide rien. Miroir SQL de longterm.classify_close.
"""
from __future__ import annotations

from . import longterm

# Tolérance relative (distance entrée→niveau) pour classer une clôture au TP ou au SL.
_TOL = 0.15


async def digest_longterm(pool, days: int = 1) -> dict | None:
    """DD max (en R) + répartition des clôtures sur N jours. None si pas de pool.

    close_type dérivé dans la requête : TARGET si la sortie touche ~le TP, STOP si ~le SL, sinon OTHER
    (inclut les lignes auto-guéries sans entry/sl). Le DD est calculé en Python sur la séquence
    ordonnée des R via longterm.max_drawdown_r (une seule source de vérité).
    """
    if pool is None:
        return None
    async with pool.acquire() as con:
        row = await con.fetchrow(
            "SELECT count(*) n, "
            f" count(*) FILTER (WHERE tp IS NOT NULL AND entry IS NOT NULL "
            f"   AND abs(exit_price - tp) <= {_TOL}*abs(tp - entry)) n_target, "
            f" count(*) FILTER (WHERE sl IS NOT NULL AND entry IS NOT NULL "
            f"   AND abs(exit_price - sl) <= {_TOL}*abs(sl - entry)) n_stop "
            "FROM omni_trades WHERE status='CLOSED' "
            "AND closed_at > now() - ($1||' days')::interval",
            str(days))
        d = dict(row) if row else {"n": 0, "n_target": 0, "n_stop": 0}
        n = int(d.get("n") or 0)
        d["n_other"] = max(0, n - int(d.get("n_target") or 0) - int(d.get("n_stop") or 0))
        seq = await con.fetch(
            "SELECT result_r FROM omni_trades WHERE status='CLOSED' "
            "AND closed_at > now() - ($1||' days')::interval AND result_r IS NOT NULL "
            "ORDER BY closed_at", str(days))
        d["max_dd_r"] = longterm.max_drawdown_r([float(r["result_r"]) for r in seq])
        return d


async def digest_calendar(pool, months: int = 6) -> list[dict]:
    """Perf MENSUELLE des trades zone clôturés : par mois → n, wins, total_r, profit. [] si pas de pool."""
    if pool is None:
        return []
    async with pool.acquire() as con:
        rows = await con.fetch(
            "SELECT to_char(date_trunc('month', closed_at),'YYYY-MM') mois, "
            " count(*) n, count(*) FILTER (WHERE result_r>0) wins, "
            " coalesce(sum(result_r),0) total_r, coalesce(sum(profit),0) profit "
            "FROM omni_trades WHERE status='CLOSED' "
            "AND closed_at > now() - ($1||' months')::interval "
            "GROUP BY 1 ORDER BY 1", str(months))
        return [dict(r) for r in rows]
