#!/usr/bin/env python3
"""Calibration RiskPercentBase par simulation Monte-Carlo (reproductible, seed fixe).

Reproduit la table P(DD>=10%) / P(DD>=20%) de PATCH_PLAN.md (section "Calibration
RiskPercentBase par simulation"). Capitalisation composee : gain = +risk*RR, perte = -risk.

Usage :
  python tools/mc_dd_calibration.py                     # table par defaut (20 000 chemins)
  python tools/mc_dd_calibration.py --paths 50000 --trades 200
"""
import argparse
import random


def sim(wr, rr, risk, n_trades=100, paths=20000, dd_seuils=(0.10, 0.20), seed=42):
    rng = random.Random(seed)
    hits = {s: 0 for s in dd_seuils}
    for _ in range(paths):
        eq = 1.0
        peak = 1.0
        maxdd = 0.0
        for _ in range(n_trades):
            if rng.random() < wr:
                eq *= (1 + risk * rr)
            else:
                eq *= (1 - risk)
            if eq > peak:
                peak = eq
            dd = 1 - eq / peak
            if dd > maxdd:
                maxdd = dd
        for s in dd_seuils:
            if maxdd >= s:
                hits[s] += 1
    return {s: hits[s] / paths for s in dd_seuils}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=20000)
    ap.add_argument("--trades", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    print(f"P(DD>=10%) / P(DD>=20%) sur {a.trades} trades, {a.paths} chemins, seed={a.seed}")
    print("WR    RR    risque | P(DD>=10%) | P(DD>=20%)")
    for wr in (0.35, 0.40, 0.45, 0.50, 0.55):
        for rr in (1.5, 2.0):
            for risk in (0.005, 0.01, 0.02):
                r = sim(wr, rr, risk, a.trades, a.paths, seed=a.seed)
                print(f"{int(wr*100)}%  1:{rr}  {risk*100:.1f}%   |   {r[0.10]*100:5.1f}%   |   {r[0.20]*100:5.1f}%")


if __name__ == "__main__":
    main()
