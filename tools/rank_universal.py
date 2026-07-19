#!/usr/bin/env python3
"""Universal CSV classifier/ranker for EA journals.

Separates diagnostics, rejected research families, valid backtests, and
forward/demo files before ranking. It is read-only by default and prints a
compact summary to stdout so PATCH_PLAN.md can remain the single report file.
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-16", "utf-8-sig", "utf-8", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def to_float(value: str) -> float:
    try:
        return float((value or "0").replace(",", "."))
    except ValueError:
        return 0.0


def classify(path: Path) -> str:
    name = path.name.upper()
    rel = str(path).upper()
    if name.startswith("_") or "SUMMARY" in name:
        return "diagnostics"
    if "RESEARCH" in name or "DIAG" in name or "DIAGNOSTIC" in rel:
        return "diagnostics"
    if re.search(r"EA_V[1-9]", name):
        return "families_rejected"
    if "FORWARD" in rel or "DEMO" in rel:
        return "forward_demo"
    return "valid_backtests"


def parse_file(path: Path) -> dict:
    text = read_text(path)
    rows = [r for r in csv.reader(text.splitlines(), delimiter=";") if r]
    if not rows:
        return {"file": str(path), "category": classify(path), "trades": 0, "net": 0.0, "pf": 0.0, "win_pct": 0.0}

    header = rows[0]
    has_header = header and header[0].strip().lower() in ("datetime", "date")
    data = rows[1:] if has_header else rows
    idx = {h.strip().lower(): i for i, h in enumerate(header)} if has_header else {}
    profits: list[float] = []

    for row in data:
        reason = ""
        profit = 0.0
        if "reason" in idx and "profit" in idx and len(row) > max(idx["reason"], idx["profit"]):
            reason = row[idx["reason"]]
            profit = to_float(row[idx["profit"]])
        elif len(row) >= 34:
            reason = row[4]
            profit = to_float(row[32])
        elif len(row) >= 17:
            reason = row[12]
            profit = to_float(row[14])
        if reason == "CLOSE":
            profits.append(profit)

    wins = [p for p in profits if p > 0]
    losses = [p for p in profits if p < 0]
    gross_win = sum(wins)
    gross_loss = -sum(losses)
    trades = len(profits)
    pf = gross_win / gross_loss if gross_loss > 0 else (999.0 if gross_win > 0 else 0.0)
    return {
        "file": str(path.relative_to(ROOT)),
        "category": classify(path),
        "trades": trades,
        "net": round(sum(profits), 2),
        "pf": round(pf, 2),
        "win_pct": round(100.0 * len(wins) / trades, 1) if trades else 0.0,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*", default=[str(ROOT / "logs" / "runs")])
    ap.add_argument("--top", type=int, default=20)
    args = ap.parse_args()

    files: list[Path] = []
    for item in args.paths:
        p = Path(item)
        if not p.is_absolute():
            p = ROOT / p
        if p.is_dir():
            files.extend(sorted(p.rglob("*.csv")))
        elif p.suffix.lower() == ".csv":
            files.append(p)

    results = [parse_file(p) for p in files if p.is_file()]
    counts: dict[str, int] = {}
    for r in results:
        counts[r["category"]] = counts.get(r["category"], 0) + 1

    print("CSV_CLASSIFICATION")
    for cat in ("valid_backtests", "diagnostics", "families_rejected", "forward_demo"):
        print(f"{cat};{counts.get(cat, 0)}")

    print("")
    print("VALID_BACKTEST_RANKING")
    print("rank;trades;win_pct;net;pf;file")
    valid = [r for r in results if r["category"] == "valid_backtests" and r["trades"] > 0]
    valid.sort(key=lambda r: (r["net"], r["pf"], r["trades"]), reverse=True)
    for i, r in enumerate(valid[: args.top], 1):
        print(f"{i};{r['trades']};{r['win_pct']};{r['net']};{r['pf']};{r['file']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
