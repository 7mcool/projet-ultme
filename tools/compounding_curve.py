#!/usr/bin/env python3
"""COMPOUNDING — mesurer le levier réel du compounding (chantier COOL long terme).

La charte : « le levier réel = compounding × risque dosé × flux décorrélés (pas un PF rêvé) ».
Cet outil MESURE le premier facteur sur des trades réels : il compare la courbe balance-FIXE
(chaque trade risque un montant constant — droite de référence) à la courbe equity-COURANTE
(fixed-fractional composé, le sizing réel d'OMNI sur solde). L'écart = ce que le compounding
ajoute (ou retire, si la séquence est perdante : le composé AMPLIFIE aussi les drawdowns).

Fidèle à la charte : il MESURE, il ne décide rien et ne change aucun réel. Toute la logique
mathématique vient du socle mesuré `longterm` (source unique, testée) — cet outil n'est que le
câblage CSV→socle→rapport. Miroir offline de ce que le digest live calcule en base.

Usage : python compounding_curve.py trades.csv [out.md] [--risk 0.01] [--rcol R_net]
        (csv attendu : une colonne de R par trade parmi R_net / result_r / R)
"""
from __future__ import annotations

import csv
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "services", "orderflow"))
from orderflow.strategy import longterm  # noqa: E402  (socle mesuré = source unique de vérité)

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
    """Séquence de R par trade + le nom de colonne effectivement utilisé.

    Auto : R_net (net de coûts, le plus honnête) → result_r → R. Les lignes non numériques
    sont sautées (jamais d'invention). L'ordre du fichier = l'ordre chronologique des trades.
    """
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return [], ""
    cols = rows[0].keys()
    if rcol is None:
        # colonne la MIEUX couverte (ne pas jeter des trades quand une colonne nette est clairsemée) ;
        # égalité → ordre de _RCOLS (net d'abord).
        cand = [(c, _rcov(rows, c)) for c in _RCOLS if c in cols]
        rcol = max(cand, key=lambda t: t[1])[0] if cand and max(t[1] for t in cand) > 0 else None
    if rcol is None or rcol not in cols:
        raise SystemExit(f"[compounding] aucune colonne de R trouvée (essayé {_RCOLS}) dans {path}")
    out: list[float] = []
    for row in rows:
        try:
            out.append(float(row[rcol]))
        except (TypeError, ValueError):
            continue
    return out, rcol


def build_report(returns: list[float], risk_frac: float, rcol: str) -> str:
    n = len(returns)
    fixed = longterm.equity_curve_fixed(returns, start=1.0, risk_frac=risk_frac)
    comp = longterm.equity_curve_compound(returns, start=1.0, risk_frac=risk_frac)
    tot_fixed = longterm.total_return(fixed)
    tot_comp = longterm.total_return(comp)
    dd_fixed = longterm.max_drawdown_pct(fixed)
    dd_comp = longterm.max_drawdown_pct(comp)
    sum_r = sum(returns)
    lever = (tot_comp / tot_fixed) if tot_fixed not in (0.0,) else None
    lines = [
        "# COMPOUNDING — balance-FIXE vs equity-COURANTE (chantier COOL)",
        "",
        f"- trades mesurés : {n}  (colonne R = `{rcol}`)",
        f"- somme des R : {round(sum_r, 2)}  (indépendant du sizing)",
        f"- risque par trade : {risk_frac * 100:.2f} % du capital de départ (fixe) / de l'équité (composé)",
        "",
        "## Rendement total sur la période",
        f"- balance-FIXE (référence linéaire) : {tot_fixed * 100:.1f} %",
        f"- equity-COURANTE (composé, sizing OMNI réel) : {tot_comp * 100:.1f} %",
        f"- levier du compounding (composé / fixe) : {round(lever, 2) if lever is not None else 'n/a'}×",
        "",
        "## Drawdown maximal de la courbe d'équité",
        f"- balance-FIXE : {dd_fixed * 100:.1f} %",
        f"- equity-COURANTE : {dd_comp * 100:.1f} %",
        "",
        "## Lecture honnête",
        "Le compounding n'est un levier QUE si la séquence est porteuse (somme R > 0) : sur une",
        "série perdante il amplifie aussi le drawdown (composé ≥ fixe en DD). Si le rendement",
        "composé dépasse nettement le fixe SANS gonfler le DD au-delà des garde-fous compte,",
        "le levier « compounding » de la charte est mesuré réel ; sinon il est illusoire ici.",
    ]
    return "\n".join(lines) + "\n"


def _arg(flag: str, default: str) -> str:
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv and sys.argv.index(flag) + 1 < len(sys.argv) else default


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("usage: compounding_curve.py trades.csv [out.md] [--risk 0.01] [--rcol R_net]", file=sys.stderr)
        return 2
    risk = float(_arg("--risk", "0.01"))
    rcol = _arg("--rcol", "") or None
    returns, used = load_returns(args[0], rcol)
    if not returns:
        print("[compounding] aucun R exploitable", file=sys.stderr)
        return 1
    report = build_report(returns, risk, used)
    out = args[1] if len(args) > 1 else "reports/COMPOUNDING_COOL.md"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"[compounding] écrit {out} (n={len(returns)}, R={used})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
