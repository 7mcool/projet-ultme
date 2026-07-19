#!/usr/bin/env bash
# Seeds shadow_outcomes from existing OBS_SIGNAL rows.
# This does not invent TP/SL results; it creates measurable records waiting for OHLC resolution.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env

PG_CONTAINER="${PG_CONTAINER:-trading-pg-db-1}"
SQL_FILE="${SHADOW_OUTCOMES_SQL:-/opt/mt5-monitor/migrate_shadow_outcomes.sql}"
# Migration plans d'entree A/B/C (colonnes b_*/c_*/plan_exp + vue v_shadow_kpi_by_entry_plan).
# Requise par l'INSERT ci-dessous (colonnes b_entry & co) — appliquee ici si presente (idempotente).
ENTRY_PLANS_SQL="${ENTRY_PLANS_SQL:-/opt/mt5-monitor/migrate_entry_plans.sql}"

psql_exec() {
  docker exec -i "$PG_CONTAINER" psql -U trading -d trading -v ON_ERROR_STOP=1 "$@"
}

# Correctif 2026-07-06 : la migration de base contient un DROP VIEW ... CASCADE (l.136) qui
# detruisait les vues dependantes de v_shadow_resolved A CHAQUE rejeu horaire (incident vu 2x).
# Elle n'est donc appliquee QUE si la table n'existe pas encore (premiere installation).
HAS_TABLE=$(docker exec "$PG_CONTAINER" psql -U trading -d trading -X -A -t -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name='shadow_outcomes';" 2>/dev/null)
if [ "${HAS_TABLE:-0}" != "1" ] && [ -f "$SQL_FILE" ]; then
  psql_exec < "$SQL_FILE" >/dev/null
fi

if [ -f "$ENTRY_PLANS_SQL" ]; then
  psql_exec < "$ENTRY_PLANS_SQL" >/dev/null
fi

# Vues d'analyse consolidees (resolved v3 + toutes les vues KPI) : re-appliquees a CHAQUE cycle.
# Auto-cicatrisation : si un rejeu accidentel de la base recasse les vues, le cycle suivant repare.
VIEWS_ALL_SQL="${VIEWS_ALL_SQL:-/opt/mt5-monitor/migrate_views_all.sql}"
if [ -f "$VIEWS_ALL_SQL" ]; then
  psql_exec < "$VIEWS_ALL_SQL" >/dev/null
fi

psql_exec <<'SQL' >/tmp/shadow_outcomes_seed.out
WITH src AS (
  SELECT
    id AS signal_id,
    coalesce(account, 'unknown') AS account,
    ea,
    symbol,
    tf,
    session,
    dt AS signal_dt,
    ingest_at AS signal_ingest,
    dir,
    entry,
    sl,
    tp,
    lot,
    risk_pct,
    spread,
    atr,
    substring(coalesce(ea_context,'') from 'regime=([^ ]+)') AS regime,
    substring(coalesce(ea_context,'') from 'ext=[^/ ]+/[^/ ]+/[^/ ]+/([^ ]+)') AS tc_status,
    substring(coalesce(ea_context,'') from 'ext=([^/ ]+)') AS ai_status,
    substring(coalesce(ea_context,'') from 'ext=[^/ ]+/([^/ ]+)') AS news_status,
    substring(coalesce(ea_context,'') from 'ext=[^/ ]+/[^/ ]+/([^/ ]+)') AS macro_status,
    substring(coalesce(ea_context,'') from 'TCscore=([^ ]+)') AS tc_score,
    nullif(regexp_replace(coalesce(substring(coalesce(ea_context,'') from 'TCconf=([^ ]+)'),''),'[^0-9.]','','g'),'')::numeric AS tc_conf,
    substring(coalesce(ea_context,'') from 'TCreason=([^ ]+)') AS tc_reason,
    ai_verdict,
    ai_note,
    ai_risque,
    ai_reason,
    news_flag,
    news_events,
    ea_context,
    -- Plans d'entree B/C (EA >= 2.12) : cles planB_*/planC_*/plan_exp dans ea_context.
    -- Vieux signaux sans cles -> regexp_match renvoie NULL -> colonnes NULL (resolveur les ignore).
    NULLIF((regexp_match(coalesce(ea_context,''),'planB_entry=([0-9.]+)'))[1],'')::numeric AS b_entry,
    NULLIF((regexp_match(coalesce(ea_context,''),'planB_sl=([0-9.]+)'))[1],'')::numeric AS b_sl,
    NULLIF((regexp_match(coalesce(ea_context,''),'planB_tp=([0-9.]+)'))[1],'')::numeric AS b_tp,
    NULLIF((regexp_match(coalesce(ea_context,''),'planC_entry=([0-9.]+)'))[1],'')::numeric AS c_entry,
    NULLIF((regexp_match(coalesce(ea_context,''),'planC_sl=([0-9.]+)'))[1],'')::numeric AS c_sl,
    NULLIF((regexp_match(coalesce(ea_context,''),'planC_tp=([0-9.]+)'))[1],'')::numeric AS c_tp,
    -- Plan D (EA >= 2.14) : ordre STOP en cassure, cles planD_* dans ea_context.
    NULLIF((regexp_match(coalesce(ea_context,''),'planD_entry=([0-9.]+)'))[1],'')::numeric AS d_entry,
    NULLIF((regexp_match(coalesce(ea_context,''),'planD_sl=([0-9.]+)'))[1],'')::numeric AS d_sl,
    NULLIF((regexp_match(coalesce(ea_context,''),'planD_tp=([0-9.]+)'))[1],'')::numeric AS d_tp,
    NULLIF((regexp_match(coalesce(ea_context,''),'plan_exp=([0-9]+)'))[1],'')::integer AS plan_exp,
    CASE
      WHEN entry IS NULL OR sl IS NULL OR tp IS NULL OR entry=0 OR sl=0 OR tp=0 THEN 'PLAN_INCOMPLETE'
      ELSE 'PENDING_OHLC'
    END AS seed_status,
    CASE
      WHEN entry IS NULL OR sl IS NULL OR tp IS NULL OR entry=0 OR sl=0 OR tp=0 THEN 'entry/sl/tp manquant dans OBS_SIGNAL'
      ELSE 'Pret pour resolution OHLC: suivre TP/SL/MFE/MAE sur horizon_bars'
    END AS seed_reason
  FROM forward_trades
  WHERE reason IN ('OBS_SIGNAL','OBS_LOT_OR_MARGIN') -- OBS_LOT_OR_MARGIN: plan complet, seul le lot demo echoue (incident 2026-07-09), sans objet en R
),
src2 AS (
  -- b_status/c_status = 'PENDING_FILL' UNIQUEMENT si le plan existe (x_entry non NULL), sinon NULL.
  SELECT
    src.*,
    CASE WHEN src.b_entry IS NOT NULL THEN 'PENDING_FILL' END AS b_status,
    CASE WHEN src.c_entry IS NOT NULL THEN 'PENDING_FILL' END AS c_status,
    CASE WHEN src.d_entry IS NOT NULL THEN 'PENDING_FILL' END AS d_status
  FROM src
)
INSERT INTO shadow_outcomes (
  signal_id, account, ea, symbol, tf, session, signal_dt, signal_ingest, dir,
  entry, sl, tp, lot, risk_pct, spread, atr, regime,
  tc_status, ai_status, news_status, macro_status, tc_score, tc_conf, tc_reason,
  ai_verdict, ai_note, ai_risque, ai_reason, news_flag, news_events, ea_context,
  b_entry, b_sl, b_tp, b_status, c_entry, c_sl, c_tp, c_status,
  d_entry, d_sl, d_tp, d_status, plan_exp,
  status, status_reason, updated_at
)
SELECT
  signal_id, account, ea, symbol, tf, session, signal_dt, signal_ingest, dir,
  entry, sl, tp, lot, risk_pct, spread, atr, regime,
  tc_status, ai_status, news_status, macro_status, tc_score, tc_conf, tc_reason,
  ai_verdict, ai_note, ai_risque, ai_reason, news_flag, news_events, ea_context,
  b_entry, b_sl, b_tp, b_status, c_entry, c_sl, c_tp, c_status,
  d_entry, d_sl, d_tp, d_status, plan_exp,
  seed_status, seed_reason, now()
FROM src2
ON CONFLICT (signal_id) DO UPDATE SET
  account=EXCLUDED.account,
  ea=EXCLUDED.ea,
  symbol=EXCLUDED.symbol,
  tf=EXCLUDED.tf,
  session=EXCLUDED.session,
  signal_dt=EXCLUDED.signal_dt,
  signal_ingest=EXCLUDED.signal_ingest,
  dir=EXCLUDED.dir,
  entry=EXCLUDED.entry,
  sl=EXCLUDED.sl,
  tp=EXCLUDED.tp,
  lot=EXCLUDED.lot,
  risk_pct=EXCLUDED.risk_pct,
  spread=EXCLUDED.spread,
  atr=EXCLUDED.atr,
  regime=EXCLUDED.regime,
  tc_status=EXCLUDED.tc_status,
  ai_status=EXCLUDED.ai_status,
  news_status=EXCLUDED.news_status,
  macro_status=EXCLUDED.macro_status,
  tc_score=EXCLUDED.tc_score,
  tc_conf=EXCLUDED.tc_conf,
  tc_reason=EXCLUDED.tc_reason,
  ai_verdict=EXCLUDED.ai_verdict,
  ai_note=EXCLUDED.ai_note,
  ai_risque=EXCLUDED.ai_risque,
  ai_reason=EXCLUDED.ai_reason,
  news_flag=EXCLUDED.news_flag,
  news_events=EXCLUDED.news_events,
  ea_context=EXCLUDED.ea_context,
  b_entry=EXCLUDED.b_entry,
  b_sl=EXCLUDED.b_sl,
  b_tp=EXCLUDED.b_tp,
  c_entry=EXCLUDED.c_entry,
  c_sl=EXCLUDED.c_sl,
  c_tp=EXCLUDED.c_tp,
  d_entry=EXCLUDED.d_entry,
  d_sl=EXCLUDED.d_sl,
  d_tp=EXCLUDED.d_tp,
  plan_exp=EXCLUDED.plan_exp,
  -- Meme convention que status : on preserve les etats terminaux poses par le resolveur,
  -- on rafraichit les etats transitoires (PENDING_FILL/PENDING_MORE_BARS/NO_PRICE_DATA ->
  -- re-simulation deterministe au cycle suivant). Les colonnes x_fill_dt/x_bars_to_fill/
  -- x_result_r/x_mfe_r/x_mae_r appartiennent au resolveur : le seed n'y touche pas.
  b_status=CASE
    WHEN shadow_outcomes.b_status IN ('TP_HIT','SL_HIT','EXPIRED','CANCELLED','AMBIGUOUS_FILL_BAR') THEN shadow_outcomes.b_status
    ELSE EXCLUDED.b_status
  END,
  c_status=CASE
    WHEN shadow_outcomes.c_status IN ('TP_HIT','SL_HIT','EXPIRED','CANCELLED','AMBIGUOUS_FILL_BAR') THEN shadow_outcomes.c_status
    ELSE EXCLUDED.c_status
  END,
  d_status=CASE
    WHEN shadow_outcomes.d_status IN ('TP_HIT','SL_HIT','EXPIRED','CANCELLED','AMBIGUOUS_FILL_BAR') THEN shadow_outcomes.d_status
    ELSE EXCLUDED.d_status
  END,
  status=CASE
    WHEN shadow_outcomes.status IN ('TP_HIT','SL_HIT','BOTH_HIT_SAME_BAR','EXPIRED') THEN shadow_outcomes.status
    ELSE EXCLUDED.status
  END,
  status_reason=CASE
    WHEN shadow_outcomes.status IN ('TP_HIT','SL_HIT','BOTH_HIT_SAME_BAR','EXPIRED') THEN shadow_outcomes.status_reason
    ELSE EXCLUDED.status_reason
  END,
  updated_at=now();
SQL

summary=$(docker exec -i "$PG_CONTAINER" psql -U trading -d trading -tAF'|' -c "
SELECT total_signals, pending_ohlc, plan_incomplete, resolved, tp_hits, sl_hits
FROM v_shadow_measurement_summary;
" 2>/dev/null)
IFS='|' read -r total pending incomplete resolved tp sl <<EOF
$summary
EOF
echo "[shadow_outcomes] total=${total:-0} pending_ohlc=${pending:-0} plan_incomplete=${incomplete:-0} resolved=${resolved:-0} tp=${tp:-0} sl=${sl:-0}"

plan_summary=$(docker exec -i "$PG_CONTAINER" psql -U trading -d trading -tAF'|' -c "
SELECT count(*) FILTER (WHERE b_entry IS NOT NULL),
       count(*) FILTER (WHERE c_entry IS NOT NULL),
       count(*) FILTER (WHERE d_entry IS NOT NULL),
       count(*) FILTER (WHERE b_status='PENDING_FILL'),
       count(*) FILTER (WHERE c_status='PENDING_FILL'),
       count(*) FILTER (WHERE d_status='PENDING_FILL')
FROM shadow_outcomes;
" 2>/dev/null)
IFS='|' read -r bplans cplans dplans bpend cpend dpend <<EOF
$plan_summary
EOF
echo "[shadow_outcomes] planB=${bplans:-0} planC=${cplans:-0} planD=${dplans:-0} planB_pending_fill=${bpend:-0} planC_pending_fill=${cpend:-0} planD_pending_fill=${dpend:-0}"
rm -f /tmp/shadow_outcomes_seed.out
