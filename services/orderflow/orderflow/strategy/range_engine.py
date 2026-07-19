"""Moteur RANGE en SHADOW (mesure honnête, Zone 1) — jamais exécuté, jamais notifié.

Le moteur TREND (map_symbol) ne trade QU'AVEC le biais D1→H4 ; en RANGE il VETO (aucun setup). Ce module
produit, EN RANGE UNIQUEMENT, les contrefactuels de mean-reversion aux BORDS du dealing range H4 :
  - LONG au discount (bord bas), SL sous le range, TP 1R (comparable au moteur trend).
  - SHORT au premium (bord haut), SL au-dessus du range, TP 1R.
Ils sont persistés dans omni_setups avec tag='RANGE_SHADOW' → résolus par le cron existant → bilan trend vs
range. Fonctions PURES. Rien n'est écrit dans les feeds POI (jamais armé) ni envoyé à Telegram.
"""
from __future__ import annotations

from .entry import atr as _atr
from .structure import find_swings, market_bias
from .types import Setup

RANGE_TAG = "RANGE_SHADOW"


def detect_regime(d1: list, h4: list, lb: int = 2) -> str:
    """'range' si D1 OU H4 est en range (structure sans HH/HL ni LH/LL nets) ; 'trend' si D1 et H4 alignés ;
    'mixed' si D1/H4 en conflit. Sert d'étiquette de régime (mesure) — le moteur range ne s'arme qu'en 'range'."""
    bd = market_bias(find_swings(d1, lb))
    bh = market_bias(find_swings(h4, lb))
    if bh == "range" or bd == "range":
        return "range"
    if bd == bh and bd in ("long", "short"):
        return "trend"
    return "mixed"


def _mk(ins, direction: str, entry: float, sl: float, tp: float, atr_val: float,
        hi: float, lo: float, bd: str, bh: str) -> Setup:
    side = "demand" if direction == "long" else "supply"
    fp = f"RANGE:{ins.symbol}:{direction}:{round(entry, ins.digits)}:{round(sl, ins.digits)}"
    mid = round((hi + lo) / 2.0, 8)
    return Setup(
        symbol=ins.symbol, instrument_class=ins.klass, tf="H4", kind="RANGE", side=side,
        direction=direction, zone_id=fp, entry=round(entry, 8), sl=round(sl, 8), tp=round(tp, 8),
        rr=1.0, atr=round(atr_val, 8), risk_pct=1.0, bias_d1=bd, bias_h4=bh,
        pd_side=("discount" if direction == "long" else "premium"), fib_pos=(0.0 if direction == "long" else 1.0),
        swept=False, confirm_mode="range_shadow", confirm_score=0.0, guard_reason="", fingerprint=fp,
        tag=RANGE_TAG,
        meta={"engine": "range", "regime": "range", "range_lo": round(lo, 8), "range_hi": round(hi, 8),
              "tp_mid": mid, "shadow_only": True},
    )


def range_setups(ins, d1: list, h4: list, lb: int = 2,
                 buffer_atr: float = 0.5, deep_frac: float = 0.10) -> list[Setup]:
    """Contrefactuels RANGE (long bord bas + short bord haut) si régime='range'. [] sinon. TP=1R (comparable trend)."""
    if detect_regime(d1, h4, lb) != "range":
        return []
    swings = find_swings(h4, lb)
    highs = [s.price for s in swings if s.kind == "high"]
    lows = [s.price for s in swings if s.kind == "low"]
    if not highs or not lows:
        return []
    hi, lo = max(highs), min(lows)                       # bornes du dealing range H4 récent
    height = hi - lo
    a = _atr(h4, 14)
    if height <= 0 or a <= 0:
        return []
    bd = market_bias(find_swings(d1, lb))
    bh = market_bias(swings)
    out: list[Setup] = []
    # LONG au discount (bord bas) : entrée juste au-dessus du plus bas, SL structurel sous le range, TP 1R.
    e_l = lo + deep_frac * height
    sl_l = lo - buffer_atr * a
    r_l = e_l - sl_l
    if r_l > 0:
        out.append(_mk(ins, "long", e_l, sl_l, e_l + r_l, a, hi, lo, bd, bh))
    # SHORT au premium (bord haut).
    e_s = hi - deep_frac * height
    sl_s = hi + buffer_atr * a
    r_s = sl_s - e_s
    if r_s > 0:
        out.append(_mk(ins, "short", e_s, sl_s, e_s - r_s, a, hi, lo, bd, bh))
    return out
