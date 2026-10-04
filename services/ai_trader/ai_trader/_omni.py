"""Accès au cerveau OMNI (services/orderflow) : logique des cours, source de vérité unique.

Les modules importés sont PURS (aucune dépendance externe) : l'IA tourne en stdlib seule.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ORDERFLOW = Path(__file__).resolve().parents[2] / "orderflow"
if str(_ORDERFLOW) not in sys.path:
    sys.path.insert(0, str(_ORDERFLOW))

from orderflow.strategy.risk_guards import AcctState, evaluate  # noqa: E402
from orderflow.strategy.structure import find_swings, market_bias  # noqa: E402
from orderflow.strategy.types import Bar as OmniBar  # noqa: E402

__all__ = ["AcctState", "evaluate", "find_swings", "market_bias", "OmniBar"]
