-- migrate_smc_views.sql — extraction des nouveaux champs SMC journalises par l'EA dans ea_context
-- (whiplash, flip_bars, liq_up/dn_atr, fvg*, ob_ctx, ote*, amd, asia_break) + vues KPI d'analyse.
--
-- Idempotent / rejouable. Prerequis : migrate_shadow_outcomes.sql deja applique.
-- ATTENTION ordre de rejeu : migrate_shadow_outcomes.sql fait un DROP VIEW ... CASCADE qui supprime
-- v_shadow_resolved (et donc les vues ci-dessous) ; si on le rejoue, il faut rejouer CE fichier apres.
--
-- Signaux legacy (champs absents de ea_context) : les substring() renvoient NULL, rien ne casse ;
-- les vues KPI regroupent ces NULL en 'UNKNOWN_LEGACY' via COALESCE (ou bucket dedie).

-- Les vues KPI SMC sont des feuilles (rien n'en depend) : drop + recreate pour rester rejouable
-- meme si leurs colonnes evoluent. CASCADE = meme convention que migrate_shadow_outcomes.sql.
DROP VIEW IF EXISTS
  v_shadow_kpi_by_whiplash,
  v_shadow_kpi_by_fvg,
  v_shadow_kpi_by_ote,
  v_shadow_kpi_by_amd,
  v_shadow_kpi_by_ob,
  v_shadow_kpi_by_liq_bucket
CASCADE;

-- ============================================================================
-- v_shadow_resolved : definition existante reprise A L'IDENTIQUE, avec les nouveaux
-- champs SMC AJOUTES EN FIN de liste (obligatoire pour que CREATE OR REPLACE passe
-- sans casser les vues dependantes existantes : memes colonnes, ajouts en queue).
-- NB : setup_family est deja extrait par la definition existante (ne pas dupliquer).
-- ============================================================================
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
  END AS tc_alignment,
  -- ==== Nouveaux champs SMC (NULL si absents => legacy) ====
  substring(coalesce(ea_context,'') from 'whiplash=([^ ]+)') AS whiplash,
  nullif(substring(coalesce(ea_context,'') from 'flip_bars=([0-9-]+)'), '')::integer AS flip_bars,
  nullif(substring(coalesce(ea_context,'') from 'liq_up_atr=([-0-9.]+)'), '')::numeric AS liq_up_atr,
  nullif(substring(coalesce(ea_context,'') from 'liq_dn_atr=([-0-9.]+)'), '')::numeric AS liq_dn_atr,
  substring(coalesce(ea_context,'') from 'fvg=([^ ]+)') AS fvg,
  nullif(substring(coalesce(ea_context,'') from 'fvg_age=([0-9-]+)'), '')::integer AS fvg_age,
  nullif(substring(coalesce(ea_context,'') from 'fvg_mit=([0-9-]+)'), '')::integer AS fvg_mit,
  substring(coalesce(ea_context,'') from 'fvg_near=([^ ]+)') AS fvg_near,
  substring(coalesce(ea_context,'') from 'ob_ctx=([^ ]+)') AS ob_ctx,
  -- 'ote=' est ancre debut-de-cle ((?:^| ) non capturant) pour ne jamais matcher une future cle
  -- se terminant par ...ote= (ex. 'note=') ; les autres cles n'ont pas cette ambiguite.
  substring(coalesce(ea_context,'') from '(?:^| )ote=([^ ]+)') AS ote,
  substring(coalesce(ea_context,'') from 'ote_dir=([^ ]+)') AS ote_dir,
  substring(coalesce(ea_context,'') from 'amd=([^ ]+)') AS amd,
  substring(coalesce(ea_context,'') from 'asia_break=([^ ]+)') AS asia_break
FROM shadow_outcomes
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED')
  AND result_r IS NOT NULL;

-- ============================================================================
-- Vues KPI SMC — memes colonnes/style que v_shadow_kpi_by_regime.
-- Le filtre status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r IS NOT NULL est
-- herite de v_shadow_resolved (comme pour les vues KPI existantes).
-- ============================================================================

CREATE OR REPLACE VIEW v_shadow_kpi_by_whiplash AS
SELECT coalesce(whiplash,'UNKNOWN_LEGACY') AS whiplash,
       count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY coalesce(whiplash,'UNKNOWN_LEGACY');

CREATE OR REPLACE VIEW v_shadow_kpi_by_fvg AS
SELECT coalesce(fvg,'UNKNOWN_LEGACY') AS fvg,
       coalesce(fvg_near,'UNKNOWN_LEGACY') AS fvg_near,
       count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY coalesce(fvg,'UNKNOWN_LEGACY'), coalesce(fvg_near,'UNKNOWN_LEGACY');

CREATE OR REPLACE VIEW v_shadow_kpi_by_ote AS
SELECT coalesce(ote,'UNKNOWN_LEGACY') AS ote,
       count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY coalesce(ote,'UNKNOWN_LEGACY');

CREATE OR REPLACE VIEW v_shadow_kpi_by_amd AS
SELECT coalesce(amd,'UNKNOWN_LEGACY') AS amd,
       count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY coalesce(amd,'UNKNOWN_LEGACY');

CREATE OR REPLACE VIEW v_shadow_kpi_by_ob AS
SELECT coalesce(ob_ctx,'UNKNOWN_LEGACY') AS ob_ctx,
       count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY coalesce(ob_ctx,'UNKNOWN_LEGACY');

-- Buckets sur la liquidite la plus proche : least(liq_up_atr, liq_dn_atr).
-- NB least() ignore les NULL partiels (si un seul cote est loggue, on bucketise sur celui-ci) ;
-- bucket 'UNKNOWN_LEGACY' seulement si les deux sont absents.
CREATE OR REPLACE VIEW v_shadow_kpi_by_liq_bucket AS
SELECT
  CASE
    WHEN least(liq_up_atr, liq_dn_atr) IS NULL THEN 'UNKNOWN_LEGACY'
    WHEN least(liq_up_atr, liq_dn_atr) < 0.5 THEN 'liq_lt_0_5'
    WHEN least(liq_up_atr, liq_dn_atr) < 1.0 THEN 'liq_0_5_1_0'
    WHEN least(liq_up_atr, liq_dn_atr) < 2.0 THEN 'liq_1_0_2_0'
    ELSE 'liq_ge_2_0'
  END AS liq_bucket,
  count(*) AS resolved,
  count(*) FILTER (WHERE result_r>0) AS positive,
  round(avg(result_r),4) AS avg_r,
  round(sum(result_r),4) AS sum_r,
  round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
GROUP BY 1;
