"""Points pivots journaliers — PUR. Enseignés dans les cours comme niveaux de réaction/objectifs.

Confluence : un POI proche d'un pivot est renforcé ; un pivot sert d'obstacle pour le TP (jamais viser
la liquidité opposée lointaine). Contexte/mesure, pas un signal seul.
"""
from __future__ import annotations

from .types import Bar


def classic(prev_high: float, prev_low: float, prev_close: float) -> dict:
    pp = (prev_high + prev_low + prev_close) / 3.0
    rng = prev_high - prev_low
    return {
        "PP": pp,
        "R1": 2 * pp - prev_low, "S1": 2 * pp - prev_high,
        "R2": pp + rng, "S2": pp - rng,
        "R3": prev_high + 2 * (pp - prev_low), "S3": prev_low - 2 * (prev_high - pp),
    }


def from_prev_day(d1_bars: list[Bar]) -> dict | None:
    """Pivots du jour à partir de la DERNIÈRE bougie D1 close (la veille)."""
    if len(d1_bars) < 1:
        return None
    b = d1_bars[-1]
    return classic(b.high, b.low, b.close)


def nearest(levels: dict, price: float) -> tuple[str, float, float]:
    """(nom, niveau, distance) du pivot le plus proche du prix."""
    best = min(levels.items(), key=lambda kv: abs(kv[1] - price))
    return best[0], best[1], abs(best[1] - price)
