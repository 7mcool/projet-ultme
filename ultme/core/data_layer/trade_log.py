"""
Logging SQLite des trades ULTME.
Schéma : data/ultme.db → table trades
"""
import sqlite3
import os
from datetime import datetime, timezone
from loguru import logger

DB_PATH = os.getenv("ULTME_DB", "data/ultme.db")

_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS trades (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_open     TEXT    NOT NULL,
    ts_close    TEXT,
    symbol      TEXT    NOT NULL,
    direction   TEXT    NOT NULL,
    entry       REAL,
    sl          REAL,
    tp          REAL,
    lots        REAL,
    order_type  TEXT    DEFAULT 'MARKET',
    conviction  TEXT    DEFAULT 'Medium',
    strategy    TEXT    DEFAULT 'MACRO',
    mode        TEXT    DEFAULT 'normal',
    status      TEXT    DEFAULT 'open',
    pnl_usd     REAL,
    r_achieved  REAL,
    notes       TEXT
);
"""


def _conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH) if os.path.dirname(DB_PATH) else "data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(_CREATE_SQL)
    conn.commit()
    return conn


def log_open(
    symbol: str,
    direction: str,
    entry: float,
    sl: float,
    tp: float,
    lots: float,
    order_type: str = "MARKET",
    conviction: str = "Medium",
    strategy: str = "MACRO",
    mode: str = "normal",
) -> int:
    """Insère un trade ouvert, retourne son id."""
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO trades "
            "(ts_open, symbol, direction, entry, sl, tp, lots, order_type, conviction, strategy, mode) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                datetime.now(timezone.utc).isoformat(),
                symbol, direction, entry, sl, tp, lots,
                order_type, conviction, strategy, mode,
            ),
        )
        trade_id = cur.lastrowid
    logger.debug(f"[DB] Trade #{trade_id} ouvert : {symbol} {direction} @ {entry}")
    return trade_id


def log_close(symbol: str, entry: float, pnl_usd: float, r_achieved: float = 0.0, notes: str = ""):
    """Marque le dernier trade ouvert sur ce symbole comme fermé."""
    with _conn() as conn:
        conn.execute(
            "UPDATE trades SET status='closed', ts_close=?, pnl_usd=?, r_achieved=?, notes=? "
            "WHERE symbol=? AND ABS(entry-?)< 0.0001 AND status='open' "
            "ORDER BY id DESC LIMIT 1",
            (
                datetime.now(timezone.utc).isoformat(),
                pnl_usd, r_achieved, notes,
                symbol, entry,
            ),
        )
    logger.debug(f"[DB] Trade fermé : {symbol} PnL=${pnl_usd:.2f} r={r_achieved:.2f}R")


def get_stats() -> dict:
    """Retourne statistiques basiques."""
    with _conn() as conn:
        cur = conn.execute(
            "SELECT COUNT(*), SUM(pnl_usd), "
            "SUM(CASE WHEN pnl_usd>0 THEN 1 ELSE 0 END) "
            "FROM trades WHERE status='closed'"
        )
        row = cur.fetchone()
    total = row[0] or 0
    pnl   = row[1] or 0.0
    wins  = row[2] or 0
    return {"trades": total, "pnl_usd": pnl, "wins": wins, "winrate": wins / total if total else 0}
