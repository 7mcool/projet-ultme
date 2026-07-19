"""Backtest offline de la méthode zone-based (cœur BACKTESTABLE).

Rejoue map_symbol bougie par bougie sur l'historique H4/D1 et RÉSOUT chaque setup (ordre limite → fill →
TP ou SL en premier) sur les bougies suivantes → PF, espérance R, win%, n, par instrument.

Ancrage honnête : ne mesure QUE le backtestable (biais D1→H4, OB/FVG, premium/discount, entrée −0.70 ATR,
SL distal, TP FIX 1R). L'ORDER FLOW crypto (veto) et la confirmation price-action LTF ne sont PAS
backtestables historiquement (pas d'archive tick/LTF fiable) → ici la zone valide s'arme (of_state=None →
modèle veto par défaut), ce qui teste la géométrie de la méthode, pas la couche de confirmation live.

Usage : python -m orderflow.strategy.backtest <bars_dir> [SYMBOLES...]
  <bars_dir> contient BARS_<SYM>_H4.csv et BARS_<SYM>_D1.csv (exportés par l'EA).
"""
from __future__ import annotations

import bisect
import sys

from .bars import read_bars
from .instruments import INSTRUMENTS, get
from .zone_registry import map_symbol


def resolve_setup(s, future_h4: list, horizon: int = 24) -> float | None:
    """R réalisé d'un setup (ordre limite) sur les `horizon` bougies suivantes. None si non résolu.
    Long : fill si low<=entry, puis SL si low<=sl / TP si high>=tp (SL prioritaire si les deux touchent)."""
    long = s.direction == "long"
    filled = False
    window = future_h4[:horizon]
    for b in window:
        if not filled:
            if (long and b.low <= s.entry) or ((not long) and b.high >= s.entry):
                filled = True
            else:
                continue
        # après fill, dans la MÊME bougie ou les suivantes : SL prioritaire (conservateur)
        if long:
            if b.low <= s.sl:
                return -1.0
            if b.high >= s.tp:
                return 1.0
        else:
            if b.high >= s.sl:
                return -1.0
            if b.low <= s.tp:
                return 1.0
    return None if filled else None   # non rempli ou non résolu dans l'horizon


def run(ins, d1: list, h4: list, warmup: int = 60, horizon: int = 24, cost_r: float = 0.05) -> dict:
    """cost_r = coût par trade (spread/slippage) en R, soustrait de chaque issue (honnête, non nul)."""
    seen: set[str] = set()
    outcomes: list[float] = []
    fills = 0
    signals = 0
    d1_ts = [b.ts for b in d1]
    win_h4 = 300          # fenêtre glissante H4 (structure/zones récentes) → coût borné par itération
    for i in range(warmup, len(h4) - 1):
        cutoff = h4[i].ts
        h4s = h4[max(0, i - win_h4): i + 1]
        j = bisect.bisect_right(d1_ts, cutoff)
        d1s = d1[max(0, j - 200): j]
        if len(d1s) < 6:
            continue
        _, _, setups = map_symbol(ins, d1s, h4s, of_state=None, ltf_bars=None)
        for s in setups:
            if s.zone_id in seen:
                continue
            seen.add(s.zone_id)
            signals += 1
            r = resolve_setup(s, h4[i + 1:], horizon)
            if r is None:
                continue
            fills += 1
            outcomes.append(r - cost_r)      # coût appliqué
    wins = sum(1 for r in outcomes if r > 0)
    gross_win = sum(r for r in outcomes if r > 0)
    gross_loss = -sum(r for r in outcomes if r < 0)
    n = len(outcomes)
    return {
        "symbol": ins.symbol, "signals": signals, "resolved": n, "fills": fills,
        "win_pct": round(100 * wins / n, 1) if n else 0.0,
        "expectancy_r": round(sum(outcomes) / n, 3) if n else 0.0,
        "pf": round(gross_win / gross_loss, 3) if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0),
        "total_r": round(sum(outcomes), 2),
    }


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: python -m orderflow.strategy.backtest <bars_dir> [SYM ...]")
        return
    bars_dir = sys.argv[1]
    symbols = sys.argv[2:] or list(INSTRUMENTS.keys())
    print(f"{'symbol':10} {'signals':>8} {'resolved':>9} {'win%':>6} {'exp_R':>7} {'PF':>6} {'totR':>8}")
    agg: list[float] = []
    for sym in symbols:
        ins = get(sym)
        if ins is None:
            continue
        d1 = read_bars(bars_dir, sym, "D1")
        h4 = read_bars(bars_dir, sym, "H4")
        if len(h4) < 70 or len(d1) < 10:
            print(f"{sym:10} (historique insuffisant: h4={len(h4)} d1={len(d1)})")
            continue
        r = run(ins, d1, h4)
        print(f"{r['symbol']:10} {r['signals']:>8} {r['resolved']:>9} {r['win_pct']:>6} "
              f"{r['expectancy_r']:>7} {r['pf']:>6} {r['total_r']:>8}")


if __name__ == "__main__":
    main()
