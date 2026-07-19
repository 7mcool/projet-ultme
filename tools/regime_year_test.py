#!/usr/bin/env python3
# regime_year_test.py - Le filtre USDJPY est-il un pari de regime ? Win% et net BUY vs SELL PAR ANNEE.
# Si la preference BUY s'inverse pendant les episodes yen-fort (fin 2022, aout 2024) -> regime-dependant.
import sys, pandas as pd
df=pd.read_csv(sys.argv[1],parse_dates=["t"]); df["yr"]=df.t.dt.year
print("USDJPY — BUY vs SELL par annee (le filtre parie BUY ; regime-dependant si ca s'inverse)\n")
hdr="annee | BUY  n  win%  netR | SELL n  win%  netR | ecart win%"
print(hdr); print("-"*len(hdr))
for yr,g in df.groupby("yr"):
    b=g[g.dir==1]; s=g[g.dir==-1]
    bw=100*b.win.mean() if len(b) else 0; sw=100*s.win.mean() if len(s) else 0
    nb=b.profit.sum()/1000; ns=s.profit.sum()/1000
    print("%5d | %3d %5.0f%% %+5.1f | %3d %5.0f%% %+5.1f | %+5.0f" % (yr,len(b),bw,nb,len(s),sw,ns,bw-sw))
print("\nSi BUY domine TOUTES les annees -> robuste. Si SELL gagne les annees yen-fort -> pari de regime confirme.")
