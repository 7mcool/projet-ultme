#!/bin/bash
# ai_grid_run.sh - (1) genere un journal CHoCH, (2) rejeu IA dessus, (3) demo ruine grid lot 1.0 + 2.0.
set +e
source /opt/mt5-monitor/monitor.env 2>/dev/null   # FIX #5 : creds backtest hors du script (BT_LOGIN/BT_PASSWORD dans monitor.env, chmod 600)
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"; : "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"; : "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
B="/config/.wine/drive_c/Program Files/MetaTrader 5"
: > /tmp/aigrid_out.txt; rm -f /tmp/aigrid_DONE

run_bt() {  # expert sym period journal inputs
  cat > /tmp/tester.ini <<EOF
[Common]
Login=${BT_LOGIN}
Password=${BT_PASSWORD}
Server=${BT_SERVER}
[Tester]
Expert=$1
Symbol=$2
Period=$3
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
$5
EOF
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe; pkill -9 -f MetaEditor64.exe" 2>/dev/null; sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/$4\""
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  local prev=-1 stable=0 cur
  for i in $(seq 1 36); do
    sleep 10
    cur=$(docker exec "$C" bash -c "test -f \"$COMMON/$4\" && (iconv -f UTF-16LE -t UTF-8 \"$COMMON/$4\" 2>/dev/null | tr -d '\r\000' | grep -c CLOSE) || echo 0")
    if [ "$cur" = "$prev" ] && [ "$cur" -gt 0 ]; then stable=$((stable+1)); else stable=0; fi; prev=$cur
    [ "$stable" -ge 2 ] && break
    docker exec "$C" bash -c "pgrep -f terminal64.exe >/dev/null 2>&1" || { [ "$cur" -gt 0 ] && break; }
  done
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 2
}

# (1) journal CHoCH EURUSDz pour le rejeu IA
CH="RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=0
OnePositionOnly=true"
run_bt EA_CHOCH_H4.ex5 EURUSDz H4 EA_CHOCH_H4_Journal.csv "$CH"
docker exec "$C" bash -c "cp \"$COMMON/EA_CHOCH_H4_Journal.csv\" /tmp/replay_src.csv" 2>/dev/null
docker cp "$C:/tmp/replay_src.csv" /tmp/replay_src.csv 2>/dev/null

# (2) rejeu IA
echo "=== REJEU IA (DeepSeek juge des signaux CHoCH EURUSDz passes) ===" >> /tmp/aigrid_out.txt
source /opt/mt5-monitor/monitor.env
DEEPSEEK_KEY="$DEEPSEEK_KEY" python3 /tmp/replay_ai.py /tmp/replay_src.csv 120 >> /tmp/aigrid_out.txt 2>&1

# (3) demo ruine grid (meme grid, lot plus gros)
echo "" >> /tmp/aigrid_out.txt
echo "=== DEMO RUINE GRID (meme strat, lot croissant) - depot 1000\$ ===" >> /tmp/aigrid_out.txt
for L in 0.10 1.00 2.00; do
  run_bt EA_MONSTER_TEST.ex5 EURUSDz M15 EA_MONSTER_Journal.csv "InpLotSize=$L
InpGridStepPips=10.0
InpTakeProfitPips=8.0
InpMaxTrades=5
InpFastEMA=9
InpSlowEMA=21"
  docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/EA_MONSTER_Journal.csv\" 2>/dev/null" | tr -d '\r\000' | awk -F';' -v lot="$L" '
    $13=="CLOSE"{ n++; p=$15+0; net+=p; if($14=="EXIT_SO")so++; bal+=p; if(bal<minb)minb=bal }
    END{ printf "lot=%-5s trades=%-4d net=%+9.2f (%+7.1f%%) stop-outs(SO)=%-3d pire_cumul=%+.0f\$\n", lot, n+0, net+0, net/10, so+0, minb+0 }' >> /tmp/aigrid_out.txt
done
echo "=== TERMINE ===" >> /tmp/aigrid_out.txt; touch /tmp/aigrid_DONE
