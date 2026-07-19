"""Ichimoku Kinko Hyo — PUR. Enseigné dans les cours (indices/guide complet) comme outil de tendance/entrée.

Ici : couche de CONFIRMATION/CONTEXTE de la méthode zone-based (Tenkan/Kijun + nuage Kumo), pas un
générateur de signal indépendant. Confirme la réaction au POI quand l'alignement Ichimoku va dans le sens.
"""
from __future__ import annotations

from .types import Bar


def _mid(bars: list[Bar], period: int) -> float | None:
    if len(bars) < period:
        return None
    window = bars[-period:]
    return (max(b.high for b in window) + min(b.low for b in window)) / 2.0


def state(bars: list[Bar], tenkan_p: int = 9, kijun_p: int = 26, senkou_b_p: int = 52) -> dict:
    """État Ichimoku sur la dernière bougie close (nuage approximé à l'instant, non projeté)."""
    tenkan = _mid(bars, tenkan_p)
    kijun = _mid(bars, kijun_p)
    senkou_b = _mid(bars, senkou_b_p)
    close = bars[-1].close if bars else None
    senkou_a = (tenkan + kijun) / 2.0 if (tenkan is not None and kijun is not None) else None
    cloud_top = cloud_bottom = None
    if senkou_a is not None and senkou_b is not None:
        cloud_top = max(senkou_a, senkou_b)
        cloud_bottom = min(senkou_a, senkou_b)
    bias = "neutral"
    if close is not None and cloud_top is not None and tenkan is not None and kijun is not None:
        if close > cloud_top and tenkan >= kijun:
            bias = "long"
        elif close < cloud_bottom and tenkan <= kijun:
            bias = "short"
    return {"tenkan": tenkan, "kijun": kijun, "senkou_a": senkou_a, "senkou_b": senkou_b,
            "cloud_top": cloud_top, "cloud_bottom": cloud_bottom, "bias": bias}


def confirms(bars: list[Bar], direction: int) -> bool:
    """Ichimoku confirme-t-il le sens ? (Tenkan/Kijun alignés, prix pas du mauvais côté du nuage)."""
    st = state(bars)
    if st["tenkan"] is None or st["kijun"] is None:
        return False
    if direction > 0:
        return st["tenkan"] >= st["kijun"] and st["bias"] != "short"
    return st["tenkan"] <= st["kijun"] and st["bias"] != "long"
