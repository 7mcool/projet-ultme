#!/usr/bin/env bash
# sizing_hold_release.sh - Leve un GEL TEMPORAIRE de reglage au changement de journee.
#
# POURQUOI (31/07) : le sizing a ete rendu EGAL sur les trois horizons (charte : « risque 0.5-1 %,
# EGAL pour tous les setups ») alors que la journee etait deja a -1.67 % avec un plafond a -2 %. Or ce
# plafond BLOQUE les nouveaux ordres une fois atteint, il n'empeche pas le trade en cours de le
# depasser : une seule perte a 1 % aurait fait finir la journee vers -2.7 % au lieu de -2 %. On a donc
# GELE l'ancien sizing pour la fin de la journee, et la correction reprend sur une journee neuve.
#
# COMMENT : le gel est un fichier /app/.env DANS le conteneur (pydantic le lit au demarrage). C'est le
# seul levier propre ici, parce qu'il ne faut SURTOUT PAS recreer le conteneur : les correctifs du
# 30-31/07 (feeds.hold_feed, _explain_feed_drops, _plans_morts, config) y sont deployes a chaud et une
# recreation les perdrait. `docker restart` les conserve, `docker compose up` non.
#
# IDEMPOTENT : sans gel en place, le script sort en silence. Il tourne donc chaque nuit comme FILET :
# tout gel temporaire oublie est leve au changement de journee, jamais plus tard.
# Convention du depot : aucune sortie inutile, sortie 0 tant que le script lui-meme fonctionne.
set +e

DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env"
# shellcheck source=/dev/null
[ -f "$DIR/alert_lib.sh" ] && . "$DIR/alert_lib.sh"

C="${OMNI_STRATEGY_CONTAINER:-omni-strategy}"
MARQUEUR="${SIZING_HOLD_MARKER:-GEL TEMPORAIRE}"

command -v docker >/dev/null 2>&1 || exit 0
[ "$(docker inspect -f '{{.State.Running}}' "$C" 2>/dev/null)" = "true" ] || exit 0

# Y a-t-il un gel a lever ? (on ne touche QUE les fichiers portant notre marqueur)
if ! docker exec "$C" sh -c "grep -q '$MARQUEUR' /app/.env 2>/dev/null"; then
  exit 0                                   # rien a lever : silence total
fi

AVANT="$(docker exec "$C" python -c 'from orderflow.config import settings as s; print(s.horizon_risk_mult)' 2>/dev/null)"
docker exec "$C" sh -c "rm -f /app/.env" 2>/dev/null
docker restart "$C" >/dev/null 2>&1
sleep 75
APRES="$(docker exec "$C" python -c 'from orderflow.config import settings as s; print(s.horizon_risk_mult)' 2>/dev/null)"
SANTE="$(docker inspect -f '{{.State.Health.Status}}' "$C" 2>/dev/null)"

echo "[sizing_hold_release] gel leve : $AVANT -> $APRES (sante: ${SANTE:-?})"

# Le controle qui compte : le reglage a-t-il VRAIMENT change, et le cerveau est-il vivant ?
if [ -z "$APRES" ] || [ "$AVANT" = "$APRES" ]; then
  if command -v alert_once >/dev/null 2>&1; then
    alert_once "sizing_hold_release_echec" "⚠️ <b>OMNI — levee du gel de sizing INCERTAINE</b>
Avant : <code>${AVANT:-?}</code>
Apres : <code>${APRES:-injoignable}</code>
Sante du conteneur : ${SANTE:-?}
Le reglage n'a pas change comme prevu. A verifier a la main."
  fi
  exit 0
fi

if command -v tg >/dev/null 2>&1; then
  tg "✅ <b>OMNI — sizing revenu a la normale</b>
Le gel temporaire de la journee est leve : <code>${AVANT}</code> → <code>${APRES}</code>.
Le risque est de nouveau EGAL sur les trois horizons, comme le veut la charte.
Rappel honnete : ça n'améliore pas l'espérance — ça aligne seulement l'argent sur la mesure."
fi
exit 0
