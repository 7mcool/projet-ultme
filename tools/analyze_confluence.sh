#!/usr/bin/env bash
# analyze_confluence.sh — Mesure (cout NUL) des filtres de confluence sur CHoCH H4
# a partir des CSV deja generes par EA_RESEARCH_PATTERNS_H4 (UTF-16, ';').
# Segmente les setups SetupType=CHOCH par ctxOB(17)/ctxFVG(18)/ctxSweep(16),
# calcule E[R@1:1] = (%WIN - %LOSS) base sur la colonne Verdict(28) (PAS Res5R),
# et PF (1:1) = nWIN/nLOSS, par paire et par fenetre (3Y / DEV / TEST).
# Usage : bash tools/analyze_confluence.sh
set -euo pipefail
cd "$(dirname "$0")/../logs/runs"
printf "%-8s %-5s %-5s %5s %6s %8s %6s\n" PAIR WIN SEG N WIN% "E[R]" PF
echo "-------------------------------------------------------"
for f in EA_RESEARCH_PATTERNS_H4_*_H4_dep1000_*.csv; do
  pair=$(echo "$f" | sed -E 's/.*PATTERNS_H4_([A-Z]+m)_H4.*/\1/')
  case "$f" in
    *20230601_20260601*) win="3Y";;
    *20230601_20250601*) win="DEV";;
    *20250601_20260601*) win="TEST";;
    *) win="?";;
  esac
  iconv -f UTF-16 -t UTF-8 "$f" 2>/dev/null | awk -F';' -v PAIR="$pair" -v WIN="$win" '
    $5=="CHOCH"{
      v=$28; w=(v ~ /^WIN/)?1:0; l=(v=="LOSS")?1:0;
      tot["ALL"]++;win["ALL"]+=w;los["ALL"]+=l;
      k=($17=="1")?"OB+":"OB-";tot[k]++;win[k]+=w;los[k]+=l;
      k=($18=="1")?"FVG+":"FVG-";tot[k]++;win[k]+=w;los[k]+=l;
      k=($16=="1")?"SWP+":"SWP-";tot[k]++;win[k]+=w;los[k]+=l;
    }
    END{
      n=split("ALL OB+ OB- FVG+ FVG- SWP+ SWP-",o," ");
      for(i=1;i<=n;i++){s=o[i];N=tot[s]+0;ww=win[s]+0;ll=los[s]+0;
        er=(N>0)?(ww-ll)/N:0;pf=(ll>0)?ww/ll:99;wp=(N>0)?100*ww/N:0;
        printf "%-8s %-5s %-5s %5d %6.1f %+8.3f %6.2f\n",PAIR,WIN,s,N,wp,er,pf}
      print "-------------------------------------------------------"
    }'
done
