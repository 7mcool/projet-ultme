"""Moteur V1 en SHADOW PURE (mesure honnête, Zone 1) — jamais armé, jamais notifié, jamais exécuté.

POURQUOI : l'ancienne v1 avait DEUX briques réellement mesurées porteuses — le CHoCH H4 (premier edge
qui passait avec coûts réels) et le FILTRE SWEEP de liquidité (AlphaGo/sweep, 2e edge candidat). La
refonte zone-based ne les mesure plus séparément. Ce module continue de les mesurer, sans influencer
la moindre décision : les setups produits partent en base avec tag='V1_CHOCH_SHADOW' et sont résolus
par les résolveurs existants → verdict au gate (n>=30) comme toute autre brique.

Règle du signal (fidèle à la v1) :
1. biais H4 par la structure ;
2. CHoCH : le prix casse PAR LE CORPS le dernier pivot opposé → changement de caractère ;
3. FILTRE : ce mouvement doit avoir BALAYÉ de la liquidité (sweep d'un plus bas/plus haut) — sans
   sweep, pas de setup (c'est tout l'objet de la mesure : le sweep filtre-t-il vraiment le bruit ?) ;
4. entrée LIMITE au retest du niveau cassé, SL au-delà de l'extrême de l'impulsion, TP 1R
   (comparable au moteur trend : même métrique, donc comparaison honnête).

Fonctions PURES (aucun I/O). Même forme que range_engine.py : detect + _mk + fonction principale.
"""
from __future__ import annotations

from .entry import atr as _atr
from .liquidity import detect_sweep, equal_levels
from .structure import _alt, detect_choch, find_swings, market_bias
from .types import Setup

V1_TAG = "V1_CHOCH_SHADOW"


def _last_swing(swings: list, kind: str):
    """Dernier pivot d'un type, sur la séquence ALTERNÉE — EXACTEMENT la référence que
    structure.detect_bos/detect_choch utilise, sinon la géométrie du setup ne collerait pas au CHoCH."""
    for s in reversed(_alt(swings)):
        if s.kind == kind:
            return s
    return None


def find_sweep(h4: list, before_idx: int, direction: int, lookback: int = 5) -> float | None:
    """Cherche une PRISE DE LIQUIDITÉ juste avant le CHoCH : une bougie qui dépasse l'extrême récent
    puis clôture en deçà (fausse cassure). Retourne le niveau balayé, None sinon.

    Deux exigences qui évitent les faux positifs : (1) le balayage précède STRICTEMENT le changement
    de caractère (la manipulation vient avant, pas pendant) ; (2) le niveau est l'extrême récent —
    un vieux niveau que le prix traverse en descendant n'est pas de la liquidité prise.
    Le motif lui-même est délégué à liquidity.detect_sweep (mèche au-delà + clôture réintégrée)."""
    for j in range(max(1, before_idx - lookback), before_idx):
        window = h4[max(0, j - lookback):j]
        if not window:
            continue
        level = max(b.high for b in window) if direction < 0 else min(b.low for b in window)
        if detect_sweep([h4[j]], level, direction):
            return level
    return None


def detect_v1(d1: list, h4: list, lb: int = 2, equal_tol_atr: float = 0.10) -> dict | None:
    """CHoCH H4 filtré par sweep de liquidité. None si pas de signal.

    Retourne {dir, level, choch_idx, ref_idx, swept_level, eq_pools, bias_d1, bias_h4} — `dir` est le
    sens APRÈS le changement de caractère (un CHoCH baissier ouvre un scénario vendeur)."""
    if len(h4) < 12 or len(d1) < 6:
        return None
    swings = find_swings(h4, lb)
    bh = market_bias(swings)
    if bh not in ("long", "short"):
        return None                                   # sans tendance établie, « changement » n'a aucun sens
    bias_dir = 1 if bh == "long" else -1
    idx = detect_choch(h4, swings, bias_dir)
    if idx is None:
        return None
    new_dir = -bias_dir                               # le CHoCH annonce le sens OPPOSÉ au biais en cours
    ref = _last_swing(swings, "low" if new_dir < 0 else "high")
    if ref is None or idx <= ref.idx:
        return None
    a = _atr(h4, 14)
    if a <= 0:
        return None

    # FILTRE de la v1 : sans liquidité prise avant le CHoCH, on ne prend pas le trade.
    swept_level = find_sweep(h4, idx, new_dir)
    if swept_level is None:
        return None
    # Annotation seule (mesure) : combien d'egal sommets/creux traînaient du côté balayé.
    tol = equal_tol_atr * a
    eq_pools = len(equal_levels(swings, "high" if new_dir < 0 else "low", tol)) if tol > 0 else 0

    return {"dir": "long" if new_dir > 0 else "short", "level": ref.price, "choch_idx": idx,
            "ref_idx": ref.idx, "swept_level": round(swept_level, 8), "eq_pools": eq_pools, "atr": a,
            "bias_d1": market_bias(find_swings(d1, lb)), "bias_h4": bh}


def _mk(ins, direction: str, entry: float, sl: float, tp: float, atr_val: float,
        sig: dict) -> Setup:
    side = "demand" if direction == "long" else "supply"
    fp = f"V1CHOCH:{ins.symbol}:{direction}:{round(entry, ins.digits)}:{round(sl, ins.digits)}"
    return Setup(
        symbol=ins.symbol, instrument_class=ins.klass, tf="H4", kind="CHOCH", side=side,
        direction=direction, zone_id=fp, entry=round(entry, 8), sl=round(sl, 8), tp=round(tp, 8),
        rr=1.0, atr=round(atr_val, 8), risk_pct=1.0,
        bias_d1=sig["bias_d1"], bias_h4=sig["bias_h4"],
        pd_side="", fib_pos=0.0, swept=True, confirm_mode="v1_shadow", confirm_score=0.0,
        guard_reason="", fingerprint=fp, tag=V1_TAG,
        meta={"engine": "v1_choch", "shadow_only": True, "choch_idx": sig["choch_idx"],
              "level_broken": round(sig["level"], 8), "swept_level": sig["swept_level"],
              "eq_pools": sig["eq_pools"],
              "note": "ancien edge v1 (CHoCH + sweep) remesuré — aucune influence sur l'exécution"},
    )


def v1_setups(ins, d1: list, h4: list, lb: int = 2, buffer_atr: float = 0.25,
              equal_tol_atr: float = 0.10) -> list[Setup]:
    """Au plus UN contrefactuel V1 par appel (entrée limite au retest du niveau cassé, TP 1R). [] sinon."""
    sig = detect_v1(d1, h4, lb, equal_tol_atr)
    if sig is None:
        return []
    a = sig["atr"]
    seg = h4[sig["ref_idx"]:sig["choch_idx"] + 1]
    if not seg:
        return []
    entry = sig["level"]
    if sig["dir"] == "long":
        sl = min(b.low for b in seg) - buffer_atr * a
        risk = entry - sl
    else:
        sl = max(b.high for b in seg) + buffer_atr * a
        risk = sl - entry
    if risk <= 0:
        return []
    tp = entry + risk if sig["dir"] == "long" else entry - risk
    return [_mk(ins, sig["dir"], entry, sl, tp, a, sig)]
