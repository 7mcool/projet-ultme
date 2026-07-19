#!/bin/bash
# breadth_oos.sh - Validation OOS des candidats breadth CHoCH. DEV (passe) + TEST (recent) separes, config figee, vraie commission.
# Regle : on garde une paire seulement si DEV ET TEST sont positifs (PF>=1.1). EURUSDz/USDJPYz = reference (doivent tenir).
set +e
C=mt5-backtest-mt5-1
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
OUT=/tmp/breadth_oos_results.txt; : > "$OUT"; rm -f /tmp/breadth_oos_DONE
CH="RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
Swing_Left_Bars=2
Swing_Right_Bars=2
CommissionPerLotPerSide=0
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false"

run_bt() {
  local sym="$1" from="$2" to="$3" tag="$4"
  cat > /tmp/tester.ini <<EOF
[Common]
Login=$BT_LOGIN
Password=$BT_PASSWORD
Server=$BT_SERVER
[Tester]
Expert=EA_CHOCH_H4.ex5
Symbol=$sym
Period=H4
Model=1
FromDate=$from
ToDate=$to
Deposit=1000
Currency=USD
Leverage=100
Optimization=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
$CH
EOF
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe; pkill -9 -f MetaEditor64.exe" 2>/dev/null; sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/EA_CHOCH_H4_Journal.csv\""
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  local prev=-1 stable=0 cur
  for i in $(seq 1 24); do
    sleep 10
    cur=$(docker exec "$C" bash -c "test -f \"$COMMON/EA_CHOCH_H4_Journal.csv\" && (iconv -f UTF-16LE -t UTF-8 \"$COMMON/EA_CHOCH_H4_Journal.csv\" 2>/dev/null | tr -d '\r\000' | grep -c CLOSE) || echo 0")
    if [ "$cur" = "$prev" ] && [ "$cur" -gt 0 ]; then stable=$((stable+1)); else stable=0; fi; prev=$cur
    [ "$stable" -ge 2 ] && break
    docker exec "$C" bash -c "pgrep -f terminal64.exe >/dev/null 2>&1" || { [ "$cur" -gt 0 ] && break; }
  done
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 2
  docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/EA_CHOCH_H4_Journal.csv\" 2>/dev/null" | tr -d '\r\000' | awk -F';' -v tag="$tag" '
    $13=="CLOSE"{ n++; p=$15+0; net+=p; if(p>0){w++;gp+=p} else if(p<0){gl+=-p}; eq+=p; if(eq>pk)pk=eq; if(pk>0){d=100*(pk-eq)/(1000+pk); if(d>mdd)mdd=d} }
    END{ pf=(gl>0)?gp/gl:99; wp=(n>0)?100*w/n:0; printf "%-18s tr=%-4d win%%=%-5.1f net=%+8.2f (%+6.1f%%) PF=%-5.2f DD=%-5.1f\n", tag, n+0, wp, net+0, net/10, pf, mdd+0 }' >> "$OUT"
  echo "[done] $tag" >&2
}

echo "=== OOS CHoCH : DEV 2023.06-2025.02  |  TEST 2025.02-2026.06 (vraie commission) ===" >> "$OUT"
for s in EURUSDz USDJPYz USDCADz EURJPYz USDCHFz; do
  run_bt "$s" 2023.06.01 2025.02.01 "${s}_DEV"
  run_bt "$s" 2025.02.01 2026.06.01 "${s}_TEST"
  echo "" >> "$OUT"
done
echo "=== TERMINE ===" >> "$OUT"; touch /tmp/breadth_oos_DONE
