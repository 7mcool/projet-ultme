#!/bin/bash
# multipos_test.sh - Mesure de l'empilement de positions sur la meme paire (1 vs 5 vs 10), cap desactive.
# But : se renforcer sur les signaux aide-t-il (net/PF) ou n'augmente que le drawdown ? Sur le rig backtest, 3Y, vraie commission.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
OUT=/tmp/multipos_results.txt; : > "$OUT"; rm -f /tmp/multipos_DONE

run_bt() {
  local tag="$1" expert="$2" sym="$3" journal="$4" inputs="$5"
  cat > /tmp/tester.ini <<EOF
[Common]
Login=$BT_LOGIN
Password=$BT_PASSWORD
Server=$BT_SERVER
[Tester]
Expert=$expert
Symbol=$sym
Period=H4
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
  for i in $(seq 1 30); do
    sleep 10
    cur=$(docker exec "$C" bash -c "test -f \"$COMMON/$journal\" && (iconv -f UTF-16LE -t UTF-8 \"$COMMON/$journal\" 2>/dev/null | tr -d '\r\000' | grep -c CLOSE) || echo 0")
    if [ "$cur" = "$prev" ] && [ "$cur" -gt 0 ]; then stable=$((stable+1)); else stable=0; fi; prev=$cur
    [ "$stable" -ge 2 ] && break
    docker exec "$C" bash -c "pgrep -f terminal64.exe >/dev/null 2>&1" || { [ "$cur" -gt 0 ] && break; }
  done
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 2
  docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/$journal\" 2>/dev/null" | tr -d '\r\000' | awk -F';' -v tag="$tag" '
    $13=="CLOSE"{ n++; p=$15+0; net+=p; if(p>0){w++;gp+=p} else if(p<0){gl+=-p}; eq+=p; if(eq>pk)pk=eq; if(pk>0){d=100*(pk-eq)/(1000+pk); if(d>mdd)mdd=d} }
    END{ pf=(gl>0)?gp/gl:99; wp=(n>0)?100*w/n:0; printf "%-20s positions=%-4d win%%=%-5.1f net=%+8.2f (%+6.1f%%) PF=%-5.2f maxDD=%-5.1f\n", tag, n+0, wp, net+0, net/10, pf, mdd+0 }' >> "$OUT"
  echo "[done] $tag" >&2
}

AG_BASE="RequireSweepContext=true
ExitMode=0
RiskReward=1.0
SL_ATR_Multiplier=2.0
CommissionPerLotPerSide=0
Swing_Left_Bars=2
Swing_Right_Bars=2
OnePositionOnly=true
EnablePortfolioCap=false"
CH_BASE="RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
Swing_Left_Bars=2
Swing_Right_Bars=2
CommissionPerLotPerSide=0
OnePositionOnly=true
EnablePortfolioCap=false"

echo "=== AlphaGo+sweep : 1 vs 5 vs 10 positions ===" >> "$OUT"
for s in EURUSDz XAUUSDz; do for N in 1 5 10; do run_bt "AG_${s}_P${N}" EA_AG_TRADER.ex5 "$s" EA_AG_TRADER_Journal.csv "$AG_BASE
MaxPositionsPerSymbol=$N"; done; done
echo "=== CHoCH : 1 vs 5 vs 10 positions ===" >> "$OUT"
for s in EURUSDz USDJPYz; do for N in 1 5 10; do run_bt "CH_${s}_P${N}" EA_CHOCH_H4.ex5 "$s" EA_CHOCH_H4_Journal.csv "$CH_BASE
MaxPositionsPerSymbol=$N"; done; done
echo "=== TERMINE ===" >> "$OUT"; touch /tmp/multipos_DONE
