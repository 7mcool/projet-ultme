#!/bin/bash
# bench_8pairs.sh - BANC SYSTEMATIQUE filtre ML sur 7 majeures (CHoCH) + Or (AlphaGo).
# Regenere chaque journal proprement (depot 100k, tous signaux, comm 3.5, 2021-2026), CSVFileName unique,
# fin = ligne "final balance". Puis dataset + permutation test par marche -> carte definitive filtrable/prendre-tout.
set +e
C=mt5-backtest-mt5-1
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
TLOG="/config/.wine/drive_c/Program Files/MetaTrader 5/Tester/logs"
docker exec "$C" bash -lc "mkdir -p /config/bench; rm -f /config/bench/*.csv /config/bench_DONE /config/bench_results.txt"

run_bt() {  # symbol
  local sym="$1" jrn="bench_${1}.csv"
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
FromDate=2021.01.01
ToDate=2026.06.01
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
MaxTradesPerDay=3
CSVFileName=$jrn
EOF
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/$jrn\""
  local base=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  for i in $(seq 1 90); do
    sleep 8
    local cur=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
    [ "$cur" -gt "$base" ] && break
  done
  sleep 2
  docker exec "$C" bash -c "mkdir -p /config/bench; cp \"$COMMON/$jrn\" /config/bench/$jrn; pkill -9 -f terminal64.exe 2>/dev/null
    n=\$(iconv -f UTF-16LE -t UTF-8 /config/bench/$jrn 2>/dev/null | tr -d '\r\000' | grep -c CLOSE); echo \"[done] $sym CLOSE=\$n\""
}

for s in EURUSDz USDJPYz GBPUSDz USDCHFz AUDUSDz USDCADz NZDUSDz; do run_bt "$s"; done

docker exec "$C" bash -lc '
. /config/mlenv/bin/activate
NEWS="'"$COMMON"'/news_history.csv"
ARGS=""
for s in EURUSDz USDJPYz GBPUSDz USDCHFz AUDUSDz USDCADz NZDUSDz; do
  python /config/build_dataset.py "$NEWS" /config/bench/ds_$s.csv /config/bench/bench_$s.csv >/dev/null 2>&1
  ARGS="$ARGS /config/bench/ds_$s.csv:${s%z}"
done
# Or via AlphaGo (dataset deja construit), inclus s il a assez de trades
[ -f /config/pf/ds_xau.csv ] && ARGS="$ARGS /config/pf/ds_xau.csv:XAU(AlphaGo)"
echo "=== BANC PERMUTATION 7 MAJEURES + OR ===" > /config/bench_results.txt
python /config/permutation_test.py 80 $ARGS >> /config/bench_results.txt 2>&1
touch /config/bench_DONE'
