#!/usr/bin/env bash
# Resolve OMNI shadow signals against broker OHLC from the MT5 container.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env

PG_CONTAINER="${PG_CONTAINER:-trading-pg-db-1}"
MT5_CONTAINER="${MT5_CONTAINER:-metatrader-5-umed-mt5-1}"
WORK="${SHADOW_RESOLVE_WORKDIR:-/opt/mt5-monitor/shadow_eval}"
PYWIN_LINK="${SHADOW_PYWIN_LINK:-/tmp/pywin.exe}"
PYWIN_TARGET="${SHADOW_PYWIN_TARGET:-/config/.wine/drive_c/Program Files (x86)/Python39-32/python.exe}"
mkdir -p "$WORK"

signals="$WORK/shadow_signals.csv"
results="$WORK/shadow_results.csv"

docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1 >/dev/null <<'SQL'
SET client_min_messages TO warning;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS observed_bars integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS resolver_tf text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS last_close numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS close_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS price_source text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS resolved_at timestamptz;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS hit_1h text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS r_1h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mfe_1h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mae_1h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS close_1h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS bars_1h integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS hit_3h text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS r_3h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mfe_3h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mae_3h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS close_3h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS bars_3h integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS hit_6h text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS r_6h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mfe_6h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mae_6h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS close_6h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS bars_6h integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS hit_12h text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS r_12h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mfe_12h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mae_12h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS close_12h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS bars_12h integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS hit_24h text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS r_24h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mfe_24h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS mae_24h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS close_24h numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS bars_24h integer;
-- Plans B/C (contrat A/B/C) : normalement crees par la migration livree en
-- parallele ; repetes ici en IF NOT EXISTS pour garder le script autoportant.
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_entry numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_sl numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_tp numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_status text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_fill_dt timestamptz;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_bars_to_fill integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_result_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_mfe_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_mae_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_entry numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_sl numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_tp numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_status text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_fill_dt timestamptz;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_bars_to_fill integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_result_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_mfe_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_mae_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_entry numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_sl numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_tp numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_status text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_fill_dt timestamptz;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_bars_to_fill integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_result_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_mfe_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_mae_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS plan_exp integer;
ALTER TABLE shadow_outcomes DROP CONSTRAINT IF EXISTS shadow_outcomes_status_check;
ALTER TABLE shadow_outcomes ADD CONSTRAINT shadow_outcomes_status_check CHECK (
  status IN ('PENDING_OHLC','PENDING_MORE_BARS','NO_PRICE_DATA','PLAN_INCOMPLETE','TP_HIT','SL_HIT','BOTH_HIT_SAME_BAR','EXPIRED','CANCELLED','ERROR')
);
SQL

docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1 -c "\copy (
SELECT
  signal_id, symbol, tf, signal_dt, dir, entry, sl, tp, risk_pct,
  coalesce(horizon_bars,24) AS horizon_bars,
  b_entry, b_sl, b_tp, b_status,
  c_entry, c_sl, c_tp, c_status,
  d_entry, d_sl, d_tp, d_status,
  coalesce(plan_exp,6) AS plan_exp
FROM shadow_outcomes
WHERE status IN ('PENDING_OHLC','PENDING_MORE_BARS','NO_PRICE_DATA','PLAN_INCOMPLETE','ERROR','TP_HIT','SL_HIT','BOTH_HIT_SAME_BAR','EXPIRED')
   OR b_status IN ('PENDING_FILL','PENDING_MORE_BARS')
   OR c_status IN ('PENDING_FILL','PENDING_MORE_BARS')
   OR d_status IN ('PENDING_FILL','PENDING_MORE_BARS')
ORDER BY signal_id
) TO STDOUT WITH CSV HEADER" > "$signals"

docker cp "$DIR/shadow_resolve_mt5.py" "$MT5_CONTAINER:/tmp/shadow_resolve_mt5.py"
docker cp "$signals" "$MT5_CONTAINER:/tmp/shadow_signals.csv"
docker exec "$MT5_CONTAINER" ln -sf "$PYWIN_TARGET" "$PYWIN_LINK"
docker exec -u abc "$MT5_CONTAINER" wine "$PYWIN_LINK" /tmp/shadow_resolve_mt5.py /tmp/shadow_signals.csv /tmp/shadow_results.csv
docker cp "$MT5_CONTAINER:/tmp/shadow_results.csv" "$results"

{
  cat <<'SQL'
CREATE TEMP TABLE shadow_resolve_import (
  signal_id bigint,
  status text,
  status_reason text,
  hit text,
  hit_dt text,
  bars_to_hit integer,
  result_r numeric,
  mfe_r numeric,
  mae_r numeric,
  observed_bars integer,
  resolver_tf text,
  last_close numeric,
  close_r numeric,
  hit_1h text,
  r_1h numeric,
  mfe_1h numeric,
  mae_1h numeric,
  close_1h numeric,
  bars_1h integer,
  hit_3h text,
  r_3h numeric,
  mfe_3h numeric,
  mae_3h numeric,
  close_3h numeric,
  bars_3h integer,
  hit_6h text,
  r_6h numeric,
  mfe_6h numeric,
  mae_6h numeric,
  close_6h numeric,
  bars_6h integer,
  hit_12h text,
  r_12h numeric,
  mfe_12h numeric,
  mae_12h numeric,
  close_12h numeric,
  bars_12h integer,
  hit_24h text,
  r_24h numeric,
  mfe_24h numeric,
  mae_24h numeric,
  close_24h numeric,
  bars_24h integer,
  b_status text,
  b_fill_dt timestamptz,
  b_bars_to_fill integer,
  b_result_r numeric,
  b_mfe_r numeric,
  b_mae_r numeric,
  c_status text,
  c_fill_dt timestamptz,
  c_bars_to_fill integer,
  c_result_r numeric,
  c_mfe_r numeric,
  c_mae_r numeric,
  d_status text,
  d_fill_dt timestamptz,
  d_bars_to_fill integer,
  d_result_r numeric,
  d_mfe_r numeric,
  d_mae_r numeric
);
COPY shadow_resolve_import FROM STDIN WITH CSV HEADER;
SQL
  tr -d '\r' < "$results"
  printf '\\.\n'
  cat <<'SQL'
UPDATE shadow_outcomes s
SET
  status = i.status,
  status_reason = i.status_reason,
  hit = nullif(i.hit,''),
  hit_dt = nullif(i.hit_dt,''),
  bars_to_hit = i.bars_to_hit,
  result_r = i.result_r,
  mfe_r = i.mfe_r,
  mae_r = i.mae_r,
  observed_bars = i.observed_bars,
  resolver_tf = nullif(i.resolver_tf,''),
  last_close = i.last_close,
  close_r = i.close_r,
  hit_1h = nullif(i.hit_1h,''),
  r_1h = i.r_1h,
  mfe_1h = i.mfe_1h,
  mae_1h = i.mae_1h,
  close_1h = i.close_1h,
  bars_1h = i.bars_1h,
  hit_3h = nullif(i.hit_3h,''),
  r_3h = i.r_3h,
  mfe_3h = i.mfe_3h,
  mae_3h = i.mae_3h,
  close_3h = i.close_3h,
  bars_3h = i.bars_3h,
  hit_6h = nullif(i.hit_6h,''),
  r_6h = i.r_6h,
  mfe_6h = i.mfe_6h,
  mae_6h = i.mae_6h,
  close_6h = i.close_6h,
  bars_6h = i.bars_6h,
  hit_12h = nullif(i.hit_12h,''),
  r_12h = i.r_12h,
  mfe_12h = i.mfe_12h,
  mae_12h = i.mae_12h,
  close_12h = i.close_12h,
  bars_12h = i.bars_12h,
  hit_24h = nullif(i.hit_24h,''),
  r_24h = i.r_24h,
  mfe_24h = i.mfe_24h,
  mae_24h = i.mae_24h,
  close_24h = i.close_24h,
  bars_24h = i.bars_24h,
  -- Plans B/C : le python emet b_status='' quand il n'a PAS (re)simule le plan
  -- (pas de plan, export ancien, ou statut final deja en base). Dans ce cas le
  -- groupe b_* est conserve tel quel ; sinon il est reecrit en bloc (y compris
  -- b_result_r -> NULL pour un CANCELLED). Les colonnes A ci-dessus gardent le
  -- comportement historique (toujours recalculees par le python).
  b_status = CASE WHEN nullif(i.b_status,'') IS NOT NULL THEN i.b_status ELSE s.b_status END,
  b_fill_dt = CASE WHEN nullif(i.b_status,'') IS NOT NULL THEN i.b_fill_dt ELSE s.b_fill_dt END,
  b_bars_to_fill = CASE WHEN nullif(i.b_status,'') IS NOT NULL THEN i.b_bars_to_fill ELSE s.b_bars_to_fill END,
  b_result_r = CASE WHEN nullif(i.b_status,'') IS NOT NULL THEN i.b_result_r ELSE s.b_result_r END,
  b_mfe_r = CASE WHEN nullif(i.b_status,'') IS NOT NULL THEN i.b_mfe_r ELSE s.b_mfe_r END,
  b_mae_r = CASE WHEN nullif(i.b_status,'') IS NOT NULL THEN i.b_mae_r ELSE s.b_mae_r END,
  c_status = CASE WHEN nullif(i.c_status,'') IS NOT NULL THEN i.c_status ELSE s.c_status END,
  c_fill_dt = CASE WHEN nullif(i.c_status,'') IS NOT NULL THEN i.c_fill_dt ELSE s.c_fill_dt END,
  c_bars_to_fill = CASE WHEN nullif(i.c_status,'') IS NOT NULL THEN i.c_bars_to_fill ELSE s.c_bars_to_fill END,
  c_result_r = CASE WHEN nullif(i.c_status,'') IS NOT NULL THEN i.c_result_r ELSE s.c_result_r END,
  c_mfe_r = CASE WHEN nullif(i.c_status,'') IS NOT NULL THEN i.c_mfe_r ELSE s.c_mfe_r END,
  c_mae_r = CASE WHEN nullif(i.c_status,'') IS NOT NULL THEN i.c_mae_r ELSE s.c_mae_r END,
  d_status = CASE WHEN nullif(i.d_status,'') IS NOT NULL THEN i.d_status ELSE s.d_status END,
  d_fill_dt = CASE WHEN nullif(i.d_status,'') IS NOT NULL THEN i.d_fill_dt ELSE s.d_fill_dt END,
  d_bars_to_fill = CASE WHEN nullif(i.d_status,'') IS NOT NULL THEN i.d_bars_to_fill ELSE s.d_bars_to_fill END,
  d_result_r = CASE WHEN nullif(i.d_status,'') IS NOT NULL THEN i.d_result_r ELSE s.d_result_r END,
  d_mfe_r = CASE WHEN nullif(i.d_status,'') IS NOT NULL THEN i.d_mfe_r ELSE s.d_mfe_r END,
  d_mae_r = CASE WHEN nullif(i.d_status,'') IS NOT NULL THEN i.d_mae_r ELSE s.d_mae_r END,
  price_source = 'MT5_Exness_OHLC',
  resolved_at = now(),
  updated_at = now()
FROM shadow_resolve_import i
WHERE s.signal_id = i.signal_id;

SELECT status, count(*) FROM shadow_outcomes GROUP BY status ORDER BY count(*) DESC, status;
SELECT plan, status, count(*) FROM (
  SELECT 'B' AS plan, b_status AS status FROM shadow_outcomes WHERE b_status IS NOT NULL
  UNION ALL
  SELECT 'C' AS plan, c_status AS status FROM shadow_outcomes WHERE c_status IS NOT NULL
  UNION ALL
  SELECT 'D' AS plan, d_status AS status FROM shadow_outcomes WHERE d_status IS NOT NULL
) p GROUP BY plan, status ORDER BY plan, count(*) DESC, status;
SQL
} | docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1

echo "[shadow_resolve] signals=$signals results=$results"
