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

-- Etat order-flow crypto courant (lu par le cerveau strategie pour la confirmation au POI).
CREATE TABLE IF NOT EXISTS crypto_of_state (
  exchange text, symbol text PRIMARY KEY, score int,
  delta double precision, cvd double precision, price double precision,
  absorption_buy double precision DEFAULT 0, absorption_sell double precision DEFAULT 0,
  poc double precision, val double precision, vah double precision,
  ts bigint, updated_at timestamptz DEFAULT now()
);

-- OBSERVATION futures (SHADOW only) : OI / funding / liquidations. Ne pilote aucune decision.
CREATE TABLE IF NOT EXISTS crypto_futures_obs (
  symbol text PRIMARY KEY, mark double precision, funding double precision, next_funding_ts bigint,
  open_interest double precision, oi_ts bigint,
  last_liq_side text, last_liq_qty double precision, last_liq_price double precision, last_liq_ts bigint,
  liq_buy_qty double precision DEFAULT 0, liq_sell_qty double precision DEFAULT 0,
  updated_at timestamptz DEFAULT now()
);

-- Points d'interet (zones) cartographies par le cerveau zone-based (mesure shadow POI).
CREATE TABLE IF NOT EXISTS omni_poi (
  zone_id text PRIMARY KEY, symbol text, instrument_class text, tf text,
  kind text, side text, proximal double precision, distal double precision,
  impulse_hi double precision, impulse_lo double precision,
  has_fvg boolean, broke_opposite boolean, swept boolean,
  pd_side text, fib_pos double precision, bias_d1 text, bias_h4 text,
  mitigations int DEFAULT 0, armed boolean DEFAULT false,
  confirm_mode text, confirm_score double precision,
  vp_poc double precision, vp_val double precision, vp_vah double precision, absorption double precision,
  status text, created_ts bigint, expiry_ts bigint, updated_at timestamptz DEFAULT now()
);

-- Setups armes (mesure shadow de l'esperance par instrument). Resolus par
-- infra/vps/mt5-monitor/omni_setups_resolve.sh -> remplit status/result_r/mfe_r/mae_r/resolved_at.
CREATE TABLE IF NOT EXISTS omni_setups (
  setup_id text, created_at timestamptz DEFAULT now(), signal_dt timestamptz,
  symbol text, instrument_class text, zone_id text, tf text, kind text, side text, dir text,
  bias_d1 text, bias_h4 text, pd_side text, fib_pos double precision, swept boolean,
  entry double precision, sl double precision, tp double precision, rr double precision, atr double precision,
  risk_pct double precision, confirm_mode text, confirm_score double precision,
  guard_reason text, fingerprint text, tag text DEFAULT 'SHADOW démo — non prouvé',
  shadow jsonb,
  -- ⚠️ COLONNES MORTES (constate le 29/07) : jamais ecrites, jamais lues, NULL partout. Le VRAI lien
  -- setup <-> ticket broker est `omni_trades.setup_row_id` -> `omni_setups.id`. Ne pas lire leur NULL
  -- comme un lien manquant. Conservees (un DROP sur la base de mesure vivante est irreversible).
  ea_ticket bigint, forward_trade_id bigint,
  status text DEFAULT 'PENDING_FILL', fill_dt timestamptz,
  result_r double precision, mfe_r double precision, mae_r double precision,
  resolved_at timestamptz, updated_at timestamptz DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_omni_setup_fp_day
  ON omni_setups(fingerprint, date_trunc('day', (coalesce(signal_dt, created_at)) AT TIME ZONE 'UTC'));
CREATE INDEX IF NOT EXISTS ix_omni_setups_sym ON omni_setups(symbol, created_at DESC);

-- Ledger des trades REELS du systeme zone (OMNI v2), keyed par position_id (join ENTER<->EXIT).
CREATE TABLE IF NOT EXISTS omni_trades (
  position_id bigint PRIMARY KEY, symbol text, dir text,
  entry double precision, sl double precision, tp double precision,
  opened_at timestamptz DEFAULT now(),
  exit_price double precision, result_r double precision, profit double precision,
  closed_at timestamptz, status text DEFAULT 'OPEN'
);
CREATE INDEX IF NOT EXISTS ix_omni_trades_closed ON omni_trades(closed_at DESC) WHERE status='CLOSED';

-- Decisions HUMAINES prises depuis Telegram sur un signal d'etude (prendre/modifier/ignorer).
-- Alimentee par le cerveau qui ingere tg_bridge/HUMAN_DECISIONS.jsonl ecrit par le bot.
CREATE TABLE IF NOT EXISTS omni_human_decisions (
  id bigserial PRIMARY KEY, ts bigint, uid bigint, token text, zone_id text, symbol text,
  decision text, entry double precision, sl double precision, tp double precision, risk double precision,
  orig_entry double precision, orig_sl double precision, orig_tp double precision,
  result text, created_at timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_omni_human_dec_zone ON omni_human_decisions(zone_id, ts DESC);

-- Extensions prevues (adaptateurs futures) :
--   crypto_liquidity_levels, crypto_orderbook_snapshots, crypto_orderflow_settings
