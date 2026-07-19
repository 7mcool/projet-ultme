"""Boucle mesure→gate (brèche B1) — rendre VRAI le « la mesure gouverne ».

Constat de la réfutation : aucune stat résolue ne désactivait jamais une brique. Les gates
étaient des constantes en dur (ex. « combo mesuré PF>=1.25 » en commentaire), et les variantes
shadow « ne pilotent JAMAIS un ordre » — donc à perpétuité, sans promotion ni retrait. La
fidélité aux cours devenait de fait infalsifiable au runtime.

Ce module fournit la décision MANQUANTE : à partir des issues résolues PAR TAG de brique
(désormais disponibles depuis que omni_setups est résolu, Étape 0), il décide si une brique
reste active ou passe en shadow. Règle d'or de la charte respectée :
  - échantillon insuffisant  → on CONTINUE de mesurer (aucun retrait a priori) ;
  - mesuré perdant (n>=min_n) → passe en shadow (cesse de piloter un ordre) ;
  - mesuré porteur           → reste actif.
Fonctions PURES (aucun I/O) → testables ; le câblage (lecture omni_setups groupé par tag,
écriture d'un flag enabled) est fait par l'appelant (runner/cron).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class BrickVerdict:
    tag: str
    n: int
    pf: float
    expectancy_r: float
    enabled: bool
    reason: str


def _pf(outcomes: list[float]) -> float:
    gw = sum(r for r in outcomes if r > 0)
    gl = -sum(r for r in outcomes if r < 0)
    return gw / gl if gl > 0 else (float("inf") if gw > 0 else 1.0)  # gw==gl==0 => breakeven neutre (pas 'perdant')


def decide_brick(tag: str, outcomes: list[float], min_n: int = 30,
                 pf_floor: float = 1.0, exp_floor: float = 0.0) -> BrickVerdict:
    """Décide l'état d'UNE brique d'après ses issues résolues (liste de R par trade)."""
    n = len(outcomes)
    pf = _pf(outcomes)
    exp = sum(outcomes) / n if n else 0.0
    if n < min_n:
        return BrickVerdict(tag, n, round(pf, 3), round(exp, 3), True,
                            f"échantillon insuffisant (n={n}<{min_n}) — on MESURE, pas de retrait a priori")
    if pf < pf_floor or exp < exp_floor:
        return BrickVerdict(tag, n, round(pf, 3), round(exp, 3), False,
                            f"mesuré perdant (PF={pf:.2f}<{pf_floor}, exp={exp:.3f}) — passe en shadow")
    return BrickVerdict(tag, n, round(pf, 3), round(exp, 3), True,
                        f"mesuré porteur (PF={pf:.2f}, exp={exp:.3f})")


def gate_map(by_tag: dict[str, list[float]], min_n: int = 30,
             pf_floor: float = 1.0, exp_floor: float = 0.0) -> dict[str, BrickVerdict]:
    """{tag: [R,...]} → {tag: BrickVerdict}. Le résultat pilote les flags enabled par brique."""
    return {tag: decide_brick(tag, outs, min_n, pf_floor, exp_floor) for tag, outs in by_tag.items()}
