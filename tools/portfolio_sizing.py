#!/usr/bin/env python3
# portfolio_sizing.py - TEST (4) : le SIZING adapte au contexte bat-il le sizing plat 1% ?
# C'est le coeur de l'hybride "DeepSeek 1x/jour -> taille du lot" : on remplace l'avis DeepSeek par un
# multiplicateur de risque deterministe (volatilite, proximite-news) et on mesure net%/DD/Calmar vs plat.
# Si aucune regle ne bat le plat -> DeepSeek-sizer n'aidera pas non plus. Entrees/sorties restent mecaniques.
#   usage: python portfolio_sizing.py NEWS_CSV DEPOSIT journal1.csv:pair1 ...
import sys, csv, codecs, bisect, datetime as dt

NEWS_CSV = sys.argv[1]; DEPOSIT = float(sys.argv[2]); ARGS = sys.argv[3:]
RISK = 0.01

def last_sunday(y,m):
    d=dt.date(y,m,31); return d-dt.timedelta(days=(d.weekday()+1)%7)
def server_to_utc(t):
    s=dt.datetime.combine(last_sunday(t.year,3),dt.time(1,0)); e=dt.datetime.combine(last_sunday(t.year,10),dt.time(1,0))
    return t-dt.timedelta(hours=3 if s<=t<e else 2)
def sym_ccy(s):
    s=s.upper()
    for suf in ("Z","M",".A","_I"):
        if s.endswith(suf): s=s[:-len(suf)]; break
    return s[:3],s[3:6]

def load_news(path):
    ev={}
    try:
        for row in csv.reader(open(path,newline="",encoding="utf-8",errors="ignore")):
            if len(row)<5 or row[3]!="HIGH": continue
            try: t=dt.datetime.strptime(row[1].strip(),"%m/%d/%Y %H:%M:%S")
            except: continue
            ev.setdefault(row[4].strip(),[]).append(t)
        for k in ev: ev[k].sort()
    except: pass
    return ev
NEWS=load_news(NEWS_CSV)
def dist_news(utc,b,q):
    best=1e9
    for c in (b,q):
        l=NEWS.get(c)
        if not l: continue
        i=bisect.bisect_left(l,utc)
        for j in (i-1,i):
            if 0<=j<len(l): best=min(best,abs((l[j]-utc).total_seconds())/60.0)
    return best

def read_rows(p):
    raw=open(p,"rb").read()
    for bom,enc in ((codecs.BOM_UTF16_LE,"utf-16-le"),(codecs.BOM_UTF8,"utf-8-sig")):
        if raw.startswith(bom): return raw.decode(enc).replace("\r","").split("\n")
    return raw.decode("utf-8","ignore").replace("\r","").split("\n")

trades=[]   # (close_time, R, atr, pair, news_min)
for a in ARGS:
    path,pair=a.rsplit(":",1); pend=None
    for line in read_rows(path):
        c=line.split(";")
        if len(c)<15: continue
        if c[12].startswith("ENTER"):
            try: et=dt.datetime.strptime(c[0].strip(),"%Y.%m.%d %H:%M")
            except: pend=None; continue
            try: atr=float(c[11])
            except: atr=0.0
            b,q=sym_ccy(c[1]); pend=(et,atr,pair,dist_news(server_to_utc(et),b,q))
        elif c[12]=="CLOSE" and pend:
            try: ct=dt.datetime.strptime(c[0].strip(),"%Y.%m.%d %H:%M")
            except: ct=pend[0]
            try: p=float(c[14])
            except: p=0.0
            trades.append((ct, p/(RISK*DEPOSIT), pend[1], pend[2], pend[3])); pend=None
trades.sort()

# mediane ATR par paire (normalise la vol entre paires)
from statistics import median
med={}
for pr in set(t[3] for t in trades):
    a=[t[2] for t in trades if t[3]==pr and t[2]>0]
    med[pr]=median(a) if a else 1.0

def clamp(x,a,b): return max(a,min(b,x))
def mult(rule, atr, pair, news):
    if rule=="plat": return 1.0
    if rule=="vol-parite": return clamp(med[pair]/atr,0.5,1.5) if atr>0 else 1.0
    if rule=="news-aware": return 1.3 if news<=90 else 0.9   # news = carburant (Phase B)
    if rule=="combine": return clamp((med[pair]/atr if atr>0 else 1.0)*(1.3 if news<=90 else 0.9),0.4,1.8)
    return 1.0

SPLIT=dt.datetime(2025,2,1)
def sim(rule,lo,hi):
    eq=peak=DEPOSIT; mdd=0.0; n=0
    for ct,R,atr,pair,news in trades:
        if not (lo<=ct<hi): continue
        n+=1; eq*= (1+ R*RISK*mult(rule,atr,pair,news))
        if eq>peak: peak=eq
        d=100*(peak-eq)/peak
        if d>mdd: mdd=d
    net=(eq/DEPOSIT-1)*100
    return net,mdd,(net/mdd if mdd>0 else 0),n

print(f"TEST (4) OOS — SIZING CONTEXTUEL, portefeuille B ({len(trades)} trades)")
for label,lo,hi in (("GLOBAL",dt.datetime.min,dt.datetime.max),("DEV (<2025-02)",dt.datetime.min,SPLIT),("TEST (>=2025-02)",SPLIT,dt.datetime.max)):
    print(f"\n== {label} ==")
    print(f"{'regle':>12} | {'net%':>7} | {'DD max':>7} | {'Calmar':>7}")
    base=None
    for rule in ("plat","vol-parite","news-aware","combine"):
        net,mdd,cal,n=sim(rule,lo,hi)
        if rule=="plat": base=cal
        flag="" if rule=="plat" else ("  mieux" if cal>base else "  pas mieux")
        print(f"{rule:>12} | {net:>+6.0f}% | {mdd:>6.1f}% | {cal:>6.2f}{flag}")
print("\nVERDICT OOS news-aware : REEL seulement s'il bat 'plat' en DEV ET en TEST.")
