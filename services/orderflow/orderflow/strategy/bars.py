"""Lecture des bougies exportées par l'EA : BARS_<SYM>_<TF>.csv dans le Common/Files MT5.

Format ligne (écrit par OmniBarExport.mqh) : ts;open;high;low;close;volume  (ts = ms epoch, ';' séparateur).
On ne garde que les bougies CLÔTURÉES ; l'EA n'exporte que des bougies closes.
"""
from __future__ import annotations

import datetime as dt
import os
import time

from .types import Bar

# Fermeture hebdomadaire FX/métaux/indices (approx Exness, alignée sur instruments.is_open) :
# vendredi 21:00 UTC → dimanche 22:00 UTC = 49 h sans aucune bougie nouvelle possible.
_WEEKEND_CLOSED_SECONDS = 49 * 3600
_WEEK_SECONDS = 7 * 24 * 3600


# Durée d'une unité de temps, en secondes. UNE seule table pour tout le service : l'âge d'une bougie
# se juge sur sa CLÔTURE (ts d'ouverture + durée), jamais sur son ouverture — sinon une H4 est
# déclarée « périmée » alors qu'elle vient à peine de fermer (bug DXY : perçu périmé ~50 % du temps).
_TF_SECONDS = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800,
               "H1": 3600, "H4": 14400, "D1": 86400, "W1": 604800}


def tf_seconds(tf: str) -> int | None:
    """Durée d'une bougie de cette UT en secondes. None si l'UT est inconnue (aucune supposition)."""
    return _TF_SECONDS.get(str(tf or "").upper())


def close_ts_ms(bar, tf: str) -> int | None:
    """Timestamp de CLÔTURE (ms) d'une bougie : ouverture + durée de l'UT. None si UT inconnue."""
    dur = tf_seconds(tf)
    if dur is None or bar is None:
        return None
    return int(bar.ts) + dur * 1000


def _weekend_overlap_seconds(start_ts: float, end_ts: float) -> float:
    """Secondes de fermeture hebdo (ven 21:00 UTC → dim 22:00 UTC) dans [start_ts, end_ts].

    Sert à mesurer l'âge des bougies en TEMPS-MARCHÉ : pendant la fermeture, aucune
    bougie ne peut clôturer, donc ce temps ne doit pas compter comme du retard.
    (UTC sans DST : avancer de 7 jours retombe exactement sur ven 21:00 UTC.)
    """
    if end_ts <= start_ts:
        return 0.0
    d = dt.datetime.fromtimestamp(start_ts, tz=dt.timezone.utc)
    friday = (d - dt.timedelta(days=(d.weekday() - 4) % 7)).replace(
        hour=21, minute=0, second=0, microsecond=0)
    w_start = friday.timestamp()
    if w_start > start_ts:
        w_start -= _WEEK_SECONDS
    total = 0.0
    while w_start < end_ts:
        w_end = w_start + _WEEKEND_CLOSED_SECONDS
        total += max(0.0, min(end_ts, w_end) - max(start_ts, w_start))
        w_start += _WEEK_SECONDS
    return total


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


def file_status(bridge_dir: str, symbol: str, tf: str, max_age_seconds: float,
                weekend_open: bool = True) -> dict:
    """État des dernières données closes, avec une grâce après la clôture attendue.

    D1 et H4 ne sont réécrits qu'à l'ouverture d'une nouvelle bougie. Comparer leur
    mtime à une limite unique de 15 minutes les déclarait donc périmés presque toute
    la journée. La date de la dernière bougie close est la référence correcte.

    weekend_open=False (FX/métaux/indices) : l'âge est compté en TEMPS-MARCHÉ — la
    fermeture hebdo (ven 21:00 → dim 22:00 UTC) est soustraite. Sans cela, la D1 de
    vendredi (48-72 h d'âge mural lundi, limite 24 h 15) rendait tous ces instruments
    STALE tout le lundi et faisait clôturer leurs signaux en masse (bug 2026-07-19).
    """
    path = os.path.join(bridge_dir, f"BARS_{symbol}_{tf}.csv")
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            parsed = parse_bars(f.read())
    except OSError:
        return {"status": "MISSING", "age_s": None}
    if not parsed:
        return {"status": "INVALID", "age_s": None}
    tf_s = tf_seconds(tf)
    if tf_s is None:
        return {"status": "INVALID", "age_s": None}
    close_ts = parsed[-1].ts / 1000.0 + tf_s
    now = time.time()
    age_s = max(0.0, now - close_ts)
    if not weekend_open:
        age_s = max(0.0, age_s - _weekend_overlap_seconds(close_ts, now))
    # Une barre close reste la dernière observation disponible jusqu'à la
    # clôture de la barre suivante. `max_age_seconds` est la grâce réseau/EA.
    allowed_age = tf_s + max_age_seconds
    status = "OK" if max_age_seconds > 0 and age_s <= allowed_age else "STALE"
    return {"status": status, "age_s": round(age_s, 1),
            "last_bar_ts": parsed[-1].ts}
