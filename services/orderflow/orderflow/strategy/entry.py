"""Entrée / SL / TP — PUR. Fidèle aux cours + mesures.

- Entrée LIMITE profonde : proximal ∓ 0.70·ATR (entrer profond, pas serré à la proximal). [mesuré : -0.70 ATR domine]
- SL structurel au-delà du distal (jamais dans la FVG). [mesuré : SL large domine]
- TP FIX 1R. [mesuré : FIX 1R domine ; gros R:R = perdant]
"""
from __future__ import annotations

from .types import Bar, Zone


def atr(bars: list[Bar], period: int = 14) -> float:
    """ATR (moyenne simple des true ranges) sur les `period` dernières bougies."""
    if len(bars) < 2:
        return 0.0
    trs: list[float] = []
    for i in range(1, len(bars)):
        h, l, pc = bars[i].high, bars[i].low, bars[i - 1].close
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    window = trs[-period:] if len(trs) >= period else trs
    return sum(window) / len(window) if window else 0.0


def adr(d1_bars: list[Bar], period: int = 14) -> float:
    """Average Daily Range (amplitude moyenne des D1) — sert au réalisme du TP et au contexte (cours)."""
    if len(d1_bars) < 1:
        return 0.0
    window = d1_bars[-period:]
    return sum(b.high - b.low for b in window) / len(window)


def build_entry(zone: Zone, atr_val: float, deep_atr: float = 0.70, sl_buffer_atr: float = 0.10,
                min_stop_atr: float = 1.0, fvg_bounds: tuple[float, float] | None = None) -> dict | None:
    """Construit entry/sl/tp d'une zone. SL au-delà du distal, PLANCHER min_stop_atr·ATR (cours : SL LARGE,
    jamais serré) → évite l'effondrement du stop sur zone étroite (donc pas de lot surdimensionné).
    Retourne None si SL tomberait DANS la FVG (interdit par les cours)."""
    if atr_val <= 0:
        return None
    min_stop = min_stop_atr * atr_val
    if zone.side == "demand":                      # long
        entry = zone.proximal - deep_atr * atr_val
        entry = max(entry, zone.zone_lo)           # rester dans la zone (achat profond)
        sl = zone.distal - sl_buffer_atr * atr_val
        if entry - sl < min_stop:                  # PLANCHER : SL jamais serré
            sl = entry - min_stop
        risk = entry - sl
        if risk <= 0:
            return None
        tp = entry + risk                          # 1R
        direction = "long"
    else:                                          # supply → short
        entry = zone.proximal + deep_atr * atr_val
        entry = min(entry, zone.zone_hi)
        sl = zone.distal + sl_buffer_atr * atr_val
        if sl - entry < min_stop:
            sl = entry + min_stop
        risk = sl - entry
        if risk <= 0:
            return None
        tp = entry - risk
        direction = "short"

    if fvg_bounds is not None:
        lo, hi = min(fvg_bounds), max(fvg_bounds)
        if lo <= sl <= hi:                         # SL dans la FVG → rejet
            return None

    return {"entry": round(entry, 8), "sl": round(sl, 8), "tp": round(tp, 8),
            "rr": 1.0, "direction": direction, "risk_dist": round(abs(risk), 8)}
