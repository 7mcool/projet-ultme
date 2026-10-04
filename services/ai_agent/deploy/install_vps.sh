#!/usr/bin/env bash
# Installe OMNI-AGENT sur le VPS (root). Idempotent. Le cron n'est activé que si `check` passe.
# Prérequis : le code est dans /opt/ai-agent/repo (voir services/ai_agent/README.md).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BASE=/opt/ai-agent
REPO="$BASE/repo"

python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
  || { echo "Python >= 3.10 requis" >&2; exit 1; }

# Tant que `check` n'a pas réussi pour CETTE version, aucun cycle ne doit tourner.
if [ -f /etc/cron.d/omni-ai-agent ]; then
  rm -f /etc/cron.d/omni-ai-agent
  echo "Cron OMNI-AGENT désactivé le temps de la vérification."
fi
mkdir -p "$BASE/data"
install -m 755 "$HERE/run_cycle.sh" "$BASE/run_cycle.sh"
[ -f "$BASE/agent.env" ] || install -m 600 "$HERE/agent.env.example" "$BASE/agent.env"
set -a; . "$BASE/agent.env"; set +a
MODEL="${AI_AGENT_MODEL:-qwen3:8b}"

# Garde-fou RAM : le modèle ne doit pas affamer le MT5 qui trade.
need_gb="${OLLAMA_MIN_FREE_GB:-9}"
avail_gb=$(awk '/MemAvailable/ {printf "%d", $2/1048576}' /proc/meminfo)
echo "RAM disponible : ${avail_gb} Go (il en faut ~${need_gb} pour ${MODEL})"
if ! docker ps --format '{{.Names}}' | grep -qx omni-ollama; then
  if [ "$avail_gb" -lt "$need_gb" ] && [ "${FORCE:-0}" != "1" ]; then
    echo "RAM insuffisante : choisis un modèle plus petit (AI_AGENT_MODEL=qwen3:4b, OLLAMA_MIN_FREE_GB=5)" \
         "dans $BASE/agent.env, ou relance avec FORCE=1." >&2
    exit 1
  fi
fi

docker compose -f "$HERE/ollama-compose.yml" -p omni-ollama up -d
for _ in $(seq 60); do curl -sf http://127.0.0.1:11434/api/tags >/dev/null && break; sleep 1; done
docker exec omni-ollama ollama pull "$MODEL"

cd "$REPO/services/ai_agent"
if python3 -m ai_agent check; then
  install -m 644 "$HERE/omni-ai-agent.cron" /etc/cron.d/omni-ai-agent
  echo "✅ OMNI-AGENT activé : premier cycle à la prochaine minute :10 (UTC). Logs : /var/log/omni-ai-agent.log"
else
  echo "❌ check en échec : cron NON activé. Corrige puis relance ce script." >&2
  exit 1
fi
