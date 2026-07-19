#!/bin/bash
# vps_choch_breadth.sh - CARTOUCHE FINALE : ~2500 signaux CHoCH propres en compensant la
# profondeur limitee (~2021) par la LARGEUR (12 paires liquides), 2021-2026, costed (comm 3.5).
# Attend la VRAIE sortie du terminal par paire (ShutdownTerminal=1). Puis dataset + walk-forward XGBoost.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
docker exec "$C" bash -lc 'pkill -9 -f terminal64.exe 2>/dev/null; mkdir -p /config/njb; rm -f /config/njb/*.csv /config/njb_DONE /config/njb_results.txt'
CH="RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=3.5
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false"

run_bt() {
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
FromDate=2021.01.01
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
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/EA_CHOCH_H4_Journal.csv\""
  # VRAI signal de fin : nouvelle ligne "final balance" dans le log tester (robuste aux pauses de sync)
  local TLOG="/config/.wine/drive_c/Program Files/MetaTrader 5/Tester/logs"
  fbcount() { docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null | head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0"; }
  local base=$(fbcount)
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  local done=0 cur
  for i in $(seq 1 90); do
    sleep 8
    cur=$(fbcount)
    [ "$cur" -gt "$base" ] && { done=1; break; }
  done
  sleep 2  # laisser l'EA flusher (OnDeinit) avant capture
  docker exec "$C" bash -c "cp \"$COMMON/EA_CHOCH_H4_Journal.csv\" /config/njb/${sym}.csv 2>/dev/null; pkill -9 -f terminal64.exe 2>/dev/null
    n=\$(iconv -f UTF-16LE -t UTF-8 /config/njb/${sym}.csv 2>/dev/null | tr -d '\r\000' | grep -c ENTER)
    last=\$(iconv -f UTF-16LE -t UTF-8 /config/njb/${sym}.csv 2>/dev/null | tr -d '\r\000' | grep ENTER | tail -1 | cut -d';' -f1)
    echo \"[done] ${sym} ENTER=\$n fin=\$last (complete=$done)\""
}

for s in EURUSDz USDJPYz GBPUSDz USDCHFz USDCADz AUDUSDz NZDUSDz EURJPYz GBPJPYz EURGBPz AUDJPYz XAUUSDz; do run_bt "$s"; done

docker exec "$C" bash -lc '
. /config/mlenv/bin/activate
NEWS="'"$COMMON"'/news_history.csv"
J=$(ls /config/njb/*.csv 2>/dev/null)
echo "===== DATASET LARGEUR (2021-2026, 12 paires) =====" >> /config/njb_results.txt
python /config/build_dataset.py "$NEWS" /config/njb/dataset_breadth.csv $J >> /config/njb_results.txt 2>&1
echo "" >> /config/njb_results.txt
echo "===== WALK-FORWARD XGBOOST (cartouche finale) =====" >> /config/njb_results.txt
python /config/train_filter.py /config/njb/dataset_breadth.csv >> /config/njb_results.txt 2>&1
echo "=== TERMINE ===" >> /config/njb_results.txt; touch /config/njb_DONE'
