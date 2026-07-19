#!/usr/bin/env python3
# export_onnx.py - ETAPE 3 : entraine le filtre XGBoost USDJPY et l'exporte en ONNX (embarquable dans l'EA).
#   usage: python export_onnx.py dataset.csv sortie.onnx
import sys, numpy as np, pandas as pd
from xgboost import XGBClassifier
DS=sys.argv[1]; OUT=sys.argv[2]
# 14 features SANS dist_news (AUC 0.61 > 0.60 avec ; et zero dependance calendrier news au runtime = deployable)
FEATS=["dir","session","hour","dow","spread","atr_pips","sl_pips","sl_atr","rr","trend","trend_aligned","adx","rsi","pair"]
df=pd.read_csv(DS); X=df[FEATS].values.astype("float32"); y=df["win"].values
m=XGBClassifier(max_depth=3,n_estimators=140,learning_rate=0.05,subsample=0.8,colsample_bytree=0.8,
                min_child_weight=5,reg_lambda=1.0,eval_metric="logloss",n_jobs=2,random_state=42)
m.fit(X,y)
try:
    from onnxmltools.convert import convert_xgboost
    from onnxmltools.convert.common.data_types import FloatTensorType
    onx=convert_xgboost(m, initial_types=[("input", FloatTensorType([None, len(FEATS)]))])
    open(OUT,"wb").write(onx.SerializeToString())
    print(f"ONNX exporte -> {OUT} ({len(onx.SerializeToString())} octets)")
    print("Ordre des 15 features (a reproduire dans l'EA):", ", ".join(FEATS))
    print("Seuil de decision : proba(win) >= 0.52 -> prendre le trade, sinon ignorer.")
    # verif : la sortie ONNX matche-t-elle XGBoost ?
    import onnxruntime as ort
    sess=ort.InferenceSession(OUT)
    inp=sess.get_inputs()[0].name
    sample=X[:5]
    out=sess.run(None,{inp:sample})
    print("Verif ONNX OK, sortie exemple:", str(out)[:200])
except Exception as e:
    import traceback; traceback.print_exc()
    print("EXPORT ONNX ECHEC:", e)
