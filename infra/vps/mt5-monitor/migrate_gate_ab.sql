-- migrate_gate_ab.sql — 2026-07-14 (etape 3 du plan de niveau, PRE-ENREGISTRE)
-- Proces A/B des portes d'execution, rejouees offline depuis ea_context sur les
-- signaux resolus POSTERIEURS a l'etude 16j (fenetre d'essai >= 2026.07.15 :
-- l'etude s'arrete au 14/07 — rejouer les memes jours serait de l'in-sample).
--
-- 3 variantes pre-enregistrees (decision : adopter une variante UNIQUEMENT si, a
-- n>=250 resolus, avg_r NET de couts > 0 avec t clusterise-jour >= 2 ET PF net >= 1.25 ;
-- si aucune ne passe, la porte TC n'etait pas un edge — on le dit) :
--   GATE_V213        : TC_OK & |TCbias|>=0.5 & meme sens & PAS contre-biais H4 (porte live)
--   GATE_ALIGNED     : idem SANS le veto H4 (tension #1 de l'etude : les 35 bloques +10R)
--   GATE_GOOD_FRESH  : ALIGNED & TCscore=GOOD & TCage<2h (coeur robuste de l'etude, PF 2.7)
--
-- Couts : cost_r = spread(points)*point / |entry-sl| (point par symbole Exness m).
-- Idempotent : CREATE OR REPLACE VIEW, aucun DROP.

CREATE OR REPLACE VIEW v_shadow_gate_ab AS
WITH base AS (
  SELECT
    symbol, dir, status, result_r, signal_dt,
    substring(signal_dt,1,10) AS sig_day,
    tc_status, tc_score,
    nullif(substring(ea_context from 'TCbias=(-?[0-9.]+)'),'')::numeric  AS tcbias,
    nullif(substring(ea_context from 'TCage=([0-9.]+)'),'')::numeric     AS tcage,
    substring(ea_context from 'htf_bias=([A-Z]+)')                        AS htf,
    spread * (CASE
       WHEN symbol LIKE 'USDJPY%' THEN 0.001
       WHEN symbol LIKE 'XAUUSD%' THEN 0.01
       WHEN symbol LIKE 'XAGUSD%' THEN 0.001
       WHEN symbol LIKE 'BTCUSD%' THEN 0.01
       ELSE 0.00001 END) / nullif(abs(entry - sl),0)                      AS cost_r
  FROM shadow_outcomes
  WHERE status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR')
    AND substring(signal_dt,1,10) >= '2026.07.15'      -- fenetre d'essai OOS (post-etude)
),
flags AS (
  SELECT *,
    (tc_status='TC_OK' AND tcbias IS NOT NULL AND abs(tcbias)>=0.5
       AND tcbias*(CASE WHEN dir='BUY' THEN 1 ELSE -1 END) > 0)              AS aligned,
    ((htf='UP' AND dir='SELL') OR (htf='DOWN' AND dir='BUY'))                AS contra_h4
  FROM base
),
variants AS (
  SELECT 'GATE_V213' AS gate, * FROM flags WHERE aligned AND NOT coalesce(contra_h4,false)
  UNION ALL
  SELECT 'GATE_ALIGNED', * FROM flags WHERE aligned
  UNION ALL
  SELECT 'GATE_GOOD_FRESH', * FROM flags
    WHERE aligned AND upper(coalesce(tc_score,''))='GOOD' AND tcage IS NOT NULL AND tcage < 2.0
)
SELECT
  g.gate,
  coalesce(v.n,0)          AS n_resolved,
  v.days_active,
  v.sum_r, v.avg_r, v.pf_r, v.win_pct,
  v.sum_r_net, v.avg_r_net, v.pf_net
FROM (VALUES ('GATE_V213'),('GATE_ALIGNED'),('GATE_GOOD_FRESH')) AS g(gate)
LEFT JOIN (
  SELECT gate,
    count(*)                                        AS n,
    count(DISTINCT sig_day)                         AS days_active,
    round(sum(result_r),3)                          AS sum_r,
    round(avg(result_r),4)                          AS avg_r,
    round(sum(result_r) FILTER (WHERE result_r>0)
      / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r,
    round(100.0*count(*) FILTER (WHERE result_r>0)/count(*),1) AS win_pct,
    round(sum(result_r - coalesce(cost_r,0)),3)     AS sum_r_net,
    round(avg(result_r - coalesce(cost_r,0)),4)     AS avg_r_net,
    round(sum(result_r - coalesce(cost_r,0)) FILTER (WHERE result_r - coalesce(cost_r,0) > 0)
      / nullif(-sum(result_r - coalesce(cost_r,0)) FILTER (WHERE result_r - coalesce(cost_r,0) < 0),0),3) AS pf_net
  FROM variants GROUP BY gate
) v ON v.gate = g.gate
ORDER BY g.gate;

-- ============================================================================
-- v_shadow_remeasure : file de re-mesure ONE-SHOT (etape 5), donnees POST-etude
-- uniquement (>= 2026.07.15). Un test chacun, seuil ecrit avant, verdict binaire.
-- ============================================================================
CREATE OR REPLACE VIEW v_shadow_remeasure AS
WITH base AS (
  SELECT symbol, dir, status, result_r,
    substring(ea_context from 'amd=([A-Z]+)')                 AS amd,
    substring(ea_context from 'asia_break=([A-Z]+)')          AS asia_break,
    substring(ea_context from 'fvg_near=([YN])')              AS fvg_near,
    nullif(substring(ea_context from 'fvg_mit=([0-9]+)'),'')::int AS fvg_mit,
    substring(ea_context from 'ote_dir=([A-Z]+)')             AS ote_dir,
    substring(ea_context from 'setup_family=([A-Z_]+)')       AS family,
    substring(ea_context from 'htf_bias=([A-Z]+)')            AS htf,
    tc_status,
    nullif(substring(ea_context from 'TCbias=(-?[0-9.]+)'),'')::numeric AS tcbias
  FROM shadow_outcomes
  WHERE status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR')
    AND substring(signal_dt,1,10) >= '2026.07.15'
)
SELECT 'MANIP' AS candidat, 50 AS seuil_n, count(*) AS n,
       round(sum(result_r),2) AS sum_r, round(avg(result_r),4) AS avg_r,
       round(sum(result_r) FILTER (WHERE result_r>0)/nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf
FROM base WHERE amd='MANIP'
UNION ALL
SELECT 'ASIA_DOWN', 100, count(*), round(sum(result_r),2), round(avg(result_r),4),
       round(sum(result_r) FILTER (WHERE result_r>0)/nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3)
FROM base WHERE asia_break='DOWN'
UNION ALL
SELECT 'FVG_NEAR_MIT01_HORS_SCALP', 150, count(*), round(sum(result_r),2), round(avg(result_r),4),
       round(sum(result_r) FILTER (WHERE result_r>0)/nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3)
FROM base WHERE fvg_near='Y' AND fvg_mit<=1 AND coalesce(family,'')<>'SCALP'
UNION ALL
SELECT 'OTE_DIR_OPP_HORS_SCALP', 300, count(*), round(sum(result_r),2), round(avg(result_r),4),
       round(sum(result_r) FILTER (WHERE result_r>0)/nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3)
FROM base WHERE ote_dir IN ('BUY','SELL') AND coalesce(family,'')<>'SCALP'
  AND ote_dir <> dir
UNION ALL
SELECT 'NZDUSD_IN_GATE', 30, count(*), round(sum(result_r),2), round(avg(result_r),4),
       round(sum(result_r) FILTER (WHERE result_r>0)/nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3)
FROM base WHERE symbol LIKE 'NZDUSD%'
  AND tc_status='TC_OK' AND tcbias IS NOT NULL AND abs(tcbias)>=0.5
  AND tcbias*(CASE WHEN dir='BUY' THEN 1 ELSE -1 END) > 0
  AND NOT coalesce((htf='UP' AND dir='SELL') OR (htf='DOWN' AND dir='BUY'),false);
