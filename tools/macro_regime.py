#!/usr/bin/env python3
# macro_regime.py - L'IA MACRO (detecteur de regime risk-on/risk-off). Pas de prediction de prix.
# Idee causale: le risk-off = le DOLLAR monte contre TOUTES les paires (SYNCHRONISATION), pas la volatilite.
# DXY synthetique depuis les majeures + score de synchronisation -> label regime. Teste sur crise 2008 + calme.
import datetime as dt, numpy as np, pandas as pd
import dukascopy_python as dk
from dukascopy_python.instruments import (INSTRUMENT_FX_MAJORS_EUR_USD as EU,
  INSTRUMENT_FX_MAJORS_GBP_USD as GU, INSTRUMENT_FX_MAJORS_AUD_USD as AU, INSTRUMENT_FX_MAJORS_NZD_USD as NU,
  INSTRUMENT_FX_MAJORS_USD_JPY as UJ, INSTRUMENT_FX_MAJORS_USD_CHF as UC, INSTRUMENT_FX_MAJORS_USD_CAD as UD)
USDQUOTE={"EURUSD":EU,"GBPUSD":GU,"AUDUSD":AU,"NZDUSD":NU}   # USD = quote -> force USD ~ 1/prix
USDBASE ={"USDJPY":UJ,"USDCHF":UC,"USDCAD":UD}               # USD = base  -> force USD ~ prix
def fetch(inst,y0,y1):
    fr=[]
    for y in range(y0,y1):
        try: fr.append(dk.fetch(inst,dk.INTERVAL_HOUR_4,dk.OFFER_SIDE_BID,dt.datetime(y,1,1),dt.datetime(y+1,1,1)))
        except Exception: pass
    if not fr: return None
    s=pd.concat(fr).close
    return s[~s.index.duplicated(keep="first")].sort_index()

def build(y0,y1,label):
    series={}
    for n,i in {**USDQUOTE,**USDBASE}.items():
        s=fetch(i,y0,y1)
        if s is not None: series[n]=s
    df=pd.DataFrame(series).dropna()
    # log-rendement de la FORCE USD pour chaque paire (USD quote -> -ret prix ; USD base -> +ret prix)
    usd=pd.DataFrame(index=df.index)
    for n in df.columns:
        r=np.log(df[n]).diff()
        usd[n]= -r if n in USDQUOTE else r
    # DXY synthetique = cumul de la force USD moyenne
    dxy=usd.mean(axis=1).cumsum()
    # SYNCHRONISATION = |fraction des paires ou USD monte - 0.5|*2, lisse ; + pente DXY
    sync=( (usd>0).mean(axis=1).rolling(30).mean() )      # part des paires ou USD monte (lisse ~5j)
    dxyslope=pd.Series(dxy,index=df.index).diff(30)       # pente DXY sur ~5j
    # RISK-OFF = USD monte de facon synchronisee (sync haute) ET DXY en hausse
    riskoff = ((sync>0.62) & (dxyslope>dxyslope.quantile(0.6))).astype(int)
    print(f"== {label} ({df.index.min().date()}->{df.index.max().date()}, {len(df)} barres) ==")
    print(f"  part du temps en RISK-OFF detecte : {100*riskoff.mean():.0f}%")
    # repartition annuelle du risk-off
    rr=pd.DataFrame({"ro":riskoff}); rr["yr"]=rr.index.year
    yrs=" ".join(f"{y}:{100*g.ro.mean():.0f}%" for y,g in rr.groupby("yr"))
    print(f"  risk-off par an : {yrs}")
    return df.index, riskoff.values, dxy.values

print("DETECTEUR MACRO (synchronisation USD) — un bon detecteur doit voir BEAUCOUP de risk-off en 2008, PEU en 2021-25.\n")
build(2007,2012,"CRISE 2007-2011")
print()
build(2021,2026,"CALME 2021-2025")
print("\nValide SEULEMENT si risk-off >>en 2008 (Lehman) que 2021-25. Sinon le detecteur ne distingue pas mieux que la vol.")
