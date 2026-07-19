#!/usr/bin/env python3
# portfolio_analyze.py - ETAPE 4 : courbe d'equite PORTEFEUILLE des 3 actifs valides (tous signaux, zero filtre).
# Combine les P&L par date sur un compte partage -> PF global, DD max reel, net%, stats par flux, correlation.
# Critere de verrouillage : PF global > 1.3 ET DD max < 20%.
#   usage: python portfolio_analyze.py DEPOSIT journal1.csv:Label1 journal2.csv:Label2 ...
import sys, codecs, datetime as dt

DEPOSIT = float(sys.argv[1])
ARGS = sys.argv[2:]

def read_rows(path):
    raw = open(path, "rb").read()
    for bom, enc in ((codecs.BOM_UTF16_LE,"utf-16-le"), (codecs.BOM_UTF8,"utf-8-sig")):
        if raw.startswith(bom): return raw.decode(enc).replace("\r","").split("\n")
    return raw.decode("utf-8","ignore").replace("\r","").split("\n")

def load(path):
    trades, pend = [], False
    for line in read_rows(path):
        c = line.split(";")
        if len(c) < 15: continue
        if c[12].startswith("ENTER"): pend = True
        elif c[12] == "CLOSE" and pend:
            try: t = dt.datetime.strptime(c[0].strip(), "%Y.%m.%d %H:%M")
            except Exception: t = None
            try: p = float(c[14])
            except Exception: p = 0.0
            if t is not None: trades.append((t, p))
            pend = False
    return trades

def stats(trades):
    n = len(trades)
    if not n: return dict(n=0, win=0, net=0, pf=0)
    p = [x[1] for x in trades]
    w = sum(1 for x in p if x > 0); gp = sum(x for x in p if x > 0); gl = -sum(x for x in p if x < 0)
    return dict(n=n, win=100*w/n, net=sum(p), pf=(gp/gl if gl > 0 else 99.0))

streams = {}
for a in ARGS:
    path, label = a.rsplit(":", 1)
    streams[label] = load(path)

print(f"=== FLUX (depot {DEPOSIT:.0f}, commission incluse) ===")
for lab, tr in streams.items():
    s = stats(tr)
    rng = f"{tr[0][0].date()}..{tr[-1][0].date()}" if tr else "-"
    print(f"  {lab:16s} trades={s['n']:<4d} win%={s['win']:5.1f}  net={s['net']:+10.2f}  PF={s['pf']:5.2f}  {rng}")

# --- PORTEFEUILLE : compte partage, P&L fusionnes par date de cloture ---
allt = sorted((t, p, lab) for lab, tr in streams.items() for (t, p) in tr)
eq = peak = DEPOSIT; maxdd = 0.0; gp = gl = 0.0; dddate = None
for t, p, lab in allt:
    eq += p
    if eq > peak: peak = eq
    dd = 100*(peak - eq)/peak
    if dd > maxdd: maxdd = dd; ddate = t
    if p > 0: gp += p
    elif p < 0: gl += -p
net = eq - DEPOSIT
pf = gp/gl if gl > 0 else 99.0

# --- correlation des rendements mensuels entre flux ---
def monthly(tr):
    m = {}
    for t, p in tr: m[(t.year, t.month)] = m.get((t.year, t.month), 0.0) + p
    return m
labels = list(streams); mm = {l: monthly(streams[l]) for l in labels}
allmonths = sorted(set().union(*[set(mm[l]) for l in labels])) if labels else []
def corr(a, b):
    xa = [mm[a].get(k, 0.0) for k in allmonths]; xb = [mm[b].get(k, 0.0) for k in allmonths]
    n = len(xa)
    if n < 3: return 0.0
    ma = sum(xa)/n; mb = sum(xb)/n
    cov = sum((x-ma)*(y-mb) for x, y in zip(xa, xb))
    va = sum((x-ma)**2 for x in xa); vb = sum((y-mb)**2 for y in xb)
    return cov/((va*vb)**0.5) if va > 0 and vb > 0 else 0.0

print(f"\n=== PORTEFEUILLE COMBINE (tous signaux, zero filtre) ===")
print(f"  trades total : {len(allt)}")
print(f"  net          : {net:+.2f}  ({100*net/DEPOSIT:+.1f}% sur {DEPOSIT:.0f})")
print(f"  Profit Factor: {pf:.2f}")
print(f"  DD max reel  : {maxdd:.1f}%" + (f"  (au {ddate.date()})" if ddate else ""))
if len(labels) >= 2:
    print(f"\n=== CORRELATION rendements mensuels (proche 0 = decorrele = bon) ===")
    for i in range(len(labels)):
        for j in range(i+1, len(labels)):
            print(f"  {labels[i]:16s} vs {labels[j]:16s} : {corr(labels[i], labels[j]):+.2f}")

ok_pf = pf > 1.3; ok_dd = maxdd < 20.0
print(f"\n=== VERROUILLAGE (critere : PF>1.3 ET DD<20%) ===")
print(f"  PF {pf:.2f} {'OK' if ok_pf else 'ECHEC'}  |  DD {maxdd:.1f}% {'OK' if ok_dd else 'ECHEC'}")
print("  >>> " + ("PORTEFEUILLE VALIDE - on verrouille." if (ok_pf and ok_dd)
      else "NE PASSE PAS - ajuster (paires/risque) avant verrouillage."))
