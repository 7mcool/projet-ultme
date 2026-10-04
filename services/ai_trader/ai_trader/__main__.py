"""CLI : `python -m ai_trader run --state-dir DIR` (un cycle) · `python -m ai_trader report --state-dir DIR`.

DIR contient : state.json (cerveau + compte), trades.csv (journal append-only), REPORT.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

from . import engine, report
from .config import UNIVERSE, guards_enabled
from .data import fetch

TRADE_FIELDS = ("phase", "sym", "style", "side", "opened_utc", "closed_utc", "entry", "sl", "tp", "exit", "reason",
                "pred_r", "cost_r", "r_gross", "r_net", "pnl_usd", "equity")


def _load_state(d: Path, now_ms: int) -> dict:
    p = d / "state.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return engine.new_state(now_ms)


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _read_trades(d: Path) -> list[dict]:
    p = d / "trades.csv"
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _append_trades(d: Path, rows: list[dict]) -> None:
    p = d / "trades.csv"
    new = not p.exists()
    with p.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TRADE_FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)


def cmd_run(d: Path) -> int:
    d.mkdir(parents=True, exist_ok=True)
    now_ms = int(time.time() * 1000)
    state = _load_state(d, now_ms)
    bars, errors = {}, {}
    for inst in UNIVERSE:
        try:
            bars[inst.name] = fetch(inst, now_ms)
            if not bars[inst.name]:
                errors[inst.name] = "aucune bougie close reçue"
        except Exception as e:  # réseau / format : on saute l'instrument, il sera rattrapé au run suivant
            errors[inst.name] = f"{type(e).__name__}: {str(e)[:120]}"
    if len(errors) == len(UNIVERSE):
        print("ÉCHEC : aucun fournisseur de données n'a répondu.", errors, file=sys.stderr)
        return 2
    guards = guards_enabled()
    t0 = time.time()
    closed = engine.run(state, bars, now_ms, guards=guards)
    _append_trades(d, closed)
    _write_atomic(d / "state.json", json.dumps(state, separators=(",", ":")))
    md = report.build(state, _read_trades(d), now_ms, guards, errors)
    _write_atomic(d / "REPORT.md", md)
    print(f"{state['runs'][-1]['events']} bougies traitées en {time.time() - t0:.1f}s · {len(closed)} trades clôturés · "
          f"{len(state['positions'])} ouverts · equity {state['account']['equity']:.2f} · erreurs {len(errors)}")
    return 0


def cmd_report(d: Path) -> int:
    state = json.loads((d / "state.json").read_text(encoding="utf-8"))
    print(report.build(state, _read_trades(d), int(time.time() * 1000), guards_enabled(), {}))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ai_trader", description="IA de trading autonome — paper, préquentielle.")
    ap.add_argument("command", choices=("run", "report"))
    ap.add_argument("--state-dir", default="state", type=Path)
    a = ap.parse_args(argv)
    return cmd_run(a.state_dir) if a.command == "run" else cmd_report(a.state_dir)


if __name__ == "__main__":
    sys.exit(main())
