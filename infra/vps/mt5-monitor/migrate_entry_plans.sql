-- migrate_entry_plans.sql — 2026-07-06
-- Plans d'entree A/B/C (EA >= 2.12) : le plan A reste porte par les colonnes existantes
-- (entry/sl/tp/status/result_r/...). Les plans B et C (ordres limites pullback ATR,
-- cles planB_*/planC_*/plan_exp dans ea_context) recoivent leurs propres colonnes b_*/c_*
-- + plan_exp (fenetre de fill en bougies H1, defaut EA = 6 ; NULL si cle absente —
-- le resolveur applique coalesce(plan_exp,6)).
--
-- Idempotent / rejouable : ADD COLUMN IF NOT EXISTS + CREATE OR REPLACE VIEW, aucun DROP.
-- Prerequis : migrate_shadow_outcomes.sql applique (table shadow_outcomes).
-- ATTENTION : ce fichier ne touche PAS a v_shadow_resolved (propriete de
-- migrate_smc_views3.sql — regle de rejeu du projet). La vue ci-dessous lit
-- shadow_outcomes directement : le rejeu de migrate_shadow_outcomes.sql
-- (DROP VIEW ... CASCADE sur v_shadow_resolved & co) ne la supprime donc pas.
--
-- Statuts b_status / c_status (contrat A/B/C) :
--   NULL                 : pas de plan (signal pre-2.12, cles absentes de ea_context)
--   'PENDING_FILL'       : plan seede, limite pas encore touchee
--   'CANCELLED'          : jamais rempli dans plan_exp bougies H1 (x_result_r = NULL, pas 0 ;
--                          le 0-par-signal se calcule dans la vue via avg_r_per_signal)
--   'TP_HIT' / 'SL_HIT'  : rempli puis premier-touche TP/SL sur M1 apres le fill
--   'EXPIRED'            : rempli mais ni TP ni SL dans l'horizon global (result = close_r)
--   'PENDING_MORE_BARS'  : bougies M1 insuffisantes pour conclure (repris au cycle suivant)
--   'NO_PRICE_DATA'      : pas de donnees M1 disponibles
--   'AMBIGUOUS_FILL_BAR' : la bougie M1 de fill touche aussi TP ET SL (non mesurable)

-- ==== Plan B ====
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_entry numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_sl numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_tp numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_status text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_fill_dt timestamptz;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_bars_to_fill integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_result_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_mfe_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS b_mae_r numeric;

-- ==== Plan C ====
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_entry numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_sl numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_tp numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_status text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_fill_dt timestamptz;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_bars_to_fill integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_result_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_mfe_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS c_mae_r numeric;

-- ==== Plan D (EA >= 2.14) : ordre STOP en cassure (+BreakoutATR_D x ATR au-dela de
-- l'entree A), miroir exact du plan B (limit pullback). Fill inverse : BUY high>=entry. ====
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_entry numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_sl numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_tp numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_status text;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_fill_dt timestamptz;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_bars_to_fill integer;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_result_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_mfe_r numeric;
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS d_mae_r numeric;

-- ==== Commun ====
ALTER TABLE shadow_outcomes ADD COLUMN IF NOT EXISTS plan_exp integer;

-- Index pour le resolveur (scan des plans a traiter), meme style que idx_shadow_outcomes_status.
CREATE INDEX IF NOT EXISTS idx_shadow_outcomes_b_status ON shadow_outcomes(b_status);
CREATE INDEX IF NOT EXISTS idx_shadow_outcomes_c_status ON shadow_outcomes(c_status);
CREATE INDEX IF NOT EXISTS idx_shadow_outcomes_d_status ON shadow_outcomes(d_status);

-- ============================================================================
-- v_shadow_kpi_by_entry_plan : comparaison A vs B vs C — toujours 3 lignes
-- (VALUES + LEFT JOIN), meme s'il n'existe encore aucun plan B/C seede.
--   signals          : plans existants (PLAN_A = count(*) de tous les signaux ;
--                      PLAN_B/C = lignes avec x_entry non NULL)
--   filled           : PLAN_A = resolus (TP_HIT/SL_HIT/EXPIRED/BOTH_HIT_SAME_BAR) ;
--                      PLAN_B/C = TP_HIT/SL_HIT/EXPIRED/AMBIGUOUS_FILL_BAR
--   fill_rate_pct    : 100*filled/signals
--   positive         : result_r > 0, FILTER (WHERE is_filled)
--   avg_r_per_fill   : avg(result_r) FILTER (WHERE is_filled) — exclut CANCELLED/pending/
--                      ambigus, y compris le result_r PROVISOIRE (mark-to-market) que le
--                      resolveur ecrit sur les PENDING_MORE_BARS du plan A
--   sum_r / pf_r     : memes filtres is_filled + meme convention d'arrondi que les autres
--                      vues KPI du projet
--   avg_r_per_signal : sum_r / signals — un CANCELLED vaut 0 dans CETTE metrique seulement
--                      (cout d'opportunite d'un plan jamais rempli)
-- ============================================================================
CREATE OR REPLACE VIEW v_shadow_kpi_by_entry_plan AS
WITH plan_rows AS (
  SELECT
    'PLAN_A' AS entry_plan,
    status,
    result_r,
    (status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR')) AS is_filled,
    TRUE AS is_touched  -- plan A = entree au marche : toujours touche au signal
  FROM shadow_outcomes
  UNION ALL
  SELECT
    'PLAN_B',
    b_status,
    b_result_r,
    (b_status IN ('TP_HIT','SL_HIT','EXPIRED','AMBIGUOUS_FILL_BAR')),
    (b_fill_dt IS NOT NULL)  -- limite touchee (fill simule), meme si pas encore resolue
  FROM shadow_outcomes
  WHERE b_entry IS NOT NULL
  UNION ALL
  SELECT
    'PLAN_C',
    c_status,
    c_result_r,
    (c_status IN ('TP_HIT','SL_HIT','EXPIRED','AMBIGUOUS_FILL_BAR')),
    (c_fill_dt IS NOT NULL)
  FROM shadow_outcomes
  WHERE c_entry IS NOT NULL
  UNION ALL
  SELECT
    'PLAN_D',
    d_status,
    d_result_r,
    (d_status IN ('TP_HIT','SL_HIT','EXPIRED','AMBIGUOUS_FILL_BAR')),
    (d_fill_dt IS NOT NULL)  -- stop touche (cassure simulee), meme si pas encore resolu
  FROM shadow_outcomes
  WHERE d_entry IS NOT NULL
),
agg AS (
  SELECT
    entry_plan,
    count(*) AS signals,
    count(*) FILTER (WHERE is_filled) AS filled,
    round(100.0 * (count(*) FILTER (WHERE is_filled))::numeric / nullif(count(*),0), 2) AS fill_rate_pct,
    count(*) FILTER (WHERE is_filled AND result_r > 0) AS positive,
    round(avg(result_r) FILTER (WHERE is_filled), 4) AS avg_r_per_fill,
    round(sum(result_r) FILTER (WHERE is_filled), 4) AS sum_r,
    round((sum(result_r) FILTER (WHERE is_filled AND result_r>0)) / nullif(-sum(result_r) FILTER (WHERE is_filled AND result_r<0),0), 3) AS pf_r,
    round(coalesce(sum(result_r) FILTER (WHERE is_filled),0) / nullif(count(*),0), 4) AS avg_r_per_signal,
    count(*) FILTER (WHERE is_touched) AS touched
  FROM plan_rows
  GROUP BY entry_plan
)
SELECT
  p.entry_plan,
  coalesce(a.signals, 0) AS signals,
  coalesce(a.filled, 0) AS filled,
  a.fill_rate_pct,
  coalesce(a.positive, 0) AS positive,
  a.avg_r_per_fill,
  a.sum_r,
  a.pf_r,
  a.avg_r_per_signal,
  coalesce(a.touched, 0) AS touched
FROM (VALUES ('PLAN_A'),('PLAN_B'),('PLAN_C'),('PLAN_D')) AS p(entry_plan)
LEFT JOIN agg a ON a.entry_plan = p.entry_plan
ORDER BY p.entry_plan;
