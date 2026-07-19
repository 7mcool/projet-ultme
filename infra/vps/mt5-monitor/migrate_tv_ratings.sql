-- migrate_tv_ratings.sql — 2026-07-15 (equivalent TC vps-natif, MESURE SEULE)
-- Notes techniques TradingView (Recommend.All en [-1;+1]) snapshotees 1x/heure a :58.
-- PRE-ENREGISTRE (avant toute donnee) : TV_ALIGNED = signe(rec_h1) concorde avec dir
-- ET |rec_h1| >= 0.10 (bande "buy/sell" officielle TV) ; TV_STRONG >= 0.50.
-- Verdict a n>=300 signaux resolus joints — decision seulement la, pas avant.
-- Idempotent : IF NOT EXISTS / CREATE OR REPLACE.

CREATE TABLE IF NOT EXISTS tv_ratings (
  id         bigserial PRIMARY KEY,
  ts         timestamptz NOT NULL DEFAULT now(),
  symbol     text NOT NULL,          -- symbole MT5 (suffixe m)
  tv_symbol  text NOT NULL,          -- source TradingView (OANDA:/TVC:/COINBASE:)
  rec_h1     numeric,                -- Recommend.All|60
  rec_h4     numeric,                -- Recommend.All|240
  rec_d      numeric                 -- Recommend.All (daily)
);
CREATE INDEX IF NOT EXISTS idx_tv_ratings_sym_ts ON tv_ratings(symbol, ts DESC);

-- Jointure signal shadow <-> derniere note TV anterieure (fenetre 2h max).
-- signal_dt est en texte 'YYYY.MM.DD HH:MM' HEURE SERVEUR MT5 (UTC+0 constate) :
-- on le parse en timestamptz UTC pour la comparaison.
CREATE OR REPLACE VIEW v_shadow_tv AS
WITH sig AS (
  SELECT signal_id, symbol, dir, status, result_r, signal_dt,
         to_timestamp(signal_dt, 'YYYY.MM.DD HH24:MI') AT TIME ZONE 'UTC' AS sig_ts
  FROM shadow_outcomes
  WHERE substring(signal_dt,1,10) >= '2026.07.15'      -- serie neuve, aucune retro-jointure
)
SELECT s.*, r.rec_h1, r.rec_h4, r.rec_d, r.ts AS tv_ts,
  CASE
    WHEN r.rec_h1 IS NULL THEN 'TV_MISSING'
    WHEN abs(r.rec_h1) < 0.10 THEN 'TV_NEUTRAL'
    WHEN r.rec_h1 * (CASE WHEN s.dir='BUY' THEN 1 ELSE -1 END) > 0 THEN
      CASE WHEN abs(r.rec_h1) >= 0.50 THEN 'TV_STRONG_ALIGNED' ELSE 'TV_ALIGNED' END
    ELSE
      CASE WHEN abs(r.rec_h1) >= 0.50 THEN 'TV_STRONG_CONTRA' ELSE 'TV_CONTRA' END
  END AS tv_alignment
FROM sig s
LEFT JOIN LATERAL (
  SELECT rec_h1, rec_h4, rec_d, ts FROM tv_ratings r
  WHERE r.symbol = s.symbol AND r.ts <= s.sig_ts AND r.ts > s.sig_ts - interval '2 hours'
  ORDER BY r.ts DESC LIMIT 1
) r ON true;

-- KPI par alignement TV (resolus seulement)
CREATE OR REPLACE VIEW v_shadow_kpi_by_tv AS
SELECT tv_alignment,
  count(*) AS n,
  round(sum(result_r),2) AS sum_r,
  round(avg(result_r),4) AS avg_r,
  round(sum(result_r) FILTER (WHERE result_r>0)/nullif(-sum(result_r) FILTER (WHERE result_r<0),0),3) AS pf,
  round(100.0*count(*) FILTER (WHERE result_r>0)/count(*),1) AS win_pct
FROM v_shadow_tv
WHERE status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR')
GROUP BY tv_alignment ORDER BY tv_alignment;
