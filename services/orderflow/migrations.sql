-- Schema Order Flow crypto (Postgres). Applique automatiquement par storage.connect(),
-- fourni ici pour reference / application manuelle. Prefixe crypto_ (isole du trading OMNI).

CREATE TABLE IF NOT EXISTS crypto_orderflow_candles (
  exchange text NOT NULL,
  symbol   text NOT NULL,
  ts       bigint NOT NULL,               -- debut de bougie (ms epoch)
  open double precision, high double precision, low double precision, close double precision,
  volume double precision,
  delta  double precision,                -- volume achats agressifs - ventes agressives
  cvd    double precision,                -- cumulative volume delta au moment de la cloture
  PRIMARY KEY (exchange, symbol, ts)
);
CREATE INDEX IF NOT EXISTS ix_cof_candles_sym_ts ON crypto_orderflow_candles(symbol, ts DESC);

CREATE TABLE IF NOT EXISTS crypto_orderflow_alerts (
  id bigserial PRIMARY KEY,
  exchange text, symbol text, ts bigint,
  type text, price double precision, value double precision, threshold double precision,
  message text, confidence double precision,
  created_at timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_cof_alerts_sym_ts ON crypto_orderflow_alerts(symbol, ts DESC);

-- Extensions prevues (adaptateurs futures) :
--   crypto_liquidity_levels, crypto_orderbook_snapshots, crypto_orderflow_settings
