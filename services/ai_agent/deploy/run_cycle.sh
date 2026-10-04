#!/usr/bin/env bash
# Lance un cycle d'OMNI-AGENT (appelé par cron via /opt/mt5-monitor/cron_notify.sh).
# Un seul cycle à la fois : si le précédent tourne encore, on sort proprement (code 0).
set -euo pipefail
KIND="${1:-trade}"
set -a
# shellcheck disable=SC1091
. /opt/mt5-monitor/monitor.env 2>/dev/null || true      # bot Telegram partagé
# shellcheck disable=SC1091
. /opt/ai-agent/agent.env
set +a
cd /opt/ai-agent/repo/services/ai_agent
exec flock -n -E 0 /var/lock/omni-ai-agent.lock python3 -m ai_agent cycle "$KIND"
