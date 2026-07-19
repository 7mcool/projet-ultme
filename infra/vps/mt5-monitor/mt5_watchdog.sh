#!/usr/bin/env bash
# mt5_watchdog.sh - Detecte un crash / deadlock / arret du terminal MT5 et le RELANCE + alerte Telegram.
# Ajout Phase 1 (2026-07-17) apres l'incident du 16/07 19:24 (deadlock, ~4h37 offline, signal EURUSD manque
# car le terminal etait crashe). Complementaire de shadow_liveness.sh (qui alerte mais ne relance pas).
# Cron */5. Conservateur : cooldown + garde marche + marqueurs precis, pour ne JAMAIS boucler.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
[ -f "$DIR/market_guard.sh" ] && . "$DIR/market_guard.sh" 2>/dev/null || true

C="${MT5_CONTAINER:-metatrader-5-umed-mt5-1}"
# POULS v2 (fix 2026-07-19) : fraicheur mesuree sur ACCT.txt (ecrit ~15 s par l'EA zone), plus
# jamais sur le CSV legacy — v1 archivee, son silence est NORMAL et faisait boucler les restarts.
CSV="/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/${WATCHDOG_PULSE_NAME:-ACCT.txt}"
LOGDIR="/config/.wine/drive_c/Program Files/MetaTrader 5/logs"
MAX_AGE_S="${WATCHDOG_MAX_AGE_S:-1800}"           # pouls v2 fige > 30 min alors que marche ouvert => deadlock probable
CRASH_RECENT_S="${WATCHDOG_CRASH_RECENT_S:-900}"  # marqueur crash/deadlock dans les 15 dernieres min
COOLDOWN_S="${WATCHDOG_COOLDOWN_S:-1800}"         # 30 min mini entre deux restarts
STATE="${WATCHDOG_STATE:-/tmp/mt5_watchdog.last}"

tg() {
  local token="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}" chats="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}" chat
  { [ -z "$token" ] || [ -z "$chats" ]; } && return 0
  for chat in $(printf '%s' "$chats" | tr ',;' '  '); do
    [ -z "$chat" ] && continue
    curl -sS --max-time 15 --retry 1 "https://api.telegram.org/bot$token/sendMessage" \
      -d chat_id="$chat" -d parse_mode=HTML --data-urlencode "text=$1" >/dev/null 2>&1
  done
}

restart_now() {
  local reason="$1" now last
  if [ "${WATCHDOG_DRY_RUN:-0}" = "1" ]; then
    echo "[watchdog] (DRY_RUN) aurait redémarré : $reason"
    return
  fi
  now=$(date +%s); last=$(cat "$STATE" 2>/dev/null || echo 0)
  if [ $((now-last)) -lt "$COOLDOWN_S" ]; then
    echo "[watchdog] $reason mais cooldown actif ($((now-last))s) -> pas de restart"
    return
  fi
  printf '%s' "$now" > "$STATE" 2>/dev/null
  echo "[watchdog] RESTART ($reason)"
  docker restart "$C" >/dev/null 2>&1
  tg "🔁 <b>OMNI — redémarrage automatique</b>
Le terminal MT5 a été relancé par le watchdog.
Raison : $reason
Tes positions restent protégées côté broker (SL/TP).
🕒 $(date -u '+%d/%m %H:%M') UTC"
}

# 1) Conteneur arrete ?
if ! docker ps --format '{{.Names}}' | grep -q "^${C}$"; then
  restart_now "conteneur MT5 arrêté"
  exit 0
fi

now=$(date +%s)
today=$(date -u +%Y%m%d)

# 2) Marqueur de crash / deadlock recent dans le log terminal du jour (heure terminal = UTC)
last_crash_hms=$(docker exec "$C" bash -c "iconv -f UTF-16LE -t UTF-8 \"$LOGDIR/$today.log\" 2>/dev/null | grep -aE 'crashlog generated|possible deadlock' | tail -1" 2>/dev/null | grep -aoE '[0-9]{2}:[0-9]{2}:[0-9]{2}' | tail -1)
if [ -n "$last_crash_hms" ]; then
  crash_epoch=$(date -u -d "$(date -u +%Y-%m-%d) $last_crash_hms" +%s 2>/dev/null)
  if [ -n "$crash_epoch" ] && [ $((now-crash_epoch)) -ge 0 ] && [ $((now-crash_epoch)) -le "$CRASH_RECENT_S" ]; then
    restart_now "crash/deadlock détecté dans le log ($last_crash_hms UTC)"
    exit 0
  fi
fi

# 3) Journal fige alors que le marche est ouvert (deadlock silencieux)
if type market_guard_should_run_global >/dev/null 2>&1 && ! market_guard_should_run_global; then
  echo "[watchdog] marche ferme -> ok (pas de controle de fraicheur)"
  exit 0
fi
if [ -f "$CSV" ]; then
  age=$(( now - $(stat -c %Y "$CSV") ))
  if [ "$age" -gt "$MAX_AGE_S" ]; then
    restart_now "journal figé depuis ${age}s (deadlock probable, marché ouvert)"
    exit 0
  fi
  echo "[watchdog] OK age=${age}s"
else
  echo "[watchdog] CSV introuvable: $CSV"
fi
