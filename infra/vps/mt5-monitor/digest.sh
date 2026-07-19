#!/bin/bash
# digest.sh - Envoie un digest email (SMTP) des KPI forward-test depuis trading-pg. Cron quotidien.
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env"   # PG_CONTAINER SMTP_HOST SMTP_PORT SMTP_USER SMTP_PASS SMTP_TO
DATE=$(date -u '+%Y-%m-%d %H:%M UTC')
KPI=$(docker exec -i "$PG_CONTAINER" psql -U trading -d trading -c "SELECT ea,symbol,signals,closed,win_pct,net,pf FROM v_forward_kpi;" 2>/dev/null)
[ -z "$KPI" ] && KPI="(aucun flux enregistre pour le moment)"
TOT=$(docker exec -i "$PG_CONTAINER" psql -U trading -d trading -tAc "SELECT coalesce(count(*) FILTER (WHERE reason='CLOSE'),0) || ' trades fermes, net ' || coalesce(round(sum(profit) FILTER (WHERE reason='CLOSE'),2),0) FROM forward_trades;" 2>/dev/null)

BODY="Digest forward-test demo (MT5) - $DATE

KPI par flux :
$KPI

Cumul : $TOT
Benchmark backtest cible : EURUSD PF~1.30 | USDJPY PF~1.24 | AGT EUR PF 2.6 / GBP 2.0.
(Rapport automatique, lecture seule, demo only.)"

printf "From: MT5 Monitor <%s>\nTo: %s\nSubject: [MT5] Digest forward-test - %s\n\n%s\n" "$SMTP_USER" "$SMTP_TO" "$DATE" "$BODY" > /tmp/digest_mail.txt
curl -s --url "smtps://$SMTP_HOST:$SMTP_PORT" --ssl-reqd --mail-from "$SMTP_USER" --mail-rcpt "$SMTP_TO" --user "$SMTP_USER:$SMTP_PASS" -T /tmp/digest_mail.txt
echo "digest exit=$?"
rm -f /tmp/digest_mail.txt
