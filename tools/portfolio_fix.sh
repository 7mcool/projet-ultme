#!/bin/bash
# portfolio_fix.sh - ETAPE 4b : corriger le portefeuille qui echoue (PF 1.06 / DD 25.6%).
# (1) re-run EURUSD AVEC son filtre Order Block valide (CSVFileName unique -> pas de course cp).
# (2) comparer : A=USDJPY+XAU (sans EURUSD)  B=EURUSD_OB+USDJPY+XAU  (les journaux USDJPY/XAU existent deja).
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env 2>/dev/null
: "${BT_LOGIN:?BT_LOGIN manquant dans monitor.env}"
: "${BT_PASSWORD:?BT_PASSWORD manquant dans monitor.env}"
: "${BT_SERVER:=Exness-MT5Trial10}"
C=mt5-backtest-mt5-1
COMMON="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
TLOG="/config/.wine/drive_c/Program Files/MetaTrader 5/Tester/logs"
docker exec "$C" bash -lc "rm -f \"$COMMON/pf_EURUSD_OB.csv\" /config/pf_fix_DONE /config/pf_fix_results.txt"

cat > /tmp/tester.ini <<EOF
[Common]
Login=$BT_LOGIN
Password=$BT_PASSWORD
Server=$BT_SERVER
[Tester]
Expert=EA_CHOCH_H4.ex5
Symbol=EURUSDz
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
RequireOBContext=true
SL_ATR_Multiplier=2.0
RiskReward=1.0
CommissionPerLotPerSide=3.5
OnePositionOnly=true
MaxPositionsPerSymbol=1
EnablePortfolioCap=false
RiskPercentBase=1.0
MaxDrawdownPercent=99.0
MaxTradesPerDay=3
CSVFileName=pf_EURUSD_OB.csv
EOF
docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null; sleep 3
docker cp /tmp/tester.ini "$C:/config/.wine/drive_c/tester.ini" >/dev/null
docker exec "$C" bash -c "chown abc:abc /config/.wine/drive_c/tester.ini"
base=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
docker exec -d -u abc -e WINEPREFIX=/config/.wine -e WINEDEBUG=-all -e DISPLAY=:1 "$C" wine "C:\\Program Files\\MetaTrader 5\\terminal64.exe" "/config:C:\\tester.ini"
for i in $(seq 1 90); do
  sleep 8
  cur=$(docker exec "$C" bash -c "f=\$(ls -t \"$TLOG\"/*.log 2>/dev/null|head -1); [ -n \"\$f\" ] && iconv -f UTF-16LE -t UTF-8 \"\$f\" 2>/dev/null | grep -c 'final balance' || echo 0")
  [ "$cur" -gt "$base" ] && break
done
sleep 3
docker exec "$C" bash -c "pkill -9 -f terminal64.exe" 2>/dev/null

docker exec "$C" bash -lc '
. /config/mlenv/bin/activate
COMMON="'"$COMMON"'"
{
echo "########## A : USDJPY + XAU  (EURUSD retire) ##########"
python /config/portfolio_analyze.py 100000 /config/pf/CHoCH_USDJPY.csv:CHoCH-USDJPY /config/pf/AlphaGo_XAU.csv:AlphaGo-XAU
echo ""
echo "########## B : EURUSD(filtre OB) + USDJPY + XAU ##########"
python /config/portfolio_analyze.py 100000 "$COMMON/pf_EURUSD_OB.csv":CHoCH-EURUSD-OB /config/pf/CHoCH_USDJPY.csv:CHoCH-USDJPY /config/pf/AlphaGo_XAU.csv:AlphaGo-XAU
} > /config/pf_fix_results.txt 2>&1
touch /config/pf_fix_DONE'
