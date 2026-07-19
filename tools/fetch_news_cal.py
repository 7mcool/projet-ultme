#!/usr/bin/env python3
"""Producteur NEWS_CAL.csv (calendrier éco PAR DEVISE) pour le kill-switch news du cerveau OMNI.

Le lecteur (services/orderflow/orderflow/strategy/news.py) attend un CSV `iso_utc;impact;currency`.
Jusqu'ici AUCUN producteur ne l'écrivait → le kill-switch par devise no-oppait en silence. Ce script
comble le trou : il récupère le calendrier hebdo ForexFactory (JSON public, même source que
ai_news_window.sh), filtre les devises suivies + impacts High/Medium/Low, et écrit NEWS_CAL.csv
ATOMIQUEMENT dans le Common/Files de MT5 (bridge).

Dépendance-légère (stdlib urllib/json/datetime) → tourne partout (cron VPS, PC Windows, conteneur MT5).
Usage : python fetch_news_cal.py [BRIDGE_DIR]   (défaut : $CRYPTO_BRIDGE_DIR)
À planifier ~toutes les 30 min (Task Scheduler / cron) sur le terminal démo 436506275.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.request

FF_URLS = [
    "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
    "https://nfs.faireconomy.media/ff_calendar_nextweek.json",
]
# Devises suivies = union des devises des 16 instruments (miroir de strategy/news._SYM_CCY).
CCYS = {"USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF", "SGD"}
IMPACTS = {"High": "HIGH", "Medium": "MEDIUM", "Low": "LOW"}


def _fetch(url: str, timeout: int = 20) -> list:
    req = urllib.request.Request(url, headers={"User-Agent": "omni-newscal/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:                       # noqa: S310 (URL fixe de confiance)
        return json.loads(r.read().decode("utf-8", "ignore"))


def _to_iso_utc(s: str) -> str | None:
    s = (s or "").strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S%z"):
        try:
            return dt.datetime.strptime(s, fmt).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            continue
    try:
        d = dt.datetime.fromisoformat(s)
        d = d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d
        return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S%z")
    except ValueError:
        return None


def build_rows(events: list) -> list[str]:
    """[(evt)] → ['iso_utc;IMPACT;CCY', ...] filtrées (devises suivies + High/Medium/Low)."""
    rows: list[str] = []
    for e in events:
        ccy = (e.get("country") or e.get("currency") or "").strip().upper()
        imp = IMPACTS.get((e.get("impact") or "").strip())
        if not imp or ccy not in CCYS:
            continue
        iso = _to_iso_utc(e.get("date") or e.get("datetime") or "")
        if iso:
            rows.append(f"{iso};{imp};{ccy}")
    return rows


def main() -> int:
    bridge = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CRYPTO_BRIDGE_DIR", "")
    if not bridge:
        print("NEWS_CAL: bridge dir absent (argv[1] ou $CRYPTO_BRIDGE_DIR)", file=sys.stderr)
        return 2
    events: list = []
    for url in FF_URLS:
        try:
            events += _fetch(url)
        except Exception as ex:  # noqa: BLE001 — une source KO ne doit pas tout casser
            print(f"NEWS_CAL: fetch {url} KO ({type(ex).__name__})", file=sys.stderr)
    rows = sorted(set(build_rows(events)))
    if not rows:
        # On NE tronque PAS un fichier existant à zéro (perte du calendrier = kill-switch aveugle) : on log et on sort.
        print("NEWS_CAL: 0 event pertinent (fichier existant conservé)", file=sys.stderr)
        return 1
    os.makedirs(bridge, exist_ok=True)
    path = os.path.join(bridge, "NEWS_CAL.csv")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write("iso_utc;impact;currency\n")
        f.write("\n".join(rows) + "\n")
    os.replace(tmp, path)          # écriture ATOMIQUE (le lecteur ne voit jamais un fichier à moitié écrit)
    print(f"NEWS_CAL: {len(rows)} events -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
