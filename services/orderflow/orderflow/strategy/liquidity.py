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
    Approx : sur les dernières bougies, une mèche a dépassé la zone du côté du stop puis réintégré.

    ⚠️ LIMITE CONNUE, MESURÉE LE 21/07 : `ref` est le BORD DE LA ZONE, pas un niveau de liquidité.
    Ce test ne dit donc PAS ce que les cours appellent un sweep — il dit seulement « le prix a
    dépassé la zone puis est revenu ». Sur NZDUSD, le `swept=True` venait d'une bougie H4 de la
    veille sur le distal de la FVG : il ne portait sur aucune liquidité réelle.
    Conservé tel quel (il alimente les étoiles et le score, dont l'historique doit rester
    comparable) ; la version fidèle aux cours est `sweep_conforme` ci-dessous, en OBSERVATION."""
    ref = zone_lo if direction > 0 else zone_hi
    return detect_sweep(bars, ref, direction)


def sweep_conforme(bars: list[Bar], levels: list[float], direction: int,
                   lookback: int = 5) -> dict:
    """SWEEP AU SENS DES COURS, sur un VRAI niveau de liquidité. OBSERVATION — ne décide rien.

    « Pour valider une liquidité comme manipulation : (1) laisser le prix TRAVERSER le niveau,
    puis (2) CLÔTURER AU-DELÀ ; (3) chercher le displacement/CHoCH de réintégration en LTF. »
    — DEEP_FORMATION_SMC_ICT.md:452
    « Très important : la clôture doit être AU-DELÀ du niveau, pas en-deçà. » — :446

    Ici : termes (1) et (2), sur les `lookback` dernières bougies closes, contre les niveaux de
    liquidité fournis (equal highs/lows, plus-bas de session…). Le terme (3) est évalué par
    l'appelant, qui seul dispose de la structure.

    Retourne {ok, niveau, depassement, bougies_depuis, bar_index} — `ok=False` et `niveau=None`
    si aucun niveau n'a été balayé. `bar_index` = index ABSOLU de la bougie de sweep dans `bars`
    (le terme 3 exige une cassure POSTÉRIEURE : sans cet index, l'appelant ne peut pas ordonner).
    Ne renvoie JAMAIS un booléen seul : c'est le niveau balayé qui donne son sens à la mesure.
    """
    vide = {"ok": False, "niveau": None, "depassement": 0.0, "bougies_depuis": None,
            "bar_index": None}
    if not bars or not levels:
        return vide
    recent = bars[-lookback:]
    base = len(bars) - len(recent)                  # offset absolu du début de la fenêtre
    meilleur = None
    for lvl in levels:
        for i, b in enumerate(recent):
            traverse = (b.low < lvl) if direction > 0 else (b.high > lvl)
            reintegre = (b.close > lvl) if direction > 0 else (b.close < lvl)
            if not (traverse and reintegre):
                continue
            depassement = (lvl - b.low) if direction > 0 else (b.high - lvl)
            depuis = len(recent) - 1 - i
            # on retient le balayage le plus PROFOND : c'est celui qui a ramassé le plus de stops
            if meilleur is None or depassement > meilleur["depassement"]:
                meilleur = {"ok": True, "niveau": round(float(lvl), 8),
                            "depassement": round(float(depassement), 8), "bougies_depuis": depuis,
                            "bar_index": base + i}
    return meilleur or vide
