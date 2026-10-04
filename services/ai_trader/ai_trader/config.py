"""Configuration — fixée A PRIORI (2026-10-04), jamais réglée en regardant le rapport.

Ancrage honnête : modifier ces valeurs APRÈS avoir lu les résultats = surajustement. Tout changement
se note dans le README (date + raison) et doit repartir sur un état neuf pour que le « live » reste lisible.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Instrument:
    name: str        # nom lisible (= nom MT5 sans le suffixe Exness « m »)
    klass: str       # "crypto" | "fx" | "metal"
    provider: str    # "binance" | "yahoo"
    ticker: str      # symbole côté fournisseur


# Les 11 instruments de la charte (7 majors forex + or + argent + BTC + ETH).
# Or/argent : futures COMEX (GC=F/SI=F) faute de spot gratuit — proxy fidèle en H1, pas identique au CFD.
UNIVERSE: tuple[Instrument, ...] = (
    Instrument("BTCUSD", "crypto", "binance", "BTCUSDT"),
    Instrument("ETHUSD", "crypto", "binance", "ETHUSDT"),
    Instrument("EURUSD", "fx", "yahoo", "EURUSD=X"),
    Instrument("GBPUSD", "fx", "yahoo", "GBPUSD=X"),
    Instrument("USDJPY", "fx", "yahoo", "JPY=X"),
    Instrument("AUDUSD", "fx", "yahoo", "AUDUSD=X"),
    Instrument("NZDUSD", "fx", "yahoo", "NZDUSD=X"),
    Instrument("USDCAD", "fx", "yahoo", "CAD=X"),
    Instrument("USDCHF", "fx", "yahoo", "CHF=X"),
    Instrument("XAUUSD", "metal", "yahoo", "GC=F"),
    Instrument("XAGUSD", "metal", "yahoo", "SI=F"),
)
NAMES: tuple[str, ...] = tuple(i.name for i in UNIVERSE)
BY_NAME: dict[str, Instrument] = {i.name: i for i in UNIVERSE}


@dataclass(frozen=True, slots=True)
class Style:
    """Une façon de trader que l'IA peut choisir librement. Sortie = triple barrière :
    SL à k_sl·ATR, TP à rr·k_sl·ATR, sinon sortie au prix de clôture après `horizon` bougies."""
    name: str
    k_sl: float
    rr: float
    horizon: int


STYLES: tuple[Style, ...] = (
    Style("court_1R", 1.0, 1.0, 12),
    Style("charte_1R", 1.5, 1.0, 24),     # le plus proche de la charte : TP fixe 1R
    Style("large_1R", 2.5, 1.0, 48),
    Style("swing_2R", 1.5, 2.0, 48),      # gros R:R = mesuré perdant par le passé → re-vérifié (Zone 1)
)
STYLE_BY_NAME: dict[str, Style] = {s.name: s for s in STYLES}

TF_MS = 3_600_000            # H1
ATR_N = 14
WARMUP = 250                 # bougies d'historique avant la 1re décision (indicateurs + biais H4/D1)

# Apprentissage en ligne (SGD à pas constant = mémoire glissante → colle au PRÉSENT).
LR = 0.01
L2 = 1e-4
FEATURE_CLIP = 4.0

# Décision
EDGE_MIN_R = 0.05            # espérance NETTE prédite minimale (en R) pour agir
QUALIFY_N = 30               # trades shadow avant de juger un style (exploration libre avant)
SCORE_ALPHA = 0.05           # mémoire du score shadow ≈ 20 derniers trades (le présent)

# Compte paper
START_EQUITY = 10_000.0
RISK_PCT = 0.5               # risque ÉGAL par trade (charte : 0.5–1 %, jamais modulé sur conviction)

# Coûts aller-retour (spread + glissement), en points de base du prix — volontairement prudents.
COST_BPS: dict[str, float] = {"crypto": 10.0, "fx": 1.5, "metal": 3.0}

# Garde-fous compte (charte) — actifs par défaut ; l'utilisateur seul peut les couper.
DAILY_STOP_PCT = 2.0
DAILY_TARGET_PCT = 1.0
LOSS_STREAK_MAX = 3
MAX_NEW_PER_HOUR = 2         # cluster cap
MAX_OPEN = 2                 # ~2 positions / 2R simultanés


def guards_enabled() -> bool:
    return os.environ.get("AI_TRADER_GUARDS", "1").strip() not in ("0", "false", "off", "no")
