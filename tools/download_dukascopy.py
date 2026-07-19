#!/usr/bin/env python3
# download_dukascopy.py - Telecharge USDJPY H4 (Dukascopy) sur un regime YEN-FORT (2007-2013) pour le test
# decisif : le filtre USDJPY (entraine 2021-2026 yen-faible) survit-il a un regime oppose ?
import sys, datetime as dt, pandas as pd
import dukascopy_python as dk
from dukascopy_python.instruments import INSTRUMENT_FX_MAJORS_USD_JPY as USDJPY
OUT=sys.argv[1] if len(sys.argv)>1 else "/config/duka_USDJPY_H4.csv"
frames=[]
for y in range(2007,2014):
    try:
        d=dk.fetch(USDJPY, dk.INTERVAL_HOUR_4, dk.OFFER_SIDE_BID, dt.datetime(y,1,1), dt.datetime(y+1,1,1))
        frames.append(d); print(f"[ok] {y}: {len(d)} barres  close {d.close.min():.1f}-{d.close.max():.1f}", flush=True)
    except Exception as e:
        print(f"[err] {y}: {e}", flush=True)
df=pd.concat(frames)
df.to_csv(OUT)
print(f"\nTOTAL {len(df)} barres H4  {df.index.min()} -> {df.index.max()}  -> {OUT}")
print("Niveau USDJPY par an (close moyen) — yen FORT = bas niveau :")
df["yr"]=df.index.year
for y,g in df.groupby("yr"): print(f"  {y}: {g.close.mean():.1f}  ({g.close.min():.1f}-{g.close.max():.1f})")
