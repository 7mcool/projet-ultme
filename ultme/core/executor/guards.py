"""
Circuit-breakers de compte — non contournables.
Chaque garde vérifie avant chaque ordre.
"""

import math
import os
import sqlite3
from datetime import date, datetime
from loguru import logger


DB_PATH = os.getenv("DB_PATH", "./data/ultme.db")

MAX_DAILY_DD_PCT        = float(os.getenv("MAX_DAILY_DD_PCT",        "5.0"))
MAX_CONSECUTIVE_LOSSES  = int(os.getenv("MAX_CONSECUTIVE_LOSSES",    "3"))
MAX_RISK_PER_TRADE_PCT  = float(os.getenv("MAX_RISK_PER_TRADE_PCT",  "60.0"))
# Risque portefeuille total (toutes positions ouvertes + nouveau trade)
MAX_PORTFOLIO_RISK_PCT  = float(os.getenv("MAX_PORTFOLIO_RISK_PCT",  "120.0"))
# Garde de securite absolu (nb positions) — seulement limite extreme
MAX_SIMULTANEOUS_POS    = int(os.getenv("MAX_SIMULTANEOUS_POS",      "10"))
ALLOW_REAL_TRADING      = os.getenv("ALLOW_REAL_TRADING", "false").lower() == "true"


def _db():
    os.makedirs(os.path.dirname(DB_PATH) if os.path.dirname(DB_PATH) else ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS daily_stats (
            trade_date  TEXT PRIMARY KEY,
            start_bal   REAL,
            current_bal REAL,
            n_trades    INTEGER DEFAULT 0,
            n_losses    INTEGER DEFAULT 0,
            consec_loss INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    return conn


def check_all(
    balance: float,
    open_positions: int,
    risk_pct: float,
    env: str = "demo",
    portfolio_risk_pct: float = 0.0,
) -> tuple[bool, str]:
    """
    Vérifie tous les garde-fous avant de placer un ordre.
    Retourne (ok: bool, raison: str).

    portfolio_risk_pct : risque total portefeuille cumulé (positions existantes + ce trade),
                         exprimé en % du capital. 0 = pas de tracking.

    Les checks de risque en % (par trade et portefeuille) ne s'appliquent qu'en réel :
    sur un compte démo $20, le minimum de 0.01 lot dépasse systématiquement les seuils —
    ce serait bloquer toute expérimentation. Le seul guard non contournable est
    ALLOW_REAL_TRADING pour le compte réel.
    """

    if env == "real" and not ALLOW_REAL_TRADING:
        return False, "ALLOW_REAL_TRADING=false — passage réel non autorisé"

    # Guard non-fini : s'applique toujours (démo et réel).
    # portfolio_risk_usd = inf est positionné par session_monitor quand une position
    # ouverte n'a pas de SL valide — doit bloquer même en démo.
    if not math.isfinite(risk_pct) or not math.isfinite(portfolio_risk_pct):
        return False, "risque non calculable (inf/nan) — ordre bloqué"

    # Guards de risque en % : uniquement pour le compte réel
    if env == "real":
        if risk_pct > MAX_RISK_PER_TRADE_PCT:
            return False, (
                f"Risque trade {risk_pct:.1f}% > max {MAX_RISK_PER_TRADE_PCT}% par trade"
            )
        if portfolio_risk_pct > 0 and portfolio_risk_pct > MAX_PORTFOLIO_RISK_PCT:
            return False, (
                f"Risque portefeuille {portfolio_risk_pct:.1f}% > max {MAX_PORTFOLIO_RISK_PCT}% "
                f"-- attendre cloture d'une position ou augmentation du capital"
            )
    else:
        # Demo : log informatif seulement, jamais bloquant
        if risk_pct > MAX_RISK_PER_TRADE_PCT:
            logger.warning(f"[DEMO] Risque trade {risk_pct:.1f}% dépasse seuil réel ({MAX_RISK_PER_TRADE_PCT}%) — OK en démo")

    if open_positions >= MAX_SIMULTANEOUS_POS:
        return False, f"Plafond absolu atteint ({MAX_SIMULTANEOUS_POS} positions)"

    today = str(date.today())
    conn  = _db()
    row   = conn.execute(
        "SELECT start_bal, current_bal, consec_loss FROM daily_stats WHERE trade_date=?",
        (today,)
    ).fetchone()

    if row:
        start_bal, current_bal, consec_loss = row
        if start_bal > 0:
            dd_pct = (start_bal - balance) / start_bal * 100
            if dd_pct >= MAX_DAILY_DD_PCT:
                conn.close()
                return False, f"DD journalier -{dd_pct:.1f}% ≥ limite -{MAX_DAILY_DD_PCT}%"
        if consec_loss >= MAX_CONSECUTIVE_LOSSES:
            conn.close()
            return False, f"{consec_loss} pertes consécutives — pause 1h requise"

    conn.close()
    return True, "OK"


def record_trade_start(balance: float):
    """Enregistre le solde de début de journée."""
    today = str(date.today())
    conn  = _db()
    existing = conn.execute(
        "SELECT start_bal FROM daily_stats WHERE trade_date=?", (today,)
    ).fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO daily_stats (trade_date, start_bal, current_bal) VALUES (?, ?, ?)",
            (today, balance, balance)
        )
        conn.commit()
    conn.close()


def record_trade_result(won: bool, new_balance: float):
    """Met à jour les stats après clôture d'un trade."""
    today = str(date.today())
    conn  = _db()
    row   = conn.execute(
        "SELECT n_trades, n_losses, consec_loss FROM daily_stats WHERE trade_date=?",
        (today,)
    ).fetchone()

    if row:
        n, nl, cl = row
        new_cl = 0 if won else cl + 1
        new_nl = nl if won else nl + 1
        conn.execute(
            """UPDATE daily_stats
               SET n_trades=?, n_losses=?, consec_loss=?, current_bal=?
               WHERE trade_date=?""",
            (n + 1, new_nl, new_cl, new_balance, today)
        )
    else:
        conn.execute(
            "INSERT INTO daily_stats VALUES (?,?,?,?,?,?)",
            (today, new_balance, new_balance, 1, 0 if won else 1, 0 if won else 1)
        )
    conn.commit()
    conn.close()
    logger.info(f"Trade {'WIN' if won else 'LOSS'} enregistré — balance={new_balance}")
