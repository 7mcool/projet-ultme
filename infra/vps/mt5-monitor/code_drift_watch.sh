#!/usr/bin/env bash
# code_drift_watch.sh - Crie si le cerveau PERD les correctifs deployes a chaud.
#
# POURQUOI (31/07) : les correctifs des 30-31/07 sont deployes par `docker cp` dans le conteneur, pas
# encore cuits dans l'image (une reconstruction demande de reinstaller toutes les dependances, et le
# VPS n'avait ni la RAM ni la charge pour la supporter sans risque). Consequence :
#   `docker restart`      -> les correctifs SURVIVENT (verifie)
#   `docker compose up`   -> ils DISPARAISSENT en silence, et le systeme repart avec les anciens bugs
# Sans ce controle, cette regression serait INVISIBLE : le conteneur serait « healthy », les ordres
# continueraient de se poser, et on remettrait des semaines a comprendre que les ordres annules pour
# rien sont revenus. Un retour en arriere silencieux est pire qu'une panne franche.
#
# Ce script ne repare RIEN (il ne redeploie pas tout seul : ce serait masquer le probleme). Il DIT.
# La vraie solution reste de reconstruire l'image au calme -- ce controle devient alors une garde
# permanente contre toute regression future.
#
# Convention du depot : aucune sortie inutile, sortie 0 tant que le script lui-meme fonctionne.
set +e

DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env"
# shellcheck source=/dev/null
[ -f "$DIR/alert_lib.sh" ] && . "$DIR/alert_lib.sh"

C="${OMNI_STRATEGY_CONTAINER:-omni-strategy}"

command -v docker >/dev/null 2>&1 || exit 0
[ "$(docker inspect -f '{{.State.Running}}' "$C" 2>/dev/null)" = "true" ] || exit 0

# Chaque marqueur = un correctif mesure, avec la panne qu'il empeche.
# DEUX PIEGES payes comptant en ecrivant ce script, ne pas les reintroduire :
#  1. `docker exec` SANS -i n'envoie pas le heredoc : python ne recoit rien, ne sort rien, et le
#     controle repondait « tous les correctifs presents » alors qu'une regression etait bien la.
#     Un faux feu vert est pire que pas de controle du tout.
#  2. D'ou la SENTINELLE ci-dessous : le script python imprime toujours quelque chose. Une sortie
#     vide ne veut donc plus dire « rien a signaler », elle veut dire « le controle n'a pas tourne »
#     -- et ca, ca merite une alerte, pas un silence.
RAPPORT="$(docker exec -i "$C" python - <<'PY' 2>/dev/null
manquants = []
try:
    from orderflow.strategy import feeds, runner
    from orderflow.config import settings as s
    # 30/07 : un flux non recalcule se perimait en 15 min -> l'EA annulait les ordres (138 cas).
    if not hasattr(feeds, "hold_feed"):
        manquants.append("feeds.hold_feed (ordres annules pour rien)")
    # 30/07 : cinq causes de retrait produisaient le meme evenement, sans rien pour les distinguer.
    if not hasattr(runner, "_explain_feed_drops"):
        manquants.append("runner._explain_feed_drops (retraits inexplicables)")
    # 31/07 : un plan dont le stop etait franchi se rearmait et retradait hors mesure (749 setups).
    if not hasattr(runner, "_plans_morts"):
        manquants.append("runner._plans_morts (plans morts qui se rearment)")
    # PAS de controle sur les VALEURS de reglage (scenario B, seuils...) : ce sont des DECISIONS,
    # elles changent legitimement, et les figer ici transformerait chaque decision de l'utilisateur en
    # fausse alerte horaire. Ce controle ne surveille que la presence du CODE -- un correctif qui
    # disparait est toujours une regression, jamais une decision.
except Exception as e:                       # le cerveau ne s'importe meme pas : c'est pire
    manquants.append(f"import du cerveau impossible: {type(e).__name__}")
# SENTINELLE : on imprime TOUJOURS. "OK" = controle fait, rien a signaler. Vide = controle NON
# execute (stdin non transmis, conteneur muet...) -> ce n est pas une bonne nouvelle, c est un trou.
print("|".join(manquants) if manquants else "OK")
PY
)"

if [ -z "$RAPPORT" ]; then
  if command -v alert_once >/dev/null 2>&1; then
    alert_once "code_drift_muet" "⚠️ <b>OMNI — le controle des correctifs n a rien pu verifier</b>
Le cerveau n a rien renvoye. Ce n est PAS un feu vert : c est un controle qui n a pas tourne.
A verifier a la main (conteneur muet, ou script casse)."
  fi
  echo "[code_drift_watch] CONTROLE MUET - rien verifie (ce n est pas un feu vert)"
  exit 0
fi

if [ "$RAPPORT" = "OK" ]; then
  if command -v alert_clear >/dev/null 2>&1; then
    alert_clear "code_drift" "✅ <b>OMNI</b> — les correctifs deployes sont de nouveau tous presents."
  fi
  echo "[code_drift_watch] tous les correctifs presents"
  exit 0
fi

if command -v alert_once >/dev/null 2>&1; then
  alert_once "code_drift" "🚨 <b>OMNI — LE CERVEAU A PERDU DES CORRECTIFS</b>
Manquant(s) : <code>${RAPPORT}</code>

Cause la plus probable : le conteneur a ete RECREE (docker compose up) au lieu d'etre redemarre. Les
correctifs des 30-31/07 sont deployes a chaud et ne survivent pas a une recreation.

Consequence si on ne fait rien : les ordres recommencent a s'annuler sans raison, et les plans dont le
stop est franchi se rearment et retradent hors mesure.

A faire : redeployer depuis /opt/orderflow (les sources y sont a jour), ou reconstruire l'image."
fi
echo "[code_drift_watch] REGRESSION : ${RAPPORT}"
exit 0
