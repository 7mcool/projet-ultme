#!/usr/bin/env python3
"""KELLY — dosage du risque par la croissance géométrique g(f) (chantier COOL long terme).

« Risque dosé » est le 2ᵉ facteur du levier de la charte. Cet outil mesure, sur des trades réels,
la fraction de capital par trade f* qui MAXIMISE la croissance géométrique composée g(f) (fraction
de Kelly), puis la confronte au dosage prudent de la charte (0.5–1 %). Kelly complet est trop
agressif en pratique (drawdowns intenables) : l'outil affiche aussi le demi-Kelly et le quart-Kelly,
et signale si la charte sur- ou sous-dose.

Fidèle à la charte : MESURE seule, aucune décision — il ne change pas le sizing IA (1×/jour). La
maths (g(f), recherche de f*) vient du socle `longterm` (source unique, testée).

Usage : python kelly_sizing.py trades.csv [out.md] [--rcol R_net] [--charte 0.01]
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
        raise SystemExit(f"[kelly] aucune colonne de R trouvée (essayé {_RCOLS}) dans {path}")
    out: list[float] = []
    for row in rows:
        try:
            out.append(float(row[rcol]))
        except (TypeError, ValueError):
            continue
    return out, rcol


def build_report(returns: list[float], rcol: str, charte_frac: float) -> str:
    n = len(returns)
    f_star, g_star = longterm.kelly_fraction_search(returns)
    g_charte = longterm.geo_growth_rate(returns, charte_frac)
    half, quarter = f_star / 2.0, f_star / 4.0
    verdict = (
        "la charte SUR-dose (au-delà de Kelly complet — risque de ruine)" if charte_frac > f_star else
        "la charte sous-dose vs Kelly complet — cohérent avec du fractionnaire prudent"
    )
    edge = "porteur (g>0 : croît en composé)" if g_star > 0 else "NON porteur (g≤0 : décroît en composé — aucune fraction ne sauve)"
    lines = [
        "# KELLY — dosage optimal du risque par g(f) (chantier COOL)",
        "",
        f"- trades mesurés : {n}  (colonne R = `{rcol}`)",
        f"- edge géométrique : {edge}",
        "",
        "## Fractions",
        f"- **Kelly complet f\\*** : {f_star * 100:.2f} % / trade  (g\\* = {g_star:.5f} par trade)",
        f"- demi-Kelly : {half * 100:.2f} %   |   quart-Kelly : {quarter * 100:.2f} %",
        f"- dosage charte : {charte_frac * 100:.2f} % / trade  (g = {g_charte:.5f} par trade)",
        f"- verdict : {verdict}",
        "",
        "## Lecture honnête",
        "Kelly maximise la croissance mais avec des drawdowns intenables : le fractionnaire (demi/quart)",
        "est la pratique saine. Si l'edge est NON porteur (g\\*≤0), le problème n'est pas le sizing —",
        "aucune fraction ne rend une série perdante gagnante ; c'est la brique qu'il faut passer en shadow",
        "(voir la boucle mesure→gate). Kelly est une borne HAUTE de mesure, jamais une consigne d'entrée.",
    ]
    return "\n".join(lines) + "\n"


def _arg(flag: str, default: str) -> str:
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv and sys.argv.index(flag) + 1 < len(sys.argv) else default


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("usage: kelly_sizing.py trades.csv [out.md] [--rcol R_net] [--charte 0.01]", file=sys.stderr)
        return 2
    rcol = _arg("--rcol", "") or None
    charte = float(_arg("--charte", "0.01"))
    returns, used = load_returns(args[0], rcol)
    if not returns:
        print("[kelly] aucun R exploitable", file=sys.stderr)
        return 1
    report = build_report(returns, used, charte)
    out = args[1] if len(args) > 1 else "reports/KELLY_COOL.md"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    f_star, _ = longterm.kelly_fraction_search(returns)
    print(f"[kelly] écrit {out} (n={len(returns)}, f*={f_star * 100:.2f}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
