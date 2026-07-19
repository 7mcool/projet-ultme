-- Schema minimal observabilite (trading-pg). Table plate + vue KPI. Idempotent.
CREATE TABLE IF NOT EXISTS forward_trades (
  id          bigserial PRIMARY KEY,
  ingest_at   timestamptz DEFAULT now(),
  account     text,
  ea          text,                 -- 'CHOCH' | 'AGT' (selon le journal source)
  dt          text,                 -- DateTime brut du journal (col1)
  symbol      text,
  tf          text,
  session     text,
  dir         text,
  reason      text,                 -- ENTER_BUY / ENTER_SELL / CLOSE / BLOCK_*
  exit_reason text,
  entry       numeric,
  sl          numeric,
  tp          numeric,
  lot         numeric,
  risk_pct    numeric,
  spread      numeric,
  atr         numeric,
  profit      numeric,
  exit_price  numeric,
  ea_context  text,
  ai_verdict  text,
  ai_note     numeric,
  ai_risque   text,
  ai_reason   text,
  news_flag   text,
  news_events text,
  row_hash    text UNIQUE           -- idempotence (journal cumulatif relu en boucle)
);

CREATE OR REPLACE VIEW v_forward_kpi AS
SELECT ea, symbol,
       count(*) FILTER (WHERE reason LIKE 'ENTER%')                          AS signals,
       count(*) FILTER (WHERE reason = 'CLOSE')                              AS closed,
       round(100.0*count(*) FILTER (WHERE reason='CLOSE' AND profit>0)
             / NULLIF(count(*) FILTER (WHERE reason='CLOSE'),0), 1)          AS win_pct,
       round(sum(profit) FILTER (WHERE reason='CLOSE'), 2)                   AS net,
       round( sum(profit) FILTER (WHERE reason='CLOSE' AND profit>0)
            / NULLIF(-sum(profit) FILTER (WHERE reason='CLOSE' AND profit<0),0), 2) AS pf
FROM forward_trades
GROUP BY ea, symbol
ORDER BY ea, symbol;
