#!/usr/bin/env bash
# rank_ob.sh — Parse les journaux du trader EA_CHOCH_H4 (logs/runs/ob/*.csv, UTF-16, ';')
# et calcule par run : trades / win% / net$ / net% / PF / maxDD%, a partir des lignes CLOSE.
# Cols trader (1-idx): Reason=13, ExitReason=14, Profit=15. Depot=1000.
# Usage : bash tools/rank_ob.sh
set -euo pipefail
cd "$(dirname "$0")/../logs/runs/ob"
DEP=1000
printf "%-8s %-5s %-3s %6s %6s %9s %7s %6s %7s\n" PAIR WIN OB TRADES WIN% NET\$ NET% PF MAXDD%
echo "-----------------------------------------------------------------------"
for f in EA_CHOCH_H4_OB*_*.csv; do
  [ -e "$f" ] || continue
  ob=$(echo "$f"   | sed -E 's/.*_OB([01])_.*/\1/')
  pair=$(echo "$f" | sed -E 's/.*_OB[01]_([A-Z]+m)_.*/\1/')
  win=$(echo "$f"  | sed -E 's/.*_OB[01]_[A-Z]+m_([A-Z0-9]+)_[0-9].*/\1/')
  iconv -f UTF-16 -t UTF-8 "$f" 2>/dev/null | awk -F';' -v PAIR="$pair" -v WIN="$win" -v OB="$ob" -v DEP="$DEP" '
    $13=="CLOSE"{
      p=$15+0; n++; net+=p;
      if(p>0){w++; gp+=p} else if(p<0){gl+=-p}
      eq=DEP+net; if(eq>peak)peak=eq; if(peak>0){dd=(peak-eq)/peak*100; if(dd>mdd)mdd=dd}
    }
    BEGIN{peak=DEP}
    END{
      pf=(gl>0)?gp/gl:99; wp=(n>0)?100*w/n:0; netpct=net/DEP*100;
      printf "%-8s %-5s %-3s %6d %6.1f %+9.2f %+7.1f %6.2f %7.1f\n",PAIR,WIN,OB,n,wp,net,netpct,pf,mdd
    }'
done | sort -k1,1 -k2,2 -k3,3
echo "-----------------------------------------------------------------------"
echo "(OB 0 = baseline, OB 1 = filtre Order Block. Comparer 1 vs 0 par paire/fenetre.)"
