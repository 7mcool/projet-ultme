#!/usr/bin/env python3
"""DECORRELATION_B — mesurer (enfin) la décorrélation des 11 flux (brèche B6).

La charte affirme que le vrai levier = compounding × risque dosé × flux DÉCORRÉLÉS sur 11
instruments. Or la seule décorrélation mesurée du repo portait sur 3 flux LEGACY (P&L mensuel),
et le rapport `DECORRELATION_B.md` pré-enregistré n'a jamais été écrit. Le cluster cap ne modélise
aucune corrélation, et le régime de stress (corr→1) est admis comme absent des données.

Ce script produit, à partir des returns PAR SETUP (result_r) des instruments :
- la matrice de corrélation (Pearson) par paire + la moyenne des |corr| ;
- le drawdown combiné OBSERVÉ vs le drawdown sous STRESS comonotone (corr→+1, pertes alignées) —
  borne haute du DD quand la décorrélation s'effondre. Si le stress dépasse largement l'observé,
  le « ~2 pos/2R » ne borne PAS les pertes corrélées.

Cœur PUR (aucune dépendance) → testable ; le __main__ lit un CSV (symbol,result_r[,bucket]).
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict


def pearson(a: list[float], b: list[float]) -> float:
    n = min(len(a), len(b))
    if n < 3:
        return 0.0
    a, b = a[-n:], b[-n:]
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    d = (va * vb) ** 0.5
    return cov / d if d > 0 else 0.0


def corr_matrix(by_symbol: dict[str, list[float]]) -> dict:
    syms = sorted(by_symbol)
    pairs, vals = {}, []
    for i, a in enumerate(syms):
        for b in syms[i + 1:]:
            c = pearson(by_symbol[a], by_symbol[b])
            pairs[f"{a}~{b}"] = round(c, 3)
            vals.append(abs(c))
    return {"pairs": pairs, "mean_abs_corr": round(sum(vals) / len(vals), 3) if vals else 0.0,
            "n_symbols": len(syms)}


def _max_dd(equity: list[float]) -> float:
    peak, dd = equity[0], 0.0
    for e in equity:
        peak = max(peak, e)
        dd = min(dd, e - peak)
    return dd


def _cum(returns: list[float]) -> list[float]:
    eq, c = [0.0], 0.0
    for r in returns:
        c += r
        eq.append(c)
    return eq


def portfolio_dd(by_symbol: dict[str, list[float]]) -> dict:
    """DD combiné OBSERVÉ vs STRESS comonotone (corr→1). Le stress trie chaque flux pire-en-premier
    puis aligne : borne haute du DD quand toutes les pertes se synchronisent (crise)."""
    syms = sorted(by_symbol)
    if not syms:
        return {"observed_dd_R": 0.0, "stress_comonotonic_dd_R": 0.0, "amplification": None}
    n = min(len(by_symbol[s]) for s in syms)
    observed = [sum(by_symbol[s][k] for s in syms) for k in range(n)]
    stressed = [sum(sorted(by_symbol[s])[k] for s in syms) for k in range(n)]   # corr→1
    obs = _max_dd(_cum(observed))
    st = _max_dd(_cum(stressed))
    return {"observed_dd_R": round(obs, 2), "stress_comonotonic_dd_R": round(st, 2),
            "amplification": round(st / obs, 2) if obs < 0 else None}


def build_report(by_symbol: dict[str, list[float]]) -> str:
    cm = corr_matrix(by_symbol)
    dd = portfolio_dd(by_symbol)
    lines = ["# DECORRELATION_B — mesure des flux (B6)", "",
             f"- instruments mesurés : {cm['n_symbols']}",
             f"- |corr| moyenne par paire : {cm['mean_abs_corr']} (seuil charte visé < 0.3)",
             f"- DD combiné OBSERVÉ : {dd['observed_dd_R']} R",
             f"- DD sous STRESS (corr→1, comonotone) : {dd['stress_comonotonic_dd_R']} R",
             f"- amplification stress/observé : {dd['amplification']}", "",
             "## Corrélations par paire (returns par setup)"]
    for k, v in sorted(cm["pairs"].items(), key=lambda kv: -abs(kv[1])):
        flag = "  ⚠️ >0.5" if abs(v) > 0.5 else ""
        lines.append(f"- {k}: {v}{flag}")
    lines += ["", "## Verdict",
              "Si l'amplification est élevée (le DD stressé enfonce le plancher pendant que le cluster",
              "cap/heure reste vert), le cap ne borne PAS les pertes corrélées → revendication « 11 flux",
              "décorrélés » à retirer ou le cap à piloter par cette matrice (Étape 3/4)."]
    return "\n".join(lines) + "\n"


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: decorrelation_b.py trades.csv [out.md]  (csv: symbol,result_r[,bucket])", file=sys.stderr)
        return 2
    by = defaultdict(list)
    with open(sys.argv[1], newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                by[row["symbol"]].append(float(row["result_r"]))
            except (KeyError, TypeError, ValueError):
                continue
    report = build_report(dict(by))
    out = sys.argv[2] if len(sys.argv) > 2 else "reports/DECORRELATION_B.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"[decorrelation_b] écrit {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
