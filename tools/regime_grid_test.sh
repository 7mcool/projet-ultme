#!/bin/bash
# regime_grid_test.sh - Re-run MEANREV + TREND (UTF-16 corrige) + GRID (Monster, backtest recherche).
# Compteur EXIT_SO (stop-out) pour reveler la casse du grid. 3Y, vraie commission, depot 1000.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
OUT=/tmp/rg_results.txt; : > "$OUT"; rm -f /tmp/rg_DONE

run_bt() {
  local tag="$1" expert="$2" sym="$3" period="$4" journal="$5" inputs="$6"
  cat > /tmp/tester.ini <<EOF
[Common]
Login=$BT_LOGIN
Password=$BT_PASSWORD
Server=$BT_SERVER
[Tester]
Expert=$expert
Symbol=$sym
Period=$period
Model=1
FromDate=2023.06.01
ToDate=2026.06.01
Deposit=1000
Currency=USD
Leverage=100
Optimization=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
$inputs
EOF
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe; pkill -9 -f MetaEditor64.exe" 2>/dev/null; sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/$journal\""
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  local prev=-1 stable=0 cur
  for i in $(seq 1 42); do
    sleep 10
    cur=$(docker exec "$C" bash -c "test -f \"$COMMON/$journal\" && (iconv -f UTF-16LE -t UTF-8 \"$COMMON/$journal\" 2>/dev/null | tr -d '\r\000' | grep -c CLOSE) || echo 0")
    if [ "$cur" = "$prev" ] && [ "$cur" -gt 0 ]; then stable=$((stable+1)); else stable=0; fi; prev=$cur
    [ "$stable" -ge 2 ] && break
    docker exec "$C" bash -c "pgrep -f terminal64.exe >/dev/null 2>&1" || { [ "$cur" -gt 0 ] && break; }
  done
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 2
  docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/$journal\" 2>/dev/null" | tr -d '\r\000' | awk -F';' -v tag="$tag" '
    $13=="CLOSE"{ n++; p=$15+0; net+=p; if($14=="EXIT_SO")so++; if(p>0){w++;gp+=p} else if(p<0){gl+=-p}; eq+=p; if(eq>pk)pk=eq; if(pk>0){d=100*(pk-eq)/(1000+pk); if(d>mdd)mdd=d} }
    END{ pf=(gl>0)?gp/gl:99; wp=(n>0)?100*w/n:0; printf "%-16s tr=%-4d win%%=%-5.1f net=%+8.2f (%+6.1f%%) PF=%-5.2f DD=%-5.1f SO=%d\n", tag, n+0, wp, net+0, net/10, pf, mdd+0, so+0 }' >> "$OUT"
  echo "[done] $tag" >&2
}

MR="CommissionPerLotPerSide=0
SL_ATR_Multiplier=2.0
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false
BB_Period=20
BB_Dev=2.0
RSI_Buy=30
RSI_Sell=70
ExitAtMean=true
ADX_MaxRange=0"
TR="CommissionPerLotPerSide=0
SL_ATR_Multiplier=2.0
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false
Donchian_Period=20
RequireTrendFilter=true
EMA_Period=200
ADX_MinTrend=20
Trail_ATR_Mult=3.0
FarTP_RR=0"
GRID="InpLotSize=0.10
InpGridStepPips=10.0
InpTakeProfitPips=8.0
InpMaxTrades=5
InpFastEMA=9
InpSlowEMA=21"

echo "=== MEAN-REVERSION (H4) ===" >> "$OUT"
for s in EURUSDz USDJPYz USDCHFz EURGBPz AUDUSDz; do run_bt "MR_$s" EA_MEANREV.ex5 "$s" H4 EA_MEANREV_Journal.csv "$MR"; done
echo "=== TREND-FOLLOWING (H4) ===" >> "$OUT"
for s in XAUUSDz GBPJPYz USDJPYz EURUSDz GBPUSDz; do run_bt "TR_$s" EA_TREND.ex5 "$s" H4 EA_TREND_Journal.csv "$TR"; done
echo "=== GRID Monster (M15, lot 0.10, RECHERCHE) - SO=nb stop-out ===" >> "$OUT"
for s in EURUSDz GBPUSDz; do run_bt "GRID_$s" EA_MONSTER_TEST.ex5 "$s" M15 EA_MONSTER_Journal.csv "$GRID"; done
echo "=== TERMINE ===" >> "$OUT"; touch /tmp/rg_DONE
