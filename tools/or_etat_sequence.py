import csv, io
from orderflow.strategy import retest as R
from orderflow.strategy.entry import atr
from orderflow.strategy.structure import find_swings
from orderflow.strategy.types import Bar
from orderflow.strategy.bias import compute_bias

D = "/mt5data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"

def lire(tf):
    out = []
    with io.open("%s/BARS_XAUUSDm_%s.csv" % (D, tf), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            out.append(Bar(ts=int(r["ts"]), open=float(r["open"]), high=float(r["high"]),
                           low=float(r["low"]), close=float(r["close"]), volume=float(r["volume"])))
    return out

h1, m15, h4, d1 = lire("H1"), lire("M15"), lire("H4"), lire("D1")
b = compute_bias("XAUUSDm", d1, h4, 2)
print("BOUGIES     : H1=%d  M15=%d  H4=%d  D1=%d" % (len(h1), len(m15), len(h4), len(d1)))
print("BIAIS       : D1=%s H4=%s -> %s (veto=%s)" % (b.d1, b.h4, b.direction, b.veto))
a = atr(h1, period=14)
print("ATR H1      : %.3f $   dernier prix : %.3f" % (a, h1[-1].close))
d = 1 if b.direction == "long" else (-1 if b.direction == "short" else 0)
v = R.sequence_retest(h1, m15, d, a, symbol="XAUUSDm", tf="H1", lb=2, lookback_pivots=3,
                      equal_tol_atr=0.10, sl_buffer_atr=0.20)
print("ETAPE       : %s" % v.etape)
print("RAISON      : %s" % v.raison)
print("TERMES OK   : %s" % (", ".join(k for k, x in v.termes.items() if x) or "aucun"))
if v.cassure:
    print("CASSURE     : niveau %.3f  displacement %.2f  (bougie %d/%d)"
          % (v.cassure["niveau"], v.cassure["displacement"], v.cassure["bar_idx"], len(h1)))
if v.zone:
    print("ZONE        : %.3f - %.3f  (%s)" % (v.zone.zone_lo, v.zone.zone_hi, v.zone.side))
if v.retest:
    print("RETEST      : %s" % v.retest)
if v.liquidite:
    print("LIQUIDITE   : %s" % v.liquidite)
if v.invalidation:
    print("INVALIDATION: %s" % v.invalidation)
if v.ok:
    e = R.build_entry_retest(v, a, h1[-1].close, d, swings=find_swings(h1, 2))
    print("PLAN        : %s" % e)
