#!/usr/bin/env bash
# forward_demo_stats_vps.sh - Stats LIVE du forward-test demo tournant sur le VPS (conteneur MT5/Wine).
# Tire le journal commun EA_CHOCH_H4 depuis le conteneur Docker (UTF-16, ';') et le parse comme la
# version locale : par symbole -> signaux, trades fermes, win%, net$, PF, spread moyen, sessions.
# Pre-requis : alias SSH 'vps-mt5' (cle id_ed25519_vps) deja configure dans ~/.ssh/config.
# Usage : bash tools/forward_demo_stats_vps.sh
set -euo pipefail
SSH_ALIAS="${SSH_ALIAS:-vps-mt5}"
CONTAINER="${MT5_CONTAINER:-metatrader-5-8haa-mt5-1}"
JRMT="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EA_CHOCH_H4_Journal.csv"

echo "=== FORWARD-TEST DEMO (VPS) - stats live ==="
echo "VPS : $SSH_ALIAS   conteneur : $CONTAINER"
echo "Journal : $JRMT"
echo

# Recupere le journal (converti UTF-16 -> UTF-8) depuis le conteneur. Vide => pas encore de signal.
DATA="$(ssh -o BatchMode=yes "$SSH_ALIAS" "docker exec $CONTAINER bash -c 'iconv -f UTF-16LE -t UTF-8 \"$JRMT\" 2>/dev/null || cat \"$JRMT\" 2>/dev/null'" 2>/dev/null || true)"
if [ -z "$DATA" ]; then
  echo "Pas encore de journal demo sur le VPS (EA pas attache, ou aucun signal/diagnostic ecrit)."
  echo "Verifie : login Zero OK, EA attache sur EURUSD/USDJPY H4, AlgoTrading ON."
  exit 0
fi

echo "$DATA" | tr -d '\r' | awk -F';' '
  NR==1 { next }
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
echo "$DATA" | tr -d '\r' | tail -5
echo
echo "=== BENCHMARK BACKTEST (cible) ==="
echo "  EURUSD : win ~56%  PF ~1.30  ~1 trade/semaine   |   USDJPY : win ~58%  PF ~1.24  ~1 trade/semaine"
echo "  Compte Zero : spread ~0.0 mais COMMISSION variable -> verifier le cout reel/lot dans l'historique."
echo "  -> comparer : commission+spread reels, cadence, puis win%/PF (N>=20-30 = 2-3 mois). Detail : docs/DEPLOY_VPS_FORWARD.md"
