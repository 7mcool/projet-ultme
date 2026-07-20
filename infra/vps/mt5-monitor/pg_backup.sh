#!/usr/bin/env bash
# pg_backup.sh - Sauvegarde quotidienne de la base de mesure (constat : AUCUNE sauvegarde).
#
# Toute la mesure honnete du systeme vit dans Postgres (omni_setups, omni_trades, omni_poi,
# shadow_outcomes...). Sans sauvegarde, un incident disque efface des mois de mesure et il
# devient impossible de dire ce qui marche. Ici : pg_dump compresse, retention 14 jours,
# et VERIFICATION que le dump n'est pas vide (une sauvegarde jamais verifiee n'est pas une
# sauvegarde). Alerte Telegram seulement en cas de probleme.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=/dev/null
[ -f "$DIR/monitor.env" ] && . "$DIR/monitor.env" || true
# shellcheck source=/dev/null
. "$DIR/alert_lib.sh"

PG_CONTAINER_NAME="${PG_CONTAINER:-trading-pg-db-1}"
PG_USER_NAME="${PG_USER:-trading}"
PG_DB_NAME="${PG_DB:-trading}"
BACKUP_DIR="${PG_BACKUP_DIR:-/var/backups/trading-pg}"
RETENTION_DAYS="${PG_BACKUP_RETENTION_DAYS:-14}"
MIN_BYTES="${PG_BACKUP_MIN_BYTES:-20000}"

stamp="$(date -u '+%Y%m%d_%H%M')"
out="$BACKUP_DIR/trading_${stamp}.sql.gz"
tmp="$out.part"

fail() {
  local why="$1"
  rm -f "$tmp" 2>/dev/null || true
  echo "[pg_backup] ECHEC : $why"
  alert_once "pg_backup_failed" "🗄️ <b>OMNI — sauvegarde de la base ratée</b>
Raison : ${why}
Tant que ça dure, un incident disque effacerait toute la mesure (setups, trades, résultats).
Dossier visé : <code>${BACKUP_DIR}</code>" || true
  exit 1
}

mkdir -p "$BACKUP_DIR" 2>/dev/null || fail "impossible de créer $BACKUP_DIR"
chmod 700 "$BACKUP_DIR" 2>/dev/null || true

pg_status="$(docker inspect -f '{{.State.Status}}' "$PG_CONTAINER_NAME" 2>/dev/null || true)"
[ "$pg_status" = "running" ] || fail "le conteneur $PG_CONTAINER_NAME n'est pas en marche (${pg_status:-absent})"

# pg_dump en flux -> gzip. --no-owner : le dump se restaure sur n'importe quelle instance.
if ! docker exec -i "$PG_CONTAINER_NAME" pg_dump -U "$PG_USER_NAME" -d "$PG_DB_NAME" --no-owner 2>/dev/null \
     | gzip -9 > "$tmp"; then
  fail "pg_dump a renvoyé une erreur"
fi

size="$(stat -c %s "$tmp" 2>/dev/null || echo 0)"
[ "$size" -ge "$MIN_BYTES" ] || fail "dump trop petit (${size} octets < ${MIN_BYTES}) — donc vide ou tronqué"
gzip -t "$tmp" 2>/dev/null || fail "archive gzip illisible"
# Le debut du dump est lu dans une variable : un `| head -c` ferait mourir zcat en SIGPIPE,
# et avec `pipefail` la verification echouerait alors que la sauvegarde est bonne.
head_txt="$(zcat "$tmp" 2>/dev/null | head -c 4000 || true)"
case "$head_txt" in
  *"PostgreSQL database dump"*) ;;
  *) fail "le contenu ne ressemble pas à un dump PostgreSQL" ;;
esac
rows="$(zcat "$tmp" 2>/dev/null | grep -c '^COPY ' || true)"

mv "$tmp" "$out"
chmod 600 "$out" 2>/dev/null || true

# Retention : on ne garde que RETENTION_DAYS jours (le disque est deja a plus de 80 %).
deleted="$(find "$BACKUP_DIR" -maxdepth 1 -name 'trading_*.sql.gz' -mtime "+$RETENTION_DAYS" -print -delete 2>/dev/null | wc -l | tr -d ' ')"
kept="$(find "$BACKUP_DIR" -maxdepth 1 -name 'trading_*.sql.gz' 2>/dev/null | wc -l | tr -d ' ')"

alert_clear "pg_backup_failed" "✅ <b>OMNI</b> — la sauvegarde de la base repart normalement."
echo "[pg_backup] OK $(basename "$out") ${size} octets, ${rows} tables copiées, ${kept} sauvegarde(s) conservée(s), ${deleted} supprimée(s)"
exit 0
