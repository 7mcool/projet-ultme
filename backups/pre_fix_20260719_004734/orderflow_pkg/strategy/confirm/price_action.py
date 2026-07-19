"""Confirmation FOREX / MÉTAUX par price-action au POI (méthode des cours, PUR).

Réaction = rejet dans la zone (mèche entre dans la zone puis clôture réintègre au-delà) OU
sweep+réintégration d'un niveau (fausse cassure). Bougies LTF closes uniquement.
"""
from __future__ import annotations

from ..liquidity import detect_sweep
from ..types import Bar, Zone
from .base import Confirmation


def check(zone: Zone, ltf_bars: list[Bar] | None, lookback: int = 5) -> Confirmation:
    if not ltf_bars:
        return Confirmation(False, 0.0, "pas de bougies LTF")
    recent = ltf_bars[-lookback:]

    for b in recent:
        touched = b.low <= zone.zone_hi and b.high >= zone.zone_lo
        if not touched:
            continue
        if zone.side == "demand" and b.bullish and b.close > zone.zone_lo:
            zone.confirm_mode = "price_action"
            zone.confirm_score = round(b.body_ratio, 3)
            return Confirmation(True, zone.confirm_score, "rejet haussier dans la zone")
        if zone.side == "supply" and b.bearish and b.close < zone.zone_hi:
            zone.confirm_mode = "price_action"
            zone.confirm_score = round(b.body_ratio, 3)
            return Confirmation(True, zone.confirm_score, "rejet baissier dans la zone")

    # à défaut de rejet net : sweep+réintégration du bord de zone
    ref = zone.zone_lo if zone.side == "demand" else zone.zone_hi
    if detect_sweep(recent, ref, zone.dir):
        zone.confirm_mode = "price_action"
        zone.confirm_score = 0.5
        zone.swept = True
        return Confirmation(True, 0.5, "sweep + réintégration")

    return Confirmation(False, 0.0, "pas de réaction au POI")
