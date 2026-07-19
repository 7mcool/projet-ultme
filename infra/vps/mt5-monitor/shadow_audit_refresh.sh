#!/usr/bin/env bash
# Rafraichit les resultats shadow et le rapport d'audit lisible.
# Concu pour cron : sortie concise, Telegram seulement si cron_notify detecte une erreur.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="${SHADOW_AUDIT_DIR:-$DIR/shadow_eval}"
LATEST="$OUT_DIR/OMNI_SHADOW_AUDIT_latest.md"
STAMPED="$OUT_DIR/OMNI_SHADOW_AUDIT_$(date -u '+%Y%m%d_%H%M').md"

mkdir -p "$OUT_DIR"

# Fermeture hebdo du marche (ven 21:00 -> dim 22:00 UTC) : le terminal MT5 peut etre en
# maintenance/deconnecte (ex. Exness sam 4-9, dim 6-9 UTC — vu -6 Authorization dim 05:07).
# Un echec de resolution pendant cette fenetre n'est PAS une panne : marche ferme, rien de
# nouveau a resoudre (les PENDING_* sont rattrapes au run suivant). On saute en silence au
# lieu d'alerter Telegram pour rien ; HORS fermeture, l'echec reste bloquant et alerte.
in_weekend_close() {
  local dow hour
  dow=$(date -u +%u)
  hour=$((10#$(date -u +%H)))
  [ "$dow" -eq 6 ] ||
  { [ "$dow" -eq 5 ] && [ "$hour" -ge 21 ]; } ||
  { [ "$dow" -eq 7 ] && [ "$hour" -lt 22 ]; }
}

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
if ! "$DIR/shadow_resolve.sh"; then
  if in_weekend_close; then
    echo "[shadow_audit_refresh] INFO resolution legacy sautee (fermeture hebdo marche, terminal deconnecte ; rattrapee au prochain run)"
  else
    exit 1
  fi
fi

# Résolution v2 du moteur ZONE (table omni_setups) — ferme la boucle de mesure honnête de la refonte.
# Un échec est bloquant HORS maintenance : publier un rapport sans résoudre v2 donnerait une confiance trompeuse.
echo "[shadow_audit_refresh] resolve OMNI v2 setups (omni_setups)..."
if ! "$DIR/omni_setups_resolve.sh"; then
  if in_weekend_close; then
    echo "[shadow_audit_refresh] INFO resolution v2 sautee (fermeture hebdo marche ; statuts PENDING_* conserves, rattrapes ensuite)"
  else
    exit 1
  fi
fi

echo "[shadow_audit_refresh] build report..."
"$DIR/shadow_audit_report.sh" "$LATEST" >/dev/null
cp "$LATEST" "$STAMPED"

echo "[shadow_audit_refresh] latest=$LATEST"
echo "[shadow_audit_refresh] archive=$STAMPED"
