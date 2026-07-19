"""Interface commune de confirmation."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Confirmation:
    armed: bool          # True = zone armée (le prix peut déclencher l'ordre limite)
    score: float         # force de la confirmation (0..1) ; 0 pour l'entrée directe
    note: str = ""
