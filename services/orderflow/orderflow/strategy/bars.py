"""Lecture des bougies exportées par l'EA : BARS_<SYM>_<TF>.csv dans le Common/Files MT5.

Format ligne (écrit par OmniBarExport.mqh) : ts;open;high;low;close;volume  (ts = ms epoch, ';' séparateur).
On ne garde que les bougies CLÔTURÉES ; l'EA n'exporte que des bougies closes.
"""
from __future__ import annotations

import os

from .types import Bar


def parse_bars(text: str) -> list[Bar]:
    out: list[Bar] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.lower().startswith("ts"):
            continue
        p = line.split(";")
        if len(p) < 5:
            continue
        try:
            ts = int(float(p[0]))
            o, h, l, c = float(p[1]), float(p[2]), float(p[3]), float(p[4])
            v = float(p[5]) if len(p) > 5 else 0.0
        except ValueError:
            continue
        out.append(Bar(ts, o, h, l, c, v))
    out.sort(key=lambda b: b.ts)
    return out


def read_bars(bridge_dir: str, symbol: str, tf: str) -> list[Bar]:
    path = os.path.join(bridge_dir, f"BARS_{symbol}_{tf}.csv")
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return parse_bars(f.read())
    except OSError:
        return []
