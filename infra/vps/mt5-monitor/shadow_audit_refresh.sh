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

# Flux LEGACY (v1) : plus aucun OBS_SIGNAL n'est produit depuis que l'EA tourne en mode zone
# (UseZoneFeed=true) — ce seed/resolve tourne donc a vide. On le GARDE (les donnees historiques
# shadow_outcomes servent de reference et le repli v1 existe toujours) mais il devient NON BLOQUANT :
# le 20/07 on a constate qu'un echec du flux MORT empechait la resolution de la mesure VIVANTE (v2).
if [ -x "$DIR/shadow_outcomes_seed.sh" ]; then
  echo "[shadow_audit_refresh] seed new shadow signals (legacy, non bloquant)..."
  "$DIR/shadow_outcomes_seed.sh" || echo "[shadow_audit_refresh] WARN seed legacy echoue (flux v1 tari) — on continue"
fi

echo "[shadow_audit_refresh] resolve shadow outcomes (legacy, non bloquant)..."
if ! "$DIR/shadow_resolve.sh"; then
  echo "[shadow_audit_refresh] WARN resolution legacy echouee — sans effet sur la mesure v2, on continue"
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
