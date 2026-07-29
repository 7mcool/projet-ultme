#!/usr/bin/env bash
# cron_notify.sh - Wrapper journalise pour les jobs cron MT5.
# Usage: cron_notify.sh LABEL /path/script.sh [args...]
# Journalise chaque execution. Telegram seulement sur erreur, sauf CRON_NOTIFY_ALWAYS=1.
set +e

DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env"

LABEL="${1:-cron}"
shift || true
if [ "$#" -eq 0 ]; then
  echo "usage: $0 LABEL command [args...]" >&2
  exit 2
fi

# ANTI-EMPILEMENT (23/07) — un seul exemplaire de CE job à la fois. Sans ce verrou, un cron qui dépasse
# son intervalle (VPS chargé) laissait le suivant démarrer PAR-DESSUS → empilement : constaté 6+
# monitor.sh à ~400 Mo qui ont saturé la RAM et fait CASCADER les CRON FAIL. flock NON bloquant : si une
# instance tourne déjà, on saute proprement (exit 0, AUCUNE fausse alerte). Sans flock (rare), on continue.
LOCK_FILE="/tmp/cron_notify.$(printf '%s' "$LABEL" | tr -c 'A-Za-z0-9_.-' '_').lock"
if command -v flock >/dev/null 2>&1; then
  exec 9>"$LOCK_FILE" || true
  flock -n 9 2>/dev/null || { echo "[cron_notify] ${LABEL} deja en cours -> execution sautee ($(date -u '+%FT%TZ'))" >&2; exit 0; }
fi

TG_TOKEN="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}"
TG_CHAT="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}"
HOST="$(hostname 2>/dev/null || echo vps)"
START_TS="$(date +%s)"
START_UTC="$(date -u '+%Y-%m-%d %H:%M:%S UTC')"
TMP="$(mktemp /tmp/cron_notify.XXXXXX)"
EVENT_LOG="${CRON_EVENT_LOG:-/var/log/mt5-cron-events.log}"

mask() {
  sed -E \
    -e 's/(token|api[_-]?key|password|passwd|pass|secret|authorization|bearer)[=: ]+[^ ]+/\1=***MASKED***/Ig' \
    -e 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/***EMAIL***/g' \
    -e 's/[0-9]{6,}:[A-Za-z0-9_-]{20,}/***TELEGRAM_TOKEN***/g' \
    -e 's/eyJ[A-Za-z0-9._-]+/***JWT***/g'
}

html_escape() {
  python3 -c 'import html,sys; print(html.escape(sys.stdin.read()), end="")' 2>/dev/null || cat
}

tg() {
  local msg="$1" chat out rc
  [ -z "$TG_TOKEN" ] || [ -z "$TG_CHAT" ] && return 0
  for chat in $(printf '%s' "$TG_CHAT" | tr ',;' '  '); do
    [ -z "$chat" ] && continue
    out=$(curl -sS --max-time 15 --retry 1 "https://api.telegram.org/bot${TG_TOKEN}/sendMessage" \
      -d chat_id="$chat" \
      -d parse_mode=HTML \
      --data-urlencode "text=$msg" 2>&1)
    rc=$?
    if [ $rc -ne 0 ] || printf '%s' "$out" | grep -q '"ok":false'; then
      echo "[telegram] cron send failed chat=$chat rc=$rc: $out" >&2
    fi
  done
  return 0
}

CMD="$(printf '%s' "$*" | html_escape)"
if [ "${CRON_NOTIFY_START:-0}" = "1" ]; then
  tg "<b>CRON START</b>
Job : <b>${LABEL}</b>
Hote : ${HOST}
Commande : <code>${CMD}</code>
Heure : ${START_UTC}"
fi

"$@" >"$TMP" 2>&1
RC=$?
END_TS="$(date +%s)"
DUR=$((END_TS-START_TS))
END_UTC="$(date -u '+%Y-%m-%d %H:%M:%S UTC')"
STATUS="OK"
[ "$RC" -ne 0 ] && STATUS="FAIL"

TAIL="$(tail -n "${CRON_NOTIFY_TAIL_LINES:-12}" "$TMP" 2>/dev/null | mask | head -c 2500 | html_escape)"
[ -z "$TAIL" ] && TAIL="(aucune sortie)"

TAIL_LOG="$(tail -n "${CRON_NOTIFY_TAIL_LINES:-12}" "$TMP" 2>/dev/null | mask | tr '\t\r\n' '   ' | sed 's/  */ /g' | head -c 600)"
[ -z "$TAIL_LOG" ] && TAIL_LOG="(aucune sortie)"
mkdir -p "$(dirname "$EVENT_LOG")" 2>/dev/null
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$END_TS" "$END_UTC" "$LABEL" "$STATUS" "$RC" "$DUR" "$CMD" "$TAIL_LOG" >> "$EVENT_LOG" 2>/dev/null

if [ "$RC" -ne 0 ] || [ "${CRON_NOTIFY_ALWAYS:-0}" = "1" ]; then
  tg "<b>CRON ${STATUS}</b>
Job : <b>${LABEL}</b>
Code retour : <b>${RC}</b>
Duree : ${DUR}s
Fin : ${END_UTC}
Dernieres lignes :
<pre>${TAIL}</pre>"
fi

mask < "$TMP"
rm -f "$TMP"
exit "$RC"
