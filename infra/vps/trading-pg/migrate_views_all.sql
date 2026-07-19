-- migrate_views_all.sql - fichier de CONVERGENCE des vues (genere 2026-07-06)
-- Applique a CHAQUE cycle horaire par shadow_outcomes_seed.sh : recree v_shadow_resolved (v3,
-- definition canonique) puis TOUTES les vues KPI dependantes. Idempotent, auto-cicatrisant.
-- Ordre impose : views3 (resolved + htf_bias/fvg_size) -> vues KPI de views.sql -> views2.
-- NE PAS ajouter de DROP CASCADE ici.
-- migrate_smc_views3.sql â€” 2026-07-06
-- Nouveaux champs SMC v3 journalises par l'EA dans ea_context :
--   htf_bias=UP|DOWN|FLAT|NA, fvg_size_atr=<num ou ->, fvg_pen=<num ou ->, ob_age=<int ou ->
-- (fvg_mit passe a 0|1|2 : deja extrait par la definition existante, rien a changer ici).
--
-- Idempotent / rejouable. Prerequis : migrate_shadow_outcomes.sql + migrate_smc_views.sql appliques.
-- ATTENTION ordre de rejeu : si migrate_shadow_outcomes.sql est rejoue (DROP VIEW ... CASCADE qui
-- supprime v_shadow_resolved), rejouer migrate_smc_views.sql puis migrate_smc_views2.sql PUIS ce fichier.
--
-- Signaux legacy (cles absentes de ea_context) : regexp_match() renvoie NULL, rien ne casse ;
-- valeur '-' (cle logguee mais non applicable, ex. pas de FVG) : NULLIF(x,'-') => NULL aussi.
-- Les vues KPI regroupent ces NULL via COALESCE ('UNKNOWN_LEGACY') ou bucket dedie ('UNKNOWN').

-- Les vues KPI ci-dessous sont des feuilles (rien n'en depend) : drop + recreate pour rester
-- rejouable meme si leurs colonnes evoluent. CASCADE = meme convention que migrate_smc_views.sql.
DROP VIEW IF EXISTS
  v_shadow_kpi_by_htf_bias,
  v_shadow_kpi_by_fvg_size
CASCADE;

-- ============================================================================
-- v_shadow_resolved : definition de migrate_smc_views.sql reprise A L'IDENTIQUE,
-- avec les 4 nouveaux champs v3 AJOUTES EN FIN de liste (obligatoire pour que
-- CREATE OR REPLACE passe sans casser les vues dependantes existantes :
-- memes colonnes dans le meme ordre, ajouts en queue uniquement).
-- NB : fvg_mit (desormais 0|1|2) est deja extrait plus bas (ne pas dupliquer).
-- ============================================================================
CREATE OR REPLACE VIEW v_shadow_resolved AS
SELECT
  -- Contrat de colonnes explicite : ne jamais remettre SELECT * ici. Les plans
  -- ajoutes a shadow_outcomes doivent rester en queue de vue, sinon PostgreSQL
  -- interprete le decalage comme un renommage des colonnes calculees existantes.
  signal_id,
  account,
  ea,
  symbol,
  tf,
  session,
  signal_dt,
  signal_ingest,
  dir,
  entry,
  sl,
  tp,
  lot,
  risk_pct,
  spread,
  atr,
  regime,
  tc_status,
  ai_status,
  news_status,
  macro_status,
  tc_score,
  tc_conf,
  tc_reason,
  ai_verdict,
  ai_note,
  ai_risque,
  ai_reason,
  news_flag,
  news_events,
  ea_context,
  status,
  status_reason,
  horizon_bars,
  hit,
  hit_dt,
  bars_to_hit,
  result_r,
  mfe_r,
  mae_r,
  created_at,
  updated_at,
  observed_bars,
  resolver_tf,
  last_close,
  close_r,
  price_source,
  resolved_at,
  hit_1h,
  r_1h,
  mfe_1h,
  mae_1h,
  close_1h,
  bars_1h,
  hit_3h,
  r_3h,
  mfe_3h,
  mae_3h,
  close_3h,
  bars_3h,
  hit_6h,
  r_6h,
  mfe_6h,
  mae_6h,
  close_6h,
  bars_6h,
  hit_12h,
  r_12h,
  mfe_12h,
  mae_12h,
  close_12h,
  bars_12h,
  hit_24h,
  r_24h,
  mfe_24h,
  mae_24h,
  close_24h,
  bars_24h,
  b_entry,
  b_sl,
  b_tp,
  b_status,
  b_fill_dt,
  b_bars_to_fill,
  b_result_r,
  b_mfe_r,
  b_mae_r,
  c_entry,
  c_sl,
  c_tp,
  c_status,
  c_fill_dt,
  c_bars_to_fill,
  c_result_r,
  c_mfe_r,
  c_mae_r,
  plan_exp,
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
  substring(coalesce(ea_context,'') from 'asia_break=([^ ]+)') AS asia_break,
  -- ==== Nouveaux champs SMC v3 (NULL si cle absente => legacy ; '-' => NULL via NULLIF) ====
  (regexp_match(ea_context, 'htf_bias=([^ ]+)'))[1] AS htf_bias,
  NULLIF((regexp_match(ea_context, 'fvg_size_atr=([^ ]+)'))[1], '-')::numeric AS fvg_size_atr,
  NULLIF((regexp_match(ea_context, 'fvg_pen=([^ ]+)'))[1], '-')::numeric AS fvg_pen,
  NULLIF((regexp_match(ea_context, 'ob_age=([^ ]+)'))[1], '-')::integer AS ob_age,
  -- Plan D ajoute en queue pour preserver l'ordre historique de la vue.
  d_entry,
  d_sl,
  d_tp,
  d_status,
  d_fill_dt,
  d_bars_to_fill,
  d_result_r,
  d_mfe_r,
  d_mae_r
FROM shadow_outcomes
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED')
  AND result_r IS NOT NULL;

-- ============================================================================
-- Vues KPI v3 â€” memes colonnes/style que les vues by_* de migrate_smc_views.sql
-- (resolved, positive, avg_r, sum_r, pf_r). Le filtre resolus est deja porte par
-- v_shadow_resolved ; il est repete ici explicitement (ceinture + bretelles,
-- comme dans migrate_smc_views2.sql).
-- ============================================================================

-- Groupes : UP / DOWN / FLAT / NA (valeur logguee par l'EA, groupe distinct)
-- + UNKNOWN_LEGACY (cle absente => NULL => COALESCE).
CREATE OR REPLACE VIEW v_shadow_kpi_by_htf_bias AS
SELECT coalesce(htf_bias,'UNKNOWN_LEGACY') AS htf_bias,
       count(*) AS resolved, count(*) FILTER (WHERE result_r>0) AS positive,
       round(avg(result_r),4) AS avg_r, round(sum(result_r),4) AS sum_r,
       round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r IS NOT NULL
GROUP BY coalesce(htf_bias,'UNKNOWN_LEGACY');

-- Buckets sur la taille du FVG en ATR. Le bucket 'UNKNOWN' regroupe cle absente
-- (legacy) ET valeur '-' (pas de FVG applicable) â€” indistinguables ici ; croiser
-- avec la colonne fvg (Y/N) de v_shadow_resolved si la distinction importe.
CREATE OR REPLACE VIEW v_shadow_kpi_by_fvg_size AS
SELECT
  CASE
    WHEN fvg_size_atr IS NULL THEN 'UNKNOWN'
    WHEN fvg_size_atr < 0.5 THEN 'fvg_lt_0_5'
    WHEN fvg_size_atr < 1.0 THEN 'fvg_0_5_1_0'
    WHEN fvg_size_atr < 2.0 THEN 'fvg_1_0_2_0'
    ELSE 'fvg_ge_2_0'
  END AS fvg_size_bucket,
  count(*) AS resolved,
  count(*) FILTER (WHERE result_r>0) AS positive,
  round(avg(result_r),4) AS avg_r,
  round(sum(result_r),4) AS sum_r,
  round((sum(result_r) FILTER (WHERE result_r>0)) / nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf_r
FROM v_shadow_resolved
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r IS NOT NULL
GROUP BY 1;


-- ===== Vues KPI (extraites de migrate_smc_views.sql, sans v_shadow_resolved) =====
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

-- ===== Vues croisees (migrate_smc_views2.sql) =====
-- migrate_smc_views2.sql - 2026-07-06
-- Vues d'analyse supplementaires issues de la lecture des articles MQL5 (deltas mesure n.1 et n.3).
-- Idempotent. Depend de v_shadow_resolved (migrate_smc_views.sql) qui expose ob_ctx, ote, amd,
-- regime, setup_family, result_r, status.

-- Delta 1 : croisement Order Block x OTE (l'article 22526 ne trade l'OB que si retracement >= 61.8%,
-- c'est-a-dire OBâˆ©OTE ; ici on MESURE les 4 cas au lieu d'imposer la regle).
CREATE OR REPLACE VIEW v_shadow_kpi_by_ob_ote AS
SELECT
  CASE
    WHEN COALESCE(ob_ctx,'') NOT IN ('Y','N') THEN 'UNKNOWN_LEGACY'
    WHEN ob_ctx='Y' AND ote='Y' THEN 'OB_ET_OTE'
    WHEN ob_ctx='Y'             THEN 'OB_SEUL'
    WHEN ote='Y'                THEN 'OTE_SEUL'
    ELSE 'AUCUN'
  END AS ob_ote,
  count(*) AS resolved,
  count(*) FILTER (WHERE result_r > 0) AS positive,
  round(avg(result_r)::numeric, 4) AS avg_r,
  round(sum(result_r)::numeric, 4) AS sum_r,
  CASE WHEN abs(sum(CASE WHEN result_r < 0 THEN result_r ELSE 0 END)) > 0
       THEN round((sum(CASE WHEN result_r > 0 THEN result_r ELSE 0 END)
             / abs(sum(CASE WHEN result_r < 0 THEN result_r ELSE 0 END)))::numeric, 3)
       ELSE NULL END AS pf_r
FROM v_shadow_resolved
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r IS NOT NULL
GROUP BY 1
ORDER BY sum_r DESC;

-- Delta 3 : test de l'hypothese ASMA (article 20414) "OB performe en regime neutre, structure en
-- tendance, FVG en breakout" -> on croise regime OMNI x famille de setup, sans rien implementer.
CREATE OR REPLACE VIEW v_shadow_kpi_by_regime_setup AS
SELECT
  COALESCE(NULLIF(regime,''),'UNKNOWN_LEGACY') AS regime,
  COALESCE(NULLIF(setup_family,''),'UNKNOWN_LEGACY') AS setup_family,
  count(*) AS resolved,
  count(*) FILTER (WHERE result_r > 0) AS positive,
  round(avg(result_r)::numeric, 4) AS avg_r,
  round(sum(result_r)::numeric, 4) AS sum_r,
  CASE WHEN abs(sum(CASE WHEN result_r < 0 THEN result_r ELSE 0 END)) > 0
       THEN round((sum(CASE WHEN result_r > 0 THEN result_r ELSE 0 END)
             / abs(sum(CASE WHEN result_r < 0 THEN result_r ELSE 0 END)))::numeric, 3)
       ELSE NULL END AS pf_r
FROM v_shadow_resolved
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r IS NOT NULL
GROUP BY 1, 2
ORDER BY 1, sum_r DESC;

-- Croisement AMD x sens (bonus mesure : "distribution favorise le sens de la tendance ?")
CREATE OR REPLACE VIEW v_shadow_kpi_by_amd_dir AS
SELECT
  COALESCE(NULLIF(amd,''),'UNKNOWN_LEGACY') AS amd,
  dir,
  count(*) AS resolved,
  count(*) FILTER (WHERE result_r > 0) AS positive,
  round(avg(result_r)::numeric, 4) AS avg_r,
  round(sum(result_r)::numeric, 4) AS sum_r
FROM v_shadow_resolved
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED') AND result_r IS NOT NULL
GROUP BY 1, 2
ORDER BY 1, 2;
