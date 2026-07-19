#!/usr/bin/env python3
# regime_switch_test.py - L'idee multi-regime de l'utilisateur : trader DANS le sens du regime MACRO.
# Regime = USDJPY vs SMA longue (proxy macro tendance). Risk-on (au-dessus) -> CHoCH normal (prendre BUY).
# Risk-off (en-dessous) -> CHoCH inverse (prendre SELL). Compare take-all vs regime-direction, crise + calme.
import sys, numpy as np, pandas as pd
def run(path):
    df=pd.read_csv(path,index_col=0,parse_dates=True); df.columns=[c.lower() for c in df.columns]
    o,h,l,c=df.open.values,df.high.values,df.low.values,df.close.values; n=len(df)
    tr=np.maximum(h[1:]-l[1:],np.maximum(abs(h[1:]-c[:-1]),abs(l[1:]-c[:-1])))
    atr=np.full(n,np.nan); atr[14:]=pd.Series(tr).rolling(14).mean().values[13:]
    sma=pd.Series(c).rolling(300).mean().values  # regime macro (~50 jours en H4)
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
        if np.isnan(atr[i]) or atr[i]<=0 or np.isnan(sma[i]): continue
        e=c[i]; R=2*atr[i]; tp=e+d*R; sv=e-d*R; res=None
        for j in range(i+1,min(i+200,n)):
            if d==1:
                if l[j]<=sv: res=-1; break
                if h[j]>=tp: res=1; break
            else:
                if h[j]>=sv: res=-1; break
                if l[j]<=tp: res=1; break
        if res is not None:
            regime = 1 if c[i]>sma[i] else -1   # macro : au-dessus SMA = risk-on
            rows.append((d, res, regime))
    return pd.DataFrame(rows,columns=["dir","res","regime"])

def stats(g):
    if len(g)==0: return (0,0.0)
    return (len(g), 50+50*g.res.mean())  # win% depuis res +1/-1
for path,label in ((sys.argv[1],"CRISE yen-fort 2007-13"),(sys.argv[2],"CALME yen-faible 2021-25")):
    r=run(path)
    alln,allw=stats(r)
    reg=r[r.dir==r.regime]; regn,regw=stats(reg)          # signal dans le sens du regime macro
    anti=r[r.dir!=r.regime]; antn,antw=stats(anti)
    print(f"== {label} ==")
    print(f"  take-all          : n={alln:>4d} win {allw:>4.0f}%")
    print(f"  sens-du-regime    : n={regn:>4d} win {regw:>4.0f}%   (BUY en risk-on / SELL en risk-off)")
    print(f"  contre-regime     : n={antn:>4d} win {antw:>4.0f}%")
    print()
print("ROBUSTE si 'sens-du-regime' bat 'take-all' (>50%) dans LES DEUX regimes.")
