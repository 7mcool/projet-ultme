#!/bin/bash
# ml_10y.sh - DERNIERE CARTOUCHE : etendre CHoCH a 10 ans (2016->2026), ~2500 signaux,
# re-construire le dataset + re-tester le filtre XGBoost en walk-forward. Verdict definitif.
# Si AUC reste <0.52 => chapitre ML-filtre clos. Tourne sur l'hote VPS.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
docker exec "$C" bash -lc "mkdir -p /config/news_journals10; rm -f /config/ml10_DONE /config/ml10_results.txt"

CH="RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=0
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false"

run_bt() {  # symbol
  local sym="$1"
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
FromDate=2016.06.01
ToDate=2026.06.01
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
  for i in $(seq 1 90); do
    sleep 10
    cur=$(docker exec "$C" bash -c "test -f \"$COMMON/EA_CHOCH_H4_Journal.csv\" && (iconv -f UTF-16LE -t UTF-8 \"$COMMON/EA_CHOCH_H4_Journal.csv\" 2>/dev/null | tr -d '\r\000' | grep -c CLOSE) || echo 0")
    if [ "$cur" = "$prev" ] && [ "$cur" -gt 0 ]; then stable=$((stable+1)); else stable=0; fi; prev=$cur
    [ "$stable" -ge 2 ] && break
    docker exec "$C" bash -c "pgrep -f terminal64.exe >/dev/null 2>&1" || { [ "$cur" -gt 0 ] && break; }
  done
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 2
  docker exec "$C" bash -c "cp \"$COMMON/EA_CHOCH_H4_Journal.csv\" /config/news_journals10/${sym}.csv 2>/dev/null
    first=\$(iconv -f UTF-16LE -t UTF-8 /config/news_journals10/${sym}.csv 2>/dev/null | tr -d '\r\000' | grep ENTER | head -1 | cut -d';' -f1)
    echo \"[done] ${sym} CLOSE=$cur  1er_signal=\$first\""
}

for s in EURUSDz USDJPYz USDCADz EURJPYz GBPUSDz; do run_bt "$s"; done

docker exec "$C" bash -lc '
. /config/mlenv/bin/activate
NEWS="'"$COMMON"'/news_history.csv"
J=$(ls /config/news_journals10/*.csv 2>/dev/null)
echo "===== DATASET 10 ANS =====" >> /config/ml10_results.txt
python /config/build_dataset.py "$NEWS" /config/news_journals10/dataset10.csv $J >> /config/ml10_results.txt 2>&1
echo "" >> /config/ml10_results.txt
echo "===== WALK-FORWARD XGBOOST 10 ANS =====" >> /config/ml10_results.txt
python /config/train_filter.py /config/news_journals10/dataset10.csv >> /config/ml10_results.txt 2>&1
echo "=== TERMINE ===" >> /config/ml10_results.txt; touch /config/ml10_DONE'
