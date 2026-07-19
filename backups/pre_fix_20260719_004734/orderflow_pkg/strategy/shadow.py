"""Mesure SHADOW des tactiques VOLONTAIREMENT écartées du moteur d'entrée (ancrage honnête, Zone 1).

Le cœur mesuré pilote l'exécution (entrée −0.70 ATR, TP FIX 1R, SL distal). Mais on NE JETTE PAS les
tactiques que la mesure disait perdantes : on les capture en contrefactuel à chaque setup pour les
RÉSOUDRE plus tard (shadow_resolve) et re-vérifier honnêtement. Elles ne pilotent JAMAIS un ordre.

Tactiques mesurées : gros R:R (2R/3R), entrée marché / −0.35 ATR (vs −0.70), BE 1R, trailing, partiel,
killzones/sessions, news-sizing, breaker/mitigation-block. Fonctions PURES.
"""
from __future__ import annotations


def killzone_session(hour_utc: int) -> tuple[str, str]:
    """(killzone, session) approximés en UTC. Les cours disent les killzones inutiles en swing → on MESURE."""
    if 6 <= hour_utc < 9:
        kz = "london_kz"
    elif 12 <= hour_utc < 15:
        kz = "ny_kz"
    else:
        kz = "none"
    if 23 <= hour_utc or hour_utc < 7:
        sess = "asia"
    elif 7 <= hour_utc < 12:
        sess = "london"
    elif 12 <= hour_utc < 16:
        sess = "overlap"
    else:
        sess = "newyork"
    return kz, sess


def build_variants(entry: float, sl: float, atr: float, direction: int, hour_utc: int,
                   news_flag: float = 0.0) -> dict:
    """Contrefactuels d'une entrée. direction 1 long / -1 short. Résolus par OHLC plus tard."""
    d = direction
    risk = abs(entry - sl)
    proximal_top = entry + d * 0.70 * atr   # remonte vers la proximal (entry = proximal − 0.70 ATR)
    variants = {
        # gros R:R (mesuré perdant → on re-mesure)
        "tp_1r": round(entry + d * risk, 8),
        "tp_2r": round(entry + d * 2 * risk, 8),
        "tp_3r": round(entry + d * 3 * risk, 8),
        # placement d'entrée (mesuré : −0.70 ATR domine ; on re-mesure marché / −0.35)
        "entry_market": round(proximal_top, 8),
        "entry_035": round(proximal_top - d * 0.35 * atr, 8),
        "entry_070": round(entry, 8),
        # gestion (mesurée perdante : BE/trailing/partiel → flags à évaluer à la résolution)
        "eval_be_1r": True,
        "eval_trailing": True,
        "eval_partial_1r": True,
        # timing (killzones/sessions — mesuré neutre/nul en swing)
        "killzone": killzone_session(hour_utc)[0],
        "session": killzone_session(hour_utc)[1],
        # news-sizing (mesuré mirage → on trace le flag, jamais on ne size dessus)
        "news_flag": news_flag,
    }
    return variants
