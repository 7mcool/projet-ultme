#!/bin/bash
# standard_scalp.sh - Re-teste le SCALPING (rejete sur Zero PF 0.54-0.71) sur le compte STANDARD (comm 0).
# C'est ici que la difference de cout (7$ Zero vs 2$ Standard) mord le plus (centaines de trades). Verdict honnete.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
: "${BT_STANDARD_LOGIN:?BT_STANDARD_LOGIN manquant dans monitor.env}"
: "${BT_STANDARD_SERVER:=Exness-MT5Trial9}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
TLOG="/config/.wine/drive_c/Program Files/MetaTrader 5/Tester/logs"
docker exec "$C" bash -lc "rm -f /config/sstd_DONE /config/sstd_results.txt; echo '=== SCALPING sur STANDARD (comm 0) vs ZERO (PF 0.54-0.71) ===' > /config/sstd_results.txt"

run() {  # tag sym period from to
  local tag="$1" sym="$2" per="$3" from="$4" to="$5" jrn="sstd_${1}.csv"
  cat > /tmp/tester.ini <<EOF
[Common]
Login=$BT_STANDARD_LOGIN
Password=$BT_PASSWORD
Server=$BT_STANDARD_SERVER
[Tester]
Expert=EA_CHOCH_INTRA.ex5
Symbol=$sym
Period=$per
Model=1
FromDate=$from
ToDate=$to
Deposit=100000
Currency=USD
Leverage=500
Optimization=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=0.0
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
  for i in $(seq 1 150); do sleep 8; local cur=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0"); [ "$cur" -gt "$base" ] && break; done
  sleep 2; docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null
  docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$COMMON/$jrn\" 2>/dev/null | tr -d '\r\000'" | awk -F';' -v tag="$tag" '
    $13=="CLOSE"{n++;p=$15+0;net+=p;if(p>0){w++;gp+=p}else if(p<0){gl+=-p};eq+=p;if(eq>pk)pk=eq;d=100*(pk-eq)/(100000+pk);if(d>mdd)mdd=d}
    END{pf=(gl>0)?gp/gl:99;wp=(n>0)?100*w/n:0;printf "%-16s trades=%-5d win%%=%-5.1f net=%+9.0f PF=%-5.2f DD=%-4.1f\n",tag,n+0,wp,net+0,pf,mdd+0}' | docker exec -i "$C" bash -lc "cat >> /config/sstd_results.txt"
}
run EURUSD_M15 EURUSDm M15 2023.01.01 2026.06.01
run USDJPY_M15 USDJPYm M15 2023.01.01 2026.06.01
run EURUSD_M5  EURUSDm M5  2024.06.01 2026.06.01
docker exec "$C" bash -lc "echo '=== TERMINE ===' >> /config/sstd_results.txt; touch /config/sstd_DONE"
