#!/bin/bash
# standard_retest.sh - Re-valide le socle sur le compte STANDARD (Trial9, spread~0.2, 0 commission) au lieu du
# ZERO (commission 3.5). Hypothese utilisateur : le Zero etait trop cher -> sous-estimait l'edge. Standard = vrai proxy.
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
docker exec "$C" bash -lc "mkdir -p /config/std; rm -f /config/std/*.csv /config/std_DONE /config/std_results.txt"

run_bt() {  # tag symbol ob
  local tag="$1" sym="$2" ob="$3" jrn="std_${1}.csv"
  cat > /tmp/tester.ini <<EOF
[Common]
Login=$BT_STANDARD_LOGIN
Password=$BT_PASSWORD
Server=$BT_STANDARD_SERVER
[Tester]
Expert=EA_CHOCH_H4.ex5
Symbol=$sym
Period=H4
Model=1
FromDate=2021.01.01
ToDate=2026.06.01
Deposit=100000
Currency=USD
Leverage=500
Optimization=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
RequireOBContext=$ob
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=0.0
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false
RiskPercentBase=1.0
MaxDrawdownPercent=99.0
MaxTradesPerDay=3
CSVFileName=$jrn
EOF
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/$jrn\""
  local base=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  for i in $(seq 1 90); do sleep 8; local cur=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0"); [ "$cur" -gt "$base" ] && break; done
  sleep 2
  docker exec "$C" bash -c "cp \"$COMMON/$jrn\" /config/std/$jrn 2>/dev/null; pkill -9 -f terminal64.exe 2>/dev/null"
  docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 /config/std/$jrn 2>/dev/null | tr -d '\r\000'" | awk -F';' -v tag="$tag" '
    $13=="CLOSE"{n++;p=$15+0;net+=p;if(p>0){w++;gp+=p}else if(p<0){gl+=-p};eq+=p;if(eq>pk)pk=eq;d=100*(pk-eq)/(100000+pk);if(d>mdd)mdd=d}
    END{pf=(gl>0)?gp/gl:99;wp=(n>0)?100*w/n:0;printf "%-14s trades=%-4d win%%=%-5.1f net=%+9.0f PF=%-5.2f DD=%-4.1f\n",tag,n+0,wp,net+0,pf,mdd+0}' | docker exec -i "$C" bash -lc "cat >> /config/std_results.txt"
}
docker exec "$C" bash -lc "echo '=== SOCLE sur STANDARD (Trial9, comm 0) vs ZERO (Trial10, comm 3.5) ===' > /config/std_results.txt
echo 'Rappel ZERO: EURUSD-OB PF 1.15 | USDJPY PF 1.12 | EURUSD-sansOB PF 0.92' >> /config/std_results.txt"
run_bt EURUSD_OB EURUSDm true
run_bt EURUSD_noOB EURUSDm false
run_bt USDJPY USDJPYm false
docker exec "$C" bash -lc "echo '=== TERMINE ===' >> /config/std_results.txt; touch /config/std_DONE"
