"""Structure de marché — PUR (aucun I/O). BOS / CHoCH / biais, fidèle aux cours.

Cours (LA_METHODE_FORMATIONS §1, DEEP_FORMATION_SMC_ICT §2) :
- swing valide = demi-tour majeur ; on ne garde que les vrais pics/creux.
- BIAIS par la STRUCTURE seule : haussier = HH + HL (dernier creux casse le pic précédent).
- BOS = cassure DANS le sens de la tendance, par le CORPS.
- CHoCH = cassure du dernier creux/pic valide opposé, par le CORPS (alerte de retournement).
- displacement = cassure violente, ≥50 % du corps au-delà du niveau (mèche seule = piège).
"""
from __future__ import annotations

from .types import Bar, Swing


def find_swings(bars: list[Bar], lb: int = 2) -> list[Swing]:
    """Pivots fractals : haut si strictement > `lb` bougies avant et ≥ `lb` bougies après (miroir pour bas).
    Une seule bougie ne peut PAS être à la fois pivot haut ET bas (outside bar) : on départage par le sens
    de la bougie (clôture>ouverture → haut) pour ne pas compter une bougie unique comme deux pivots."""
    out: list[Swing] = []
    n = len(bars)
    for i in range(lb, n - lb):
        hi = bars[i].high
        lo = bars[i].low
        is_high = all(hi > bars[j].high for j in range(i - lb, i)) and all(hi >= bars[j].high for j in range(i + 1, i + lb + 1))
        is_low = all(lo < bars[j].low for j in range(i - lb, i)) and all(lo <= bars[j].low for j in range(i + 1, i + lb + 1))
        if is_high and is_low:                 # outside bar : garder un seul pivot (sens de la bougie)
            if bars[i].close >= bars[i].open:
                is_low = False
            else:
                is_high = False
        if is_high:
            out.append(Swing(i, bars[i].ts, hi, "high"))
        if is_low:
            out.append(Swing(i, bars[i].ts, lo, "low"))
    out.sort(key=lambda s: (s.idx, 0 if s.kind == "high" else 1))
    return out


def _alt(swings: list[Swing]) -> list[Swing]:
    """Ne garde qu'une alternance haut/bas propre (le pivot extrême quand deux mêmes types se suivent)."""
    seq: list[Swing] = []
    for s in swings:
        if not seq or seq[-1].kind != s.kind:
            seq.append(s)
        else:
            prev = seq[-1]
            if (s.kind == "high" and s.price >= prev.price) or (s.kind == "low" and s.price <= prev.price):
                seq[-1] = s
    return seq


def market_bias(swings: list[Swing]) -> str:
    """'long' si 2 derniers hauts montants ET 2 derniers bas montants (HH+HL) ; 'short' miroir ; sinon 'range'."""
    seq = _alt(swings)
    highs = [s for s in seq if s.kind == "high"]
    lows = [s for s in seq if s.kind == "low"]
    if len(highs) < 2 or len(lows) < 2:
        return "range"
    hh = highs[-1].price > highs[-2].price
    hl = lows[-1].price > lows[-2].price
    lh = highs[-1].price < highs[-2].price
    ll = lows[-1].price < lows[-2].price
    if hh and hl:
        return "long"
    if lh and ll:
        return "short"
    return "range"


def mark_valid_swings(swings: list[Swing]) -> list[Swing]:
    """Marque `valid` un pivot qui a cassé le pivot opposé précédent (a produit un BOS)."""
    seq = _alt(swings)
    last_high = last_low = None
    for s in seq:
        if s.kind == "high":
            if last_high is not None and s.price > last_high.price and last_low is not None:
                s.valid = True
            last_high = s
        else:
            if last_low is not None and s.price < last_low.price and last_high is not None:
                s.valid = True
            last_low = s
    return seq


def displacement_ratio(bar: Bar, level: float, direction: int) -> float:
    """Part du dépassement du `level` par la bougie, normalisée par l'amplitude. direction 1=haussier, -1=baissier.
    ≥0.50 = displacement (corps), ≥0.66 = fort. <0 si la clôture n'a pas dépassé le niveau."""
    if bar.amplitude <= 0:
        return 0.0
    over = (bar.close - level) if direction > 0 else (level - bar.close)
    return over / bar.amplitude


def detect_bos(bars: list[Bar], swings: list[Swing], direction: int, min_disp: float = 0.50) -> int | None:
    """Indice de la bougie qui casse (par le CORPS, displacement ≥ min_disp) le dernier pivot dans le sens.
    direction 1 : casse le dernier swing haut ; -1 : casse le dernier swing bas. None si pas de BOS."""
    seq = _alt(swings)
    ref = None
    for s in reversed(seq):
        if direction > 0 and s.kind == "high":
            ref = s
            break
        if direction < 0 and s.kind == "low":
            ref = s
            break
    if ref is None:
        return None
    for i in range(ref.idx + 1, len(bars)):
        b = bars[i]
        broke = (b.close > ref.price) if direction > 0 else (b.close < ref.price)
        if broke and displacement_ratio(b, ref.price, direction) >= min_disp:
            return i
    return None


def detect_choch(bars: list[Bar], swings: list[Swing], direction: int, min_disp: float = 0.50) -> int | None:
    """CHoCH = cassure du dernier pivot VALIDE opposé au biais courant, par le corps.
    direction = biais courant (1 haussier). Un CHoCH baissier casse le dernier creux valide."""
    return detect_bos(bars, swings, -direction, min_disp)
