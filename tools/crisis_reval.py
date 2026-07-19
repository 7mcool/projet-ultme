#!/usr/bin/env python3
# crisis_reval.py - REVALIDATION CRISE 2008 : l'edge CHoCH de base (take-all) tient-il en crise ?
# Pour chaque majeure : telecharge Dukascopy crise (2007-2011) + clement (2021-2025), proxy CHoCH + issue,
# compare win% / PF / esperance. Si l'edge s'effondre en crise -> il etait regime-favorable.
import datetime as dt, numpy as np, pandas as pd
import dukascopy_python as dk
from dukascopy_python.instruments import (
  INSTRUMENT_FX_MAJORS_EUR_USD, INSTRUMENT_FX_MAJORS_USD_JPY, INSTRUMENT_FX_MAJORS_GBP_USD,
  INSTRUMENT_FX_MAJORS_USD_CHF, INSTRUMENT_FX_MAJORS_AUD_USD, INSTRUMENT_FX_MAJORS_USD_CAD,
  INSTRUMENT_FX_MAJORS_NZD_USD)
PAIRS=[("EURUSD",INSTRUMENT_FX_MAJORS_EUR_USD),("USDJPY",INSTRUMENT_FX_MAJORS_USD_JPY),
  ("GBPUSD",INSTRUMENT_FX_MAJORS_GBP_USD),("USDCHF",INSTRUMENT_FX_MAJORS_USD_CHF),
  ("AUDUSD",INSTRUMENT_FX_MAJORS_AUD_USD),("USDCAD",INSTRUMENT_FX_MAJORS_USD_CAD),
  ("NZDUSD",INSTRUMENT_FX_MAJORS_NZD_USD)]

def fetch(inst,y0,y1):
    fr=[]
    for y in range(y0,y1):
        try: fr.append(dk.fetch(inst,dk.INTERVAL_HOUR_4,dk.OFFER_SIDE_BID,dt.datetime(y,1,1),dt.datetime(y+1,1,1)))
        except Exception: pass
    return pd.concat(fr) if fr else None

def simulate(df):
    df=df.copy(); df.columns=[c.lower() for c in df.columns]
    o,h,l,c=df.open.values,df.high.values,df.low.values,df.close.values; n=len(df)
    tr=np.maximum(h[1:]-l[1:],np.maximum(abs(h[1:]-c[:-1]),abs(l[1:]-c[:-1])))
    atr=np.full(n,np.nan); atr[14:]=pd.Series(tr).rolling(14).mean().values[13:]
    W=2; sh=np.zeros(n,bool); sl=np.zeros(n,bool)
    for i in range(W,n-W):
        if h[i]==max(h[i-W:i+W+1]): sh[i]=True
        if l[i]==min(l[i-W:i+W+1]): sl[i]=True
    sigs=[]; lsh=np.nan; lsl=np.nan
    for i in range(W+1,n):
        if sh[i-W]: lsh=h[i-W]
        if sl[i-W]: lsl=l[i-W]
        if not np.isnan(lsh) and c[i]>lsh and c[i-1]<=lsh: sigs.append((i,1))
        elif not np.isnan(lsl) and c[i]<lsl and c[i-1]>=lsl: sigs.append((i,-1))
    wins=[]
    for (i,d) in sigs:
        if np.isnan(atr[i]) or atr[i]<=0: continue
        e=c[i]; R=2*atr[i]; tp=e+d*R; sv=e-d*R; res=None
        for j in range(i+1,min(i+200,n)):
            if d==1:
                if l[j]<=sv: res=-1; break
                if h[j]>=tp: res=1; break
            else:
                if h[j]>=sv: res=-1; break
                if l[j]<=tp: res=1; break
        if res is not None: wins.append(res)
    wins=np.array(wins)
    if len(wins)==0: return (0,0,0,0)
    w=(wins>0).mean()*100; gp=(wins>0).sum(); gl=(wins<0).sum()
    pf=gp/gl if gl>0 else 99; exp=wins.mean()  # +1/-1 par trade (R brut, SL=TP=2ATR)
    return (len(wins),w,pf,exp)

print(f"{'paire':>7} | {'CRISE 2007-2011 (n/win%/PF)':>30} | {'CLEMENT 2021-2025 (n/win%/PF)':>30}")
print("-"*78)
for name,inst in PAIRS:
    dc=fetch(inst,2007,2012); dr=fetch(inst,2021,2026)
    nc,wc,pc,ec=simulate(dc) if dc is not None else (0,0,0,0)
    nr,wr,pr,er=simulate(dr) if dr is not None else (0,0,0,0)
    flag="  edge tient" if (wc>=50 and pc>=1.0) else "  EDGE S'EFFONDRE en crise"
    print(f"{name:>7} | {nc:>5d} {wc:>5.0f}% {pc:>5.2f}            | {nr:>5d} {wr:>5.0f}% {pr:>5.2f}          |{flag}")
print("\nSeuil d'equilibre win%=50 (SL=TP=2ATR). Si win%<50/PF<1 en crise -> l'edge etait regime-favorable.")
