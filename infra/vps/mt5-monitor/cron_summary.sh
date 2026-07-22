#!/usr/bin/env bash
# cron_summary.sh - Resume Telegram matin/soir des cron et scripts MT5.
# Usage: cron_summary.sh [12h|24h|morning|evening]
set +e

DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env"

MODE="${1:-12h}"
case "$MODE" in
  24h|daily) HOURS=24; TITLE="Resume 24h";;
  morning)   HOURS=12; TITLE="Point du matin";;
  evening)   HOURS=12; TITLE="Point du soir";;
  *)         HOURS=12; TITLE="Resume 12h";;
esac

EVENT_LOG="${CRON_EVENT_LOG:-/var/log/mt5-cron-events.log}"
TG_TOKEN="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}"
TG_CHAT="${TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT:-}}"
NOW="$(date +%s)"
SINCE=$((NOW-HOURS*3600))

role_of() {
  case "$1" in
    monitor.sh) echo "lit les journaux MT5, detecte signaux/erreurs, remplit la base et Telegram" ;;
    digest_html_*) echo "envoie le rapport Gmail performance" ;;
    digest_shadow_*) echo "envoie le rapport Gmail shadow complet" ;;
    ai_regime.sh) echo "demande a DeepSeek le risque macro global du jour" ;;
    ai_news_window.sh) echo "verifie les annonces economiques proches" ;;
    ai_pairs.sh) echo "demande a DeepSeek le risque par paire" ;;
    macro_live.sh) echo "met a jour le contexte macro/FRED" ;;
    tc_signals.sh) echo "met a jour Trading Central depuis le VPS si la session le permet" ;;
    *) echo "script technique" ;;
  esac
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
      echo "[telegram] summary send failed chat=$chat rc=$rc: $out" >&2
    fi
  done
}

esc() {
  python3 -c 'import html,sys; print(html.escape(sys.stdin.read()), end="")' 2>/dev/null || cat
}

PGC() { docker exec "${PG_CONTAINER:-trading-pg-db-1}" psql -U trading -d trading -tA -F'|' "$@" 2>/dev/null; }

# Bilan trading clair (Correction #1, 17/07) : remplace les messages "aucun signal" par bougie.
# Agrege 24h depuis forward_trades : trades reels + raisons de non-trade traduites en francais simple.
trade_bilan() {
  local bal row entered closed wins pnl reasons nsig
  bal=$(cat "${REAL_BAL_CACHE:-/tmp/mt5_real_balance}" 2>/dev/null)
  [ -z "$bal" ] && bal=$(PGC -c "SELECT round(${REAL_START_DEPOSIT:-10000}+coalesce(sum(profit) FILTER(WHERE reason='CLOSE'),0),2) FROM forward_trades;")
  row=$(PGC -c "SELECT count(*) FILTER(WHERE reason LIKE 'ENTER%'), count(*) FILTER(WHERE reason='CLOSE'), count(*) FILTER(WHERE reason='CLOSE' AND profit>0), coalesce(round(sum(profit) FILTER(WHERE reason='CLOSE'),2),0) FROM forward_trades WHERE ingest_at >= now()-interval '24 hours';")
  IFS='|' read -r entered closed wins pnl <<< "$row"
  nsig=$(PGC -c "SELECT count(*) FROM forward_trades WHERE ingest_at>=now()-interval '24 hours' AND (reason='NO_SIGNAL' OR reason LIKE 'BLOCK_%' OR reason IN ('SPREAD_TOO_HIGH','REGIME_PAUSE','LOT_OR_MARGIN'));")
  reasons=$(PGC -c "SELECT reason,count(*) FROM forward_trades WHERE ingest_at>=now()-interval '24 hours' AND (reason='NO_SIGNAL' OR reason LIKE 'BLOCK_%' OR reason IN ('SPREAD_TOO_HIGH','REGIME_PAUSE','LOT_OR_MARGIN')) GROUP BY reason ORDER BY 2 DESC LIMIT 6;" | python3 -c '
import sys
tr={"NO_SIGNAL":"aucune configuration valable","BLOCK_MTF_CONTRA":"contre-tendance des unités de temps","BLOCK_NO_OB":"pas de zone validée (achat/vente)","BLOCK_DAILY_LOSS":"sécurité : perte du jour atteinte","BLOCK_DRAWDOWN":"sécurité : baisse maximale atteinte","BLOCK_LOSS_STREAK":"sécurité : trop de pertes de suite","BLOCK_MAX_TRADES":"sécurité : nombre max de trades atteint","BLOCK_EXPOSURE":"sécurité : exposition maximale","BLOCK_POSITION_OPEN":"déjà une position ouverte sur la paire","SPREAD_TOO_HIGH":"spread trop élevé","REGIME_PAUSE":"marché en pause","LOT_OR_MARGIN":"lot trop petit ou marge insuffisante"}
for line in sys.stdin:
    line=line.strip()
    if not line or "|" not in line: continue
    r,c=line.rsplit("|",1)
    print("   • %s : %s"%(tr.get(r,r.lower()),c))
' 2>/dev/null)
  printf '📋 <b>BILAN DU JOUR (24 h) — OMNI</b>\n💼 Compte : %s $ · résultat 24h : %s $ · %s ouverts, %s fermés (%s gagnés)\n😴 Aucune configuration tradable sur %s bougies analysées. Principales raisons :\n%s' \
    "${bal:-?}" "${pnl:-0}" "${entered:-0}" "${closed:-0}" "${wins:-0}" "${nsig:-0}" "${reasons:-   • aucune}"
}

if [ ! -s "$EVENT_LOG" ]; then
  tg "<b>${TITLE} cron MT5</b>
Aucune execution enregistree pour le moment.
Journal attendu : <code>${EVENT_LOG}</code>"
  exit 0
fi

DATA="$(awk -F'\t' -v s="$SINCE" '$1>=s {print}' "$EVENT_LOG" 2>/dev/null)"
if [ -z "$DATA" ]; then
  tg "<b>${TITLE} cron MT5</b>
Aucune execution sur les ${HOURS} dernieres heures.
Tout peut etre normal si les jobs etaient hors planning."
  exit 0
fi

TOTAL="$(printf '%s\n' "$DATA" | wc -l | tr -d ' ')"
OKN="$(printf '%s\n' "$DATA" | awk -F'\t' '$4=="OK"{n++} END{print n+0}')"
FAILN="$(printf '%s\n' "$DATA" | awk -F'\t' '$4!="OK"{n++} END{print n+0}')"

SUMMARY=""
while IFS=$'\t' read -r ts utc label status rc dur cmd tail; do
  [ -z "$label" ] && continue
  role="$(role_of "$label")"
  SUMMARY="${SUMMARY}
<b>${label}</b> - ${status}, ${dur}s
Role : ${role}"
done <<EOF
$(printf '%s\n' "$DATA" | awk -F'\t' '
{
  last[$3]=$0
}
END{
  for (k in last) print last[k]
}' | sort -t $'\t' -k3,3)
EOF

FAILS=""
if [ "$FAILN" -gt 0 ]; then
  FAILS="$(printf '%s\n' "$DATA" | awk -F'\t' '$4!="OK"{print $2" - "$3" rc="$5" - "$8}' | tail -n 8 | esc)"
else
  FAILS="Aucune erreur cron detectee."
fi

# BRANCHÉ le 21/07 : trade_bilan() (« Correction #1, 17/07 ») était définie mais JAMAIS appelée —
# le bilan trading (solde, PnL 24h, raisons de non-trade) n'apparaissait dans aucun message.
BILAN="$(trade_bilan 2>/dev/null)"

MSG="<b>${TITLE} cron MT5</b>
Fenetre : ${HOURS}h
Executions : <b>${TOTAL}</b> | OK : <b>${OKN}</b> | Erreurs : <b>${FAILN}</b>
${BILAN:+
$BILAN
}
<b>Dernier etat par script</b>${SUMMARY}

<b>Erreurs recentes</b>
<pre>${FAILS}</pre>"

tg "$MSG"
echo "cron_summary($MODE) total=$TOTAL ok=$OKN fail=$FAILN"
