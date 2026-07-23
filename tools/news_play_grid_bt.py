#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MESURE HONNETE : "jouer la news paie-t-il ?" — balayage grille SL x TP.

LIMITE DURE ASSUMEE (declaree, pas cachee) :
  Le modele demande "range des N MINUTES avant l'event" + "entree = cassure au
  moment de l'event". La SEULE donnee profonde 2023-2026 sur tous les instruments
  est H4. Une news a 05:00 tombe A L'INTERIEUR d'une bougie H4 04:00-08:00 : on ne
  voit ni la meche intrabar, ni l'ordre SL/TP, ni un range minute. Aucun M1/M15
  historique n'existe (repo ni VPS). Ce script est donc une APPROXIMATION H4, pas
  un test fidele du modele minute. Substitutions declarees :
    - "range pre-news minute" -> INDISPONIBLE. Unite de volatilite = ATR(14) H4.
    - "cassure du range pre-news" -> cassure du high/low de la bougie H4 precedente
      par la bougie H4 contenant la news (B0).
    - Intrabar invisible -> si SL ET TP tombent dans la MEME bougie H4 => PERTE
      (pessimiste, comme services/orderflow/orderflow/strategy/omni_setups_resolve.py).
    - Si B0 englobe les DEUX cotes du range precedent (haut+bas casses) => ordre
      inconnu => PERTE pessimiste.
COUTS HONNETES : spread elargi en news (x3 minimum) + slippage. Applique en R.
"""
import csv, datetime as dt
from collections import defaultdict

BARS_DIR = "/config/bt"
NEWS = "/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/news_history.csv"

# --- univers par devise (attribution propre : la devise pilote ces instruments) ---
CCY_SYMS = {
    "USD": ["EURUSDm","GBPUSDm","AUDUSDm","NZDUSDm","USDCADm","USDCHFm","USDJPYm","XAUUSDm","US500","USTEC"],
    "EUR": ["EURUSDm"],
    "GBP": ["GBPUSDm"],
    "JPY": ["USDJPYm","JP225"],
    "AUD": ["AUDUSDm","AUS200"],
    "CAD": ["USDCADm"],
    "CHF": ["USDCHFm"],
    "NZD": ["NZDUSDm"],
}
# spread NORMAL estime en unites de prix (Dukascopy n'a pas de spread reel -> hypothese Exness-ish)
NSPREAD = {
    "EURUSDm":0.00008,"GBPUSDm":0.00012,"AUDUSDm":0.00010,"NZDUSDm":0.00016,
    "USDCADm":0.00013,"USDCHFm":0.00014,"USDJPYm":0.010,"XAUUSDm":0.15,
    "US500":0.4,"USTEC":1.0,"JP225":7.0,"AUS200":1.5,
}
ALL_SYMS = sorted(set(NSPREAD))

SL_MULTS = [0.5, 1.0, 1.5, 2.0]      # x ATR(14) H4
TP_MULTS = [1.0, 1.5, 2.0, 3.0]      # x R (distance SL)
import os
COST_MULT = float(os.environ.get("COST","6"))  # cout round-trip en spreads NORMAUX (6 = x3 elargi x2 crossings)
SLIP_ATR = float(os.environ.get("SLIP","0.03")) # slippage entree = fraction de l'ATR (violence news)
import os
ENGULF_LOSS = os.environ.get("ENGULF","loss")  # "loss"=pessimiste force perte ; "skip"=exclut l'injugeable
ATRN = 14
HORIZON = 30        # bougies H4 max pour resoudre (~5 jours de trading)
BARSEC = 4*3600

def load_bars(sym):
    out=[]
    with open(f"{BARS_DIR}/BARS_{sym}_H4.csv") as f:
        r=csv.reader(f,delimiter=';'); next(r)
        for row in r:
            if len(row)<5: continue
            t=int(row[0])//1000
            out.append((t,float(row[1]),float(row[2]),float(row[3]),float(row[4])))
    out.sort()
    # ATR(14) prealable (Wilder simple: moyenne TR sur 14, index = barre courante utilise barres < i)
    atr=[None]*len(out)
    trs=[]
    for i in range(len(out)):
        if i==0: tr=out[i][2]-out[i][3]
        else:
            pc=out[i-1][4]
            tr=max(out[i][2]-out[i][3], abs(out[i][2]-pc), abs(out[i][3]-pc))
        trs.append(tr)
        if i>=ATRN:
            atr[i]=sum(trs[i-ATRN+1:i+1])/ATRN
    ts=[b[0] for b in out]
    return out, atr, ts

def bisect_bar(ts, t):
    # index de la bougie contenant t (open<=t<open+4h)
    lo,hi=0,len(ts)-1
    if t<ts[0]: return -1
    while lo<hi:
        mid=(lo+hi+1)//2
        if ts[mid]<=t: lo=mid
        else: hi=mid-1
    return lo

def load_news():
    ev=[]
    with open(NEWS, encoding='utf-8', errors='replace') as f:
        r=csv.DictReader(f)
        for row in r:
            if row.get("Impact")!="HIGH": continue
            ccy=row.get("Currency")
            if ccy not in CCY_SYMS: continue
            try:
                t=dt.datetime.strptime(row["Start"].strip(), "%m/%d/%Y %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
            except Exception:
                continue
            ev.append((int(t), ccy))
    ev.sort()
    return ev

def main():
    bars={};
    for s in ALL_SYMS:
        try: bars[s]=load_bars(s)
        except FileNotFoundError: print("MISSING",s)
    news=load_news()
    print(f"# events HIGH (devises couvertes) = {len(news)}")
    if news:
        print(f"# plage news = {dt.datetime.utcfromtimestamp(news[0][0])} -> {dt.datetime.utcfromtimestamp(news[-1][0])}")

    # grille : (slm,tpm) -> liste de R nets
    grid=defaultdict(list)
    n_signals=0; n_no_breakout=0; n_engulf=0; n_event_sym=0
    diag_first=True

    for t, ccy in news:
        for sym in CCY_SYMS[ccy]:
            if sym not in bars: continue
            n_event_sym+=1
            data, atr, ts = bars[sym]
            i0 = bisect_bar(ts, t)           # bougie contenant la news
            if i0<1 or i0>=len(data)-1: continue
            a = atr[i0-1]                      # ATR connu AVANT la news
            if not a or a<=0: continue
            prev = data[i0-1]                  # bougie H4 precedente = "range pre-news" proxy
            b0 = data[i0]
            ph, pl = prev[2], prev[3]
            up = b0[2] > ph                    # cassure haussiere du range prec
            dn = b0[3] < pl                    # cassure baissiere
            if not up and not dn:
                n_no_breakout+=1; continue
            engulf = up and dn                 # deux cotes casses dans B0 -> ordre inconnu
            n_signals+=1
            if engulf: n_engulf+=1

            if up and not dn:
                direction=1; entry=ph
            elif dn and not up:
                direction=-1; entry=pl
            else:
                direction = 1 if (b0[4]-b0[1])>=0 else -1
                entry = ph if direction==1 else pl

            spread=NSPREAD[sym]
            cost_price = COST_MULT*spread + SLIP_ATR*a   # round-trip elargi + slippage
            # resoudre chaque cellule
            for slm in SL_MULTS:
                sl_dist = slm*a
                if sl_dist<=0: continue
                cost_R = cost_price/sl_dist
                if direction==1: sl=entry-sl_dist
                else:            sl=entry+sl_dist
                for tpm in TP_MULTS:
                    tp = entry + direction*tpm*sl_dist
                    if engulf:
                        if ENGULF_LOSS=="loss":
                            grid[(slm,tpm)].append(-1.0 - cost_R)
                        continue
                    outcome=None
                    for j in range(i0, min(i0+HORIZON, len(data))):
                        bh, bl = data[j][2], data[j][3]
                        hit_sl = (bl<=sl) if direction==1 else (bh>=sl)
                        hit_tp = (bh>=tp) if direction==1 else (bl<=tp)
                        if hit_sl and hit_tp:
                            outcome=-1.0; break      # meme bougie -> PERTE pessimiste
                        if hit_sl:
                            outcome=-1.0; break
                        if hit_tp:
                            outcome=tpm; break
                    if outcome is None:
                        # non resolu -> mark-to-market a l'horizon
                        last=data[min(i0+HORIZON,len(data))-1][4]
                        outcome=direction*(last-entry)/sl_dist
                    grid[(slm,tpm)].append(outcome - cost_R)

    print(f"# (event x symbole) evalues = {n_event_sym}")
    print(f"# signaux (cassure) = {n_signals} | sans cassure = {n_no_breakout} | englobantes(pessimiste perte) = {n_engulf}")
    print(f"# COST_MULT={COST_MULT} (=x3 elargi round-trip) SLIP={SLIP_ATR}xATR HORIZON={HORIZON} bougies H4")
    print()
    # tableau
    hdr = "SL\\TP".ljust(7) + "".join(f"{('TP'+str(tp)+'R'):>16}" for tp in TP_MULTS)
    print(hdr)
    best=None
    for slm in SL_MULTS:
        cells=[]
        for tpm in TP_MULTS:
            rs=grid[(slm,tpm)]
            n=len(rs)
            if n==0: cells.append("   n=0"); continue
            e=sum(rs)/n
            wins=sum(1 for x in rs if x>0)
            wr=100*wins/n
            cum=sum(rs)
            cells.append(f"E{e:+.3f} w{wr:4.1f}% n{n} C{cum:+.0f}")
            if best is None or e>best[0]:
                best=(e,slm,tpm,n,wr,cum)
        print(f"SL{slm:<4} " + "".join(f"{c:>16}" for c in cells))
    print()
    if best:
        e,slm,tpm,n,wr,cum=best
        print(f"MEILLEURE CELLULE : SL={slm}xATR TP={tpm}R -> E[R] net = {e:+.4f} | %win {wr:.1f} | n={n} | R cumule {cum:+.1f}")
        print(f"POSITIVE APRES COUTS ? {'OUI' if e>0 else 'NON'}")
    # sensibilite cout : recompute best cell E a COST_MULT 3 et 9 (approx : ajuster cost lineaire impossible ici, note)

if __name__=="__main__":
    main()
