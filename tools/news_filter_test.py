#!/usr/bin/env python3
# news_filter_test.py - PHASE B : les annonces HIGH degradent-elles l'edge CHoCH ?  (ZERO ML)
# Pour chaque signal CHoCH (journal backtest), on tague NEWS si une annonce HIGH d'une des 2 devises
# de la paire tombe dans +-WINDOW min de l'entree. On compare alors, en DEV et en TEST (OOS) :
#   - bucket NEWS vs CALME (win%, PF, net, expectancy)   <- la valeur du filtre se voit ici
#   - portefeuille "filtre OFF" (tout) vs "filtre ON" (CALME seul)
# Aucune optimisation, aucun modele : test binaire interpretable sur donnees reelles.
#   usage: python news_filter_test.py news_history.csv WINDOW_MIN journal1.csv [journal2.csv ...]
import sys, csv, codecs, datetime as dt

NEWS_CSV = sys.argv[1]
WINDOW   = int(sys.argv[2]) if len(sys.argv) > 2 else 90
JOURNALS = sys.argv[3:]
SPLIT    = dt.datetime(2025, 2, 1)   # DEV < 2025-02-01 <= TEST   (meme split OOS que le projet)

# --- Exness MT5 = heure serveur EET(hiver,UTC+2)/EEST(ete,UTC+3). DST UE: dernier dim mars -> dernier dim oct.
def last_sunday(year, month):
    d = dt.date(year, month, 31)
    return d - dt.timedelta(days=(d.weekday() + 1) % 7)
def server_to_utc(t):
    start = dt.datetime.combine(last_sunday(t.year, 3), dt.time(1, 0))   # 01:00 UTC
    end   = dt.datetime.combine(last_sunday(t.year, 10), dt.time(1, 0))
    summer = start <= t < end
    return t - dt.timedelta(hours=3 if summer else 2)

def sym_ccy(sym):
    s = sym.upper()
    for suf in ("Z", "M", ".A", "_I", "C"):
        if s.endswith(suf): s = s[:-len(suf)]; break
    return s[:3], s[3:6]

# --- 1) charger les annonces HIGH (Start = MM/DD/YYYY HH:MM:SS, deja en UTC), index par minute-bucket
def load_news(path):
    ev = {}  # ccy -> list[datetime UTC]
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        for row in csv.reader(f):
            if len(row) < 5 or row[3] != "HIGH": continue
            try: t = dt.datetime.strptime(row[1].strip(), "%m/%d/%Y %H:%M:%S")
            except Exception: continue
            ev.setdefault(row[4].strip(), []).append(t)
    for k in ev: ev[k].sort()
    return ev
NEWS = load_news(NEWS_CSV)

def near_news(utc_t, base, quote):
    import bisect
    for ccy in (base, quote):
        lst = NEWS.get(ccy)
        if not lst: continue
        i = bisect.bisect_left(lst, utc_t)
        for j in (i-1, i):
            if 0 <= j < len(lst) and abs((lst[j]-utc_t).total_seconds()) <= WINDOW*60:
                return True
    return False

# --- 2) parser un journal MT5 (UTF-16LE), apparier ENTER->CLOSE
def read_rows(path):
    raw = open(path, "rb").read()
    for bom, enc in ((codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF8, "utf-8-sig")):
        if raw.startswith(bom): return raw.decode(enc).replace("\r", "").split("\n")
    return raw.decode("utf-8", "ignore").replace("\r", "").split("\n")

def parse_journal(path):
    sigs, pend = [], None
    for line in read_rows(path):
        c = line.split(";")
        if len(c) < 15: continue
        reason = c[12]
        if reason.startswith("ENTER"):
            try: t = dt.datetime.strptime(c[0].strip(), "%Y.%m.%d %H:%M")
            except Exception:
                pend = None; continue
            base, quote = sym_ccy(c[1])
            pend = {"t": t, "sym": c[1], "base": base, "quote": quote}
        elif reason == "CLOSE" and pend is not None:
            try: pend["profit"] = float(c[14])
            except Exception: pend["profit"] = 0.0
            pend["news"] = near_news(server_to_utc(pend["t"]), pend["base"], pend["quote"])
            sigs.append(pend); pend = None
    return sigs

# --- 3) stats costees (commission Raw ~ 7$/lot RT deja dans le backtest si activee ; ici profit journal brut)
def stat(rows):
    n = len(rows)
    if not n: return dict(n=0, win=0, net=0.0, pf=0.0, avg=0.0)
    w = sum(1 for r in rows if r["profit"] > 0)
    gp = sum(r["profit"] for r in rows if r["profit"] > 0)
    gl = -sum(r["profit"] for r in rows if r["profit"] < 0)
    net = sum(r["profit"] for r in rows)
    return dict(n=n, win=100*w/n, net=net, pf=(gp/gl if gl > 0 else 99.0), avg=net/n)

def line(tag, s):
    return f"  {tag:14s} n={s['n']:<4d} win%={s['win']:5.1f}  net={s['net']:+8.2f}  PF={s['pf']:5.2f}  exp/trade={s['avg']:+6.2f}"

all_sigs = []
for j in JOURNALS:
    try:
        s = parse_journal(j); all_sigs += s
        print(f"[journal] {j.split('/')[-1]:28s} signaux={len(s)}")
    except Exception as e:
        print(f"[journal] {j}  ERREUR {e}")

if not all_sigs:
    sys.exit("Aucun signal.")

for label, lo, hi in (("DEV (2023.06-2025.02)", dt.datetime.min, SPLIT),
                      ("TEST (2025.02-2026.06)", SPLIT, dt.datetime.max),
                      ("GLOBAL (3 ans)", dt.datetime.min, dt.datetime.max)):
    seg = [s for s in all_sigs if lo <= s["t"] < hi]
    news = [s for s in seg if s["news"]]; calme = [s for s in seg if not s["news"]]
    print(f"\n===== {label}  (signaux={len(seg)}, dont NEWS={len(news)}) =====")
    print(line("NEWS (HIGH)", stat(news)))
    print(line("CALME", stat(calme)))
    print(line("filtre OFF=tout", stat(seg)))
    print(line("filtre ON=CALME", stat(calme)))
    sf, sn = stat(seg), stat(calme)
    if sf["n"] and sn["n"]:
        verdict = "AJOUTE de la valeur" if (sn["pf"] > sf["pf"] and sn["avg"] > sf["avg"]) else "n'ajoute PAS de valeur nette"
        print(f"  -> filtre news (skip ±{WINDOW}min HIGH) : PF {sf['pf']:.2f}->{sn['pf']:.2f}, "
              f"exp {sf['avg']:+.2f}->{sn['avg']:+.2f}  => {verdict}")
