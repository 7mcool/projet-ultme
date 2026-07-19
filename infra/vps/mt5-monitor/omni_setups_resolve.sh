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

docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1 -c "\copy (
SELECT
  id AS row_id,
  setup_id,
  symbol,
  CASE WHEN dir='long' THEN 'BUY' WHEN dir='short' THEN 'SELL' ELSE upper(dir) END AS dir,
  entry,
  sl,
  tp,
  to_char(coalesce(signal_dt,created_at) AT TIME ZONE 'UTC','YYYY.MM.DD HH24:MI') AS signal_dt,
  greatest(1,ceil(coalesce(nullif(shadow->>'validity_h','')::numeric,96)/4.0))::int AS horizon_bars,
  greatest(1,ceil(coalesce(nullif(shadow->>'validity_h','')::numeric,96)/4.0))::int AS plan_exp,
  coalesce(nullif(shadow->>'order_kind',''),'limit') AS order_kind,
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

{
  cat <<'SQL'
CREATE TEMP TABLE omni_setup_resolve_import (
  row_id bigint,
  status text,
  result_r double precision,
  fill_dt timestamptz,
  mfe_r double precision,
  mae_r double precision,
  bars_to_fill integer
);
COPY omni_setup_resolve_import FROM STDIN WITH CSV HEADER;
SQL
  cat "$results"
  cat <<'SQL'
\.
UPDATE omni_setups s
SET status=i.status,
    result_r=i.result_r,
    fill_dt=i.fill_dt,
    mfe_r=i.mfe_r,
    mae_r=i.mae_r,
    resolved_at=CASE
      WHEN i.status IN ('TP_HIT','SL_HIT','EXPIRED','CANCELLED','AMBIGUOUS_FILL_BAR',
                        'PLAN_INCOMPLETE','ERROR') THEN now()
      ELSE NULL
    END,
    updated_at=now()
FROM omni_setup_resolve_import i
WHERE s.id=i.row_id;
SQL
} | docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1 >/dev/null

echo "[omni_setups_resolve] pending_input=$rows imported=$(( $(wc -l < "$results") - 1 ))"
