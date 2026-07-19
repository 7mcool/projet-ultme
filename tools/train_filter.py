#!/usr/bin/env python3
# train_filter.py - ETAPE 2 : le filtre XGBoost bat-il "prendre tout" HORS ECHANTILLON ?
# 1) Walk-forward (TimeSeriesSplit) : train passe -> predit futur, on accumule des probas OOS,
#    puis on balaie un seuil et on compare au baseline "prendre tout". AUC = y a-t-il du signal ?
# 2) Holdout methodo projet : train DEV (<2025-02) -> test TEST. Seuil choisi SUR DEV, applique a TEST.
# XGBoost volontairement bride (max_depth=3, regul.) pour resister au surajustement sur ~780 lignes.
import sys, numpy as np, pandas as pd
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import roc_auc_score
from xgboost import XGBClassifier

DS = sys.argv[1] if len(sys.argv) > 1 else "/config/news_journals/dataset.csv"
df = pd.read_csv(DS, parse_dates=["t"]).sort_values("t").reset_index(drop=True)
FEATS = ["dir","session","hour","dow","spread","atr_pips","sl_pips","sl_atr","rr",
         "trend","trend_aligned","adx","rsi","dist_news","pair"]
X = df[FEATS].values; y = df["win"].values; P = df["profit"].values

def params(): return dict(max_depth=3, n_estimators=140, learning_rate=0.05, subsample=0.8,
    colsample_bytree=0.8, min_child_weight=5, reg_lambda=1.0, eval_metric="logloss",
    n_jobs=2, random_state=42)

def perf(mask, label):
    p = P[mask]; n = len(p)
    if n == 0: return f"  {label:22s} n=0"
    w = (p > 0).sum(); gp = p[p > 0].sum(); gl = -p[p < 0].sum()
    pf = gp/gl if gl > 0 else 99.0
    return (f"  {label:22s} n={n:<4d} pris={100*n/len(P):4.0f}%  win%={100*w/n:5.1f}  "
            f"net={p.sum():+8.2f}  PF={pf:5.2f}  esp/trade={p.mean():+6.2f}")

# ---------- 1) WALK-FORWARD OOS ----------
print("="*72); print("1) WALK-FORWARD (TimeSeriesSplit 5 plis) - probas hors echantillon")
oos = np.full(len(df), np.nan)
for tr, te in TimeSeriesSplit(n_splits=5).split(X):
    m = XGBClassifier(**params()); m.fit(X[tr], y[tr])
    oos[te] = m.predict_proba(X[te])[:, 1]
have = ~np.isnan(oos)
auc = roc_auc_score(y[have], oos[have])
print(f"  signaux OOS notes : {have.sum()}   AUC = {auc:.3f}   (0.50 = aucun signal, >0.55 = utile)")
print(perf(have, "PRENDRE TOUT (base)"))
for thr in (0.48, 0.50, 0.52, 0.55, 0.58):
    print(perf(have & (oos >= thr), f"filtre proba>={thr:.2f}"))

# ---------- 2) HOLDOUT DEV -> TEST (methodo projet) ----------
print("="*72); print("2) HOLDOUT  train DEV(<2025-02)  ->  test TEST(>=2025-02)")
split = pd.Timestamp("2025-02-01")
dev = df["t"] < split; tst = ~dev
m = XGBClassifier(**params()); m.fit(X[dev.values], y[dev.values])
pdev = m.predict_proba(X[dev.values])[:, 1]; ptst = m.predict_proba(X[tst.values])[:, 1]
# seuil choisi SUR DEV (maximise l'esperance DEV en gardant >=50% des trades) -> applique a TEST
best_thr, best = 0.50, -1e9
Pdev = P[dev.values]
for thr in np.arange(0.45, 0.62, 0.01):
    sel = pdev >= thr
    if sel.sum() >= 0.5 * len(Pdev):
        e = Pdev[sel].mean()
        if e > best: best, best_thr = e, thr
print(f"  seuil optimise SUR DEV : {best_thr:.2f}  (esperance DEV {best:+.2f})")
Ptst = P[tst.values]; ytst = y[tst.values]
def perf_arr(p, label):
    n=len(p)
    if n==0: return f"  {label:26s} n=0"
    w=(p>0).sum(); gp=p[p>0].sum(); gl=-p[p<0].sum(); pf=gp/gl if gl>0 else 99.0
    return f"  {label:26s} n={n:<4d} win%={100*w/n:5.1f}  net={p.sum():+8.2f}  PF={pf:5.2f}  esp/trade={p.mean():+6.2f}"
print(perf_arr(Ptst, "TEST prendre tout"))
print(perf_arr(Ptst[ptst >= best_thr], f"TEST filtre proba>={best_thr:.2f}"))

# importances
m_all = XGBClassifier(**params()); m_all.fit(X, y)
imp = sorted(zip(FEATS, m_all.feature_importances_), key=lambda x:-x[1])
print("="*72); print("Features les plus utiles (gain) :")
print("  " + " | ".join(f"{f}={v:.2f}" for f,v in imp[:8]))
print("\nVERDICT : filtre utile SEULEMENT si AUC>0.55 ET l'esperance OOS monte vs 'prendre tout' "
      "en gardant assez de trades. Sinon l'edge est ce qu'il est, on n'ajoute rien.")
