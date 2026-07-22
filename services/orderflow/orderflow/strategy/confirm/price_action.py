"""Confirmation FOREX / MÉTAUX par price-action au POI (méthode des cours, PUR).

Réaction = rejet dans la zone (mèche entre dans la zone puis clôture réintègre au-delà) OU
sweep+réintégration d'un niveau (fausse cassure). Bougies LTF closes uniquement.

Phase C (22/07) — CHoCH intrazone : quand require_choch=True, une zone touchée doit aussi montrer
un CHoCH (cassure de structure) dans le sens du trade sur les LTF bars. C'est la confirmation que
les cours enseignent (DEEP_SMART_MONEY_CONCEPTS.md:65) : « le prix entre dans la zone HTF, crée un
range/manipulation, puis casse la structure interne dans le sens voulu ». Shadow d'abord.
"""
from __future__ import annotations

from ..liquidity import detect_sweep
from ..structure import detect_choch, find_swings
from ..types import Bar, Zone
from .base import Confirmation


def check(zone: Zone, ltf_bars: list[Bar] | None, lookback: int = 5,
          require_choch: bool = False, choch_min_disp: float = 0.50) -> Confirmation:
    if not ltf_bars:
        return Confirmation(False, 0.0, "pas de bougies LTF")
    recent = ltf_bars[-lookback:]

    # CHoCH intrazone (Phase C) — vérifié AVANT le rejet simple : si la zone est touchée ET qu'un
    # CHoCH dans le sens du trade s'est produit, c'est la confirmation LA PLUS FORTE (score 0.8+).
    # Si require_choch=True et pas de CHoCH → on continue vers le rejet simple (non bloquant).
    if require_choch:
        swings = find_swings(ltf_bars)
        dirn = zone.dir  # 1 pour demand (achat), -1 pour supply (vente)
        ci = detect_choch(ltf_bars, swings, dirn, min_disp=choch_min_disp)
        if ci is not None:
            zone.confirm_mode = "price_action+choch"
            zone.confirm_score = 0.85
            return Confirmation(True, 0.85, "CHoCH intrazone confirmé")
        # Pas de CHoCH → on continue vers le rejet simple. Le require_choch n'est pas bloquant :
        # il BONUS le CHoCH sans PÉNALISER son absence (shadow d'abord, porte dure après mesure).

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
