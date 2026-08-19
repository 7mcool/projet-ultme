"""Combien de fois la séquence des injonctions se serait-elle formée sur l'or récent ?
Approximation HONNÊTE : on évalue les termes HTF (cassure → zone → retest → liquidité →
invalidation). Le dernier terme, la réaction sur l'UT d'exécution, n'est pas évaluable ici faute
d'historique M15 profond — il ne peut que RÉDUIRE le compte, jamais l'augmenter."""
import csv, io
from collections import Counter
from orderflow.strategy import retest as R
from orderflow.strategy.entry import atr
from orderflow.strategy.types import Bar

D = "/mt5data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"

def lire(tf):
    out = []
    with io.open("%s/BARS_XAUUSDm_%s.csv" % (D, tf), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            out.append(Bar(ts=int(r["ts"]), open=float(r["open"]), high=float(r["high"]),
                           low=float(r["low"]), close=float(r["close"]), volume=float(r["volume"])))
    return out

h1 = lire("H1")
etapes = Counter()
prets = []
for i in range(60, len(h1) + 1):
    fen = h1[max(0, i - 120):i]
    a = atr(fen, period=14)
    if a <= 0:
        continue
    v = R.sequence_retest(fen, None, 1, a, symbol="XAUUSDm", tf="H1", lb=2,
                          lookback_pivots=3, equal_tol_atr=0.10, sl_buffer_atr=0.20,
                          exiger_reprise=False)
    # la réaction n'est pas évaluable (pas de LTF) : on s'arrête au terme précédent
    e = v.etape if v.etape != "reaction" else "PRET_SAUF_REACTION"
    etapes[e] += 1
    if e == "PRET_SAUF_REACTION":
        prets.append((i, v.zone.zone_lo, v.zone.zone_hi, v.invalidation and v.invalidation["prix"]))

n = sum(etapes.values())
print("Fenêtre analysée : %d heures d'or (%d tours de décision)" % (len(h1), n))
print()
for e, c in etapes.most_common():
    print("  %-22s %5d tours  (%4.1f %%)" % (e, c, 100.0 * c / n))
print()
print("Tours où les 6 termes HTF étaient réunis : %d" % len(prets))
if prets:
    # combien d'OCCASIONS distinctes (tours consécutifs = la même occasion)
    occ, prev = 1, prets[0][0]
    for i, *_ in prets[1:]:
        if i - prev > 1:
            occ += 1
        prev = i
    print("Occasions DISTINCTES (tours consécutifs regroupés) : %d" % occ)
    print("Soit environ 1 occasion toutes les %.0f heures d'or." % (len(h1) / max(1, occ)))
