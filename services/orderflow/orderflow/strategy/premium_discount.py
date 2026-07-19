"""Premium / Discount (Fibo 50 %) — PUR. FILTRE de zone, jamais un signal seul.

Cours (LA_METHODE_FORMATIONS §1.12, DEEP_SMART_MONEY_CONCEPTS §7) :
achat uniquement en discount (<50 % de l'impulsion, idéal 0-25 %), vente en premium.
Zone 75-100 % = jamais d'achat. L'OTE seul comme déclencheur est mesuré NUL (exclu) ; ici c'est un filtre.
"""
from __future__ import annotations

from .types import Zone


def fib_position(price: float, impulse_lo: float, impulse_hi: float) -> float:
    """Position sur l'impulsion dans [0,1] : 0 = bas, 1 = haut. Hors bornes possible."""
    rng = impulse_hi - impulse_lo
    if rng <= 0:
        return 0.5
    return (price - impulse_lo) / rng


def pd_side(fib_pos: float) -> str:
    if fib_pos < 0.5:
        return "discount"
    if fib_pos > 0.5:
        return "premium"
    return "mid"


def zone_pd_ok(zone: Zone, range_lo: float | None = None, range_hi: float | None = None) -> bool:
    """Achat (demand) autorisé seulement en discount ; vente (supply) seulement en premium.
    Cours : premium/discount du DEALING RANGE H4 (dernier swing bas↔haut), pas de l'impulsion locale.
    Si range_lo/range_hi fournis (dealing range), on les utilise ; sinon repli sur l'impulsion de la zone."""
    lo = range_lo if range_lo is not None else zone.impulse_lo
    hi = range_hi if range_hi is not None else zone.impulse_hi
    zone.fib_pos = fib_position(zone.mid, lo, hi)
    zone.pd_side = pd_side(zone.fib_pos)
    if zone.side == "demand":
        return zone.fib_pos < 0.5
    return zone.fib_pos > 0.5
