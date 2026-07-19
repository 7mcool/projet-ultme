#!/usr/bin/env python3
# regime_sizer.py - LE GARDIEN : detecteur de regime (volatilite causale) -> adapte la taille de lot.
# But DEFENSIF : couper le risque en crise, modere en calme. Teste sur USDJPY crise 2008 + clement 2021-26.
# Prouve que: (1) profil defensif coupe le DD de crise, (2) "5% en calme" est catastrophique meme hors crise.
import numpy as np, pandas as pd
def proxy(path):
    df=pd.read_csv(path,index_col=0,parse_dates=True); df.columns=[c.lower() for c in df.columns]
    o,h,l,c=df.open.values,df.high.values,df.low.values,df.close.values; n=len(df)
    tr=np.maximum(h[1:]-l[1:],np.maximum(abs(h[1:]-c[:-1]),abs(l[1:]-c[:-1])))
    atr=np.full(n,np.nan); atr[14:]=pd.Series(tr).rolling(14).mean().values[13:]
    vol=atr/c
    volpct=pd.Series(vol).rolling(250,min_periods=50).apply(lambda x:(x[-1]>=x).mean(),raw=True).values  # percentile causal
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
    rows=[]
    for (i,d) in sigs:
        if np.isnan(atr[i]) or atr[i]<=0 or np.isnan(volpct[i]): continue
        e=c[i]; R=2*atr[i]; tp=e+d*R; sv=e-d*R; res=None
        for j in range(i+1,min(i+200,n)):
            if d==1:
                if l[j]<=sv: res=-1; break
                if h[j]>=tp: res=1; break
            else:
                if h[j]>=sv: res=-1; break
                if l[j]<=tp: res=1; break
        if res is not None: rows.append((df.index[i], res, volpct[i]))
    return rows

CRISE=proxy("/config/duka_USDJPY_H4.csv")          # 2007-2013 (dont crise 2008)
CALME=proxy("/config/duka_USDJPY_H4_recent.csv")   # 2021-2025

def riskmult(profile, vp):
    if profile=="plat 1%": return 0.01
    if profile=="defensif": return 0.015 if vp<0.70 else (0.006 if vp<0.90 else 0.0025)  # calme1.5 / elev0.6 / crise0.25
    if profile=="ton 5/10%": return 0.05 if vp<0.70 else (0.02 if vp<0.90 else 0.01)
    return 0.01
def sim(trades, profile):
    eq=peak=1.0; mdd=0.0
    for (t,res,vp) in trades:
        if profile=="garde-equity":
            dd=(peak-eq)/peak  # drawdown courant de l'equite -> reduit la mise (anti-martingale)
            rk=0.01 if dd<0.08 else (0.005 if dd<0.16 else 0.0025)
        else:
            rk=riskmult(profile,vp)
        eq*= (1+ res*rk)   # res=+1/-1 (R, SL=TP=2ATR)
        if eq<=0.05: return (-100.0, 95.0)   # ruine
        if eq>peak: peak=eq
        d=100*(peak-eq)/peak
        if d>mdd: mdd=d
    return ((eq-1)*100, mdd)

print("LE GARDIEN — detecteur de regime (vol causale) -> taille de lot. USDJPY.\n")
print(f"{'profil':>11} | {'CRISE 2007-13 net/DD':>22} | {'CLEMENT 2021-25 net/DD':>24}")
print("-"*64)
for p in ("plat 1%","defensif","garde-equity","ton 5/10%"):
    nc,dc=sim(CRISE,p); nr,dr=sim(CALME,p)
    print(f"{p:>11} | {nc:>+8.0f}% DD {dc:>5.1f}%      | {nr:>+8.0f}% DD {dr:>5.1f}%")
print("\nDefensif = couper en crise (DD plus bas) sans tuer le calme. 'ton 5/10%' = DD enorme meme en calme.")
