#!/bin/bash
# run_zero_suite.sh - Re-validation Zero des 2 edges sur le VPS (conteneur mt5-backtest-mt5-1).
# AG+sweep {EURUSDz,GBPUSDz} et CHoCH {EURUSDz,USDJPYz} x {3Y,DEV,TEST}, commission REELLE Zero (=0 modelisee).
# Lance le terminal a la demande par run (RAM liberee entre), attend la stabilisation du journal, parse les stats.
# Sortie : /tmp/zero_suite_results.txt  + marqueur /tmp/zero_suite_DONE a la fin.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
OUT=/tmp/zero_results; mkdir -p "$OUT"
RES=/tmp/zero_suite_results.txt; : > "$RES"
rm -f /tmp/zero_suite_DONE

run_bt() {
  local tag="$1" expert="$2" sym="$3" from="$4" to="$5" journal="$6" inputs="$7"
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
FromDate=$from
ToDate=$to
Deposit=1000
Currency=USD
Leverage=100
Optimization=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
$inputs
EOF
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe; pkill -9 -f MetaEditor64.exe" 2>/dev/null
  sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/$journal\""
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  # attendre stabilisation du journal (ou exit terminal), max ~300s
  local prev=-1 stable=0 cur
  for i in $(seq 1 30); do
    sleep 10
    cur=$(docker exec "$C" bash -c "test -f \"$COMMON/$journal\" && (iconv -f UTF-16LE -t UTF-8 \"$COMMON/$journal\" 2>/dev/null | tr -d '\r\000' | grep -c CLOSE) || echo 0")
    if [ "$cur" = "$prev" ] && [ "$cur" -gt 0 ]; then stable=$((stable+1)); else stable=0; fi
    prev=$cur
    [ "$stable" -ge 2 ] && break
    docker exec "$C" bash -c "pgrep -f terminal64.exe >/dev/null 2>&1" || { [ "$cur" -gt 0 ] && break; }
  done
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null
  sleep 2
  docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/$journal\" 2>/dev/null" | tr -d '\r\000' > "$OUT/$tag.csv"
  awk -F';' -v tag="$tag" '
    $13=="CLOSE"{ n++; p=$15+0; net+=p; if(p>0){w++;gp+=p} else if(p<0){gl+=-p}
                 eq+=p; if(eq>pk)pk=eq; dd=pk-eq; if(pk>0){d=100*dd/(1000+pk); if(d>mdd)mdd=d} }
    END{ pf=(gl>0)?gp/gl:99; wp=(n>0)?100*w/n:0;
         printf "%-26s trades=%-3d win%%=%-5.1f net=%+8.2f PF=%-5.2f maxDD=%.1f%%\n", tag, n+0, wp, net+0, pf, mdd+0 }
  ' "$OUT/$tag.csv" >> "$RES"
  echo "[done] $tag" >&2
}

AG="RequireSweepContext=true
ExitMode=0
RiskReward=1.0
SL_ATR_Multiplier=2.0
CommissionPerLotPerSide=0
Swing_Left_Bars=2
Swing_Right_Bars=2"

CH="RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
Swing_Left_Bars=2
Swing_Right_Bars=2
CommissionPerLotPerSide=0"

echo "=== AG+sweep (EURUSDz, GBPUSDz) ===" >> "$RES"
run_bt AG_EURUSDz_3Y   EA_AG_TRADER.ex5 EURUSDz 2023.06.01 2026.06.01 EA_AG_TRADER_Journal.csv "$AG"
run_bt AG_EURUSDz_DEV  EA_AG_TRADER.ex5 EURUSDz 2023.06.01 2025.06.01 EA_AG_TRADER_Journal.csv "$AG"
run_bt AG_EURUSDz_TEST EA_AG_TRADER.ex5 EURUSDz 2025.06.01 2026.06.01 EA_AG_TRADER_Journal.csv "$AG"
run_bt AG_GBPUSDz_3Y   EA_AG_TRADER.ex5 GBPUSDz 2023.06.01 2026.06.01 EA_AG_TRADER_Journal.csv "$AG"
run_bt AG_GBPUSDz_DEV  EA_AG_TRADER.ex5 GBPUSDz 2023.06.01 2025.06.01 EA_AG_TRADER_Journal.csv "$AG"
run_bt AG_GBPUSDz_TEST EA_AG_TRADER.ex5 GBPUSDz 2025.06.01 2026.06.01 EA_AG_TRADER_Journal.csv "$AG"
echo "=== CHoCH baseline OB-off (EURUSDz, USDJPYz) ===" >> "$RES"
run_bt CH_EURUSDz_3Y   EA_CHOCH_H4.ex5 EURUSDz 2023.06.01 2026.06.01 EA_CHOCH_H4_Journal.csv "$CH"
run_bt CH_EURUSDz_DEV  EA_CHOCH_H4.ex5 EURUSDz 2023.06.01 2025.06.01 EA_CHOCH_H4_Journal.csv "$CH"
run_bt CH_EURUSDz_TEST EA_CHOCH_H4.ex5 EURUSDz 2025.06.01 2026.06.01 EA_CHOCH_H4_Journal.csv "$CH"
run_bt CH_USDJPYz_3Y   EA_CHOCH_H4.ex5 USDJPYz 2023.06.01 2026.06.01 EA_CHOCH_H4_Journal.csv "$CH"
run_bt CH_USDJPYz_DEV  EA_CHOCH_H4.ex5 USDJPYz 2023.06.01 2025.06.01 EA_CHOCH_H4_Journal.csv "$CH"
run_bt CH_USDJPYz_TEST EA_CHOCH_H4.ex5 USDJPYz 2025.06.01 2026.06.01 EA_CHOCH_H4_Journal.csv "$CH"
echo "=== SUITE ZERO TERMINEE ===" >> "$RES"
touch /tmp/zero_suite_DONE
