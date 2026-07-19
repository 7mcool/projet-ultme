#!/usr/bin/env python3
# regime_sizing.py - RISQUE DYNAMIQUE : monter a 2% SEULEMENT au "bon moment" bat-il le 1% plat ?
# Repond a "1% c'est trop petit" : on mesure des regles qui passent a 2% selon le regime (ADX/trend/calme/news)
# et on compare net%/DD/Calmar en DEV/TEST (OOS). Une regle n'est retenue que si elle bat le plat en DEV ET TEST.
#   usage: python regime_sizing.py ds1.csv ds2.csv ...
import sys, datetime as dt, pandas as pd
from statistics import median
DEPOSIT=100000.0; SPLIT=pd.Timestamp("2025-02-01")
dfs=[pd.read_csv(p,parse_dates=["t"]) for p in sys.argv[1:]]
df=pd.concat(dfs,ignore_index=True).sort_values("t").reset_index(drop=True)
# mediane ATR par paire (pour "calme")
medatr={pr:median(df[df.pair==pr].atr_pips.tolist() or [1]) for pr in df.pair.unique()}

def riskpct(rule,r):  # retourne le % de risque pour ce trade
    adx=r.adx; ta=r.trend_aligned; calm=r.atr_pips<medatr[r.pair]; news=r.dist_news<=90
    if rule=="plat 1%":        return 0.01
    if rule=="plat 2%":        return 0.02
    if rule=="ADX>=25 ->2%":   return 0.02 if adx>=25 else 0.01
    if rule=="calme ->2%":     return 0.02 if calm else 0.01
    if rule=="ideal(ADX+trend)->2%": return 0.02 if (adx>=25 and ta==1) else 0.01
    if rule=="news ->2%":      return 0.02 if news else 0.01
    if rule=="ideal+news ->2%":return 0.02 if ((adx>=25 and ta==1) or news) else 0.01
    return 0.01

def sim(rule,lo,hi):
    eq=peak=DEPOSIT; mdd=0.0; n=0
    for _,r in df.iterrows():
        if not (lo<=r.t<hi): continue
        n+=1; R=r.profit/(0.01*DEPOSIT); f=riskpct(rule,r); eq*=(1+R*f)
        if eq>peak: peak=eq
        d=100*(peak-eq)/peak
        if d>mdd: mdd=d
    net=(eq/DEPOSIT-1)*100
    return n,net,mdd,(net/mdd if mdd>0 else 0)

RULES=["plat 1%","plat 2%","ADX>=25 ->2%","calme ->2%","ideal(ADX+trend)->2%","news ->2%","ideal+news ->2%"]
print(f"RISQUE DYNAMIQUE — {len(df)} trades (portefeuille B). Monter a 2% au bon moment vs 1% plat.\n")
for label,lo,hi in (("GLOBAL",dt.datetime.min,dt.datetime.max),("DEV",dt.datetime.min,SPLIT.to_pydatetime()),("TEST",SPLIT.to_pydatetime(),dt.datetime.max)):
    print(f"== {label} ==")
    print(f"{'regle':>22} | {'net%':>7} | {'DD':>6} | {'Calmar':>7}")
    base=None
    for rule in RULES:
        n,net,mdd,cal=sim(rule,lo,hi)
        if rule=="plat 1%": base=cal
        flag="" if rule=="plat 1%" else ("  mieux" if cal>base else "  pire")
        print(f"{rule:>22} | {net:>+6.0f}% | {mdd:>5.1f}% | {cal:>6.2f}{flag}")
    print()
print("Retenir une regle de risque dynamique SEULEMENT si Calmar > plat 1% en DEV ET TEST. 'plat 2%' = le cout brut de viser gros tout le temps.")
