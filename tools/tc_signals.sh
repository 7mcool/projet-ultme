#!/usr/bin/env bash
# tc_signals.sh — wrapper VPS du daemon signaux Trading Central (parallèle à macro_live.sh / ai_pairs.sh).
# Cron suggéré (analyst views màj jusqu'à ~9x/jour FX & or) : toutes les 2-3h.
#   0 */2 * * *  /opt/mt5-monitor/tc_signals.sh >> /var/log/mt5-tc.log 2>&1
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
[ -f "$HERE/monitor.env" ] && . "$HERE/monitor.env"   # secrets : EXNESS_*, TC_*, TELEGRAM_*, TRADING_PG_DSN, FRED_KEY

# Le daemon tourne dans tc-scraper (Playwright+chromium + profil persistant Exness),
# et ecrit le fichier-pont dans le COMMON du conteneur de DEMO (jamais le live).
SCRAPER_CONTAINER="${TC_SCRAPER_CONTAINER:-tc-scraper}"
SCRAPER_SCRIPT="${TC_SCRAPER_SCRIPT:-/data/tc_signals.py}"
TARGET_CONTAINER="${TC_TARGET_CONTAINER:-metatrader-5-umed-mt5-1}"
TARGET_COMMON_DIR="${MT5_COMMON_DIR_CONTAINER:-/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files}"
TC_OUT_DIR="${TC_OUT_DIR:-/data/out}"
docker exec \
  -e TC_PROFILE="${TC_PROFILE:-/data/tc_profile}" \
  -e TC_OUT_DIR="$TC_OUT_DIR" \
  -e TC_LANG="${TC_LANG:-fr-fr}" \
  -e TC_HEADLESS="${TC_HEADLESS:-1}" \
  -e TC_PAIRS="${TC_PAIRS:-}" \
  -e TELEGRAM_TOKEN="${TELEGRAM_TOKEN:-}" \
  -e TELEGRAM_CHAT="${TELEGRAM_CHAT:-}" \
  -e TELEGRAM_BOT_TOKEN="${TELEGRAM_BOT_TOKEN:-}" \
  -e TELEGRAM_CHAT_ID="${TELEGRAM_CHAT_ID:-}" \
  -e DEEPSEEK_KEY="${DEEPSEEK_KEY:-}" \
  -e TC_AI_SCORING="${TC_AI_SCORING:-0}" \
  -e TC_AI_MODEL="${TC_AI_MODEL:-deepseek-chat}" \
  -e TC_PROXY_SERVER="${TC_PROXY_SERVER:-}" \
  -e TC_PROXY_USERNAME="${TC_PROXY_USERNAME:-}" \
  -e TC_PROXY_PASSWORD="${TC_PROXY_PASSWORD:-}" \
  -e TC_PROXY_BYPASS="${TC_PROXY_BYPASS:-}" \
  "$SCRAPER_CONTAINER" sh -lc "mkdir -p \"$TC_OUT_DIR\" && rm -f \"$TC_OUT_DIR\"/AI_TC_*.txt \"$TC_OUT_DIR\"/AI_TC_DETAIL_*.txt && python \"$SCRAPER_SCRIPT\""
rc=$?
if [ $rc -eq 0 ]; then
  files="$(docker exec "$SCRAPER_CONTAINER" sh -lc "ls \"$TC_OUT_DIR\"/AI_TC_*.txt \"$TC_OUT_DIR\"/AI_TC_DETAIL_*.txt 2>/dev/null" 2>/dev/null || true)"
  if [ -n "$files" ]; then
    while IFS= read -r f; do
      [ -z "$f" ] && continue
      name="$(basename "$f")"
      docker exec "$SCRAPER_CONTAINER" cat "$f" | docker exec -i "$TARGET_CONTAINER" bash -lc "tmp=\"$TARGET_COMMON_DIR/$name.tmp\"; cat > \"\$tmp\" && mv \"\$tmp\" \"$TARGET_COMMON_DIR/$name\""
    done <<EOF
$files
EOF
  fi
fi
notify_tc_error() {
  command -v curl >/dev/null || return 0
  local tg_token="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}" tg_chats="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}" chat
  [ -n "$tg_token" ] && [ -n "$tg_chats" ] || return 0
  for chat in $(printf '%s' "$tg_chats" | tr ',;' '  '); do
    [ -z "$chat" ] && continue
    curl -s "https://api.telegram.org/bot${tg_token}/sendMessage" \
      --data-urlencode "chat_id=${chat}" \
      --data-urlencode "text=Trading Central: mise a jour echouee, code=$rc. Reconnecter Exness/TC si la session a expire." >/dev/null
  done
}
if [ $rc -ne 0 ]; then
  notify_tc_error
  exit $rc
fi
[ $rc -ne 0 ] && command -v curl >/dev/null && \
  TG_TOKEN="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}" TG_CHAT="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}" && \
  [ -n "$TG_TOKEN" ] && [ -n "$TG_CHAT" ] && \
  curl -s "https://api.telegram.org/bot${TG_TOKEN}/sendMessage" \
    --data-urlencode "chat_id=${TG_CHAT}" \
    --data-urlencode "text=⚠️ tc_signals.sh exit=$rc (auth Exness à rafraîchir ? relancer tc_login.py)" >/dev/null
exit $rc
