#!/usr/bin/env bash
# mt5_update_watch.sh - Surveille les mises a jour MT5 : dit si une build est ANNONCEE mais pas encore
# DEMARREE, et signale chaque changement de build (une mise a jour redemarre le terminal = evenement
# de trading). Ne redemarre JAMAIS rien lui-meme.
#
# POURQUOI (30/07) : MT5 se met a jour SEUL, sans rien demander. Constate : le 25/07 a 16h55 LiveUpdate
# annonce la build 6061, a 19h35:50 il remplace terminal64.exe, a 19h35:54 il relance le terminal
# ("MetaTrader 5 x64 build 6061 started"). Le CONTENEUR, lui, n'a jamais redemarre (RestartCount=0) :
# la date du conteneur ne dit donc RIEN de la version qui tourne - je m'y suis fait piegier une fois.
# Pendant la coupure (~1-2 min) il n'y a plus de bougies ni d'ACCT.txt. Avant le correctif du 30/07
# (feeds.hold_feed), le flux POI se perimait au bout de 15 min (ZoneFeedMaxAgeMinutes) et l'EA annulait
# TOUS les ordres en attente. Le maintien de flux couvre desormais cette fenetre.
#
# METHODE - les deux builds telles que MT5 les DECLARE dans ses propres journaux :
#   build QUI TOURNE : derniere ligne "... build N started"
#   build ANNONCEE   : derniere ligne LiveUpdate "new version build N is available"
#   annoncee > qui tourne  =>  mise a jour en attente d'un redemarrage.
#
# DEUX PIEGES payes comptant, ne pas les reintroduire :
#  1. Les journaux MT5 sont en UTF-16LE : un `grep` direct ne trouve RIEN (faux negatif silencieux).
#     -> toujours passer par `iconv -f UTF-16LE`.
#  2. Le chemin contient des espaces ("Program Files", "MetaTrader 5") : une boucle `for f in $(ls ...)`
#     decoupe les noms et renvoie du vide. -> `while IFS= read -r f`.
# Ne PAS comparer la date de terminal64.exe a /proc/<pid> : /proc/<pid> ne donne pas fiablement la date
# de demarrage (verifie : il renvoyait la date du jour). Bonne reponse par hasard = piege a retardement.
#
# Convention du depot : aucune sortie inutile, sortie 0 tant que le script fonctionne. Dans le doute
# (build indeterminable), on se TAIT plutot que de crier une fausse alerte.
set +e

DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env"
# shellcheck source=/dev/null
[ -f "$DIR/alert_lib.sh" ] && . "$DIR/alert_lib.sh"

MT5_LOGS_DIR="${MT5_LOGS_DIR_HOST:-/var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data/.wine/drive_c/Program Files/MetaTrader 5/logs}"
STATE_BUILD="${ALERT_STATE_ROOT:-/var/lib/mt5-monitor}/alerts/mt5_build.seen"
LOGS_SCAN="${MT5_UPDATE_LOGS_SCAN:-20}"      # nb de journaux quotidiens balayes (du plus ancien au plus recent)

[ -d "$MT5_LOGS_DIR" ] || exit 0
command -v iconv >/dev/null 2>&1 || exit 0

running=""; announced=""
while IFS= read -r f; do
  txt="$(iconv -f UTF-16LE -t UTF-8 "$f" 2>/dev/null)"
  [ -z "$txt" ] && continue
  r="$(printf '%s' "$txt" | grep -oiE 'build [0-9]+ started' | grep -oE '[0-9]+' | tail -1)"
  a="$(printf '%s' "$txt" | grep -i 'LiveUpdate' | grep -oiE 'new version build [0-9]+' | grep -oE '[0-9]+' | tail -1)"
  [ -n "$r" ] && running="$r"
  [ -n "$a" ] && announced="$a"
done < <(ls -t "$MT5_LOGS_DIR"/*.log 2>/dev/null | head -"$LOGS_SCAN" | tac)

[ -z "$running" ] && exit 0                  # build en cours inconnue : on se tait

# 1) CHANGEMENT DE BUILD : le terminal a redemarre sur une autre version -> le dire une fois.
mkdir -p "$(dirname "$STATE_BUILD")" 2>/dev/null
seen=""
[ -f "$STATE_BUILD" ] && seen="$(tr -dc '0-9' < "$STATE_BUILD")"
if [ -n "$seen" ] && [ "$seen" != "$running" ]; then
  if command -v tg >/dev/null 2>&1; then
    tg "🔄 <b>MT5 s'est mis a jour</b> : build <b>${seen} → ${running}</b>.
Le terminal a redemarre pour l'appliquer (~1-2 min sans bougies ni ACCT.txt). Les ordres en attente
sont proteges par le maintien de flux (correctif du 30/07).
A verifier au calme : l'EA est bien reattache et journalise, et une recompilation avec la nouvelle
build est souhaitable."
  fi
  echo "[mt5_update_watch] build changee : $seen -> $running"
fi
printf '%s\n' "$running" > "$STATE_BUILD" 2>/dev/null

# 2) ANNONCEE MAIS PAS DEMARREE : s'appliquera au prochain redemarrage, choisi par MT5.
if [ -n "$announced" ] && [ "$announced" -gt "$running" ] 2>/dev/null; then
  if command -v alert_once >/dev/null 2>&1; then
    alert_once "mt5_update_pending" "🔄 <b>MT5 — mise a jour EN ATTENTE</b>
Annoncee : build <b>${announced}</b> · en cours : build <b>${running}</b>.
Elle s'appliquera au prochain redemarrage du terminal, a un moment que MT5 choisit seul.

Impact : ~1-2 min sans bougies ni ACCT.txt. Les ordres en attente sont proteges (maintien de flux,
30/07), mais mieux vaut <b>choisir</b> ce redemarrage marche ferme que le subir en pleine session.

Aucun redemarrage n'a ete declenche automatiquement."
  fi
  # Toujours une ligne de bilan sur la sortie : c'est ce que cron_notify.sh journalise, et c'est ce
  # qu'on relit pour savoir ce que le script a VU (une alerte silencieuse est intestable).
  echo "[mt5_update_watch] mise a jour EN ATTENTE : build $running en cours, $announced annoncee"
  exit 0
fi

if command -v alert_clear >/dev/null 2>&1; then
  alert_clear "mt5_update_pending" "✅ <b>MT5</b> — plus de mise a jour en attente (build ${running})."
fi
echo "[mt5_update_watch] a jour : build $running en cours${announced:+, derniere annoncee $announced}"
exit 0
