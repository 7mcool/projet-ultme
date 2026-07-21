#!/usr/bin/env bash
# Alerte si le journal shadow OMNI ne progresse plus alors que le marche est ouvert.
# Concu pour cron via cron_notify.sh : exit 1 => alerte Telegram immediate.
# Ajout 2026-07-06 apres l'incident "charts fermes -> shadow mort silencieusement".
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
[ -f "$DIR/market_guard.sh" ] && . "$DIR/market_guard.sh" || true
# POULS v2 (fix 2026-07-19) : la vie de MT5 se mesure sur ACCT.txt, ecrit toutes les ~15 s par
# l'EA zone — PAS sur le CSV legacy (v1 archivee : son journal se tait legitimement, et l'ancrer
# ici faisait redemarrer le terminal en boucle toutes les 20-30 min = valse des ordres v2).
COMMON="/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
PULSE="$COMMON/${LIVENESS_PULSE_NAME:-ACCT.txt}"
CSV="$COMMON/${SHADOW_CSV_NAME:-EA_OMNI_VPS_FREQ_H1.csv}"
MAX_AGE_S="${SHADOW_LIVENESS_MAX_AGE_S:-600}"
if type market_guard_should_run_global >/dev/null 2>&1; then
  if ! market_guard_should_run_global; then echo "[shadow_liveness] marche ferme -> skip"; exit 0; fi
fi
# MAINTENANCE / REDEMARRAGE (21/07) : un deploiement volontaire ne doit pas ressembler a une panne.
. "$DIR/maintenance_lib.sh" 2>/dev/null || true
if type maintenance_active >/dev/null 2>&1 && maintenance_active; then
  echo "[shadow_liveness] maintenance en cours -> skip"; exit 0
fi
if type container_settling >/dev/null 2>&1 && container_settling metatrader-5-umed-mt5-1; then
  echo "[shadow_liveness] conteneur en redemarrage -> on laisse revenir"; exit 0
fi
if ! docker ps --format '{{.Names}}' | grep -q '^metatrader-5-umed-mt5-1$'; then
  echo "[shadow_liveness] CRIT conteneur umed absent ou arrete"; exit 1
fi
if [ ! -f "$PULSE" ]; then echo "[shadow_liveness] CRIT pouls v2 introuvable: $PULSE"; exit 1; fi
age=$(( $(date +%s) - $(stat -c %Y "$PULSE") ))
if [ "$age" -gt "$MAX_AGE_S" ]; then
  echo "[shadow_liveness] CRIT pouls v2 (ACCT.txt) fige depuis ${age}s (> ${MAX_AGE_S}s) alors que le marche est ouvert. EA detache, charts fermes ou terminal mort ?"
  exit 1
fi
# CSV legacy : simple INFO desormais (v1 = observation pure, silence normal — aucune alerte dure).
if [ -f "$CSV" ]; then
  csv_age=$(( $(date +%s) - $(stat -c %Y "$CSV") ))
  echo "[shadow_liveness] INFO journal legacy age=${csv_age}s (observation v1)"
fi
echo "[shadow_liveness] OK pouls v2 age=${age}s"
