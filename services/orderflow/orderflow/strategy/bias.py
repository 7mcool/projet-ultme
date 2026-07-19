"""Biais top-down D1→H4 — PUR. C'est le VETO (l'édge le plus fort mesuré).

Cours : le biais vient de la STRUCTURE seule (jamais de la liquidité), déterminé sur le gros TF (D1)
puis confirmé/aligné en H4. On n'exécute JAMAIS contre le biais H4.
Mesure : TC ALIGNED PF 1.27 vs CONTRA PF 0.705 → le couple "exécuter aligné / vetoter contra" = l'édge.
"""
from __future__ import annotations

from .structure import find_swings, market_bias
from .types import Bar, Bias


def compute_bias(symbol: str, d1: list[Bar], h4: list[Bar], lb: int = 2) -> Bias:
    """Direction = D1 ; H4 ne doit pas être opposé. D1 range → direction 'none' (pas de setup)."""
    bd1 = market_bias(find_swings(d1, lb)) if len(d1) > 2 * lb + 2 else "range"
    bh4 = market_bias(find_swings(h4, lb)) if len(h4) > 2 * lb + 2 else "range"

    if bd1 == "range":
        return Bias(symbol, bd1, bh4, "none", veto=True, note="D1 en range — pas de biais directionnel")

    opposite = {"long": "short", "short": "long"}[bd1]
    if bh4 == opposite:
        return Bias(symbol, bd1, bh4, "none", veto=True, note=f"H4 ({bh4}) contredit D1 ({bd1}) — VETO")

    # D1 directionnel, H4 aligné ou neutre → on suit D1
    return Bias(symbol, bd1, bh4, bd1, veto=False,
                note=("H4 aligné" if bh4 == bd1 else "H4 neutre (range) — suit D1"))
