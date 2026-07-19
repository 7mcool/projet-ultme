"""Dimensionnement — PUR. Fidèle aux cours : risque$ / distance au stop, % ÉGAL pour tous les setups.

Cours (DEEP_GESTION_DU_RISQUE) : Lot = (montant à risquer) / (distance stop) / (valeur du point). 0.5-1 %,
jamais > 3 %, MÊME risque pour tous les setups (moduler à la hausse sur conviction = mesuré PERDANT).
Le feed porte risk_pct + niveaux ; l'EA recalcule le lot exact sur l'equity live. Ici = référence/log.
"""
from __future__ import annotations


def risk_amount(equity: float, risk_pct: float) -> float:
    return max(0.0, equity) * max(0.0, risk_pct) / 100.0


def reference_lot(equity: float, risk_pct: float, entry: float, sl: float,
                  value_per_price_unit_per_lot: float) -> float:
    """Lot de référence (log/sanity). value_per_price_unit_per_lot = valeur, en devise du compte,
    d'un mouvement de prix de 1.0 pour 1.0 lot. L'EA fait le calcul broker-exact ensuite."""
    dist = abs(entry - sl)
    if dist <= 0 or value_per_price_unit_per_lot <= 0:
        return 0.0
    ra = risk_amount(equity, risk_pct)
    return round(ra / (dist * value_per_price_unit_per_lot), 4)


def clamp_risk_pct(risk_pct: float, lo: float = 0.5, hi: float = 1.0) -> float:
    """Borne le risque dans [lo, hi] (0.5-1 %). Le cap dur absolu reste géré par les garde-fous."""
    return max(lo, min(hi, risk_pct))
