"""DXY LIVE (synthétique) : le broker démo n'a PAS de symbole DXY tradable → on RECONSTRUIT l'indice dollar à
partir des barres H4 des majors déjà exportées par l'EA (BARS_<major>_H4.csv dans le bridge), et on écrit
BARS_DXY_H4.csv que `strategy/macro.py` consomme (EMA50 → biais dollar per-symbole).

Formule ICE Dollar Index (poids officiels), SEK indisponible (poids 4.2 %) → on l'omet (impact directionnel négligeable) :
  DXY = 50.14348112 · EURUSD^-0.576 · USDJPY^0.136 · GBPUSD^-0.119 · USDCAD^0.091 · USDCHF^0.036
On calcule DXY sur les CLOSE (et OPEN) alignés par timestamp ; high/low = enveloppe open/close (macro n'utilise que le close).
Lancé par cron (`python -m orderflow.strategy.dxy_synth`). Idempotent : réécrit le fichier à chaque passage.
"""
from __future__ import annotations

import logging

from ..config import settings
from . import bars as bars_mod

log = logging.getLogger("orderflow.strategy.dxy_synth")

# (symbole broker, exposant). Poids ICE officiels (hors SEK).
_LEGS = [("EURUSDm", -0.576), ("USDJPYm", 0.136), ("GBPUSDm", -0.119), ("USDCADm", 0.091), ("USDCHFm", 0.036)]
_K = 50.14348112


def _dxy(prices: dict[str, float]) -> float | None:
    v = _K
    for sym, exp in _LEGS:
        p = prices.get(sym)
        if not p or p <= 0:
            return None
        v *= p ** exp
    return v


def build(bridge_dir: str) -> int:
    """Reconstruit BARS_DXY_H4.csv depuis les majors. Retourne le nombre de barres écrites (0 si données insuffisantes)."""
    legs = {sym: {b.ts: b for b in bars_mod.read_bars(bridge_dir, sym, "H4")} for sym, _ in _LEGS}
    if any(len(m) < 60 for m in legs.values()):
        log.warning("DXY synth : barres majors insuffisantes (%s)", {s: len(m) for s, m in legs.items()})
        return 0
    common = set.intersection(*[set(m) for m in legs.values()])   # timestamps présents pour TOUS les majors
    rows = []
    for ts in sorted(common):
        close = _dxy({sym: legs[sym][ts].close for sym, _ in _LEGS})
        opn = _dxy({sym: legs[sym][ts].open for sym, _ in _LEGS})
        if close is None or opn is None:
            continue
        hi, lo = max(opn, close), min(opn, close)
        rows.append((ts, opn, hi, lo, close))
    if len(rows) < 60:
        return 0
    rows = rows[-400:]                                            # même profondeur que l'EA (400 H4)
    import os
    path = os.path.join(bridge_dir, "BARS_DXY_H4.csv")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("ts;open;high;low;close;volume\n")
        for ts, o, h, l, c in rows:
            f.write(f"{ts};{o:.3f};{h:.3f};{l:.3f};{c:.3f};0\n")
    os.replace(tmp, path)
    log.info("DXY synth écrit : %d barres, dernier close=%.3f", len(rows), rows[-1][4])
    return len(rows)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    build(settings.crypto_bridge_dir)
