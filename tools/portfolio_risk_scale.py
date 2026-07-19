#!/usr/bin/env python3
# portfolio_risk_scale.py - TEST (1) : portefeuille B a differents niveaux de risque -> le vrai prix du "viser gros".
# Reconstruit la courbe d'equite PARTAGEE (compounding) a partir des journaux 1%, en scalant le risque,
# avec un plancher de RUINE. Montre : multiple final, net%, DD max, ruine ? -> reponse honnete au "+50%".
#   usage: python portfolio_risk_scale.py DEPOSIT journal1.csv journal2.csv ...
import sys, codecs, datetime as dt

DEPOSIT = float(sys.argv[1]); JOURNALS = sys.argv[2:]
RISK_AT_JOURNAL = 0.01   # les journaux ont ete generes a RiskPercentBase=1%

def read_rows(path):
    raw = open(path, "rb").read()
    for bom, enc in ((codecs.BOM_UTF16_LE,"utf-16-le"), (codecs.BOM_UTF8,"utf-8-sig")):
        if raw.startswith(bom): return raw.decode(enc).replace("\r","").split("\n")
    return raw.decode("utf-8","ignore").replace("\r","").split("\n")

trades = []   # (close_time, R-multiple)
for jp in JOURNALS:
    pend = False
    for line in read_rows(jp):
        c = line.split(";")
        if len(c) < 15: continue
        if c[12].startswith("ENTER"): pend = True
        elif c[12] == "CLOSE" and pend:
            try: t = dt.datetime.strptime(c[0].strip(), "%Y.%m.%d %H:%M")
            except Exception: t = None
            try: p = float(c[14])
            except Exception: p = 0.0
            # R-multiple = profit / (risque en $ au journal) ; risque$ = 1% de DEPOSIT (base plate)
            if t is not None: trades.append((t, p / (RISK_AT_JOURNAL * DEPOSIT)))
            pend = False
trades.sort()
print(f"Portefeuille B : {len(trades)} trades, R-multiple moyen = {sum(r for _,r in trades)/len(trades):+.3f}\n")
print(f"{'risque/trade':>12} | {'equite finale':>14} | {'net%':>9} | {'DD max':>7} | {'RUINE ?':>20}")
print("-"*74)

RUIN_FLOOR = 0.05 * DEPOSIT   # equite < 5% du depart = mort (margin call de fait)
for f in (0.01, 0.02, 0.03, 0.05, 0.10, 0.20):
    eq = peak = DEPOSIT; maxdd = 0.0; ruined = None
    for t, R in trades:
        eq *= (1.0 + R * f)
        if eq <= RUIN_FLOOR:
            ruined = t; eq = 0.0; break
        if eq > peak: peak = eq
        dd = 100*(peak - eq)/peak
        if dd > maxdd: maxdd = dd
    net = (eq/DEPOSIT - 1)*100
    ru = f"OUI (ruine {ruined.date()})" if ruined else "non"
    fin = "0 (ruine)" if ruined else f"x{eq/DEPOSIT:.2f}"
    print(f"{f*100:>10.0f} % | {fin:>14} | {net:>+8.0f}% | {maxdd:>6.1f}% | {ru:>20}")

print("\nLecture : le PF (1.16) ne change pas avec le risque ; seuls le rendement, le DD et la RUINE changent.")
print("'+50%' rapide = risque eleve = DD violent et/ou ruine. Pas de raccourci - c'est la math, pas un avis.")
