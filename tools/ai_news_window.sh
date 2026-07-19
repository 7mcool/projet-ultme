#!/bin/bash
# ai_news_window.sh - NEWS-SIZING DEFENSIF : ecrit AI_NEWS.txt (multiplicateur de lot) selon la proximite d'une
# annonce HIGH. Pres d'une news HIGH (+-90 min) -> 0.6 (on REDUIT : le slippage/gap en reel detruit l'edge des
# trades-news, mesure). Sinon 1.0. (Auparavant 1.3 = amplifier = mirage backtest rejete.) Cron ~10 min, banc umed.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env
. "$DIR/market_guard.sh" 2>/dev/null || . /opt/mt5-monitor/market_guard.sh 2>/dev/null || true
AI_PAIRS_LIST="${AI_PAIRS_LIST:-EURUSD USDJPY GBPUSD USDCHF AUDUSD USDCAD NZDUSD XAUUSD}"
if command -v market_guard_should_run_global >/dev/null 2>&1 && ! market_guard_should_run_global $AI_PAIRS_LIST; then
  echo "[ai_news $(date -u +%H:%M)] SKIP_MARKET_CLOSED $(market_guard_reason)"
  exit 0
fi
CAL_CACHE="${CAL_CACHE_DIR:-/opt/mt5-monitor/cache}"
mkdir -p "$CAL_CACHE" 2>/dev/null
curl -s --max-time 20 "https://nfs.faireconomy.media/ff_calendar_thisweek.json" > /tmp/ainews.json.tmp 2>/dev/null
if python3 - /tmp/ainews.json.tmp <<'PY' >/dev/null 2>&1
import json,sys
d=json.load(open(sys.argv[1]))
raise SystemExit(0 if isinstance(d,list) else 1)
PY
then
  mv /tmp/ainews.json.tmp /tmp/ainews.json
  cp /tmp/ainews.json "$CAL_CACHE/ff_calendar_thisweek.json" 2>/dev/null
elif [ -s "$CAL_CACHE/ff_calendar_thisweek.json" ]; then
  cp "$CAL_CACHE/ff_calendar_thisweek.json" /tmp/ainews.json
else
  mv /tmp/ainews.json.tmp /tmp/ainews.json 2>/dev/null || true
fi
MULT=$(python3 - <<'PY' 2>/dev/null
import json,datetime as dt
now=dt.datetime.now(dt.timezone.utc); mult="0.8"
try:
    d=json.load(open("/tmp/ainews.json"))
    if not isinstance(d,list): raise ValueError("calendar invalid")
    mult="1.0"
    for e in d:
        if e.get("impact")!="High": continue
        ds=str(e.get("date",""))
        try: t=dt.datetime.fromisoformat(ds)
        except Exception: continue
        if t.tzinfo is None: t=t.replace(tzinfo=dt.timezone.utc)
        if abs((t-now).total_seconds())<=90*60: mult="0.6"; break
except Exception: pass
print(mult)
PY
)
[ -z "$MULT" ] && MULT="0.8"
# ecrire dans le banc d'essai umed (PAS le live 8haa sans autorisation explicite)
docker exec metatrader-5-umed-mt5-1 bash -lc "tmp=\"/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_NEWS.txt.tmp\"; printf '%s\n' '$MULT' > \"\$tmp\" && mv \"\$tmp\" \"/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_NEWS.txt\"" 2>/dev/null
echo "[ai_news $(date -u +%H:%M)] AI_NEWS=$MULT"
