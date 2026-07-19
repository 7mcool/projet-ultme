#!/usr/bin/env python3
# trend_filter_test.py - Le filtre USDJPY = "trader avec la tendance" (XAI). Cette regle TRANSPARENTE
# generalise-t-elle ? Par paire : take-all vs trend-aligned-only vs counter-trend, en DEV/TEST (OOS).
# Si "with-trend" bat "take-all" sur plusieurs paires -> regle transparente deployable (mieux qu'un ONNX opaque).
#   usage: python trend_filter_test.py ds1.csv:NOM ds2.csv:NOM ...
import sys, datetime as dt, pandas as pd
SPLIT=pd.Timestamp("2025-02-01")
def stats(d):
    n=len(d)
    if n==0: return (0,0,0)
    w=(d.profit>0).mean()*100; gp=d.profit[d.profit>0].sum(); gl=-d.profit[d.profit<0].sum()
    return (n, w, gp/gl if gl>0 else 99)
print(f"{'marche':>8} | {'segment':>14} | {'DEV n/win/PF':>22} | {'TEST n/win/PF':>22}")
print("-"*78)
for a in sys.argv[1:]:
    path,name=a.rsplit(":",1)
    df=pd.read_csv(path,parse_dates=["t"])
    dev=df[df.t<SPLIT]; tst=df[df.t>=SPLIT]
    for seg,fn in (("take-all",lambda d:d),("with-trend",lambda d:d[d.trend_aligned==1]),("counter-trend",lambda d:d[d.trend_aligned==0])):
        nd,wd,pd_=stats(fn(dev)); nt,wt,pt=stats(fn(tst))
        print(f"{name:>8} | {seg:>14} | {nd:>4d} {wd:>4.0f}% {pd_:>5.2f}        | {nt:>4d} {wt:>4.0f}% {pt:>5.2f}")
    print("-"*78)
print("\nGENERALISE si 'with-trend' > 'take-all' en PF sur DEV ET TEST, sur plusieurs paires. Sinon = quirk USDJPY/regime.")
