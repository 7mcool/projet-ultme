#!/usr/bin/env bash
# Fenetre de MAINTENANCE partagee par les surveillants (21/07).
#
# POURQUOI : le 21/07 a 08h20, l'alerte « conteneur umed absent ou arrete » est partie alors que
# c'etait un DEPLOIEMENT en cours (redemarrage volontaire du terminal). Une maintenance ne doit pas
# ressembler a une panne : sinon les vraies alertes se noient dans le bruit, et l'utilisateur finit
# par ne plus les lire — c'est exactement ce qu'il faut eviter.
#
# DEUX garde-fous, jamais un silence permanent :
#   1) drapeau explicite MAINTENANCE.flag (pose par un deploiement, retire a la fin), avec une
#      DUREE MAXIMALE : au-dela, il est ignore meme s'il traine ;
#   2) tolerance automatique au REDEMARRAGE : un conteneur qui vient de demarrer (ou qui est en
#      train de demarrer) n'est pas une panne — on laisse le temps de revenir.
#
# Utilisation :
#   . "$(dirname "$0")/maintenance_lib.sh"
#   maintenance_active && { echo "[x] maintenance en cours -> skip"; exit 0; }
#   container_settling NAME && { echo "[x] conteneur en redemarrage -> skip"; exit 0; }

MAINT_FLAG="${MAINT_FLAG:-/var/lib/mt5-monitor/MAINTENANCE.flag}"
MAINT_MAX_S="${MAINT_MAX_S:-1800}"          # 30 min : au-dela, le drapeau ne protege plus
SETTLE_S="${SETTLE_S:-240}"                 # 4 min de grace apres un demarrage de conteneur

maintenance_active() {
  [ -f "$MAINT_FLAG" ] || return 1
  local age
  age=$(( $(date +%s) - $(stat -c %Y "$MAINT_FLAG" 2>/dev/null || echo 0) ))
  if [ "$age" -gt "$MAINT_MAX_S" ]; then
    # Drapeau oublie : on le retire nous-memes et on REPREND la surveillance (securite).
    rm -f "$MAINT_FLAG" 2>/dev/null || true
    return 1
  fi
  return 0
}

maintenance_begin() {                       # maintenance_begin "raison"
  mkdir -p "$(dirname "$MAINT_FLAG")" 2>/dev/null || true
  printf '%s|%s\n' "$(date -u +%FT%TZ)" "${1:-deploiement}" > "$MAINT_FLAG" 2>/dev/null || true
}

maintenance_end() { rm -f "$MAINT_FLAG" 2>/dev/null || true; }

# Le conteneur vient-il de (re)demarrer, ou est-il en train de le faire ? -> ce n'est pas une panne.
container_settling() {                      # container_settling NOM
  local name="$1" state started age
  state="$(docker inspect -f '{{.State.Status}}' "$name" 2>/dev/null || echo absent)"
  case "$state" in
    restarting|created|paused) return 0 ;;
    running) ;;
    *) return 1 ;;                          # absent/exited : ce n'est PAS un simple redemarrage
  esac
  started="$(docker inspect -f '{{.State.StartedAt}}' "$name" 2>/dev/null || echo '')"
  [ -n "$started" ] || return 1
  age=$(( $(date +%s) - $(date -d "$started" +%s 2>/dev/null || echo 0) ))
  [ "$age" -ge 0 ] && [ "$age" -lt "$SETTLE_S" ]
}
