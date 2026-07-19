#!/usr/bin/env python3
# chochsim.py - Proxy CHoCH en Python sur donnees OHLC H4 + simulation d'issue (SL/TP = 2xATR, RR=1).
# But : tester si le biais directionnel du filtre USDJPY (BUY gagne) S'INVERSE dans un regime yen-fort.
# Genere signaux de cassure de structure (swing break), simule TP-avant-SL, reporte BUY vs SELL par an.
#   usage: python chochsim.py ohlc.csv
import sys, numpy as np, pandas as pd
df=pd.read_csv(sys.argv[1], index_col=0, parse_dates=True)
df.columns=[c.lower() for c in df.columns]
o,h,l,c=df.open.values,df.high.values,df.low.values,df.close.values
n=len(df)
# ATR(14)
tr=np.maximum(h[1:]-l[1:], np.maximum(abs(h[1:]-c[:-1]), abs(l[1:]-c[:-1])))
atr=np.full(n,np.nan); atr[14:]=pd.Series(tr).rolling(14).mean().values[13:]
ema200=pd.Series(c).ewm(span=200,adjust=False).mean().values   # tendance macro
# swings (centre 2/2)
W=2; sh=np.zeros(n,bool); sl=np.zeros(n,bool)
for i in range(W,n-W):
    if h[i]==max(h[i-W:i+W+1]): sh[i]=True
    if l[i]==min(l[i-W:i+W+1]): sl[i]=True
# signaux : cassure du dernier swing confirme (CHoCH proxy), 1 trade a la fois, cooldown via "flat"
sigs=[]; last_sh=np.nan; last_sl=np.nan; flat=True
for i in range(W+1,n):
    if sh[i-W]: last_sh=h[i-W]
    if sl[i-W]: last_sl=l[i-W]
    if not flat or np.isnan(atr[i]) or atr[i]<=0:
        # gerer la position ouverte
        pass
    if flat and not np.isnan(last_sh) and c[i]>last_sh and c[i-1]<=last_sh:
        sigs.append((i,1)); flat=False
    elif flat and not np.isnan(last_sl) and c[i]<last_sl and c[i-1]>=last_sl:
        sigs.append((i,-1)); flat=False
    # sortie : on simule l'issue ci-dessous et on libere (flat) a la cloture du trade
    if not flat:
        flat=True  # simplification : 1 signal/barre max, issue simulee independamment
# simuler l'issue de chaque signal
rows=[]
for (i,d) in sigs:
    if np.isnan(atr[i]) or atr[i]<=0: continue
    entry=c[i]; R=2*atr[i]; tp=entry+d*R; slv=entry-d*R
    win=None
    for j in range(i+1,min(i+200,n)):
        if d==1:
            if l[j]<=slv: win=0; break
            if h[j]>=tp: win=1; break
        else:
            if h[j]>=slv: win=0; break
            if l[j]<=tp: win=1; break
    if win is None: continue
    wt = 1 if ((d==1 and c[i]>ema200[i]) or (d==-1 and c[i]<ema200[i])) else 0  # signal dans le sens EMA200 ?
    rows.append((df.index[i].year, d, win, wt))
r=pd.DataFrame(rows,columns=["yr","dir","win","wt"])
print(f"Proxy CHoCH sur {sys.argv[1].split('/')[-1]} — {len(r)} signaux simules (SL/TP=2xATR)\n")
print("annee | BUY n/win% | SELL n/win% | ecart BUY-SELL")
print("-"*52)
for yr,g in r.groupby("yr"):
    b=g[g.dir==1]; s=g[g.dir==-1]
    bw=100*b.win.mean() if len(b) else 0; sw=100*s.win.mean() if len(s) else 0
    print(f"{yr:>5} | {len(b):>3d} {bw:>5.0f}% | {len(s):>4d} {sw:>5.0f}% | {bw-sw:>+5.0f}")
b=r[r.dir==1]; s=r[r.dir==-1]
print("-"*52)
print(f"GLOBAL: BUY {len(b)} {100*b.win.mean():.0f}% | SELL {len(s)} {100*s.win.mean():.0f}% | ecart {100*b.win.mean()-100*s.win.mean():+.0f}")
# --- FILTRE EMA200 transparent auto-adaptatif : with-trend vs counter-trend ---
wt=r[r.wt==1]; ct=r[r.wt==0]; allw=100*r.win.mean()
print(f"\nFILTRE EMA200 (auto-adaptatif) : with-trend {len(wt)} {100*wt.win.mean():.0f}% | counter-trend {len(ct)} {100*ct.win.mean():.0f}% | take-all {len(r)} {allw:.0f}%")
print("-> ROBUSTE si 'with-trend' bat 'take-all' dans LES DEUX regimes (yen-fort ET yen-faible).")
