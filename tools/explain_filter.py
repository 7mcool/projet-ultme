#!/usr/bin/env python3
# explain_filter.py - XAI : POURQUOI le filtre USDJPY marche ? Importances (gain) + win% par tercile de chaque
# feature -> comprendre ce que le filtre capte (vers une regle transparente). Pas de boite noire.
#   usage: python explain_filter.py dataset.csv
import sys, numpy as np, pandas as pd
from xgboost import XGBClassifier
FEATS=["dir","session","hour","dow","spread","atr_pips","sl_pips","sl_atr","rr","trend","trend_aligned","adx","rsi","pair"]
df=pd.read_csv(sys.argv[1]); X=df[FEATS].values; y=df["win"].values
m=XGBClassifier(max_depth=3,n_estimators=140,learning_rate=0.05,subsample=0.8,colsample_bytree=0.8,min_child_weight=5,reg_lambda=1.0,eval_metric="logloss",n_jobs=2,random_state=42)
m.fit(X,y)
imp=sorted(zip(FEATS,m.feature_importances_),key=lambda x:-x[1])
print(f"USDJPY filtre — {len(df)} trades, win base {100*y.mean():.1f}%\n")
print("Features les plus utiles (gain) :")
for f,v in imp[:6]: print(f"  {f:14s} {v:.3f}")
print("\nWin% par tercile (bas/moyen/haut) — montre le SENS du signal :")
for f,_ in imp[:6]:
    col=df[f].values
    if len(np.unique(col))<3:
        # binaire/categoriel : win% par valeur
        vals=sorted(np.unique(col))[:4]
        s=" ".join(f"{v:g}->{100*y[col==v].mean():.0f}%(n{int((col==v).sum())})" for v in vals)
        print(f"  {f:14s} {s}")
        continue
    q=np.quantile(col,[0,1/3,2/3,1.0])
    parts=[]
    for i in range(3):
        lo,hi=q[i],q[i+1]
        msk=(col>=lo)&(col<=hi) if i==2 else (col>=lo)&(col<hi)
        if msk.sum()>0: parts.append(f"[{lo:.1f}-{hi:.1f}]->{100*y[msk].mean():.0f}%")
    print(f"  {f:14s} {'  '.join(parts)}")
