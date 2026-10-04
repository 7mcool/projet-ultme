#!/usr/bin/env bash
# Lance un cycle d'OMNI-AGENT (appelé par cron via /opt/mt5-monitor/cron_notify.sh). Un seul cycle à la fois.
# trade : si le cycle précédent tourne encore, on le signale et on sort (0). reflect : on attend jusqu'à 1 h.
set -euo pipefail
KIND="${1:-trade}"
set -a
# shellcheck disable=SC1091
. /opt/mt5-monitor/monitor.env 2>/dev/null || true      # bot Telegram partagé
# shellcheck disable=SC1091
. /opt/ai-agent/agent.env
set +a
cd /opt/ai-agent/repo/services/ai_agent
LOCK=/var/lock/omni-ai-agent.lock
if [ "$KIND" = "reflect" ]; then
  exec flock -w 3600 "$LOCK" python3 -m ai_agent cycle reflect
fi
rc=0
flock -n -E 75 "$LOCK" python3 -m ai_agent cycle "$KIND" || rc=$?
if [ "$rc" -eq 75 ]; then
  echo "$(date -u '+%F %T') cycle précédent encore en cours : ce cycle est sauté"
  exit 0
fi
exit "$rc"
