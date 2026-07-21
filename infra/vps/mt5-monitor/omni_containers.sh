#!/usr/bin/env bash
# omni_containers.sh - Le cerveau, le bot et la base sont-ils vivants ET sains ?
#
# Constat du 20/07 : RIEN ne surveillait omni-strategy, omni-telegram-bot ni trading-pg-db-1.
# Un cerveau arrete = zero signal, en silence complet. Ici : controle toutes les 10 min,
# redemarrage avec garde de frequence (cooldown) pour ne jamais boucler, et notification.
# Cette garde est la SEULE a redemarrer ces conteneurs : les autres scripts se contentent
# d'alerter, pour qu'il n'y ait jamais deux mains sur le meme interrupteur.
#
# Porte aussi l'alerte disque (le / du VPS etait a 81 %) : un disque plein casse Postgres,
# les logs et les sauvegardes en meme temps.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/maintenance_lib.sh" 2>/dev/null || true
# shellcheck source=/dev/null
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
# shellcheck source=/dev/null
. "$DIR/alert_lib.sh"

CONTAINERS="${OMNI_WATCH_CONTAINERS:-omni-strategy omni-telegram-bot trading-pg-db-1}"
RESTART_COOLDOWN_S="${OMNI_RESTART_COOLDOWN_S:-1800}"   # 30 min mini entre deux redemarrages
DISK_WARN_PCT="${DISK_WARN_PCT:-85}"
DISK_CRIT_PCT="${DISK_CRIT_PCT:-92}"
PG_USER_NAME="${PG_USER:-trading}"
PG_DB_NAME="${PG_DB:-trading}"

problems=0
report=""

container_state() {   # -> "running|exited|absent"
  local name="$1" st
  st="$(docker inspect -f '{{.State.Status}}' "$name" 2>/dev/null || true)"
  [ -z "$st" ] && st="absent"
  printf '%s' "$st"
}

container_health() {  # -> "healthy|unhealthy|starting|none"
  local name="$1" h
  h="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$name" 2>/dev/null || true)"
  [ -z "$h" ] && h="none"
  printf '%s' "$h"
}

restart_container() {
  local name="$1" why="$2"
  if [ "${OMNI_CONTAINERS_DRY_RUN:-0}" = "1" ]; then
    echo "[omni_containers] (DRY_RUN) aurait redémarré $name : $why"
    return 0
  fi
  if ! cooldown_ok "restart_$name" "$RESTART_COOLDOWN_S"; then
    echo "[omni_containers] $name : $why — cooldown actif, pas de redémarrage"
    alert_once "container_${name}_loop" "🛑 <b>OMNI — ${name} retombe en panne</b>
Raison : ${why}
Un redémarrage a déjà eu lieu il y a moins de $((RESTART_COOLDOWN_S / 60)) min : je n'insiste pas (une boucle de redémarrages ferait plus de mal que de bien).
Il faut regarder les journaux du conteneur." || true
    return 0
  fi
  cooldown_stamp "restart_$name"
  echo "[omni_containers] RESTART $name ($why)"
  if docker restart "$name" >/dev/null 2>&1; then
    tg "🔁 <b>OMNI — ${name} redémarré</b>
Raison : ${why}
Le service est reparti automatiquement. Si cela se répète, il faudra ouvrir les journaux.
🕒 $(date -u '+%d/%m %H:%M') UTC"
  else
    alert_once "container_${name}_restart_failed" "❌ <b>OMNI — impossible de redémarrer ${name}</b>
Raison initiale : ${why}
La commande de redémarrage a échoué. Intervention manuelle nécessaire." || true
  fi
}

if ! command -v docker >/dev/null 2>&1; then
  echo "[omni_containers] docker introuvable"
  exit 0
fi

# MAINTENANCE (21/07) : pendant un deploiement, un conteneur qui redemarre n'est pas une panne.
if type maintenance_active >/dev/null 2>&1 && maintenance_active; then
  echo "[omni_containers] maintenance en cours -> surveillance suspendue (max 30 min)"; exit 0
fi

for c in $CONTAINERS; do
  # Conteneur qui vient de demarrer : on lui laisse le temps de se poser avant de juger.
  if type container_settling >/dev/null 2>&1 && container_settling "$c"; then
    echo "[omni_containers] $c vient de redemarrer -> on laisse revenir"; continue
  fi
  st="$(container_state "$c")"
  health="$(container_health "$c")"
  case "$st" in
    running)
      if [ "$health" = "unhealthy" ]; then
        problems=$((problems + 1))
        report="${report}${report:+ | }${c}: en marche mais MALADE"
        restart_container "$c" "le conteneur se déclare en mauvaise santé (unhealthy)"
      else
        report="${report}${report:+ | }${c}: ok(${health})"
        alert_clear "container_${c}_down" "✅ <b>OMNI</b> — ${c} est de nouveau en marche."
        alert_clear "container_${c}_loop" ""
        alert_clear "container_${c}_restart_failed" ""
      fi
      ;;
    absent)
      problems=$((problems + 1))
      report="${report}${report:+ | }${c}: ABSENT"
      alert_once "container_${c}_down" "❌ <b>OMNI — ${c} n'existe plus</b>
Le conteneur n'est pas seulement arrêté : il a disparu de la machine.
Je ne peux pas le recréer tout seul (il faut son docker compose). Intervention manuelle." || true
      ;;
    *)
      problems=$((problems + 1))
      report="${report}${report:+ | }${c}: ${st}"
      alert_once "container_${c}_down" "❌ <b>OMNI — ${c} est arrêté</b>
État docker : ${st}
Je tente un redémarrage automatique." || true
      restart_container "$c" "conteneur arrêté (${st})"
      ;;
  esac
done

# Sante reelle de la base : un conteneur "running" qui ne repond pas au SQL reste une panne.
PG_CONTAINER_NAME="${PG_CONTAINER:-trading-pg-db-1}"
if [ "$(container_state "$PG_CONTAINER_NAME")" = "running" ]; then
  if docker exec -i "$PG_CONTAINER_NAME" psql -U "$PG_USER_NAME" -d "$PG_DB_NAME" -tAc 'SELECT 1;' >/dev/null 2>&1; then
    alert_clear "pg_no_answer" "✅ <b>OMNI</b> — la base de mesure répond de nouveau."
  else
    problems=$((problems + 1))
    report="${report} | postgres: NE REPOND PAS"
    alert_once "pg_no_answer" "🗄️ <b>OMNI — la base de mesure ne répond plus</b>
Le conteneur ${PG_CONTAINER_NAME} tourne, mais une requête simple échoue.
Tant que ça dure : plus de mesure shadow, plus de rapport chiffré." || true
    restart_container "$PG_CONTAINER_NAME" "la base ne répond plus aux requêtes"
  fi
fi

# Disque : un / plein casse Postgres, les logs et les sauvegardes d'un coup.
used_pct="$(df -P / 2>/dev/null | awk 'NR==2{gsub("%","",$5); print $5}')"
case "${used_pct:-}" in ''|*[!0-9]*) used_pct="" ;; esac
if [ -n "$used_pct" ]; then
  free_h="$(df -Ph / 2>/dev/null | awk 'NR==2{print $4}')"
  report="${report} | disque: ${used_pct}% (${free_h:-?} libres)"
  if [ "$used_pct" -ge "$DISK_CRIT_PCT" ]; then
    problems=$((problems + 1))
    alert_once "disk_crit" "🔥 <b>OMNI — disque presque plein</b>
Le disque / est utilisé à <b>${used_pct} %</b> (${free_h:-?} libres).
À ce niveau, Postgres peut refuser d'écrire et les sauvegardes échouent. Il faut faire de la place maintenant." || true
  elif [ "$used_pct" -ge "$DISK_WARN_PCT" ]; then
    problems=$((problems + 1))
    alert_once "disk_warn" "💾 <b>OMNI — disque qui se remplit</b>
Le disque / est utilisé à <b>${used_pct} %</b> (${free_h:-?} libres).
Rien n'est cassé, mais il faut prévoir du ménage (journaux, images docker, sauvegardes)." || true
  else
    alert_clear "disk_warn" "✅ <b>OMNI</b> — le disque est redescendu sous ${DISK_WARN_PCT} %."
    alert_clear "disk_crit" ""
  fi
fi

if [ "$problems" -eq 0 ]; then
  echo "[omni_containers] OK ${report}"
else
  echo "[omni_containers] ${problems} problème(s) : ${report}"
fi
exit 0
