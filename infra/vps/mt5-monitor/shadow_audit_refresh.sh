#!/usr/bin/env bash
# Rafraichit les resultats shadow et le rapport d'audit lisible.
# Concu pour cron : sortie concise, Telegram seulement si cron_notify detecte une erreur.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${SHADOW_AUDIT_DIR:-$DIR/shadow_eval}"
LATEST="$OUT_DIR/OMNI_SHADOW_AUDIT_latest.md"
STAMPED="$OUT_DIR/OMNI_SHADOW_AUDIT_$(date -u '+%Y%m%d_%H%M').md"

mkdir -p "$OUT_DIR"

if [ -x "$DIR/tc_archive_common.sh" ]; then
  echo "[shadow_audit_refresh] archive TC bridge snapshots..."
  "$DIR/tc_archive_common.sh" || echo "[shadow_audit_refresh] WARN tc archive failed"
fi

# Correctif 2026-07-06 : seed des NOUVEAUX signaux OBS_SIGNAL avant resolution.
# Sans cette etape, seuls les 310 signaux de la semaine 1 etaient mesures.
if [ -x "$DIR/shadow_outcomes_seed.sh" ]; then
  echo "[shadow_audit_refresh] seed new shadow signals..."
  "$DIR/shadow_outcomes_seed.sh"
fi

echo "[shadow_audit_refresh] resolve shadow outcomes..."
"$DIR/shadow_resolve.sh"

# Résolution v2 du moteur ZONE (table omni_setups) — ferme la boucle de mesure honnête de la refonte.
# Un échec est bloquant : publier un rapport sans résoudre v2 donnerait une confiance trompeuse.
echo "[shadow_audit_refresh] resolve OMNI v2 setups (omni_setups)..."
"$DIR/omni_setups_resolve.sh"

echo "[shadow_audit_refresh] build report..."
"$DIR/shadow_audit_report.sh" "$LATEST" >/dev/null
cp "$LATEST" "$STAMPED"

echo "[shadow_audit_refresh] latest=$LATEST"
echo "[shadow_audit_refresh] archive=$STAMPED"
