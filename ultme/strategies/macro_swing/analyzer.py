"""
MACRO SWING v1 — Analyseur de setup.
Produit : entrée, SL, TP, sizing pour chaque instrument.
"""

from dataclasses import dataclass
from typing import Optional
from ultme.core.data_layer.market import trend_analysis


CONVICTION_RISK = {
    "HIGH":   0.03,   # 3 % du capital
    "MEDIUM": 0.02,   # 2 %
    "LOW":    0.01,   # 1 %
}

MIN_RR = 3.0          # R:R minimum accepté
SL_ATR_MULT = 1.5     # SL = 1.5 × ATR daily
TP_ATR_MULT = 7.5     # TP = 7.5 × ATR daily → R:R = 5:1
LIMIT_RETRACE = 0.3   # Entrée limite = 0.3 × ATR en faveur (retracement)

INSTRUMENTS = ["EURUSD", "USDJPY", "XAUUSD"]


@dataclass
class Setup:
    symbol:      str
    direction:   str          # BUY | SELL
    conviction:  str          # HIGH | MEDIUM | LOW
    entry:       float        # prix d'entrée (marché ou limite)
    sl:          float        # stop loss
    tp:          float        # take profit
    rr:          float        # R:R réel
    risk_pct:    float        # % du capital à risquer
    reason:      str
    order_type:  str = "MARKET"   # MARKET | LIMIT


def compute_setup(symbol: str, balance: float, use_limit: bool = False) -> Optional[Setup]:
    """
    Calcule un setup complet pour un instrument.

    use_limit=True : ordre limite 0.3×ATR en faveur (meilleur prix, R:R amélioré).
    use_limit=False : ordre marché (exécution immédiate, certaine).
    """
    analysis = trend_analysis(symbol)

    if analysis["direction"] == "FLAT":
        return None

    direction  = analysis["direction"]
    conviction = analysis["conviction"]
    close      = analysis["close"]
    atr        = analysis["atr_daily"]

    if atr <= 0:
        return None

    # Prix d'entrée : marché ou limite retracée
    if use_limit:
        retrace = atr * LIMIT_RETRACE
        entry = close - retrace if direction == "BUY" else close + retrace
        order_type = "LIMIT"
    else:
        entry = close
        order_type = "MARKET"

    sl_dist = atr * SL_ATR_MULT
    tp_dist = atr * TP_ATR_MULT

    if direction == "BUY":
        sl = entry - sl_dist
        tp = entry + tp_dist
    else:
        sl = entry + sl_dist
        tp = entry - tp_dist

    rr = tp_dist / sl_dist

    if rr < MIN_RR:
        return None

    risk_pct = CONVICTION_RISK.get(conviction, 0.01)

    decimals = 3 if "JPY" in symbol else (1 if "XAU" in symbol else 5)
    return Setup(
        symbol=symbol,
        direction=direction,
        conviction=conviction,
        entry=round(entry, decimals),
        sl=round(sl, decimals),
        tp=round(tp, decimals),
        rr=round(rr, 2),
        risk_pct=risk_pct,
        reason=analysis["reason"],
        order_type=order_type,
    )


def calc_lot_size(
    balance: float,
    risk_pct: float,
    entry: float,
    sl: float,
    symbol: str,
) -> float:
    """
    Calcule la taille de lot en fonction du risque.
    Formule : Lots = (balance × risk%) / (sl_pips × pip_value)
    """
    risk_usd = balance * risk_pct
    sl_dist  = abs(entry - sl)

    # Valeur approximative d'un lot selon l'instrument
    # (sera affinée quand l'API confirme les tailles de contrats)
    pip_values = {
        "EURUSDm": 10.0,   # 1 pip = 10$ pour 1 lot standard
        "USDJPYm": 9.0,
        "XAUUSDm": 100.0,  # or : 1 pip = $1 × 100
        "EURUSD":  10.0,
        "USDJPY":  9.0,
        "XAUUSD":  100.0,
    }
    pip_value = pip_values.get(symbol, 10.0)

    # sl_dist en unités de prix → convertir en pips
    if "JPY" in symbol:
        sl_pips = sl_dist * 100   # 1 pip = 0.01 pour JPY
    elif "XAU" in symbol or "GC" in symbol:
        sl_pips = sl_dist * 10    # 1 pip = 0.1 pour l'or
    else:
        sl_pips = sl_dist * 10000  # 1 pip = 0.0001 pour EUR/USD etc.

    if sl_pips <= 0:
        return 0.01

    lots = risk_usd / (sl_pips * pip_value)
    # Arrondir au 0.01 lot minimum
    lots = max(0.01, round(lots / 0.01) * 0.01)
    # Plafond à 1 lot pour le compte démo $20
    lots = min(lots, 1.0)

    return lots


def scan_all(balance: float, use_limit: bool = False) -> list[Setup]:
    """Scanne tous les instruments et retourne les setups valides."""
    setups = []
    for sym in INSTRUMENTS:
        setup = compute_setup(sym, balance, use_limit=use_limit)
        if setup:
            setups.append(setup)
    # Trier par conviction (HIGH en premier)
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    setups.sort(key=lambda s: order.get(s.conviction, 3))
    return setups
