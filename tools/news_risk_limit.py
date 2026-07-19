#!/usr/bin/env python3
# news_risk_limit.py - Trouve la LIMITE du risque sur les trades-news : on risque X% UNIQUEMENT pres d'une
# annonce HIGH (<=90 min), 1% sinon, pour X croissant. Montre ou ca pique (rendement max) et ou ca casse (DD/ruine).
#   usage: python news_risk_limit.py ds1.csv ds2.csv ...
import sys, datetime as dt, pandas as pd
DEPOSIT=100000.0; SPLIT=pd.Timestamp("2025-02-01"); RUIN=0.05*DEPOSIT
# SLIP_R = haircut de slippage news en R par trade-news (round-trip). 0=backtest naif. 0.2-0.5=realiste news.
SLIP_R=float(sys.argv[1]); FILES=sys.argv[2:]
df=pd.concat([pd.read_csv(p,parse_dates=["t"]) for p in FILES],ignore_index=True).sort_values("t").reset_index(drop=True)
def sim(xnews,lo,hi):
    eq=peak=DEPOSIT; mdd=0.0; ruined=None
    for _,r in df.iterrows():
        if not (lo<=r.t<hi): continue
        isnews=r.dist_news<=90
        f=(xnews/100.0) if isnews else 0.01
        R=r.profit/(0.01*DEPOSIT) - (SLIP_R if isnews else 0.0)   # slippage ampute le R des trades-news
        eq*=(1+ R*f )
        if eq<=RUIN: ruined=r.t; eq=0; break
        if eq>peak: peak=eq
        d=100*(peak-eq)/peak
        if d>mdd: mdd=d
    net=(eq/DEPOSIT-1)*100
    return net,mdd,ruined
nn=int((df.dist_news<=90).sum())
print(f"LIMITE DU RISQUE SUR LES NEWS — {len(df)} trades dont {nn} pres d'une HIGH (<=90min). Non-news fixes a 1%.\n")
print(f"{'risque news':>11} | {'net GLOBAL':>10} {'DD':>6} | {'net DEV':>8} {'DD':>6} | {'net TEST':>8} {'DD':>6} | ruine?")
for x in (1,2,3,4,5,6,8,10,15):
    ng,dg,rg=sim(x,dt.datetime.min,dt.datetime.max)
    nd,dd,rd=sim(x,dt.datetime.min,SPLIT.to_pydatetime())
    nt,dt2,rt=sim(x,SPLIT.to_pydatetime(),dt.datetime.max)
    ru="OUI "+str(rg.date()) if rg else "non"
    print(f"{x:>9.0f} % | {ng:>+9.0f}% {dg:>5.1f}% | {nd:>+7.0f}% {dd:>5.1f}% | {nt:>+7.0f}% {dt2:>5.1f}% | {ru}")
print("\nLa limite utile = le X ou le net plafonne / le DD devient inacceptable / ruine apparait. Au-dela = sur-pari.")
