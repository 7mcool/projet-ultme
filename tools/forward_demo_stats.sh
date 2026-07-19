#!/usr/bin/env bash
# forward_demo_stats.sh - Stats LIVE du forward-test demo (journal commun EA_CHOCH_H4).
# Lit le journal demo (UTF-16, ';'), affiche par symbole : signaux, trades fermes, win%, net$, PF,
# spread moyen, repartition par session, et les 5 dernieres lignes. Rappelle le benchmark backtest.
# Cols (1-idx): DateTime1 Symbol2 TF3 Session4 Dir5 ... Spread11 ATR12 Reason13 ExitReason14 Profit15.
# Usage : bash tools/forward_demo_stats.sh
set -euo pipefail
J="/c/Users/hp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EA_CHOCH_H4_Journal.csv"
if [ ! -e "$J" ]; then echo "Pas encore de journal demo ($J). Attache l'EA et attends un signal."; exit 0; fi

echo "=== FORWARD-TEST DEMO - stats live ==="
echo "Journal : $J"
echo
iconv -f UTF-16 -t UTF-8 "$J" 2>/dev/null | awk -F';' '
  NR==1 { next }                                   # header
  {
    sym=$2; if(sym==""||sym=="Symbol") next;
    syms[sym]=1;
    if($13 ~ /^ENTER/){ enter[sym]++; spr[sym]+=$11; sprn[sym]++; sess[sym","$4]++; }
    if($13=="CLOSE"){ cl[sym]++; p=$15+0; net[sym]+=p;
      if(p>0){w[sym]++; gp[sym]+=p} else if(p<0){gl[sym]+=-p} }
  }
  END{
    for(s in syms){
      pf=(gl[s]>0)?gp[s]/gl[s]:99; wp=(cl[s]>0)?100*w[s]/cl[s]:0;
      av=(sprn[s]>0)?spr[s]/sprn[s]:0;
      printf "--- %s ---\n", s;
      printf "  signaux(ENTER)=%d  trades fermes=%d  win%%=%.1f  net=%+.2f  PF=%.2f  spread moyen=%.1f pts\n",
             enter[s], cl[s], wp, net[s], pf, av;
    }
    print "";
    print "  Repartition des signaux par session :";
    for(k in sess) printf "    %s : %d\n", k, sess[k];
  }'
echo
echo "--- 5 dernieres lignes du journal ---"
iconv -f UTF-16 -t UTF-8 "$J" 2>/dev/null | tail -5
echo
echo "=== BENCHMARK BACKTEST (cible) ==="
echo "  EURUSDm : win ~56%  PF ~1.30  ~1 trade/semaine"
echo "  USDJPYm : win ~58%  PF ~1.24  ~1 trade/semaine"
echo "  -> comparer surtout : spread reel vs modelise, cadence, puis win%/PF (N>=20-30 = 2-3 mois)."
echo "  (Detail : docs/FORWARD_TEST_DEMO.md)"
