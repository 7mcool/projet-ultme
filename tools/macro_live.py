#!/usr/bin/env python3
# macro_live.py - DETECTEUR MACRO EN LIVE (deploye). Idee causale : le RISK-OFF = le dollar monte contre TOUTES
# les paires en meme temps (SYNCHRONISATION), pas la volatilite. Calcule le DXY synthetique + la synchro sur les
# 30 derniers jours et sort un FACTEUR de risque global (0.5 risk-off / 0.8 neutre / 1.0 risk-on) que l'EA applique
# a TOUTES les paires. Sortie: facteur|regime|detail
import datetime as dt, numpy as np, pandas as pd
import dukascopy_python as dk
from dukascopy_python.instruments import (INSTRUMENT_FX_MAJORS_EUR_USD as EU,
  INSTRUMENT_FX_MAJORS_GBP_USD as GU, INSTRUMENT_FX_MAJORS_AUD_USD as AU, INSTRUMENT_FX_MAJORS_NZD_USD as NU,
  INSTRUMENT_FX_MAJORS_USD_JPY as UJ, INSTRUMENT_FX_MAJORS_USD_CHF as UC, INSTRUMENT_FX_MAJORS_USD_CAD as UD)
USDQUOTE={"EURUSD":EU,"GBPUSD":GU,"AUDUSD":AU,"NZDUSD":NU}   # USD=quote -> force USD ~ -rendement prix
USDBASE ={"USDJPY":UJ,"USDCHF":UC,"USDCAD":UD}               # USD=base  -> force USD ~ +rendement prix
import os, json, urllib.request
def fjson(f,r,detail): print(f"{f}|{r}|{detail}")
def fred(series,limit=6):   # FRED (officiel) : renfort si FRED_KEY dispo dans l'env ; sinon None (comportement inchangé)
    k=os.environ.get("FRED_KEY","")
    if not k: return None
    try:
        u=f"https://api.stlouisfed.org/fred/series/observations?series_id={series}&api_key={k}&file_type=json&sort_order=desc&limit={limit}"
        d=json.load(urllib.request.urlopen(u,timeout=15))
        return [float(o["value"]) for o in d["observations"] if o["value"]!="."]
    except Exception: return None
def yf_last(ticker):
    # yfinance (gratuit) : dernière valeur intraday d'un ticker (ex ^VIX, DX-Y.NYB). None si indispo.
    try:
        import yfinance as yf
        h=yf.Ticker(ticker).history(period="5d",interval="1h")
        if len(h)==0: return None
        return float(h["Close"].dropna().iloc[-1])
    except Exception:
        return None
def fred_stress():
    # RENFORT FRED MUSCLE : jauge de stress macro INDEPENDANTE de la synchro prix (signaux avancés, DEFENSIFS only).
    # Renvoie (stress in [0,1], note). 0=calme, 1=stress extreme. None si pas de cle FRED (comportement inchange).
    if not os.environ.get("FRED_KEY",""): return None,""
    s=0.0; notes=[]
    vix=fred("VIXCLS")                       # peur des marches actions (proxy risque global) - FRED journalier
    vfred=vix[0] if vix else None
    vyf=yf_last("^VIX")                      # yfinance : VIX intraday (plus réactif que le FRED journalier)
    v=max([x for x in (vfred,vyf) if x is not None],default=None)   # on prend le PLUS prudent des deux
    if v is not None:
        src="yf" if (vyf is not None and (vfred is None or vyf>=vfred)) else "fred"
        if   v>=30: s=max(s,0.9); notes.append(f"VIX={v:.0f}!!({src})")
        elif v>=25: s=max(s,0.7); notes.append(f"VIX={v:.0f}!({src})")
        elif v>=20: s=max(s,0.4); notes.append(f"VIX={v:.0f}({src})")
    hy=fred("BAMLH0A0HYM2")                   # spread credit high-yield = meilleur signal de stress credit
    if hy and len(hy)>=5:
        h=hy[0]; rising=h>hy[4]
        if   h>=6.0: s=max(s,0.9); notes.append(f"HY={h:.1f}%!!")
        elif h>=5.0: s=max(s,0.6); notes.append(f"HY={h:.1f}%"+("↑" if rising else ""))
        elif rising and h>=4.0: s=max(s,0.4); notes.append(f"HY={h:.1f}%↑")
    spr=fred("T10Y2Y")                        # courbe des taux : inversion = signal recession
    if spr and spr[0]<0: s=max(s,0.35); notes.append(f"courbe({spr[0]:.2f})")
    return s," ".join(notes)
try:
    end=dt.datetime.utcnow(); start=end-dt.timedelta(days=30)
    series={}
    for n,i in {**USDQUOTE,**USDBASE}.items():
        try:
            s=dk.fetch(i,dk.INTERVAL_HOUR_4,dk.OFFER_SIDE_BID,start,end).close
            series[n]=s[~s.index.duplicated(keep="first")].sort_index()
        except Exception: pass
    df=pd.DataFrame(series).dropna()
    if len(df)<20 or df.shape[1]<5:
        fjson("0.8","NEUTRE (donnees insuffisantes)","fallback"); raise SystemExit
    usd=pd.DataFrame(index=df.index)
    for n in df.columns:
        r=np.log(df[n]).diff()
        usd[n]= -r if n in USDQUOTE else r
    recent=usd.tail(12)                                  # ~2 jours
    up_frac=float((recent>0).mean(axis=1).mean())        # part moyenne de paires ou USD monte (synchro)
    dxy_move=float(usd.tail(12).mean(axis=1).sum())      # mouvement net USD recent
    # RENFORT FRED : DXY officiel en hausse + courbe des taux inversée = confirmation risk-off
    fnote=""; dxy=fred("DTWEXBGS")
    if dxy and len(dxy)>=2 and dxy[0]>dxy[1]: up_frac=max(up_frac,0.62); fnote+=" DXY-officiel↑"
    # base : synchro dollar (dukascopy)
    if up_frac>=0.62 and dxy_move>0:
        f,r="0.5","RISK-OFF (dollar fort synchronisé, prudence)"
    elif up_frac<=0.38 and dxy_move<0:
        f,r="1.0","RISK-ON (dollar faible, appétit pour le risque)"
    else:
        f,r="0.8","NEUTRE (pas de tendance dollar claire)"
    # RENFORT FRED MUSCLE : le stress macro (VIX/credit/courbe) peut FORCER la prudence meme si la synchro prix est muette
    # (signaux avancés, DEFENSIFS uniquement : ils ne PEUVENT QUE réduire le facteur, jamais l'augmenter).
    st,snote=fred_stress()
    if st is not None and st>0:
        fnote+=f" [{snote}]"
        if   st>=0.85: f,r="0.4","RISK-OFF FORT (stress macro FRED)"             # cap dur sur stress extreme
        elif st>=0.6:  f,r=str(min(float(f),0.5)),r+" +stress-FRED"
        elif st>=0.4:  f,r=str(min(float(f),0.7)),r+" +tension-FRED"
    fjson(f,r,f"synchro={up_frac:.0%} mouvement_USD={dxy_move:+.4f}{fnote}")
except SystemExit:
    pass
except Exception as e:
    print(f"0.8|NEUTRE (erreur)|{str(e)[:40]}")
