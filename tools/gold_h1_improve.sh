#!/bin/bash
# gold_h1_improve.sh - Ameliorer l'OR en H1 (baseline: AG H1 XAU TRAIL x3 = +10.6%, PF 1.15, DD 15.3%).
# On attaque surtout le DRAWDOWN : trailing plus serre, filtre volume (moins de trades mais mieux), prise partielle, stop plus large.
# XAUUSDz H1, 3Y, vraie commission. EA_AG_INTRA (Timeframe=PERIOD_CURRENT -> H1 via [Tester]).
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
OUT=/tmp/goldh1_results.txt; : > "$OUT"; rm -f /tmp/goldh1_DONE
BASE="RequireSweepContext=true
CommissionPerLotPerSide=0
SL_ATR_Multiplier=2.0
Swing_Left_Bars=2
Swing_Right_Bars=2
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false"

run_bt() {
  local tag="$1" inputs="$2"
  cat > /tmp/tester.ini <<EOF
[Common]
Login=$BT_LOGIN
Password=$BT_PASSWORD
Server=$BT_SERVER
[Tester]
Expert=EA_AG_INTRA.ex5
Symbol=XAUUSDz
Period=H1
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
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/EA_AG_TRADER_Journal.csv\""
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  local prev=-1 stable=0 cur
  for i in $(seq 1 36); do
    sleep 10
    cur=$(docker exec "$C" bash -c "test -f \"$COMMON/EA_AG_TRADER_Journal.csv\" && (iconv -f UTF-16LE -t UTF-8 \"$COMMON/EA_AG_TRADER_Journal.csv\" 2>/dev/null | tr -d '\r\000' | grep -c CLOSE) || echo 0")
    if [ "$cur" = "$prev" ] && [ "$cur" -gt 0 ]; then stable=$((stable+1)); else stable=0; fi; prev=$cur
    [ "$stable" -ge 2 ] && break
    docker exec "$C" bash -c "pgrep -f terminal64.exe >/dev/null 2>&1" || { [ "$cur" -gt 0 ] && break; }
  done
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 2
  docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/EA_AG_TRADER_Journal.csv\" 2>/dev/null" | tr -d '\r\000' | awk -F';' -v tag="$tag" '
    $13=="CLOSE"{ n++; p=$15+0; net+=p; if(p>0){w++;gp+=p} else if(p<0){gl+=-p}; eq+=p; if(eq>pk)pk=eq; if(pk>0){d=100*(pk-eq)/(1000+pk); if(d>mdd)mdd=d} }
    END{ pf=(gl>0)?gp/gl:99; wp=(n>0)?100*w/n:0; printf "%-16s tr=%-4d win%%=%-5.1f net=%+8.2f (%+6.1f%%) PF=%-5.2f DD=%-5.1f\n", tag, n+0, wp, net+0, net/10, pf, mdd+0 }' >> "$OUT"
  echo "[done] $tag" >&2
}

echo "=== OR H1 amelioration (baseline = TRAIL_M3) ===" >> "$OUT"
run_bt "TRAIL_M2"   "$BASE
ExitMode=1
Trail_ATR_Mult=2.0"
run_bt "TRAIL_M3"   "$BASE
ExitMode=1
Trail_ATR_Mult=3.0"
run_bt "TRAIL_M4"   "$BASE
ExitMode=1
Trail_ATR_Mult=4.0"
run_bt "TRAIL_VOL"  "$BASE
ExitMode=1
Trail_ATR_Mult=3.0
RequireVolContext=true"
run_bt "FIX_2R"     "$BASE
ExitMode=0
RiskReward=2.0"
run_bt "FIX_3R"     "$BASE
ExitMode=0
RiskReward=3.0"
run_bt "PARTIAL"    "$BASE
ExitMode=2
Trail_ATR_Mult=3.0"
run_bt "SLWIDE_TR3" "$BASE
ExitMode=1
Trail_ATR_Mult=3.0
SL_ATR_Multiplier=3.0"
echo "=== TERMINE ===" >> "$OUT"; touch /tmp/goldh1_DONE
