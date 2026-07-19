-- migrate_smc_views2.sql - 2026-07-06
-- Vues d'analyse supplementaires issues de la lecture des articles MQL5 (deltas mesure n.1 et n.3).
-- Idempotent. Depend de v_shadow_resolved (migrate_smc_views.sql) qui expose ob_ctx, ote, amd,
-- regime, setup_family, result_r, status.

-- Delta 1 : croisement Order Block x OTE (l'article 22526 ne trade l'OB que si retracement >= 61.8%,
-- c'est-a-dire OB∩OTE ; ici on MESURE les 4 cas au lieu d'imposer la regle).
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
