#!/usr/bin/env python3
# permutation_test.py - BANC SYSTEMATIQUE : pour chaque marche, AUC walk-forward reelle vs distribution NULLE
# (labels melanges K fois) -> p-value. Bonferroni pour N marches = 0.05/N. Reponse definitive : quelles paires
# acceptent un filtre ML (p significatif) et lesquelles restent "prendre tout".
#   usage: python permutation_test.py K ds1.csv:NOM1 ds2.csv:NOM2 ...
import sys, numpy as np, pandas as pd
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import roc_auc_score
from xgboost import XGBClassifier
FEATS=["dir","session","hour","dow","spread","atr_pips","sl_pips","sl_atr","rr","trend","trend_aligned","adx","rsi","dist_news","pair"]
K=int(sys.argv[1]); PAIRS=sys.argv[2:]
N=len(PAIRS); BONF=0.05/N
def params(): return dict(max_depth=3,n_estimators=140,learning_rate=0.05,subsample=0.8,colsample_bytree=0.8,min_child_weight=5,reg_lambda=1.0,eval_metric="logloss",n_jobs=2,random_state=42,verbosity=0)
def wf_auc(X,y):
    oos=np.full(len(y),np.nan)
    for tr,te in TimeSeriesSplit(n_splits=5).split(X):
        if len(np.unique(y[tr]))<2: continue
        m=XGBClassifier(**params()); m.fit(X[tr],y[tr]); oos[te]=m.predict_proba(X[te])[:,1]
    h=~np.isnan(oos)
    return roc_auc_score(y[h],oos[h]) if len(np.unique(y[h]))>1 else 0.5
print(f"BANC PERMUTATION — {N} marches, K={K} melanges. Bonferroni = p<{BONF:.4f}\n")
print(f"{'marche':>10} {'n':>5} {'AUC':>7} {'p-value':>8}  verdict")
print("-"*60)
results=[]
for a in PAIRS:
    path,name=a.rsplit(":",1)
    df=pd.read_csv(path).sort_values("t").reset_index(drop=True)
    X=df[FEATS].values; y=df["win"].values.astype(int)
    if len(df)<60: print(f"{name:>10} {len(df):>5}  (trop peu de trades, ignore)"); continue
    real=wf_auc(X,y); rng=np.random.default_rng(0); null=[]
    for k in range(K):
        ys=y.copy(); rng.shuffle(ys); null.append(wf_auc(X,ys))
    p=(np.array(null)>=real).mean()
    v=("FILTRABLE (survit Bonferroni)" if p<BONF else ("marginal" if p<0.05 else "PRENDRE TOUT (pas de signal)"))
    print(f"{name:>10} {len(df):>5} {real:>7.3f} {p:>8.3f}  {v}")
    results.append((name,real,p))
print("\n-> FILTRABLE = entrainer un filtre XGBoost/ONNX. PRENDRE TOUT = pas de tri, edge mecanique seul.")
