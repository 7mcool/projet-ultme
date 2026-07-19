"""Lecture des bougies exportées par l'EA : BARS_<SYM>_<TF>.csv dans le Common/Files MT5.

Format ligne (écrit par OmniBarExport.mqh) : ts;open;high;low;close;volume  (ts = ms epoch, ';' séparateur).
On ne garde que les bougies CLÔTURÉES ; l'EA n'exporte que des bougies closes.
"""
from __future__ import annotations

import os
import time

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


def file_status(bridge_dir: str, symbol: str, tf: str, max_age_seconds: float) -> dict:
    """État des dernières données closes, avec une grâce après la clôture attendue.

    D1 et H4 ne sont réécrits qu'à l'ouverture d'une nouvelle bougie. Comparer leur
    mtime à une limite unique de 15 minutes les déclarait donc périmés presque toute
    la journée. La date de la dernière bougie close est la référence correcte.
    """
    path = os.path.join(bridge_dir, f"BARS_{symbol}_{tf}.csv")
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            parsed = parse_bars(f.read())
    except OSError:
        return {"status": "MISSING", "age_s": None}
    if not parsed:
        return {"status": "INVALID", "age_s": None}
    tf_seconds = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800,
                  "H1": 3600, "H4": 14400, "D1": 86400}.get(tf.upper())
    if tf_seconds is None:
        return {"status": "INVALID", "age_s": None}
    close_ts = parsed[-1].ts / 1000.0 + tf_seconds
    age_s = max(0.0, time.time() - close_ts)
    # Une barre close reste la dernière observation disponible jusqu'à la
    # clôture de la barre suivante. `max_age_seconds` est la grâce réseau/EA.
    allowed_age = tf_seconds + max_age_seconds
    status = "OK" if max_age_seconds > 0 and age_s <= allowed_age else "STALE"
    return {"status": status, "age_s": round(age_s, 1),
            "last_bar_ts": parsed[-1].ts}
