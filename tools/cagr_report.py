#!/usr/bin/env python3
"""CAGR — taux de croissance annuel composé mesuré sur trades réels (chantier COOL long terme).

Le CAGR répond à « à quelle vitesse le compte grandit-il RÉELLEMENT, en composé, par an ? » — la
seule métrique d'objectif honnête pour le long terme (vs un PF hors-sol). Il se calcule sur la
courbe d'équité COMPOSÉE et se rapporte au temps CALENDAIRE réellement écoulé (dérivé des
horodatages des trades), pas au nombre de trades.

Fidèle à la charte : MESURE seule. La maths (courbe composée + CAGR) vient du socle `longterm`.
Si les horodatages manquent, on retombe sur une hypothèse de trades/an passée en option (annonce
explicite dans le rapport — jamais d'invention silencieuse).

Usage : python cagr_report.py trades.csv [out.md] [--risk 0.01] [--rcol R_net]
        [--timecol entry_time] [--ppy 250]   (ppy = trades/an de repli si pas d'horodatage)
"""
from __future__ import annotations

import csv
import datetime as dt
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "services", "orderflow"))
from orderflow.strategy import longterm  # noqa: E402

_RCOLS = ("R_net", "result_r", "R")
_TIMECOLS = ("exit_time", "entry_time", "closed_at", "time")
_TIMEFMTS = ("%Y.%m.%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y.%m.%d")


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


def _parse_dt(s: str) -> dt.datetime | None:
    s = (s or "").strip()
    if not s:
        return None
    for fmt in _TIMEFMTS:
        try:
            return dt.datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def load_rows(path: str, rcol: str | None, timecol: str | None) -> tuple[list[float], list[dt.datetime], str, str]:
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return [], [], "", ""
    cols = rows[0].keys()
    if rcol is None:
        cand = [(c, _rcov(rows, c)) for c in _RCOLS if c in cols]
        rcol = max(cand, key=lambda t: t[1])[0] if cand and max(t[1] for t in cand) > 0 else None
    if rcol is None or rcol not in cols:
        raise SystemExit(f"[cagr] aucune colonne de R trouvée (essayé {_RCOLS}) dans {path}")
    tcol = timecol or next((c for c in _TIMECOLS if c in cols), None)
    returns, times = [], []
    for row in rows:
        try:
            r = float(row[rcol])
        except (TypeError, ValueError):
            continue
        returns.append(r)
        times.append(_parse_dt(row.get(tcol, "")) if tcol else None)
    times = [t for t in times if t is not None]
    return returns, times, rcol, (tcol or "")


def _periods_per_year(n_returns: int, times: list[dt.datetime], ppy_fallback: float) -> tuple[float, str]:
    if len(times) >= 2:
        span_days = (max(times) - min(times)).total_seconds() / 86400.0
        if span_days > 0:
            years = span_days / 365.25
            return n_returns / years, f"horodatage réel ({span_days:.0f} j ≈ {years:.2f} an)"
    return ppy_fallback, f"repli --ppy={ppy_fallback} trades/an (pas d'horodatage exploitable)"


def build_report(returns: list[float], times: list[dt.datetime], risk_frac: float,
                 rcol: str, ppy_fallback: float) -> str:
    n = len(returns)
    comp = longterm.equity_curve_compound(returns, start=1.0, risk_frac=risk_frac)
    tot = longterm.total_return(comp)
    ppy, ppy_src = _periods_per_year(n, times, ppy_fallback)
    cagr = longterm.cagr(comp, periods_per_year=ppy, n_periods=n)
    lines = [
        "# CAGR — croissance annuelle composée mesurée (chantier COOL)",
        "",
        f"- trades mesurés : {n}  (colonne R = `{rcol}`, risque {risk_frac * 100:.2f} %/trade)",
        f"- base temps : {ppy_src}",
        f"- rendement total composé sur la période : {tot * 100:.1f} %",
        f"- **CAGR** : {cagr * 100:.1f} % / an",
        "",
        "## Lecture honnête",
        "Le CAGR est l'objectif honnête : il intègre le TEMPS réel, pas seulement le nombre de coups.",
        "Un rendement total flatteur sur 5 ans devient un CAGR modeste — c'est la mesure qui gouverne",
        "l'ambition « viser plus haut ». Comparer au risque dosé : viser un CAGR au-delà de ce que",
        "le drawdown (voir DRAWDOWN_COOL) permet de tenir revient à surdimensionner et à ruiner le compte.",
    ]
    return "\n".join(lines) + "\n"


def _arg(flag: str, default: str) -> str:
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv and sys.argv.index(flag) + 1 < len(sys.argv) else default


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("usage: cagr_report.py trades.csv [out.md] [--risk 0.01] [--rcol R_net] [--timecol exit_time] [--ppy 250]", file=sys.stderr)
        return 2
    risk = float(_arg("--risk", "0.01"))
    rcol = _arg("--rcol", "") or None
    timecol = _arg("--timecol", "") or None
    ppy_fallback = float(_arg("--ppy", "250"))
    returns, times, used, tused = load_rows(args[0], rcol, timecol)
    if not returns:
        print("[cagr] aucun R exploitable", file=sys.stderr)
        return 1
    report = build_report(returns, times, risk, used, ppy_fallback)
    out = args[1] if len(args) > 1 else "reports/CAGR_COOL.md"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"[cagr] écrit {out} (n={len(returns)}, R={used}, time={tused or 'aucun'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
