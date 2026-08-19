#!/usr/bin/env bash
# Prints a compact OMNI shadow audit from PostgreSQL views.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env

PG_CONTAINER="${PG_CONTAINER:-trading-pg-db-1}"
OUT="${1:-}"

PG() {
  docker exec -i "$PG_CONTAINER" psql -U trading -d trading -X -q -P pager=off "$@"
}

section() {
  printf '\n## %s\n\n' "$1"
}

run_table() {
  local sql="$1"
  PG -c "$sql"
}

{
  printf '# OMNI Shadow Audit\n\n'
  printf 'Generated UTC: %s\n\n' "$(date -u '+%Y-%m-%d %H:%M:%S')"

  section "Global KPI"
  run_table "SELECT * FROM v_shadow_kpi;"

  section "OMNI Zone - Plans comparés"
  run_table "SELECT variant_name, origin, observed, final_count, winners,
    round(avg_r::numeric,4) AS avg_r,
    round(sum_r::numeric,4) AS sum_r,
    round(profit_factor::numeric,3) AS profit_factor,
    round(open_mark_r::numeric,4) AS open_mark_r
    FROM v_omni_variant_kpi
    ORDER BY variant_name, origin;"

  section "OMNI Zone - Trades reels par session de remplissage"
  run_table "SELECT * FROM v_omni_live_kpi_by_session ORDER BY sum_r DESC;"

  section "OMNI Zone - Sessions par contexte"
  run_table "SELECT * FROM v_omni_live_kpi_by_session_context
    ORDER BY trades DESC, sum_r DESC LIMIT 80;"

  section "OMNI Zone - Avis IA Shadow"
  run_table "SELECT
    coalesce(ai_shadow->>'verdict','NON_ANALYSE') AS verdict,
    coalesce(ai_shadow->>'data_quality','INCONNUE') AS data_quality,
    count(*) AS setups,
    round(avg(nullif(ai_shadow->>'score_10','')::numeric),2) AS note_moyenne,
    round(avg(nullif(ai_shadow->>'proposed_risk_multiplier','')::numeric),3) AS poids_moyen
    FROM omni_setups
    GROUP BY 1,2 ORDER BY setups DESC;"

  section "OMNI Zone - Utilite mesuree des avis IA"
  run_table "SELECT
    coalesce(ai_shadow->>'verdict','INCONNU') AS verdict,
    coalesce(ai_shadow->>'recommended_action','INCONNUE') AS action_proposee,
    count(*) AS resolus,
    count(*) FILTER (WHERE result_r>0) AS gagnants,
    round((100.0*count(*) FILTER (WHERE result_r>0)/nullif(count(*),0))::numeric,1) AS reussite_pct,
    round(avg(result_r)::numeric,3) AS r_moyen,
    round(sum(result_r)::numeric,3) AS r_total,
    round((sum(result_r) FILTER (WHERE result_r>0)
      / nullif(abs(sum(result_r) FILTER (WHERE result_r<0)),0))::numeric,3) AS profit_factor
    FROM omni_setups
    WHERE ai_shadow IS NOT NULL AND result_r IS NOT NULL
    GROUP BY 1,2 ORDER BY resolus DESC;"

  section "Status"
  run_table "SELECT status, count(*) FROM shadow_outcomes GROUP BY status ORDER BY count(*) DESC, status;"

  section "Horizons"
  run_table "SELECT * FROM v_shadow_kpi_by_horizon ORDER BY CASE horizon WHEN '1h' THEN 1 WHEN '3h' THEN 2 WHEN '6h' THEN 3 WHEN '12h' THEN 4 WHEN '24h' THEN 5 ELSE 99 END;"

  section "Shadow Drawdown"
  run_table "SELECT * FROM v_shadow_drawdown;"

  section "RR / Winrate Expectancy"
  run_table "SELECT * FROM v_shadow_rr_expectancy ORDER BY CASE context_type WHEN 'GLOBAL' THEN 0 WHEN 'SYMBOL' THEN 1 WHEN 'REGIME' THEN 2 WHEN 'SESSION' THEN 3 WHEN 'TC' THEN 4 WHEN 'IA' THEN 5 WHEN 'SETUP' THEN 6 ELSE 9 END, expectancy_r DESC NULLS LAST LIMIT 80;"

  section "Pairs"
  run_table "SELECT * FROM v_shadow_kpi_by_symbol ORDER BY sum_r DESC;"

  section "Sessions"
  run_table "SELECT * FROM v_shadow_kpi_by_session ORDER BY sum_r DESC;"

  section "Regimes"
  run_table "SELECT * FROM v_shadow_kpi_by_regime ORDER BY sum_r DESC;"

  section "TC Alignment"
  run_table "SELECT * FROM v_shadow_kpi_by_tc_alignment ORDER BY sum_r DESC;"

  section "AI Verdict"
  run_table "SELECT * FROM v_shadow_kpi_by_ai_verdict ORDER BY sum_r DESC;"

  section "Risk Buckets"
  run_table "SELECT * FROM v_shadow_kpi_by_risk_bucket ORDER BY risk_bucket;"

  section "Setup Families"
  run_table "SELECT * FROM v_shadow_kpi_by_setup ORDER BY sum_r DESC, resolved DESC LIMIT 30;"

  section "External Status"
  run_table "SELECT * FROM v_shadow_kpi_by_external_status ORDER BY sum_r DESC, resolved DESC LIMIT 30;"

  section "Top Contexts"
  run_table "SELECT * FROM v_shadow_top_contexts ORDER BY sum_r DESC LIMIT 20;"

  section "Worst Contexts"
  run_table "SELECT * FROM v_shadow_top_contexts ORDER BY sum_r ASC LIMIT 20;"

  section "Action Flags"
  run_table "WITH r AS (
    SELECT * FROM v_shadow_resolved
  )
  SELECT flag, count(*) AS signals, round(sum(result_r),4) AS sum_r, round(avg(result_r),4) AS avg_r
  FROM (
    SELECT 'tc_contra' AS flag, result_r FROM r WHERE tc_alignment='TC_CONTRA'
    UNION ALL SELECT 'volatilite', result_r FROM r WHERE regime='VOLATILITE'
    UNION ALL SELECT 'overlap_london_ny', result_r FROM r WHERE session='Overlap_London_NewYork'
    UNION ALL SELECT 'ai_accepte', result_r FROM r WHERE ai_verdict='ACCEPTE'
    UNION ALL SELECT 'tc_aligned', result_r FROM r WHERE tc_alignment='TC_ALIGNED'
    UNION ALL SELECT 'btc_xau_usdjpy', result_r FROM r WHERE symbol IN ('BTCUSDm','XAUUSDm','USDJPYm')
  ) f
  GROUP BY flag
  ORDER BY sum_r DESC;"
} | if [ -n "$OUT" ]; then tee "$OUT"; else cat; fi
