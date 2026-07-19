#!/usr/bin/env python3
# fetch_news_history.py - Tire l'historique du calendrier economique (ecocal / ForexFactory-Investing)
# sur la fenetre de backtest, par tranches mensuelles (robuste + reprise), dedup, et sauvegarde un CSV
# exploitable par le matching news<->signaux CHoCH. NE FAIT AUCUN TRADE - lecture/donnees seulement.
#   venv: /config/mlenv ; usage: python fetch_news_history.py 2023-06-01 2026-06-22 /chemin/news_history.csv
import sys, time, datetime as dt
import pandas as pd
from ecocal import Calendar

START = sys.argv[1] if len(sys.argv) > 1 else "2023-06-01"
END   = sys.argv[2] if len(sys.argv) > 2 else "2026-06-22"
OUT   = sys.argv[3] if len(sys.argv) > 3 else "/tmp/news_history.csv"

def get_df(ec):
    for a in ("calendar", "data", "df"):
        o = getattr(ec, a, None)
        if isinstance(o, pd.DataFrame):
            return o
    return None

def months(start, end):
    d = dt.date.fromisoformat(start); e = dt.date.fromisoformat(end)
    while d < e:
        nxt = (d.replace(day=28) + dt.timedelta(days=7)).replace(day=1)  # 1er du mois suivant
        yield d.isoformat(), min(nxt, e).isoformat()
        d = nxt

frames, total = [], 0
for a, b in months(START, END):
    for attempt in range(3):
        try:
            ec = Calendar(startHorizon=a, endHorizon=b, withDetails=False)
            df = get_df(ec)
            n = 0 if df is None else len(df)
            total += n
            if df is not None and n:
                frames.append(df)
            print(f"[ok] {a}->{b}  events={n}  cumul={total}", flush=True)
            break
        except Exception as e:
            print(f"[retry {attempt+1}] {a}->{b}  err={e}", flush=True)
            time.sleep(3)
    time.sleep(0.5)

if not frames:
    sys.exit("Aucun evenement recupere.")
allev = pd.concat(frames, ignore_index=True).drop_duplicates(subset=["Id"])
allev = allev.sort_values("Start").reset_index(drop=True)
allev.to_csv(OUT, index=False)
hi = (allev["Impact"] == "HIGH").sum()
print(f"\nTOTAL {len(allev)} evenements uniques  (HIGH={hi})  -> {OUT}")
print("Devises:", ", ".join(sorted(allev['Currency'].dropna().unique())[:30]))
print("Periode:", allev['Start'].min(), "->", allev['Start'].max())
