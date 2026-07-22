"""Confluences FUSION mécanisables — PUR (aucun I/O). Règles ADDITIONNELLES des cours transcrits,
capturées en OBSERVATION SHADOW : elles enrichissent le contexte d'un signal et sont MESURÉES (meta),
mais ne pilotent PAS l'entrée et NE gonflent PAS la note étoile (ancrage honnête : mesurer avant de
promouvoir en porte dure — cf. règle d'or CLAUDE.md).

Règles couvertes (LA_METHODE_FORMATIONS / DEEP_* / FUSION) :
- OTE (Optimal Trade Entry, ICT) : retracement 62–79 % du dealing range = zone d'entrée idéale.
- Niveaux ronds / psychologiques : figures rondes (aimant à liquidité).
- Filtre W1 (semaine) : ne pas contrarier la tendance hebdomadaire (biais supérieur).
- Régime MM : EMA50 D1 = tendance de fond ; on trade dans son sens.
"""
from __future__ import annotations

import datetime as dt

from .structure import find_swings, market_bias
from .types import Bar


def ema(values: list[float], period: int) -> float | None:
    if period <= 0 or len(values) < period:
        return None
    k = 2.0 / (period + 1)
    e = sum(values[:period]) / period
    for v in values[period:]:
        e = v * k + e * (1 - k)
    return e


def ma_regime(d1: list[Bar], direction: int, period: int = 50) -> dict:
    """Régime de tendance de fond D1 par EMA : prix au-dessus = régime haussier (cours : trader avec la MM)."""
    closes = [b.close for b in d1]
    e = ema(closes, period)
    if e is None or not closes:
        return {"regime": "n/a", "aligned": None, "ema": None}
    price = closes[-1]
    regime = "haussier" if price > e else "baissier"
    aligned = (direction > 0 and price > e) or (direction < 0 and price < e)
    return {"regime": regime, "aligned": bool(aligned), "ema": round(e, 8)}


def resample_weekly(d1: list[Bar]) -> list[Bar]:
    """Regroupe les bougies D1 en bougies W1 (semaine ISO). PUR."""
    out: list[Bar] = []
    cur_key = None
    o = h = l = c = v = 0.0
    ts0 = 0
    for b in d1:
        iso = dt.datetime.fromtimestamp(b.ts / 1000, dt.timezone.utc).isocalendar()
        key = (iso[0], iso[1])
        if key != cur_key:
            if cur_key is not None:
                out.append(Bar(ts0, o, h, l, c, v))
            cur_key = key
            ts0, o, h, l, c, v = b.ts, b.open, b.high, b.low, b.close, b.volume
        else:
            h = max(h, b.high)
            l = min(l, b.low)
            c = b.close
            v += b.volume
    if cur_key is not None:
        out.append(Bar(ts0, o, h, l, c, v))
    return out


def weekly_bias(d1: list[Bar], lb: int = 2) -> str:
    """Biais W1 (filtre hebdo supérieur des cours). 'range' si historique insuffisant."""
    wk = resample_weekly(d1)
    if len(wk) < 6:
        return "range"
    return market_bias(find_swings(wk, lb))


def round_step(klass: str, digits: int, price: float = 0.0) -> float:
    """Pas psychologique (niveau rond majeur) selon l'instrument."""
    if klass == "metal":
        return 10.0            # or/argent : niveaux $10
    if klass == "crypto":
        # ÉCHELLE DU PRIX (corrigé 21/07) : 1000 valait pour BTC (~100 k) mais mesurait ETH
        # (~3 k) contre les multiples de 1000 $ — near quasi jamais vrai, dist_atr aberrant,
        # la confluence « niveau rond » d'ETH était fausse en base. Le rond majeur suit
        # l'ordre de grandeur du prix : BTC→1000, ETH→100, SOL→10.
        p = price or 0.0
        return (1000.0 if p >= 20_000 else 100.0 if p >= 2_000 else
                10.0 if p >= 200 else 1.0 if p >= 20 else 1000.0 if p <= 0 else 0.1)
    if klass == "index":
        return 100.0
    if klass == "commodity":
        return 1.0             # pétrole : le dollar rond (85.00, 86.00) est le repère suivi
    if digits == 3:            # JPY (3 décimales)
        return 1.0             # figure = 1.000
    return 0.01               # majors 5 décimales : figure = 0.0100


def round_level(price: float, klass: str, digits: int, atr: float) -> dict:
    """Niveau rond le plus proche + distance (en ATR). near=True si dans ~0.3 ATR (aimant à liquidité)."""
    step = round_step(klass, digits, price)
    if step <= 0 or price <= 0:
        return {"level": None, "dist_atr": None, "near": False}
    nearest = round(price / step) * step
    dist = abs(price - nearest)
    near = bool(atr > 0 and dist <= 0.30 * atr)
    return {"level": round(nearest, digits), "dist_atr": round(dist / atr, 2) if atr > 0 else None, "near": near}


def ote(pd_range_fib: float, direction: int) -> dict:
    """Optimal Trade Entry (ICT) : achat = discount profond (fib 0.21–0.38 depuis le bas = retrace 62–79 %) ;
    vente = miroir (0.62–0.79). ideal_pd = encore plus profond (idéal des cours)."""
    f = pd_range_fib
    if direction > 0:
        return {"in_ote": bool(0.21 <= f <= 0.38), "ideal_pd": bool(f <= 0.25), "fib": round(f, 3)}
    return {"in_ote": bool(0.62 <= f <= 0.79), "ideal_pd": bool(f >= 0.75), "fib": round(f, 3)}


def confluences(direction: int, d1: list[Bar], pd_range_fib: float, entry: float,
                klass: str, digits: int, atr: float) -> dict:
    """Agrège les confluences FUSION + libellés FR pour le message. NE gate PAS, NE change PAS les étoiles.
    `count` = nombre de confluences réunies (mesuré → on saura plus tard si ça prédit le gain)."""
    reg = ma_regime(d1, direction)
    wk = weekly_bias(d1)
    o = ote(pd_range_fib, direction)
    rnd = round_level(entry, klass, digits, atr)
    dir_str = "long" if direction > 0 else "short"
    wk_aligned = (wk == dir_str)
    labels: list[str] = []
    if o["in_ote"]:
        labels.append("OTE ✅ (entrée optimale 62–79 %)")
    if reg["aligned"]:
        labels.append(f"régime D1 {reg['regime']} aligné (EMA50)")
    if wk_aligned:
        labels.append(f"semaine W1 {wk} alignée")
    if rnd["near"]:
        labels.append(f"proche niveau rond {rnd['level']}")
    count = sum((o["in_ote"], reg["aligned"] is True, wk_aligned, rnd["near"]))
    return {
        "ote": o, "ma_regime": reg, "weekly_bias": wk, "weekly_aligned": bool(wk_aligned),
        "round": rnd, "count": int(count), "labels": labels,
    }
