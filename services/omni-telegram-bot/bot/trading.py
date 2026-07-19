"""Lecture SEULE de la base de trading OMNI (forward_trades) pour le tableau de bord.

Aucune ecriture, aucune action : on lit et on presente. Les vraies actions (fermer une
position, changer le risque) viendront plus tard, via un pont de commande vers l'EA + confirmation.
"""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from .config import settings

_engine: AsyncEngine | None = None

REASON_FR = {
    "NO_SIGNAL": "aucune configuration valable",
    "OBS_SIGNAL": "signal observé (shadow, pas d'ordre)",
    "DIAG_NO_ORDER": "diagnostic, pas d'ordre",
    "OBS_LOT_OR_MARGIN": "shadow : lot/marge insuffisants",
    "ENTER_BUY": "ACHAT ouvert",
    "ENTER_SELL": "VENTE ouverte",
    "CLOSE": "position fermée",
    "BLOCK_MTF_CONTRA": "contre-tendance des unités de temps",
    "BLOCK_NO_OB": "pas de zone validée (achat/vente)",
    "BLOCK_DAILY_LOSS": "sécurité : perte du jour atteinte",
    "BLOCK_DRAWDOWN": "sécurité : baisse maximale atteinte",
    "BLOCK_LOSS_STREAK": "sécurité : trop de pertes de suite",
    "BLOCK_MAX_TRADES": "sécurité : nombre max de trades atteint",
    "BLOCK_EXPOSURE": "sécurité : exposition maximale",
    "BLOCK_POSITION_OPEN": "déjà une position ouverte sur la paire",
    "SPREAD_TOO_HIGH": "spread trop élevé",
    "REGIME_PAUSE": "marché en pause",
    "LOT_OR_MARGIN": "lot trop petit ou marge insuffisante",
    "GLOBAL_SL_HALT": "arrêt global de sécurité",
}


def reason_fr(code: str) -> str:
    return REASON_FR.get(code or "", (code or "").lower())


def available() -> bool:
    return bool(settings.trading_database_url)


def _get_engine() -> AsyncEngine | None:
    global _engine
    if not settings.trading_database_url:
        return None
    if _engine is None:
        _engine = create_async_engine(settings.trading_database_url, echo=False, pool_pre_ping=True)
    return _engine


async def _rows(sql: str, params: dict | None = None) -> list[dict]:
    eng = _get_engine()
    if eng is None:
        return []
    async with eng.connect() as c:
        res = await c.execute(text(sql), params or {})
        return [dict(r) for r in res.mappings().all()]


async def dashboard() -> dict | None:
    if not available():
        return None
    agg = await _rows(
        """
        SELECT
          count(*) FILTER (WHERE reason LIKE 'ENTER%')                    AS entered,
          count(*) FILTER (WHERE reason='CLOSE')                          AS closed,
          count(*) FILTER (WHERE reason='CLOSE' AND profit>0)             AS wins,
          coalesce(round(sum(profit) FILTER (WHERE reason='CLOSE')::numeric,2),0) AS pnl24
        FROM forward_trades WHERE ingest_at >= now()-interval '24 hours'
        """
    )
    alltime = await _rows(
        "SELECT coalesce(round(sum(profit) FILTER (WHERE reason='CLOSE')::numeric,2),0) AS cum,"
        " max(ingest_at) AS last_ingest FROM forward_trades"
    )
    a = agg[0] if agg else {}
    b = alltime[0] if alltime else {}
    return {
        "entered": a.get("entered", 0),
        "closed": a.get("closed", 0),
        "wins": a.get("wins", 0),
        "pnl24": a.get("pnl24", 0),
        "cumulative": b.get("cum", 0),
        "last_ingest": b.get("last_ingest"),
    }


async def recent_entries(limit: int = 8) -> list[dict]:
    return await _rows(
        """
        SELECT dt, symbol, dir, entry, sl, tp, lot, risk_pct, reason
        FROM forward_trades
        WHERE reason LIKE 'ENTER%'
        ORDER BY dt DESC LIMIT :lim
        """,
        {"lim": limit},
    )


async def recent_closes(limit: int = 8) -> list[dict]:
    return await _rows(
        """
        SELECT dt, symbol, exit_reason, profit, exit_price
        FROM forward_trades
        WHERE reason='CLOSE'
        ORDER BY dt DESC LIMIT :lim
        """,
        {"lim": limit},
    )


async def signals(limit: int = 10) -> list[dict]:
    return await _rows(
        """
        SELECT dt, symbol, dir, reason, ai_verdict, ai_note
        FROM forward_trades
        ORDER BY ingest_at DESC LIMIT :lim
        """,
        {"lim": limit},
    )


async def system() -> dict | None:
    if not available():
        return None
    counts = await _rows(
        """
        SELECT reason, count(*) AS n
        FROM forward_trades
        WHERE ingest_at >= now()-interval '24 hours'
        GROUP BY reason ORDER BY n DESC LIMIT 8
        """
    )
    last = await _rows("SELECT max(ingest_at) AS last_ingest FROM forward_trades")
    return {"last_ingest": last[0]["last_ingest"] if last else None, "counts": counts}


async def voice_snapshot() -> dict | None:
    """Résumé factuel du Shadow pour une restitution vocale courte."""
    if not available():
        return None
    try:
        rows = await _rows(
            """
            SELECT
              count(*) AS total,
              count(*) FILTER (WHERE created_at >= now()-interval '24 hours') AS new_24h,
              count(*) FILTER (WHERE status IN ('TP_HIT','SL_HIT','EXPIRED')) AS final,
              count(*) FILTER (WHERE status='PENDING_FILL') AS waiting_entry,
              count(*) FILTER (WHERE status='PENDING_MORE_BARS') AS observing,
              count(*) FILTER (WHERE ai_completed_at IS NOT NULL) AS ai_reviewed,
              max(created_at) AS latest
            FROM omni_setups
            """
        )
        legacy = await _rows(
            """
            SELECT
              count(*) FILTER (
                WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r IS NOT NULL
              ) AS resolved,
              round(
                (sum(result_r) FILTER (
                  WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r>0
                ))
                / nullif(-sum(result_r) FILTER (
                  WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r<0
                ),0),
                2
              ) AS profit_factor
            FROM shadow_outcomes
            """
        )
    except Exception:
        return None
    current = rows[0] if rows else {}
    historical = legacy[0] if legacy else {}
    return {**current, **historical}


async def source_health(limit: int = 8) -> list[dict]:
    """Dernier état des sources capturé avec chaque setup Shadow."""
    try:
        return await _rows(
            """
            SELECT DISTINCT ON (symbol)
              symbol,
              created_at,
              shadow #> '{synergy,source_status}' AS sources
            FROM omni_setups
            WHERE shadow #> '{synergy,source_status}' IS NOT NULL
            ORDER BY symbol, created_at DESC
            LIMIT :lim
            """,
            {"lim": limit},
        )
    except Exception:
        return []
