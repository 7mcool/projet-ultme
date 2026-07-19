#!/bin/bash
# portfolio_final.sh - ETAPE 4 : backtest PORTEFEUILLE final des 3 actifs valides, tous signaux, costed,
# depot 100k (pas d'epuisement), halte DD desactivee (mesurer le vrai DD). Puis analyse PF/DD/correlation.
# Detection de fin = ligne "final balance" (robuste). Tourne sur l'hote VPS.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
TLOG="/config/.wine/drive_c/Program Files/MetaTrader 5/Tester/logs"
docker exec "$C" bash -lc 'pkill -9 -f terminal64.exe 2>/dev/null; mkdir -p /config/pf; rm -f /config/pf/*.csv /config/pf_DONE /config/pf_results.txt'

run_bt() {  # label expert symbol journal inputs
  local label="$1" expert="$2" sym="$3" journal="$4" inputs="$5"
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
FromDate=2021.01.01
ToDate=2026.06.01
Deposit=100000
Currency=USD
Leverage=100
Optimization=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
$inputs
EOF
  docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 3
  docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
  docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini; rm -f \"$COMMON/$journal\""
  local base=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
  docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
  for i in $(seq 1 90); do
    sleep 8
    local cur=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
    [ "$cur" -gt "$base" ] && break
  done
  sleep 2
  docker exec "$C" bash -c "mkdir -p /config/pf; cp \"$COMMON/$journal\" /config/pf/${label}.csv; pkill -9 -f terminal64.exe 2>/dev/null
    n=\$(iconv -f UTF-16LE -t UTF-8 /config/pf/${label}.csv 2>/dev/null | tr -d '\r\000' | grep -c CLOSE); echo \"[done] ${label} CLOSE=\$n\""
}

CHOCH="RequireOBContext=false
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=3.5
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false
RiskPercentBase=1.0
MaxDrawdownPercent=99.0
MaxTradesPerDay=3"
GOLD="RequireSweepContext=true
RequireVolContext=false
ExitMode=0
RiskReward=1.0
SL_ATR_Multiplier=2.0
Swing_Left_Bars=2
Swing_Right_Bars=2
RiskPercentBase=1.0
CommissionPerLotPerSide=3.5
EnablePortfolioCap=false
MaxDrawdownPercent=99.0
MaxTradesPerDay=3
AllowDemoOnly=true
DiagnosticOnly=false"

run_bt CHoCH_EURUSD EA_CHOCH_H4.ex5 EURUSDz EA_CHOCH_H4_Journal.csv "$CHOCH"
run_bt CHoCH_USDJPY EA_CHOCH_H4.ex5 USDJPYz EA_CHOCH_H4_Journal.csv "$CHOCH"
run_bt AlphaGo_XAU  EA_AG_TRADER.ex5 XAUUSDz EA_AG_TRADER_Journal.csv "$GOLD"

docker exec "$C" bash -lc '
. /config/mlenv/bin/activate
python /config/portfolio_analyze.py 100000 \
  /config/pf/CHoCH_EURUSD.csv:CHoCH-EURUSD \
  /config/pf/CHoCH_USDJPY.csv:CHoCH-USDJPY \
  /config/pf/AlphaGo_XAU.csv:AlphaGo-XAU > /config/pf_results.txt 2>&1
touch /config/pf_DONE'
