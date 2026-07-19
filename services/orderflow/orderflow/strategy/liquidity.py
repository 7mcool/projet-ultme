"""Liquidité — PUR. Equal highs/lows + détection de sweep. SHADOW (édge non prouvé) : annote, ne bloque pas seul.

Cours (DEEP_FORMATION_SMC_ICT §4) :
- equal highs/lows / PDH-PDL = liquidité potentielle.
- sweep = fausse cassure : la mèche TRAVERSE le niveau PUIS le prix clôture AU-DELÀ (réintégration),
  puis on cherche un CHoCH/displacement → entrée. On ne peut PAS anticiper la manipulation, seulement la constater.
"""
from __future__ import annotations

from .types import Bar, Swing


def equal_levels(swings: list[Swing], kind: str, tol: float) -> list[float]:
    """Niveaux d'egal high/low : pivots du même type à moins de `tol` (prix absolu) l'un de l'autre."""
    pts = [s.price for s in swings if s.kind == kind]
    out: list[float] = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if abs(pts[i] - pts[j]) <= tol:
                out.append((pts[i] + pts[j]) / 2.0)
    return out


def detect_sweep(bars: list[Bar], level: float, direction: int) -> bool:
    """Sweep récent d'un niveau : la mèche d'une bougie TRAVERSE `level`, puis clôture réintègre AU-DELÀ.
    direction 1 = sweep d'un LOW (mèche EN-DESSOUS de `level`, close AU-DESSUS = rejet haussier → setup long après),
    -1 = sweep d'un HIGH (mèche au-dessus, close en-dessous → setup short). On regarde les dernières bougies closes.
    (Le code ci-dessous fait foi : dir 1 teste b.low<level & b.close>level ; l'ancien docstring était inversé.)"""
    for b in bars[-5:]:
        if direction > 0:
            # sweep d'un low sous `level` puis réintégration au-dessus → carburant haussier
            if b.low < level and b.close > level:
                return True
        else:
            if b.high > level and b.close < level:
                return True
    return False


def swept_before_zone(bars: list[Bar], zone_lo: float, zone_hi: float, direction: int) -> bool:
    """Un niveau de liquidité a-t-il été balayé juste avant/à l'entrée dans la zone ?
    Approx : sur les dernières bougies, une mèche a dépassé la zone du côté du stop puis réintégré."""
    ref = zone_lo if direction > 0 else zone_hi
    return detect_sweep(bars, ref, direction)
