#!/bin/bash
# scalp_test.sh - TEST (3) : CHoCH descendu en scalping (M15, M5), costé, cap journalier relâché.
# Journal unique par run (CSVFileName injecte -> pas de course cp). Fin = ligne "final balance".
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
TLOG="/config/.wine/drive_c/Program Files/MetaTrader 5/Tester/logs"
docker exec "$C" bash -lc "rm -f /config/scalp_DONE /config/scalp_results.txt"

run() {  # tag symbol period from to
  local tag="$1" sym="$2" per="$3" from="$4" to="$5" jrn="scalp_${1}.csv"
  cat > /tmp/tester.ini <<EOF
[Common]
Login=$BT_LOGIN
Password=$BT_PASSWORD
Server=$BT_SERVER
[Tester]
Expert=EA_CHOCH_INTRA.ex5
Symbol=$sym
Period=$per
Model=1
FromDate=$from
ToDate=$to
Deposit=100000
Currency=USD
Leverage=100
Optimization=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=3.5
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false
RiskPercentBase=1.0
MaxDrawdownPercent=99.0
MaxTradesPerDay=50
CSVFileName=$jrn
EOF
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/$jrn\""
  local base=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  for i in $(seq 1 150); do
    sleep 8
    local cur=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
    [ "$cur" -gt "$base" ] && break
  done
  sleep 2
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null
  local line=$(docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/$jrn\" 2>/dev/null | tr -d '\r\000'" | awk -F';' -v tag="$tag" '
    $13=="CLOSE"{ n++; p=$15+0; net+=p; if(p>0){w++;gp+=p}else if(p<0){gl+=-p}; eq+=p; if(eq>pk)pk=eq; d=100*(pk-eq)/(100000+pk); if(d>mdd)mdd=d }
    END{ pf=(gl>0)?gp/gl:99; wp=(n>0)?100*w/n:0; printf "%-18s trades=%-5d win%%=%-5.1f net=%+9.0f PF=%-5.2f DD=%-5.1f", tag, n+0, wp, net+0, pf, mdd+0 }')
  docker exec "$C" bash -lc "echo \"$line\" >> /config/scalp_results.txt"
  echo "[done] $tag" >&2
}

docker exec "$C" bash -lc "echo '=== CHoCH SCALPING costé (vs H4 PF 1.12-1.16) ===' > /config/scalp_results.txt"
run EURUSD_M15 EURUSDz M15 2023.01.01 2026.06.01
run USDJPY_M15 USDJPYz M15 2023.01.01 2026.06.01
run EURUSD_M5  EURUSDz M5  2024.06.01 2026.06.01
run USDJPY_M5  USDJPYz M5  2024.06.01 2026.06.01
docker exec "$C" bash -lc "echo '=== TERMINE ===' >> /config/scalp_results.txt; touch /config/scalp_DONE"
