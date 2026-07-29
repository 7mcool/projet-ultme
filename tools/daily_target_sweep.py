#!/usr/bin/env python3
"""Sweep de l'objectif journalier X% (0.5->10) sur l'historique BACKTEST (pas de halt).
Rejoue jour par jour : on prend les trades dans l'ordre chrono ; on ARRETE la journee des que le
cumul atteint +X% (objectif) OU -2% (stop perte, fixe). Compte partage = les 3 flux fusionnes.
Sortie : rendement simple, compose, max drawdown, jours coupes -> ou est la limite ?"""
import csv, os
from collections import defaultdict

FILES = ["reports/smc_bt_trades.csv", "reports/scalp_m15_trades.csv", "reports/sweep_m15_trades.csv"]
RISK = 0.5   # % de risque par trade (charte 0.5-1%)
LOSS = 2.0   # stop perte journalier -2% (fixe, garde-fou compte)

def load(files):
    bd = defaultdict(list); tot = 0.0; nn = 0; wins = 0
    for f in files:
        if not os.path.exists(f):
            print("MANQUE:", f); continue
        with open(f, newline='', encoding='utf-8', errors='replace') as fh:
            for row in csv.DictReader(fh):
                try:
                    rn = float(row.get('R_net') or row.get('R') or 0)
                    ts = (row.get('exit_time') or row.get('entry_time') or '').strip()
                    day = ts.split(' ')[0]
                    if not day:
                        continue
                except (TypeError, ValueError):
                    continue
                bd[day].append((ts, rn)); tot += rn; nn += 1; wins += (rn > 0)
    return bd, tot, nn, wins

# --- DIAGNOSTIC PAR FLUX (baseline, sans stop journalier) ---
print("=== BASELINE PAR FLUX (somme R_net brute, sans stop) ===")
for f in FILES:
    _, tot, nn, wins = load([f])
    pf_win = (wins / nn * 100) if nn else 0
    print(f"  {os.path.basename(f):28} n={nn:>6}  sumR={tot:>9.1f}  win%={pf_win:>5.1f}  avgR={tot/nn if nn else 0:+.3f}")
print()

by_day, _, n, _ = load(FILES)

days = sorted(by_day)
for d in by_day:
    by_day[d].sort()               # ordre chronologique intra-jour
print(f"trades={n}  jours={len(days)}  plage={days[0]}..{days[-1]}  risque/trade={RISK}%  stop_perte=-{LOSS}%")
print(f"{'X%':>5} {'stopR':>6} {'ret_simple':>11} {'ret_compose':>12} {'maxDD':>7} {'jours_coupes':>12} {'jours_-2%':>9}")
lossR = LOSS / RISK
for X in [0.5, 1, 2, 3, 4, 5, 6, 7, 8, 10]:
    stopR = X / RISK
    daily = []
    coupes = 0
    stops_perte = 0
    for day in days:
        cum = 0.0
        hit_target = hit_loss = False
        for _, rn in by_day[day]:
            if cum >= stopR:
                hit_target = True; break
            if cum <= -lossR:
                hit_loss = True; break
            cum += rn
        daily.append(cum * RISK / 100.0)   # fraction de compte pour la journee
        if hit_target:
            coupes += 1
        if hit_loss:
            stops_perte += 1
    ret_simple = sum(daily) * 100
    eq = peak = 1.0
    maxdd = 0.0
    for dr in daily:
        eq *= (1 + dr); peak = max(peak, eq); maxdd = max(maxdd, (peak - eq) / peak)
    ret_comp = (eq - 1) * 100
    print(f"{X:>5} {stopR:>6.1f} {ret_simple:>10.1f}% {ret_comp:>11.1f}% {maxdd*100:>6.1f}% {coupes:>12} {stops_perte:>9}")
