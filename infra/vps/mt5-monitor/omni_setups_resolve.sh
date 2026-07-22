#!/usr/bin/env bash
# Resolve the zone-engine shadow setups against broker M1 OHLC.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env

PG_CONTAINER="${PG_CONTAINER:-trading-pg-db-1}"
MT5_CONTAINER="${MT5_CONTAINER:-metatrader-5-umed-mt5-1}"
WORK="${OMNI_SETUP_RESOLVE_WORKDIR:-/opt/mt5-monitor/omni_setup_eval}"
PYWIN_LINK="${SHADOW_PYWIN_LINK:-/tmp/pywin.exe}"
PYWIN_TARGET="${SHADOW_PYWIN_TARGET:-/config/.wine/drive_c/Program Files (x86)/Python39-32/python.exe}"
mkdir -p "$WORK"

signals="$WORK/omni_setups.csv"
results="$WORK/omni_setup_results.csv"

docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1 >/dev/null <<'SQL'
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS lifecycle_reason text;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS lifecycle_closed_at timestamptz;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS variant_results jsonb;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS mark_r double precision;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS observed_bars integer;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS resolver_tf text;
SQL

docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1 -c "\copy (
SELECT
  id AS row_id,
  setup_id,
  symbol,
  CASE WHEN dir='long' THEN 'BUY' WHEN dir='short' THEN 'SELL' ELSE upper(dir) END AS dir,
  entry,
  sl,
  tp,
  to_char(coalesce(signal_dt,created_at) AT TIME ZONE 'UTC','YYYY.MM.DD HH24:MI:SS') AS signal_dt,
  greatest(1,ceil(coalesce(nullif(shadow->>'validity_h','')::numeric,96)/4.0))::int AS horizon_bars,
  greatest(1,ceil(coalesce(nullif(shadow->>'validity_h','')::numeric,96)/4.0))::int AS plan_exp,
  greatest(1,ceil(coalesce(nullif(shadow->>'validity_h','')::numeric,96)*60.0))::int AS horizon_minutes,
  greatest(1,ceil(coalesce(nullif(shadow->>'validity_h','')::numeric,96)*60.0))::int AS plan_exp_minutes,
  coalesce(nullif(shadow->>'order_kind',''),'limit') AS order_kind,
  extract(epoch FROM lifecycle_closed_at)::bigint AS lifecycle_closed_ts,
  coalesce(lifecycle_reason,'') AS lifecycle_reason,
  shadow::text AS shadow_json,
  status
FROM omni_setups
WHERE status IN ('PENDING_FILL','PENDING_MORE_BARS')
  AND entry IS NOT NULL AND sl IS NOT NULL AND tp IS NOT NULL
ORDER BY id
) TO STDOUT WITH CSV HEADER" > "$signals"

rows="$(( $(wc -l < "$signals") - 1 ))"
if (( rows <= 0 )); then
  echo "[omni_setups_resolve] pending=0"
  exit 0
fi

docker cp "$DIR/shadow_resolve_mt5.py" "$MT5_CONTAINER:/tmp/shadow_resolve_mt5.py" >/dev/null
docker cp "$DIR/omni_setups_resolve.py" "$MT5_CONTAINER:/tmp/omni_setups_resolve.py" >/dev/null
docker cp "$signals" "$MT5_CONTAINER:/tmp/omni_setups.csv" >/dev/null
docker exec "$MT5_CONTAINER" ln -sf "$PYWIN_TARGET" "$PYWIN_LINK"
docker exec -u abc "$MT5_CONTAINER" wine "$PYWIN_LINK" \
  /tmp/omni_setups_resolve.py /tmp/omni_setups.csv /tmp/omni_setup_results.csv
docker cp "$MT5_CONTAINER:/tmp/omni_setup_results.csv" "$results" >/dev/null

pg_results="/tmp/omni_setup_results_$$.csv"
docker cp "$results" "$PG_CONTAINER:$pg_results" >/dev/null
cleanup_pg_file() {
  docker exec "$PG_CONTAINER" rm -f "$pg_results" >/dev/null 2>&1 || true
}
trap cleanup_pg_file EXIT

docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1 >/dev/null <<SQL
BEGIN;
CREATE TEMP TABLE omni_setup_resolve_import (
  row_id bigint,
  status text,
  result_r double precision,
  fill_dt timestamptz,
  mfe_r double precision,
  mae_r double precision,
  mark_r double precision,
  bars_to_fill integer,
  observed_bars integer,
  resolver_tf text,
  variant_results jsonb
);
\copy omni_setup_resolve_import FROM '$pg_results' WITH (FORMAT csv, HEADER true)
UPDATE omni_setups s
SET status=i.status,
    result_r=i.result_r,
    fill_dt=i.fill_dt,
    mfe_r=i.mfe_r,
    mae_r=i.mae_r,
    mark_r=i.mark_r,
    observed_bars=i.observed_bars,
    resolver_tf=i.resolver_tf,
    -- FUSION, pas écrasement (corrigé 21/07) : l'import reconstruit ses plans depuis la colonne
    -- shadow UNIQUEMENT — écraser variant_results entier effaçait la variante humaine
    -- 'human_modified' (storage.add_setup_variant) au premier cycle du résolveur. On garde les
    -- clés de plans existantes que l'import ne connaît pas ; l'import garde la priorité sur les
    -- siennes. (La résolution du plan humain lui-même reste à outiller côté export.)
    variant_results=jsonb_set(
      coalesce(i.variant_results, s.variant_results, '{}'::jsonb),
      '{plans}',
      coalesce(s.variant_results->'plans','{}'::jsonb)
        || coalesce(i.variant_results->'plans','{}'::jsonb)
    ),
    resolved_at=CASE
      WHEN i.status IN ('TP_HIT','SL_HIT','EXPIRED','CANCELLED','AMBIGUOUS_FILL_BAR',
                        'PLAN_INCOMPLETE','ERROR') THEN now()
      ELSE NULL
    END,
    updated_at=now()
FROM omni_setup_resolve_import i
WHERE s.id=i.row_id;
COMMIT;
SQL

cleanup_pg_file
trap - EXIT

echo "[omni_setups_resolve] pending_input=$rows imported=$(( $(wc -l < "$results") - 1 ))"
