#!/usr/bin/env python3
"""CLOSURE — discipline mesurable des clôtures TARGET/STOP/OTHER (chantier COOL long terme).

La méthode des cours impose TP FIX 1R / SL structurel : la discipline se MESURE en regardant où les
trades se ferment réellement. Trop de clôtures OTHER (ni TP ni SL — sorties discrétionnaires,
trailing, BE) = dérive vs la charte (« trailing/partiel/BE mesurés perdants »). Cet outil compte la
répartition sur des trades réels.

Deux modes, sans invention :
- si une colonne de PRIX de sortie existe (exit_price/exit/close_price), on classe via le socle
  `longterm.classify_close` (source unique, miroir de la règle SQL du digest) ;
- sinon on retombe sur la colonne de RAISON déjà écrite par le backtest/EA (exit_reasons : EXIT_TP →
  TARGET, EXIT_SL → STOP, reste → OTHER). Le mode utilisé est annoncé dans le rapport.

Fidèle à la charte : MESURE seule, aucune décision.

Usage : python closure_discipline.py trades.csv [out.md] [--tol 0.15]
"""
from __future__ import annotations

import csv
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "services", "orderflow"))
from orderflow.strategy import longterm  # noqa: E402

_EXITPRICE = ("exit_price", "exit", "close_price", "exit_close", "price_exit")
_REASON = ("exit_reasons", "exit_reason", "reason", "close_type")


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _classify_by_reason(v: str) -> str:
    u = (v or "").upper()
    if "TP" in u or "TARGET" in u:
        return "TARGET"
    if "SL" in u or "STOP" in u:
        return "STOP"
    return "OTHER"


def classify_rows(rows: list[dict], tol: float) -> tuple[dict, str]:
    """Retourne ({TARGET,STOP,OTHER,UNKNOWN: n}, mode). mode='price' (socle) ou 'reason' (repli)."""
    cols = rows[0].keys() if rows else []
    pcol = next((c for c in _EXITPRICE if c in cols), None)
    rcol = next((c for c in _REASON if c in cols), None)
    counts = {"TARGET": 0, "STOP": 0, "OTHER": 0, "UNKNOWN": 0}
    if pcol:
        for row in rows:
            k = longterm.classify_close(_num(row.get(pcol)), _num(row.get("entry")),
                                        _num(row.get("sl")), _num(row.get("tp")), tol=tol)
            counts[k if k in counts else "UNKNOWN"] += 1
        return counts, f"price ({pcol} via longterm.classify_close)"
    if rcol:
        for row in rows:
            counts[_classify_by_reason(row.get(rcol, ""))] += 1
        return counts, f"reason ({rcol}, repli)"
    raise SystemExit(f"[closure] ni prix de sortie {_EXITPRICE} ni raison {_REASON} trouvés")


def build_report(counts: dict, mode: str, tol: float) -> str:
    n = sum(counts.values())
    pct = lambda k: (100.0 * counts[k] / n) if n else 0.0
    lines = [
        "# CLOSURE — discipline des clôtures TARGET/STOP/OTHER (chantier COOL)",
        "",
        f"- trades classés : {n}  (mode : {mode}, tolérance {tol * 100:.0f} %)",
        f"- **TARGET (TP touché)** : {counts['TARGET']}  ({pct('TARGET'):.1f} %)",
        f"- **STOP (SL touché)** : {counts['STOP']}  ({pct('STOP'):.1f} %)",
        f"- **OTHER (ni TP ni SL)** : {counts['OTHER']}  ({pct('OTHER'):.1f} %)",
    ]
    if counts["UNKNOWN"]:
        lines.append(f"- indéterminés (données manquantes) : {counts['UNKNOWN']}")
    lines += [
        "",
        "## Lecture honnête",
        "TP FIX 1R = beaucoup de TARGET/STOP nets et peu d'OTHER. Une part d'OTHER élevée trahit des",
        "sorties discrétionnaires (trailing/partiel/BE) que la charte mesure perdantes : à confronter",
        "au P&L de ces OTHER avant d'y accorder du poids. La discipline est ici un FAIT mesuré, pas une",
        "intention.",
    ]
    return "\n".join(lines) + "\n"


def _arg(flag: str, default: str) -> str:
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv and sys.argv.index(flag) + 1 < len(sys.argv) else default


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("usage: closure_discipline.py trades.csv [out.md] [--tol 0.15]", file=sys.stderr)
        return 2
    tol = float(_arg("--tol", "0.15"))
    with open(args[0], newline="", encoding="utf-8", errors="ignore") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("[closure] CSV vide", file=sys.stderr)
        return 1
    counts, mode = classify_rows(rows, tol)
    report = build_report(counts, mode, tol)
    out = args[1] if len(args) > 1 else "reports/CLOSURE_COOL.md"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"[closure] écrit {out} (n={sum(counts.values())}, mode={mode})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
