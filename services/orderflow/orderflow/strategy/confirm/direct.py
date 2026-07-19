"""Confirmation DIRECTE (école Roland) : zone armée dès qu'elle est valide, entrée limite SL large,
sans cascade de confirmation LTF. Option configurable par instrument."""
from __future__ import annotations

from ..types import Zone
from .base import Confirmation


def check(zone: Zone, _ctx=None) -> Confirmation:
    zone.confirm_mode = "direct"
    zone.confirm_score = 0.0
    return Confirmation(True, 0.0, "entrée directe (zone valide)")
