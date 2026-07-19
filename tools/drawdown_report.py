#!/usr/bin/env python3
"""DRAWDOWN — mesurer le drawdown réel en R et en % (chantier COOL long terme).

Le drawdown est la vraie contrainte de survie (garde-fous compte : −2 %/j, DD compte). Cet outil
mesure, sur des trades réels, le drawdown maximal de DEUX façons complémentaires :
- en R (courbe additive des R) : indépendant du capital, comparable dans le temps ;
- en % (courbe d'équité composée) : ce que le compte ressent vraiment, sizing OMNI (fixed-fractional).

Fidèle à la charte : MESURE seule, aucune décision. Toute la maths vient du socle `longterm`
(max_drawdown_r / max_drawdown_pct, une seule source de vérité, testée).

Usage : python drawdown_report.py trades.csv [out.md] [--risk 0.01] [--rcol R_net]
"""
from __future__ import annotations

import csv
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "services", "orderflow"))
from orderflow.strategy import longterm  # noqa: E402

_RCOLS = ("R_net", "result_r", "R")


def _rcov(rows: list[dict], c: str) -> int:
    """Nombre de valeurs numériques exploitables dans la colonne c (couverture réelle)."""
    k = 0
    for r in rows:
        try:
            float(r[c])
            k += 1
        except (TypeError, ValueError, KeyError):
            pass
    return k


def load_returns(path: str, rcol: str | None = None) -> tuple[list[float], str]:
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return [], ""
    cols = rows[0].keys()
    if rcol is None:
        cand = [(c, _rcov(rows, c)) for c in _RCOLS if c in cols]
        rcol = max(cand, key=lambda t: t[1])[0] if cand and max(t[1] for t in cand) > 0 else None
    if rcol is None or rcol not in cols:
        raise SystemExit(f"[drawdown] aucune colonne de R trouvée (essayé {_RCOLS}) dans {path}")
    out: list[float] = []
    for row in rows:
        try:
            out.append(float(row[rcol]))
        except (TypeError, ValueError):
            continue
    return out, rcol


def build_report(returns: list[float], risk_frac: float, rcol: str) -> str:
    n = len(returns)
    dd_r = longterm.max_drawdown_r(returns)
    comp = longterm.equity_curve_compound(returns, start=1.0, risk_frac=risk_frac)
    dd_pct = longterm.max_drawdown_pct(comp)
    sum_r = sum(returns)
    # longueur de la pire série perdante consécutive (contexte du DD)
    worst_streak = cur = 0
    for r in returns:
        cur = cur + 1 if r < 0 else 0
        worst_streak = max(worst_streak, cur)
    lines = [
        "# DRAWDOWN — en R et en % (chantier COOL)",
        "",
        f"- trades mesurés : {n}  (colonne R = `{rcol}`)",
        f"- somme des R : {round(sum_r, 2)}",
        f"- **drawdown max EN R** : {round(dd_r, 2)} R  (courbe additive, indépendante du capital)",
        f"- **drawdown max EN %** : {dd_pct * 100:.1f} %  (équité composée, risque {risk_frac * 100:.2f} %/trade)",
        f"- pire série de pertes consécutives : {worst_streak}",
        "",
        "## Lecture honnête",
        "Le DD en R cadre le risque de la STRATÉGIE ; le DD en % cadre le risque du COMPTE au sizing",
        "choisi. Le garde-fou `3 pertes → pause` de la charte est à confronter à la pire série ci-dessus :",
        "s'il est plus court, il coupe la mesure avant le fond réel ; s'il est plus long, il ne protège pas.",
        "Un DD en % qui frôle le plancher compte (−2 %/j cumulés, DD compte) au risque nominal signale",
        "qu'il faut RÉDUIRE la fraction, pas la remonter « sur conviction ».",
    ]
    return "\n".join(lines) + "\n"


def _arg(flag: str, default: str) -> str:
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv and sys.argv.index(flag) + 1 < len(sys.argv) else default


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("usage: drawdown_report.py trades.csv [out.md] [--risk 0.01] [--rcol R_net]", file=sys.stderr)
        return 2
    risk = float(_arg("--risk", "0.01"))
    rcol = _arg("--rcol", "") or None
    returns, used = load_returns(args[0], rcol)
    if not returns:
        print("[drawdown] aucun R exploitable", file=sys.stderr)
        return 1
    report = build_report(returns, risk, used)
    out = args[1] if len(args) > 1 else "reports/DRAWDOWN_COOL.md"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"[drawdown] écrit {out} (n={len(returns)}, DD_R={round(longterm.max_drawdown_r(returns), 2)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
