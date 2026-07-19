#!/bin/bash
# vps_depth_probe.sh - mesure la PROFONDEUR REELLE d'historique H4 du compte VPS (Trial10).
# Lance CHoCH 2010->2026 et attend la VRAIE fin du terminal (ShutdownTerminal=1, pas d'heuristique).
# Reporte : 1er signal, derniere date, nb signaux, heures distinctes (00:00 only = daily = inutilisable).
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
OUT=/config/depth_probe.txt; : > "$OUT"; rm -f /config/depth_DONE
CH="RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=3.5
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false"

probe() {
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
FromDate=2010.01.01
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
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  # attendre la VRAIE sortie du terminal (ShutdownTerminal=1) - cap 25 min (download 10 ans possible)
  local gone=0
  for i in $(seq 1 150); do
    sleep 10
    docker exec "$C" bash -c "pgrep -f terminal64.exe >/dev/null 2>&1" || { gone=1; break; }
  done
  [ "$gone" = 0 ] && docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null
  sleep 2
  docker exec "$C" bash -c "cp \"$COMMON/EA_CHOCH_H4_Journal.csv\" /config/depth_${sym}.csv 2>/dev/null
    d=\$(iconv -f UTF-16LE -t UTF-8 /config/depth_${sym}.csv 2>/dev/null | tr -d '\r\000')
    n=\$(echo \"\$d\" | grep -c ENTER)
    first=\$(echo \"\$d\" | grep ENTER | head -1 | cut -d';' -f1)
    last=\$(echo \"\$d\" | grep ENTER | tail -1 | cut -d';' -f1)
    hrs=\$(echo \"\$d\" | grep ENTER | cut -d';' -f1 | awk '{print \$2}' | sort -u | tr '\n' ',')
    echo \"${sym}  ENTER=\$n  \$first -> \$last  heures=\$hrs\" >> $OUT"
}
probe EURUSDz
probe USDJPYz
echo "=== TERMINE ===" >> "$OUT"; touch /config/depth_DONE
