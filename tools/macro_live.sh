#!/bin/bash
# macro_live.sh - DAEMON du detecteur macro. Lance macro_live.py (dans le conteneur qui a dukascopy), recupere le
# facteur de risque global (DXY/synchro) et l'ecrit dans AI_MACRO.txt (l'EA l'applique a TOUTES les paires) + Telegram
# sur changement de regime. A lancer en cron toutes les 2h.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env
. "$DIR/market_guard.sh" 2>/dev/null || . /opt/mt5-monitor/market_guard.sh 2>/dev/null || true
AI_PAIRS_LIST="${AI_PAIRS_LIST:-EURUSD USDJPY GBPUSD USDCHF AUDUSD USDCAD NZDUSD XAUUSD}"
if command -v market_guard_should_run_global >/dev/null 2>&1 && ! market_guard_should_run_global $AI_PAIRS_LIST; then
  echo "[macro_live] SKIP_MARKET_CLOSED $(market_guard_reason)"
  exit 0
fi
BC=mt5-backtest-mt5-1; UC=metatrader-5-umed-mt5-1
CF="/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
RES=$(docker exec -e FRED_KEY="${FRED_KEY:-}" "$BC" bash -lc ". /config/mlenv/bin/activate && python /config/macro_live.py" 2>/dev/null | tail -1)
FACTOR=$(echo "$RES" | cut -d'|' -f1 | tr -dc '0-9.'); REGIME=$(echo "$RES" | cut -d'|' -f2); DETAIL=$(echo "$RES" | cut -d'|' -f3-)
case "$FACTOR" in 0.5|0.8|1.0) ;; *) FACTOR=0.8 ;; esac
docker exec "$UC" bash -lc "tmp=\"$CF/AI_MACRO.txt.tmp\"; printf '%s\n' '$FACTOR' > \"\$tmp\" && mv \"\$tmp\" \"$CF/AI_MACRO.txt\"" 2>/dev/null
# Telegram seulement si le regime a change
PREV=$(cat /tmp/macro_prev 2>/dev/null)
if [ "$REGIME" != "$PREV" ]; then
  ic=$([ "$FACTOR" = "0.5" ] && echo 🔴 || ([ "$FACTOR" = "1.0" ] && echo 🟢 || echo 🟡))
  TG_TOKEN="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}"; TG_CHAT="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}"
  if [ -n "$TG_TOKEN" ] && [ -n "$TG_CHAT" ]; then
    for chat in $(printf '%s' "$TG_CHAT" | tr ',;' '  '); do
      [ -z "$chat" ] && continue
      curl -s "https://api.telegram.org/bot$TG_TOKEN/sendMessage" -d chat_id="$chat" -d parse_mode=HTML --data-urlencode "text=$ic <b>Regime MACRO : $REGIME</b>
Risque global x$FACTOR sur toutes les paires.
$DETAIL" >/dev/null 2>&1
    done
    TG_CHAT=""
  fi
  [ -n "$TG_TOKEN" ] && [ -n "$TG_CHAT" ] && curl -s "https://api.telegram.org/bot$TG_TOKEN/sendMessage" -d chat_id="$TG_CHAT" -d parse_mode=HTML --data-urlencode "text=$ic <b>Régime MACRO : $REGIME</b>
Risque global ×$FACTOR sur toutes les paires.
$DETAIL" >/dev/null 2>&1
  echo "$REGIME" > /tmp/macro_prev
fi
echo "[macro_live] $REGIME factor=$FACTOR ($DETAIL)"
