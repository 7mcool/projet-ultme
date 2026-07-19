-- shadow_outcomes: base de mesure pour les signaux OMNI shadow.
-- Objectif: chaque OBS_SIGNAL devient un objet suivable jusqu'a TP/SL/expiration.

ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS account text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ea_context text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ai_verdict text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ai_note numeric;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ai_risque text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ai_reason text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS news_flag text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS news_events text;

CREATE TABLE IF NOT EXISTS shadow_outcomes (
  signal_id      bigint PRIMARY KEY REFERENCES forward_trades(id) ON DELETE CASCADE,
  account        text,
  ea             text,
  symbol         text,
  tf             text,
  session        text,
  signal_dt      text,
  signal_ingest  timestamptz,
  dir            text,
  entry          numeric,
  sl             numeric,
  tp             numeric,
  lot            numeric,
  risk_pct       numeric,
  spread         numeric,
  atr            numeric,
  regime         text,
  tc_status      text,
  ai_status      text,
  news_status    text,
  macro_status   text,
  tc_score       text,
  tc_conf        numeric,
  tc_reason      text,
  ai_verdict     text,
  ai_note        numeric,
  ai_risque      text,
  ai_reason      text,
  news_flag      text,
  news_events    text,
  ea_context     text,
  status         text NOT NULL DEFAULT 'PENDING_OHLC',
  status_reason  text NOT NULL DEFAULT 'OHLC resolver not installed yet',
  horizon_bars   integer NOT NULL DEFAULT 24,
  hit            text,
  hit_dt         text,
  bars_to_hit    integer,
  result_r       numeric,
  mfe_r          numeric,
  mae_r          numeric,
  created_at     timestamptz NOT NULL DEFAULT now(),
  updated_at     timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT shadow_outcomes_status_check CHECK (
    status IN ('PENDING_OHLC','PLAN_INCOMPLETE','TP_HIT','SL_HIT','BOTH_HIT_SAME_BAR','EXPIRED','CANCELLED','ERROR')
  )
);

CREATE INDEX IF NOT EXISTS idx_shadow_outcomes_status ON shadow_outcomes(status);
CREATE INDEX IF NOT EXISTS idx_shadow_outcomes_symbol ON shadow_outcomes(symbol);
CREATE INDEX IF NOT EXISTS idx_shadow_outcomes_ingest ON shadow_outcomes(signal_ingest);
CREATE INDEX IF NOT EXISTS idx_shadow_outcomes_session ON shadow_outcomes(session);
CREATE INDEX IF NOT EXISTS idx_shadow_outcomes_regime ON shadow_outcomes(regime);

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
ALTER TABLE shadow_outcomes DROP CONSTRAINT IF EXISTS shadow_outcomes_status_check;
ALTER TABLE shadow_outcomes ADD CONSTRAINT shadow_outcomes_status_check CHECK (
  status IN ('PENDING_OHLC','PENDING_MORE_BARS','NO_PRICE_DATA','PLAN_INCOMPLETE','TP_HIT','SL_HIT','BOTH_HIT_SAME_BAR','EXPIRED','CANCELLED','ERROR')
);

CREATE OR REPLACE VIEW v_shadow_measurement_summary AS
SELECT
  count(*) AS total_signals,
  count(*) FILTER (WHERE status='PENDING_OHLC') AS pending_ohlc,
  count(*) FILTER (WHERE status='PLAN_INCOMPLETE') AS plan_incomplete,
  count(*) FILTER (WHERE status IN ('TP_HIT','SL_HIT','BOTH_HIT_SAME_BAR','EXPIRED')) AS resolved,
  count(*) FILTER (WHERE hit='TP') AS tp_hits,
  count(*) FILTER (WHERE hit='SL') AS sl_hits,
  round(avg(result_r) FILTER (WHERE result_r IS NOT NULL), 3) AS avg_result_r,
  round(sum(result_r) FILTER (WHERE result_r IS NOT NULL), 3) AS sum_result_r
FROM shadow_outcomes;

CREATE OR REPLACE VIEW v_shadow_measurement_by_context AS
SELECT
  symbol,
  session,
  regime,
  coalesce(tc_status,'?') AS tc_status,
  coalesce(ai_status,'?') AS ai_status,
  coalesce(news_status,'?') AS news_status,
  count(*) AS signals,
  count(*) FILTER (WHERE status='PENDING_OHLC') AS pending,
  count(*) FILTER (WHERE hit='TP') AS tp_hits,
  count(*) FILTER (WHERE hit='SL') AS sl_hits,
  round(avg(result_r) FILTER (WHERE result_r IS NOT NULL), 3) AS avg_r
FROM shadow_outcomes
GROUP BY symbol, session, regime, coalesce(tc_status,'?'), coalesce(ai_status,'?'), coalesce(news_status,'?');

DROP VIEW IF EXISTS
  v_shadow_rr_expectancy,
  v_shadow_top_contexts,
  v_shadow_kpi_by_horizon,
  v_shadow_drawdown,
  v_shadow_equity_curve,
  v_shadow_kpi_by_risk_bucket,
  v_shadow_kpi_by_external_status,
  v_shadow_kpi_by_setup,
  v_shadow_kpi_by_ai_verdict,
  v_shadow_kpi_by_tc_alignment,
  v_shadow_kpi_by_regime,
  v_shadow_kpi_by_session,
  v_shadow_kpi_by_symbol,
  v_shadow_kpi,
  v_shadow_resolved
CASCADE;

CREATE OR REPLACE VIEW v_shadow_resolved AS
SELECT
  *,
  nullif(substring(coalesce(ea_context,'') from 'TCbias=([-0-9.]+)'), '')::numeric AS tc_bias_num,
  coalesce(substring(coalesce(ea_context,'') from 'setup_family=([^ ]+)'), 'UNKNOWN_LEGACY') AS setup_family,
  coalesce(substring(coalesce(ea_context,'') from 'setup_reason=([^ ]+)'), 'UNKNOWN_LEGACY') AS setup_reason,
  nullif(substring(coalesce(ea_context,'') from 'strategy_mode=([0-9-]+)'), '')::integer AS strategy_mode,
  nullif(substring(coalesce(ea_context,'') from 'auto_mode=([0-9-]+)'), '')::integer AS auto_mode,
  coalesce(substring(coalesce(ea_context,'') from 'auto_fb=([^ ]+)'), 'UNKNOWN') AS auto_fb,
  coalesce(substring(coalesce(ea_context,'') from 'meanrev=([^ ]+)'), 'UNKNOWN') AS meanrev_flag,
  nullif(substring(coalesce(ea_context,'') from 'mtf_mode=([0-9-]+)'), '')::integer AS mtf_mode,
  substring(coalesce(ea_context,'') from 'tendance=([^ ]+)') AS trend_label,
  nullif(substring(coalesce(ea_context,'') from 'ADX=([-0-9.]+)'), '')::numeric AS adx_value,
  nullif(substring(coalesce(ea_context,'') from 'RSI=([-0-9.]+)'), '')::numeric AS rsi_value,
  substring(coalesce(ea_context,'') from 'pair_fit=([^ ]+)') AS pair_fit,
  substring(coalesce(ea_context,'') from 'session_style=([^ ]+)') AS session_style_ctx,
  nullif(substring(coalesce(ea_context,'') from 'TCrr=([-0-9.]+)'), '')::numeric AS tc_rr_num,
  substring(coalesce(ea_context,'') from 'TCtrend=([^ ]*)') AS tc_trend_ctx,
  substring(coalesce(ea_context,'') from 'TCassess=([^ ]*)') AS tc_assess_ctx,
  substring(coalesce(ea_context,'') from 'tc_plan=([^ ]+)') AS tc_plan,
  substring(coalesce(ea_context,'') from 'tc_reason=([^ ]+)') AS tc_plan_reason,
  nullif(substring(coalesce(ea_context,'') from 'tc_dist_atr=([-0-9.]+)'), '')::numeric AS tc_dist_atr,
  nullif(substring(coalesce(ea_context,'') from 'risk_raw=([-0-9.]+)'), '')::numeric AS risk_raw,
  nullif(substring(coalesce(ea_context,'') from 'risk_pre=([-0-9.]+)'), '')::numeric AS risk_pre,
  nullif(substring(coalesce(ea_context,'') from 'risk_def=([-0-9.]+)'), '')::numeric AS risk_def,
  nullif(substring(coalesce(ea_context,'') from 'risk_final=([-0-9.]+)'), '')::numeric AS risk_final,
  nullif(substring(coalesce(ea_context,'') from 'risk_cap=([-0-9.]+)'), '')::numeric AS risk_cap,
  nullif(substring(coalesce(ea_context,'') from 'mult_ai=([-0-9.]+)'), '')::numeric AS mult_ai,
  nullif(substring(coalesce(ea_context,'') from 'mult_news=([-0-9.]+)'), '')::numeric AS mult_news,
  nullif(substring(coalesce(ea_context,'') from 'mult_macro=([-0-9.]+)'), '')::numeric AS mult_macro,
  nullif(substring(coalesce(ea_context,'') from 'mult_tc=([-0-9.]+)'), '')::numeric AS mult_tc,
  nullif(substring(coalesce(ea_context,'') from 'mult_streak=([-0-9.]+)'), '')::numeric AS mult_streak,
  round((abs(tp-entry) / nullif(abs(entry-sl),0))::numeric,4) AS planned_rr,
  round((1.0 / nullif((abs(tp-entry) / nullif(abs(entry-sl),0)) + 1.0,0))::numeric,4) AS planned_breakeven_wr,
  coalesce(substring(coalesce(ea_context,'') from 'strict_cap=([^ ]+)'), 'UNKNOWN') AS strict_cap,
  CASE
    WHEN nullif(substring(coalesce(ea_context,'') from 'TCbias=([-0-9.]+)'), '')::numeric IS NULL THEN 'NO_TCBIAS'
    WHEN abs(nullif(substring(coalesce(ea_context,'') from 'TCbias=([-0-9.]+)'), '')::numeric) < 0.2 THEN 'TC_NEUTRAL'
    WHEN (dir='BUY'  AND nullif(substring(coalesce(ea_context,'') from 'TCbias=([-0-9.]+)'), '')::numeric > 0.2)
      OR (dir='SELL' AND nullif(substring(coalesce(ea_context,'') from 'TCbias=([-0-9.]+)'), '')::numeric < -0.2) THEN 'TC_ALIGNED'
    ELSE 'TC_CONTRA'
  END AS tc_alignment
FROM shadow_outcomes
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED')
  AND result_r IS NOT NULL;

CREATE OR REPLACE VIEW v_shadow_kpi AS
SELECT
  count(*) AS resolved,
  count(*) FILTER (WHERE result_r > 0) AS positive,
  count(*) FILTER (WHERE result_r <= 0) AS non_positive,
  round(avg(result_r),4) AS avg_r,
  round(sum(result_r),4) AS sum_r,
  round(sum(result_r) FILTER (WHERE result_r>0),4) AS gross_win_r,
  round(-sum(result_r) FILTER (WHERE result_r<0),4) AS gross_loss_r,
  round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),4) AS pf_r,
  round(sum(result_r * coalesce(risk_pct,0)),4) AS gross_pct_points
FROM v_shadow_resolved;

CREATE OR REPLACE VIEW v_shadow_kpi_by_symbol AS
SELECT symbol, count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY symbol;

CREATE OR REPLACE VIEW v_shadow_kpi_by_session AS
SELECT session, count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY session;

CREATE OR REPLACE VIEW v_shadow_kpi_by_regime AS
SELECT regime, count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY regime;

CREATE OR REPLACE VIEW v_shadow_kpi_by_tc_alignment AS
SELECT tc_alignment, count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY tc_alignment;

CREATE OR REPLACE VIEW v_shadow_kpi_by_ai_verdict AS
SELECT coalesce(ai_verdict,'NO_AI_VERDICT') AS ai_verdict, count(*) AS resolved,
       count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY coalesce(ai_verdict,'NO_AI_VERDICT');

CREATE OR REPLACE VIEW v_shadow_kpi_by_setup AS
SELECT setup_family, setup_reason, count(*) AS resolved,
       count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY setup_family, setup_reason;

CREATE OR REPLACE VIEW v_shadow_kpi_by_external_status AS
SELECT ai_status, news_status, macro_status, tc_status, count(*) AS resolved,
       count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY ai_status, news_status, macro_status, tc_status;

CREATE OR REPLACE VIEW v_shadow_kpi_by_risk_bucket AS
SELECT
  CASE
    WHEN risk_final IS NULL THEN 'risk_unknown'
    WHEN risk_final < 0.75 THEN 'risk_lt_0_75'
    WHEN risk_final < 1.25 THEN 'risk_0_75_1_25'
    WHEN risk_final < 1.75 THEN 'risk_1_25_1_75'
    ELSE 'risk_ge_1_75'
  END AS risk_bucket,
  count(*) AS resolved,
  count(*) FILTER (WHERE result_r>0) AS positive,
  round(avg(result_r),4) AS avg_r,
  round(sum(result_r),4) AS sum_r,
  round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY 1;

CREATE OR REPLACE VIEW v_shadow_kpi_by_horizon AS
SELECT horizon, count(*) AS signals,
       count(*) FILTER (WHERE r_value > 0) AS positive,
       round(avg(r_value),4) AS avg_r,
       round(sum(r_value),4) AS sum_r,
       round((sum(r_value) FILTER (WHERE r_value>0)) / nullif(-sum(r_value) FILTER (WHERE r_value<0),0),3) AS pf_r,
       round(avg(mfe_value),4) AS avg_mfe_r,
       round(avg(mae_value),4) AS avg_mae_r
FROM (
  SELECT '1h' AS horizon, r_1h AS r_value, mfe_1h AS mfe_value, mae_1h AS mae_value FROM shadow_outcomes WHERE r_1h IS NOT NULL
  UNION ALL SELECT '3h', r_3h, mfe_3h, mae_3h FROM shadow_outcomes WHERE r_3h IS NOT NULL
  UNION ALL SELECT '6h', r_6h, mfe_6h, mae_6h FROM shadow_outcomes WHERE r_6h IS NOT NULL
  UNION ALL SELECT '12h', r_12h, mfe_12h, mae_12h FROM shadow_outcomes WHERE r_12h IS NOT NULL
  UNION ALL SELECT '24h', r_24h, mfe_24h, mae_24h FROM shadow_outcomes WHERE r_24h IS NOT NULL
) h
GROUP BY horizon;

CREATE OR REPLACE VIEW v_shadow_equity_curve AS
WITH ordered AS (
  SELECT
    signal_id,
    signal_ingest,
    symbol,
    session,
    regime,
    tc_alignment,
    ai_verdict,
    risk_pct,
    result_r,
    round((coalesce(result_r,0) * coalesce(risk_pct,0))::numeric,4) AS pct_points
  FROM v_shadow_resolved
  WHERE result_r IS NOT NULL
),
curve AS (
  SELECT
    *,
    round(sum(pct_points) OVER (ORDER BY signal_ingest, signal_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),4) AS equity_pct_points
  FROM ordered
),
peaks AS (
  SELECT
    *,
    round(max(equity_pct_points) OVER (ORDER BY signal_ingest, signal_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),4) AS peak_pct_points
  FROM curve
)
SELECT
  *,
  round((peak_pct_points - equity_pct_points)::numeric,4) AS drawdown_pct_points
FROM peaks;

CREATE OR REPLACE VIEW v_shadow_drawdown AS
SELECT
  count(*) AS resolved,
  round(min(equity_pct_points)::numeric,4) AS min_equity_pct_points,
  round(max(equity_pct_points)::numeric,4) AS max_equity_pct_points,
  round(max(drawdown_pct_points)::numeric,4) AS max_drawdown_pct_points,
  round(sum(pct_points)::numeric,4) AS final_pct_points
FROM v_shadow_equity_curve;

CREATE OR REPLACE VIEW v_shadow_rr_expectancy AS
WITH base AS (
  SELECT 'GLOBAL' AS context_type, 'ALL' AS context_value, planned_rr, result_r FROM v_shadow_resolved
  UNION ALL SELECT 'SYMBOL', symbol, planned_rr, result_r FROM v_shadow_resolved
  UNION ALL SELECT 'SESSION', session, planned_rr, result_r FROM v_shadow_resolved
  UNION ALL SELECT 'REGIME', regime, planned_rr, result_r FROM v_shadow_resolved
  UNION ALL SELECT 'TC', tc_alignment, planned_rr, result_r FROM v_shadow_resolved
  UNION ALL SELECT 'IA', coalesce(ai_verdict,'NO_AI_VERDICT'), planned_rr, result_r FROM v_shadow_resolved
  UNION ALL SELECT 'SETUP', setup_family, planned_rr, result_r FROM v_shadow_resolved
),
agg AS (
  SELECT
    context_type,
    context_value,
    count(*) AS resolved,
    count(*) FILTER (WHERE result_r > 0) AS winners,
    count(*) FILTER (WHERE result_r <= 0) AS losers,
    (count(*) FILTER (WHERE result_r > 0))::numeric / nullif(count(*),0) AS win_rate,
    avg(planned_rr) AS avg_planned_rr,
    avg(result_r) FILTER (WHERE result_r > 0) AS avg_win_r,
    abs(avg(result_r) FILTER (WHERE result_r < 0)) AS avg_loss_r,
    avg(result_r) AS expectancy_r
  FROM base
  WHERE result_r IS NOT NULL
  GROUP BY context_type, context_value
)
SELECT
  context_type,
  context_value,
  resolved,
  winners,
  losers,
  round((win_rate*100.0)::numeric,2) AS win_rate_pct,
  round(avg_planned_rr::numeric,3) AS avg_planned_rr,
  round((1.0 / nullif(avg_planned_rr + 1.0,0))::numeric * 100.0,2) AS planned_breakeven_wr_pct,
  round(avg_win_r::numeric,3) AS avg_win_r,
  round(avg_loss_r::numeric,3) AS avg_loss_r,
  round((avg_win_r / nullif(avg_loss_r,0))::numeric,3) AS realized_rr,
  round(((1.0-win_rate) / nullif(win_rate,0))::numeric,3) AS required_rr,
  round((avg_planned_rr - ((1.0-win_rate) / nullif(win_rate,0)))::numeric,3) AS planned_rr_edge,
  round(expectancy_r::numeric,4) AS expectancy_r,
  CASE
    WHEN win_rate IS NULL OR win_rate=0 THEN 'NO_WIN'
    WHEN expectancy_r > 0 THEN 'PROFIT'
    WHEN expectancy_r = 0 THEN 'BREAK_EVEN'
    ELSE 'LOSS'
  END AS verdict
FROM agg;

CREATE OR REPLACE VIEW v_shadow_top_contexts AS
SELECT symbol, session, regime, tc_alignment, coalesce(ai_verdict,'NO_AI_VERDICT') AS ai_verdict,
       count(*) AS resolved,
       round(sum(result_r),4) AS sum_r,
       round(avg(result_r),4) AS avg_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY symbol, session, regime, tc_alignment, coalesce(ai_verdict,'NO_AI_VERDICT')
HAVING count(*) >= 3;
