#!/usr/bin/env python3
# portfolio_filtered.py - ETAPE 2 du "fait tout" : le filtre ML (OOS) + sizing news-aware ameliorent-ils
# VRAIMENT le portefeuille B vs brut ? Filtre walk-forward sur les paires filtrables (USDJPY), tout garde
# sur les autres, sizing news-aware valide. Compare net%/DD/PF en DEV/TEST/GLOBAL.
#   usage: python portfolio_filtered.py THR ds1.csv:Label:filter ds2.csv:Label:nofilter ...
import sys, datetime as dt, numpy as np, pandas as pd
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBClassifier

THR = float(sys.argv[1]); ARGS = sys.argv[2:]
DEPOSIT = 100000.0; RISK = 0.01; SPLIT = pd.Timestamp("2025-02-01")
FEATS = ["dir","session","hour","dow","spread","atr_pips","sl_pips","sl_atr","rr","trend","trend_aligned","adx","rsi","dist_news","pair"]
def params(): return dict(max_depth=3,n_estimators=140,learning_rate=0.05,subsample=0.8,colsample_bytree=0.8,min_child_weight=5,reg_lambda=1.0,eval_metric="logloss",n_jobs=2,random_state=42)

def oos_proba(df):
    X=df[FEATS].values; y=df["win"].values; p=np.full(len(df),np.nan)
    for tr,te in TimeSeriesSplit(n_splits=5).split(X):
        m=XGBClassifier(**params()); m.fit(X[tr],y[tr]); p[te]=m.predict_proba(X[te])[:,1]
    return p

# collecte des trades gardes : (t, profit, dist_news)
def collect(filtered):
    rows=[]
    for a in ARGS:
        path,label,mode=a.rsplit(":",2)
        df=pd.read_csv(path,parse_dates=["t"]).sort_values("t").reset_index(drop=True)
        if filtered and mode=="filter":
            pr=oos_proba(df); keep=np.isnan(pr)|(pr>=THR)   # warmup (non note) garde
            df=df[keep]
        for _,r in df.iterrows(): rows.append((r["t"],float(r["profit"]),float(r["dist_news"])))
    rows.sort()
    return rows

def sim(rows, sized, lo, hi):
    eq=peak=DEPOSIT; mdd=0.0; gp=gl=0.0; n=0
    for t,p,nm in rows:
        if not (lo<=t<hi): continue
        n+=1; R=p/(RISK*DEPOSIT); m=(1.3 if nm<=90 else 0.9) if sized else 1.0
        d=R*RISK*m; eq*=(1+d)
        if eq>peak: peak=eq
        dd=100*(peak-eq)/peak
        if dd>mdd: mdd=dd
        if R*m>0: gp+=R*m
        elif R*m<0: gl+=-R*m
    net=(eq/DEPOSIT-1)*100; pf=gp/gl if gl>0 else 99
    return n,net,mdd,pf

base=collect(False); filt=collect(True)
print(f"{'config':>26} | {'periode':>16} | {'trades':>6} | {'net%':>7} | {'DD':>6} | {'PF':>5}")
print("-"*88)
for label,rows,sized in (("B BRUT (tout, plat)",base,False),
                         ("B + FILTRE + sizing",filt,True)):
    for per,lo,hi in (("GLOBAL",dt.datetime.min,dt.datetime.max),("DEV",dt.datetime.min,SPLIT.to_pydatetime()),("TEST",SPLIT.to_pydatetime(),dt.datetime.max)):
        n,net,mdd,pf=sim(rows,sized,lo,hi)
        print(f"{label:>26} | {per:>16} | {n:>6} | {net:>+6.0f}% | {mdd:>5.1f}% | {pf:>5.2f}")
    print("-"*88)
