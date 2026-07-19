#!/usr/bin/env bash
# analyze_ag.sh - Segmente les signaux AlphaGo (logs/runs/ag/*.csv) par famille de contexte.
# Mesure si un FILTRE separe bons/mauvais signaux. Verdict (col30): WIN_* = +1R, LOSS = -1R, NEUTRAL = 0.
# win% = wins/(wins+losses) ; E[R@1:1] = (wins-losses)/N. Cols: Symbol2 Session4 Dir6 ctx14..21 Verdict30.
# Usage : bash tools/analyze_ag.sh
set -euo pipefail
AGDIR="$(cd "$(dirname "$0")/.." && pwd)/logs/runs/ag"
TMP="$(mktemp)"
for f in "$AGDIR"/*.csv; do
  [ -e "$f" ] || continue
  (iconv -f UTF-16LE -t UTF-8 "$f" 2>/dev/null || cat "$f") | tr -d '\r\000' >> "$TMP"
done

awk -F';' '
  function pct(a,b){ return (b>0)? 100.0*a/b : 0.0 }
  $1=="DateTime" || $5=="SetupType" { next }
  $30=="" { next }
  {
    total++; sym=$2;
    win = ($30 ~ /^WIN/); loss = ($30=="LOSS"); neu = ($30=="NEUTRAL");
    if(win){W++; Wsym[sym]++} if(loss){L++; Lsym[sym]++} if(neu){NEU++}
    Nsym[sym]++;
    # flags : nom -> colonne
    split("ctxBOS:14 ctxCHoCH:15 ctxSweep:16 ctxOB:17 ctxFVG:18 ctxRej:19 ctxVol:20 ctxMom:21", F, " ");
    for(k in F){ split(F[k],kv,":"); name=kv[1]; col=kv[2]; on=($col=="1");
      idx=name SUBSEP (on?"on":"off");
      cnt[idx]++; if(win)wn[idx]++; if(loss)ls[idx]++;
    }
    FLAGS="ctxBOS ctxCHoCH ctxSweep ctxOB ctxFVG ctxRej ctxVol ctxMom";
  }
  END{
    decided = W+L;
    printf "================ BASELINE AlphaGo (tous symboles) ================\n";
    printf "Signaux total=%d | WIN=%d LOSS=%d NEUTRAL=%d\n", total, W, L, NEU;
    printf "win%% (sur decides)=%.1f%%  |  E[R@1:1]=%+.3f R/signal  |  seuil rentab 1:1 = 50%%\n\n", pct(W,decided), (total>0?(W-L)/total:0);

    printf "-- baseline par symbole --\n";
    for(s in Nsym){ dd=Wsym[s]+Lsym[s]; printf "  %-9s N=%-3d win%%=%.1f  E[R]=%+.3f\n", s, Nsym[s], pct(Wsym[s],dd), (Nsym[s]>0?(Wsym[s]-Lsym[s])/Nsym[s]:0) }

    printf "\n================ SEGMENTATION PAR FILTRE (ON vs OFF) ================\n";
    printf "%-9s | %4s %6s %8s | %4s %6s %8s | %s\n","FILTRE","N+","win%+","ER+","N-","win%-","ER-","lift win% (ON-OFF)";
    n=split(FLAGS,arr," ");
    for(i=1;i<=n;i++){ nm=arr[i];
      con=cnt[nm SUBSEP "on"]; won=wn[nm SUBSEP "on"]; lon=ls[nm SUBSEP "on"]; don=won+lon;
      cof=cnt[nm SUBSEP "off"]; wof=wn[nm SUBSEP "off"]; lof=ls[nm SUBSEP "off"]; dof=wof+lof;
      wpon=pct(won,don); wpof=pct(wof,dof);
      eron=(con>0?(won-lon)/con:0); erof=(cof>0?(wof-lof)/cof:0);
      printf "%-9s | %4d %5.1f%% %+8.3f | %4d %5.1f%% %+8.3f | %+5.1f pts\n", nm, con, wpon, eron, cof, wpof, erof, wpon-wpof;
    }
    printf "\nLecture : un filtre utile a N+ suffisant ET win%%+ nettement > 50%% ET E[R]+ > 0 (de prefErence > baseline).\n";
  }' "$TMP"
rm -f "$TMP"
