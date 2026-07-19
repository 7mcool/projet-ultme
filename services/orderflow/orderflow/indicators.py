"""Indicateurs Order Flow — fonctions PURES et testables (aucun I/O, aucun etat global)."""
from __future__ import annotations

from collections import defaultdict

from .normalize import AggressorSide, NormalizedTrade


def clamp(x: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def trade_delta(trades: list[NormalizedTrade]) -> dict:
    """Delta = volume achats agressifs - ventes agressives (en devise de cotation)."""
    buy = sum(t.quote_volume for t in trades if t.aggressor_side == AggressorSide.BUY)
    sell = sum(t.quote_volume for t in trades if t.aggressor_side == AggressorSide.SELL)
    tot = buy + sell
    return {
        "buy": buy,
        "sell": sell,
        "delta": buy - sell,
        "buy_pct": (buy / tot * 100.0) if tot > 0 else 0.0,
        "sell_pct": (sell / tot * 100.0) if tot > 0 else 0.0,
        "delta_norm": ((buy - sell) / tot) if tot > 0 else 0.0,   # [-1, 1]
    }


def ob_imbalance(bids: list, asks: list, levels: int) -> float:
    """Pression du carnet dans [-1, 1] : (bids - asks) / (bids + asks) sur N niveaux."""
    b = sum(q for _, q in bids[:levels])
    a = sum(q for _, q in asks[:levels])
    tot = b + a
    return (b - a) / tot if tot > 0 else 0.0


def vwap(trades: list[NormalizedTrade]) -> float | None:
    num = sum(t.price * t.quantity for t in trades)
    den = sum(t.quantity for t in trades)
    return (num / den) if den > 0 else None


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)


def big_trade_threshold(trades: list[NormalizedTrade], pctl: float, floor: float) -> float:
    """Seuil d'une "grosse" transaction : max(percentile, plancher). Jamais une valeur fixe universelle."""
    qv = [t.quote_volume for t in trades]
    return max(floor, percentile(qv, pctl)) if qv else floor


def volume_profile(trades: list[NormalizedTrade], bin_size: float, value_area: float = 0.70) -> dict:
    prof: dict[float, float] = defaultdict(float)
    for t in trades:
        if bin_size <= 0:
            continue
        k = round(t.price / bin_size) * bin_size
        prof[k] += t.quantity
    if not prof:
        return {"poc": None, "vah": None, "val": None, "levels": {}}
    poc = max(prof, key=lambda x: prof[x])
    total = sum(prof.values())
    target = value_area * total
    order = sorted(prof, key=lambda x: prof[x], reverse=True)
    acc, va = 0.0, []
    for k in order:
        acc += prof[k]
        va.append(k)
        if acc >= target:
            break
    return {"poc": poc, "vah": max(va), "val": min(va), "levels": {round(k, 10): round(v, 8) for k, v in prof.items()}}


def footprint(trades: list[NormalizedTrade], bin_size: float) -> dict:
    """Par niveau de prix : volume achat / vente / delta / total (approximation footprint)."""
    lv: dict[float, dict] = defaultdict(lambda: {"buy": 0.0, "sell": 0.0})
    for t in trades:
        if bin_size <= 0:
            continue
        k = round(t.price / bin_size) * bin_size
        if t.aggressor_side == AggressorSide.BUY:
            lv[k]["buy"] += t.quantity
        elif t.aggressor_side == AggressorSide.SELL:
            lv[k]["sell"] += t.quantity
    out = {}
    for k, d in lv.items():
        out[round(k, 10)] = {
            "buy": round(d["buy"], 8),
            "sell": round(d["sell"], 8),
            "delta": round(d["buy"] - d["sell"], 8),
            "total": round(d["buy"] + d["sell"], 8),
        }
    return out


def stacked_imbalances(fp: dict, ratio: float, min_vol: float) -> list[dict]:
    res = []
    for k, d in fp.items():
        b, s = d["buy"], d["sell"]
        if b + s < min_vol:
            continue
        if s > 0 and b >= s * ratio:
            res.append({"price": k, "side": "buy", "ratio": round(b / max(s, 1e-9), 2)})
        elif b > 0 and s >= b * ratio:
            res.append({"price": k, "side": "sell", "ratio": round(s / max(b, 1e-9), 2)})
    return res


def pressure_score(components: dict, weights: dict) -> int:
    """Score de pression dans [-100, +100]. components deja normalises dans [-1, 1]."""
    num, den = 0.0, 0.0
    for k, w in weights.items():
        v = components.get(k)
        if v is not None:
            num += w * clamp(v)
            den += abs(w)
    raw = (num / den) if den > 0 else 0.0
    return int(round(clamp(raw) * 100))


def score_label(score: int) -> str:
    if score <= -60:
        return "forte pression vendeuse"
    if score <= -20:
        return "pression vendeuse"
    if score < 20:
        return "situation equilibree"
    if score < 60:
        return "pression acheteuse"
    return "forte pression acheteuse"
