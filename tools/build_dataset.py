#!/usr/bin/env python3
# build_dataset.py - ETAPE 1 : construit le dataset d'apprentissage du FILTRE de signaux CHoCH
# a partir des journaux backtest deja produits (ZERO re-backtest) + l'historique news HIGH.
# Sortie : un CSV (1 ligne = 1 signal, features as-of-entree + label win/profit) + un resume
# qui dit COMBIEN de signaux on a vraiment (la question qui decide si le ML est viable).
#   usage: python build_dataset.py news_history.csv out_dataset.csv journal1.csv [journal2.csv ...]
import sys, csv, codecs, re, bisect, datetime as dt

NEWS_CSV = sys.argv[1]
OUT      = sys.argv[2]
JOURNALS = sys.argv[3:]

# --- Exness EET/EEST -> UTC (DST UE) ---
def last_sunday(y, m):
    d = dt.date(y, m, 31); return d - dt.timedelta(days=(d.weekday() + 1) % 7)
def server_to_utc(t):
    s = dt.datetime.combine(last_sunday(t.year, 3), dt.time(1, 0))
    e = dt.datetime.combine(last_sunday(t.year, 10), dt.time(1, 0))
    return t - dt.timedelta(hours=3 if s <= t < e else 2)

def sym_ccy(sym):
    s = sym.upper()
    for suf in ("Z", "M", ".A", "_I"):
        if s.endswith(suf): s = s[:-len(suf)]; break
    return s[:3], s[3:6]

# --- news HIGH (UTC) ---
def load_news(path):
    ev = {}
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        for row in csv.reader(f):
            if len(row) < 5 or row[3] != "HIGH": continue
            try: t = dt.datetime.strptime(row[1].strip(), "%m/%d/%Y %H:%M:%S")
            except Exception: continue
            ev.setdefault(row[4].strip(), []).append(t)
    for k in ev: ev[k].sort()
    return ev
NEWS = load_news(NEWS_CSV)

def dist_news_min(utc_t, base, quote):
    best = 10**9
    for ccy in (base, quote):
        lst = NEWS.get(ccy)
        if not lst: continue
        i = bisect.bisect_left(lst, utc_t)
        for j in (i-1, i):
            if 0 <= j < len(lst):
                best = min(best, abs((lst[j]-utc_t).total_seconds())/60.0)
    return min(best, 1440.0)   # plafond 24h

CTX = re.compile(r"tendance=(\w+).*ADX=(\d+).*RSI=(\d+)")
SESS = {"Sydney":0,"Tokyo":1,"London":2,"Overlap_LDN_NY":3,"NewYork":4,"Off":5}
PAIRS = {}

def read_rows(path):
    raw = open(path, "rb").read()
    for bom, enc in ((codecs.BOM_UTF16_LE,"utf-16-le"), (codecs.BOM_UTF8,"utf-8-sig")):
        if raw.startswith(bom): return raw.decode(enc).replace("\r","").split("\n")
    return raw.decode("utf-8","ignore").replace("\r","").split("\n")

def pip_of(sym): return 0.01 if "JPY" in sym.upper() else 0.0001

rows, pend = [], None
for jp in JOURNALS:
    for line in read_rows(jp):
        c = line.split(";")
        if len(c) < 15: continue
        reason = c[12]
        if reason.startswith("ENTER"):
            try: t = dt.datetime.strptime(c[0].strip(), "%Y.%m.%d %H:%M")
            except Exception: pend=None; continue
            try:
                entry=float(c[5]); sl=float(c[6]); tp=float(c[7]); atr=float(c[11]); spread=float(c[10])
            except Exception: pend=None; continue
            sym=c[1]; base,quote=sym_ccy(sym); pip=pip_of(sym)
            m=CTX.search(c[16] if len(c)>16 else "")
            trend = {"HAUSSIER":1,"BAISSIER":-1}.get(m.group(1),0) if m else 0
            adx = int(m.group(2)) if m else 0
            rsi = int(m.group(3)) if m else 50
            d = 1 if "BUY" in reason else -1
            sl_pips = abs(entry-sl)/pip
            pend = dict(t=t, sym=sym,
                dir=d, session=SESS.get(c[3],5), hour=t.hour, dow=t.weekday(),
                spread=spread, atr_pips=atr/pip, sl_pips=sl_pips,
                sl_atr=(abs(entry-sl)/atr if atr>0 else 0),
                rr=(abs(tp-entry)/abs(entry-sl) if entry!=sl else 0),
                trend=trend, trend_aligned=1 if ((d==1 and trend==1) or (d==-1 and trend==-1)) else 0,
                adx=adx, rsi=rsi,
                dist_news=dist_news_min(server_to_utc(t), base, quote))
        elif reason=="CLOSE" and pend is not None:
            try: profit=float(c[14])
            except Exception: profit=0.0
            pend["profit"]=profit; pend["win"]=1 if profit>0 else 0
            pend["pair"]=PAIRS.setdefault(pend["sym"], len(PAIRS))
            rows.append(pend); pend=None

if not rows: sys.exit("Aucun signal.")
rows.sort(key=lambda r:r["t"])

FEATS = ["dir","session","hour","dow","spread","atr_pips","sl_pips","sl_atr","rr",
         "trend","trend_aligned","adx","rsi","dist_news","pair"]
with open(OUT,"w",newline="") as f:
    w=csv.writer(f); w.writerow(["t"]+FEATS+["win","profit"])
    for r in rows: w.writerow([r["t"].isoformat()]+[r[k] for k in FEATS]+[r["win"],round(r["profit"],2)])

# --- RESUME (la question qui decide tout : combien de signaux, quelle balance) ---
n=len(rows); wins=sum(r["win"] for r in rows)
split=dt.datetime(2025,2,1)
dev=[r for r in rows if r["t"]<split]; test=[r for r in rows if r["t"]>=split]
print(f"DATASET -> {OUT}")
print(f"  signaux total      : {n}")
print(f"  win rate global    : {100*wins/n:.1f}%  (wins={wins}, loss={n-wins})")
print(f"  periode            : {rows[0]['t'].date()} -> {rows[-1]['t'].date()}")
print(f"  DEV (<2025-02)     : {len(dev)}  (win {100*sum(r['win'] for r in dev)/max(len(dev),1):.1f}%)")
print(f"  TEST (>=2025-02)   : {len(test)} (win {100*sum(r['win'] for r in test)/max(len(test),1):.1f}%)")
print(f"  features ({len(FEATS)})       : {', '.join(FEATS)}")
print(f"  paires             : " + ", ".join(f"{s}={i}" for s,i in PAIRS.items()))
near=sum(1 for r in rows if r['dist_news']<=90)
print(f"  signaux <=90min news: {near} ({100*near/n:.0f}%)")
print("\n  VIABILITE ML : " + ("OK pour un filtre poole + walk-forward" if n>=600
      else "FAIBLE - dataset mince, etendre l'historique (10 ans) avant de conclure"))
