"""Persistance Postgres (optionnelle) : bougies order flow + alertes. Vide = calcul en memoire seulement."""
from __future__ import annotations

import json
import logging

from .config import settings

log = logging.getLogger("orderflow.storage")

DDL = """
CREATE TABLE IF NOT EXISTS crypto_orderflow_candles (
  exchange text NOT NULL, symbol text NOT NULL, ts bigint NOT NULL,
  open double precision, high double precision, low double precision, close double precision,
  volume double precision, delta double precision, cvd double precision,
  PRIMARY KEY (exchange, symbol, ts)
);
CREATE INDEX IF NOT EXISTS ix_cof_candles_sym_ts ON crypto_orderflow_candles(symbol, ts DESC);
CREATE TABLE IF NOT EXISTS crypto_orderflow_alerts (
  id bigserial PRIMARY KEY, exchange text, symbol text, ts bigint,
  type text, price double precision, value double precision, threshold double precision,
  message text, confidence double precision, created_at timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_cof_alerts_sym_ts ON crypto_orderflow_alerts(symbol, ts DESC);

-- État order-flow crypto courant (lu par le cerveau stratégie pour la confirmation au POI).
CREATE TABLE IF NOT EXISTS crypto_of_state (
  exchange text, symbol text PRIMARY KEY, score int,
  delta double precision, cvd double precision, price double precision,
  absorption_buy double precision DEFAULT 0, absorption_sell double precision DEFAULT 0,
  poc double precision, val double precision, vah double precision,
  ts bigint, updated_at timestamptz DEFAULT now()
);

-- OBSERVATION futures (SHADOW only, ne pilote aucune décision) : OI / funding / liquidations.
CREATE TABLE IF NOT EXISTS crypto_futures_obs (
  symbol text PRIMARY KEY, mark double precision, funding double precision, next_funding_ts bigint,
  open_interest double precision, oi_ts bigint,
  last_liq_side text, last_liq_qty double precision, last_liq_price double precision, last_liq_ts bigint,
  liq_buy_qty double precision DEFAULT 0, liq_sell_qty double precision DEFAULT 0,
  updated_at timestamptz DEFAULT now()
);

-- Points d'intérêt (zones) cartographiés par le cerveau zone-based.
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

-- Setups armés (mesure shadow de l'espérance par instrument).
CREATE TABLE IF NOT EXISTS omni_setups (
  id bigserial PRIMARY KEY, setup_id text, created_at timestamptz DEFAULT now(), signal_dt timestamptz,
  symbol text, instrument_class text, zone_id text, tf text, kind text, side text, dir text,
  bias_d1 text, bias_h4 text, pd_side text, fib_pos double precision, swept boolean,
  entry double precision, sl double precision, tp double precision, rr double precision, atr double precision,
  risk_pct double precision, confirm_mode text, confirm_score double precision,
  guard_reason text, fingerprint text, tag text DEFAULT 'SHADOW démo — non prouvé',
  shadow jsonb,
  variant_results jsonb,
  ai_shadow jsonb, ai_model text,
  ai_requested_at timestamptz, ai_completed_at timestamptz,
  -- ⚠️ COLONNES MORTES (constate le 29/07). Rien ne les ECRIT, rien ne les LIT : NULL sur les 2458
  -- lignes. Vestiges du design legacy. NE PAS conclure d'un `ea_ticket IS NULL` que le lien entre un
  -- setup et son ticket broker manque — ce serait faux, et ca m'a fait annoncer un trou de mesure
  -- inexistant. LE VRAI LIEN est `omni_trades.setup_row_id` -> `omni_setups.id` : 73/73 des trades
  -- reels y sont rattaches, un rattrapage recupere meme les orphelins (voir la requete plus bas), et
  -- le juge lit deja le resultat REEL par cette jointure (`brick_verdicts`). Conservees plutot que
  -- supprimees : un DROP COLUMN sur la base de mesure vivante est irreversible et n'apporte rien.
  ea_ticket bigint, forward_trade_id bigint,
  status text DEFAULT 'PENDING_FILL', fill_dt timestamptz,
  result_r double precision, mfe_r double precision, mae_r double precision,
  mark_r double precision, observed_bars int, resolver_tf text,
  lifecycle_reason text, lifecycle_closed_at timestamptz,
  resolved_at timestamptz, updated_at timestamptz DEFAULT now()
);
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS id bigserial;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS lifecycle_reason text;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS lifecycle_closed_at timestamptz;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS variant_results jsonb;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS ai_shadow jsonb;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS ai_model text;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS ai_requested_at timestamptz;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS ai_completed_at timestamptz;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS mark_r double precision;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS observed_bars int;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS resolver_tf text;
-- AUDIT DES STOPS (cours) : meilleur gain atteint APRÈS que le stop ait été touché, en R.
-- NULL = non mesuré (résolution ancienne ou résolveur externe) → verdict « inconnu », jamais 0.
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS post_sl_mfe_r double precision;
-- RÉ-ARMEMENT (21/07) : un setup annulé puis ré-armé LE MÊME JOUR ne peut pas mettre sa ligne à
-- jour (ON CONFLICT DO NOTHING, voulu : cette ligne est l'observation que le résolveur mesure).
-- Elle restait donc figée sur le premier plan du jour — au point qu'une position OUVERTE pouvait
-- avoir un setup marqué CANCELLED, avec d'autres SL/TP. On note le plan réellement armé À CÔTÉ.
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS plan_courant jsonb;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS rearmements_n int;
-- CONTREFACTUEL DES ORDRES JAMAIS REMPLIS (23/07, décision user « on apprend des limites non touchées »).
-- « Et si la limite ANNULÉE avait été laissée à travailler sur sa fenêtre de validité ? ». Mesure
-- SÉPARÉE de result_r — un non-trade n'entre PAS chez le juge PF/espérance (ça fausserait l'edge) —
-- mais elle répond à « nos limites sont-elles bien placées ou trop gourmandes ? » :
--   cf_status TP_HIT = gagnant manqué · SL_HIT/BOTH_HIT_SAME_BAR = perte évitée (tant mieux qu'annulé)
--   NEVER_TOUCHED = le prix n'est jamais venu à l'entrée (limite hors de portée / patience justifiée).
-- cf_result_r = R contrefactuel (NULL pour NEVER_TOUCHED : aucun trade même en le laissant vivre).
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS cf_status text;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS cf_result_r double precision;
ALTER TABLE omni_setups ADD COLUMN IF NOT EXISTS cf_fill_dt timestamptz;
CREATE UNIQUE INDEX IF NOT EXISTS ux_omni_setups_id ON omni_setups(id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_omni_setup_fp_day
  ON omni_setups(fingerprint, date_trunc('day', (coalesce(signal_dt, created_at)) AT TIME ZONE 'UTC'));
CREATE INDEX IF NOT EXISTS ix_omni_setups_sym ON omni_setups(symbol, created_at DESC);

-- LA LEÇON DES ORDRES JAMAIS REMPLIS : que se serait-il passé si on avait laissé travailler la limite ?
-- Lecture directe : NEVER_TOUCHED (patience justifiée) vs TP_HIT (gagnants manqués) vs SL_HIT (pertes évitées).
CREATE OR REPLACE VIEW v_omni_unfilled_cf AS
SELECT
  cf_status,
  count(*)                              AS n,
  round(avg(cf_result_r)::numeric, 3)   AS r_moyen,
  round(sum(cf_result_r)::numeric, 2)   AS r_cumule
FROM omni_setups
WHERE status = 'CANCELLED' AND cf_status IS NOT NULL
GROUP BY cf_status
ORDER BY n DESC;

CREATE OR REPLACE VIEW v_omni_variant_results AS
SELECT
  s.id AS setup_row_id,
  coalesce(s.signal_dt,s.created_at) AS signal_dt,
  s.symbol, s.kind, s.dir, s.tag,
  p.key AS variant_name,
  p.value->>'origin' AS origin,
  p.value->>'direction' AS variant_direction,
  p.value->>'order_kind' AS order_kind,
  nullif(p.value->>'planned_rr','')::double precision AS planned_rr,
  p.value->>'status' AS status,
  nullif(p.value->>'result_r','')::double precision AS result_r,
  nullif(p.value->>'mark_r','')::double precision AS mark_r,
  nullif(p.value->>'mfe_r','')::double precision AS mfe_r,
  nullif(p.value->>'mae_r','')::double precision AS mae_r,
  nullif(p.value->>'observed_bars','')::int AS observed_bars,
  coalesce((p.value->>'final')::boolean,false) AS final,
  s.ai_shadow
FROM omni_setups s
CROSS JOIN LATERAL jsonb_each(coalesce(s.variant_results->'plans','{}'::jsonb)) p;

CREATE OR REPLACE VIEW v_omni_variant_kpi AS
SELECT
  variant_name,
  coalesce(origin,'UNKNOWN') AS origin,
  count(*) AS observed,
  count(*) FILTER (WHERE final) AS final_count,
  count(*) FILTER (WHERE final AND result_r > 0) AS winners,
  avg(result_r) FILTER (WHERE final) AS avg_r,
  sum(result_r) FILTER (WHERE final) AS sum_r,
  sum(result_r) FILTER (WHERE final AND result_r > 0)
    / nullif(abs(sum(result_r) FILTER (WHERE final AND result_r < 0)),0) AS profit_factor,
  avg(mark_r) FILTER (WHERE NOT final AND mark_r IS NOT NULL) AS open_mark_r
FROM v_omni_variant_results
GROUP BY variant_name, coalesce(origin,'UNKNOWN');

-- Ledger des TRADES RÉELS du système zone (OMNI v2), keyed par position_id (join ENTER↔EXIT via ce même id).
-- C'est la base de la MESURE HONNÊTE de v2 : win%/R/PF/équité, indépendante du legacy.
CREATE TABLE IF NOT EXISTS omni_trades (
  position_id bigint PRIMARY KEY, symbol text, dir text,
  entry double precision, sl double precision, tp double precision,
  lot double precision, risk_pct double precision, zone_key text, setup_id text,
  opened_event_ms bigint, opened_at timestamptz DEFAULT now(),
  exit_price double precision, result_r double precision, profit double precision,
  closed_at timestamptz, status text DEFAULT 'OPEN'
);
ALTER TABLE omni_trades ADD COLUMN IF NOT EXISTS lot double precision;
ALTER TABLE omni_trades ADD COLUMN IF NOT EXISTS risk_pct double precision;
ALTER TABLE omni_trades ADD COLUMN IF NOT EXISTS zone_key text;
ALTER TABLE omni_trades ADD COLUMN IF NOT EXISTS setup_id text;
ALTER TABLE omni_trades ADD COLUMN IF NOT EXISTS setup_row_id bigint;
ALTER TABLE omni_trades ADD COLUMN IF NOT EXISTS opened_event_ms bigint;
CREATE INDEX IF NOT EXISTS ix_omni_trades_closed ON omni_trades(closed_at DESC) WHERE status='CLOSED';
CREATE INDEX IF NOT EXISTS ix_omni_trades_setup_row ON omni_trades(setup_row_id)
  WHERE setup_row_id IS NOT NULL;

-- Session du REMPLISSAGE reel, derivee de opened_at UTC avec les memes tranches que Shadow.
-- Elle est calculee : l'historique existant devient mesurable sans migration destructive.
CREATE OR REPLACE VIEW v_omni_live_trade_context AS
SELECT
  t.*,
  CASE
    WHEN extract(hour FROM t.opened_at AT TIME ZONE 'UTC') >= 23
      OR extract(hour FROM t.opened_at AT TIME ZONE 'UTC') < 7 THEN 'asia'
    WHEN extract(hour FROM t.opened_at AT TIME ZONE 'UTC') < 12 THEN 'london'
    WHEN extract(hour FROM t.opened_at AT TIME ZONE 'UTC') < 16 THEN 'overlap'
    ELSE 'newyork'
  END AS fill_session,
  (t.opened_at AT TIME ZONE 'UTC') + interval '1 hour' AS opened_local_gmt1,
  coalesce(s.tf, '?') AS setup_tf,
  coalesce(s.kind, '?') AS setup_kind,
  coalesce(s.shadow->>'engine', 'MAIN') AS setup_engine,
  coalesce(s.shadow->>'scenario',
           CASE WHEN t.setup_id LIKE '%:B' THEN 'B' ELSE 'A' END) AS setup_scenario
FROM omni_trades t
LEFT JOIN omni_setups s ON s.id=t.setup_row_id;

CREATE OR REPLACE VIEW v_omni_live_kpi_by_session AS
SELECT
  fill_session AS session,
  count(*) AS trades,
  count(*) FILTER (WHERE result_r>0) AS winners,
  round((100.0*count(*) FILTER (WHERE result_r>0)/nullif(count(*),0))::numeric,1) AS win_pct,
  round(avg(result_r)::numeric,3) AS avg_r,
  round(sum(result_r)::numeric,3) AS sum_r,
  round((sum(result_r) FILTER (WHERE result_r>0)
    / nullif(abs(sum(result_r) FILTER (WHERE result_r<0)),0))::numeric,3) AS pf_r,
  round(sum(profit)::numeric,2) AS profit,
  round(avg(risk_pct)::numeric,3) AS avg_risk_pct
FROM v_omni_live_trade_context
WHERE status='CLOSED' AND result_r IS NOT NULL
GROUP BY fill_session;

CREATE OR REPLACE VIEW v_omni_live_kpi_by_session_context AS
SELECT
  fill_session AS session, symbol, setup_engine, setup_kind, setup_tf, setup_scenario,
  count(*) AS trades,
  count(*) FILTER (WHERE result_r>0) AS winners,
  round(avg(result_r)::numeric,3) AS avg_r,
  round(sum(result_r)::numeric,3) AS sum_r,
  round((sum(result_r) FILTER (WHERE result_r>0)
    / nullif(abs(sum(result_r) FILTER (WHERE result_r<0)),0))::numeric,3) AS pf_r
FROM v_omni_live_trade_context
WHERE status='CLOSED' AND result_r IS NOT NULL
GROUP BY fill_session, symbol, setup_engine, setup_kind, setup_tf, setup_scenario;

-- Journal brut et idempotent de chaque transition MQL5 : preuve scientifique et reprise après incident.
CREATE TABLE IF NOT EXISTS omni_execution_events (
  event_key text PRIMARY KEY, event_ms bigint, event_dt text, symbol text, reason text, dir int,
  entry double precision, sl double precision, tp double precision, lot double precision,
  ref text, risk_pct double precision, zone_key text, setup_row_id bigint,
  ingested_at timestamptz DEFAULT now()
);
ALTER TABLE omni_execution_events ADD COLUMN IF NOT EXISTS setup_row_id bigint;
CREATE INDEX IF NOT EXISTS ix_omni_exec_events_symbol ON omni_execution_events(symbol, event_ms DESC);
CREATE INDEX IF NOT EXISTS ix_omni_exec_events_zone_time
  ON omni_execution_events(zone_key, event_ms DESC) WHERE zone_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_omni_exec_events_setup_row
  ON omni_execution_events(setup_row_id) WHERE setup_row_id IS NOT NULL;

-- Répare l'historique sans l'effacer. setup_id/zone_id est stable et peut revenir plusieurs jours :
-- on choisit donc la DERNIÈRE observation créée avant la pose exacte de l'ordre.
WITH ranked AS (
  SELECT e.event_key, s.id,
         row_number() OVER (
           PARTITION BY e.event_key
           ORDER BY coalesce(s.signal_dt,s.created_at) DESC, s.id DESC) AS rn
  FROM omni_execution_events e
  JOIN omni_setups s ON s.setup_id=e.ref
  WHERE e.setup_row_id IS NULL
    AND e.reason LIKE 'ZONE_PENDING_%'
    AND coalesce(s.signal_dt,s.created_at)
        <= coalesce(to_timestamp(e.event_ms::double precision/1000.0),e.ingested_at)
           + interval '5 minutes'
)
UPDATE omni_execution_events e
SET setup_row_id=r.id
FROM ranked r
WHERE e.event_key=r.event_key AND r.rn=1;

WITH ranked AS (
  SELECT t.position_id, e.setup_row_id, s.setup_id,
         row_number() OVER (
           PARTITION BY t.position_id
           ORDER BY e.event_ms DESC NULLS LAST, e.ingested_at DESC) AS rn
  FROM omni_trades t
  JOIN omni_execution_events e
    ON e.zone_key=t.zone_key
   AND e.reason LIKE 'ZONE_PENDING_%'
   AND e.setup_row_id IS NOT NULL
   AND (t.opened_event_ms IS NULL OR e.event_ms IS NULL OR e.event_ms<=t.opened_event_ms)
  JOIN omni_setups s ON s.id=e.setup_row_id
  WHERE t.setup_row_id IS NULL
)
UPDATE omni_trades t
SET setup_row_id=r.setup_row_id, setup_id=coalesce(t.setup_id,r.setup_id)
FROM ranked r
WHERE t.position_id=r.position_id AND r.rn=1;

-- DÉCISIONS HUMAINES prises depuis Telegram sur un signal d'étude (prendre / modifier / ignorer).
-- C'est la mesure de la MAIN de l'utilisateur, à côté de la mesure du robot : sans elle, on ne
-- saurait jamais si ses modifications de SL/TP font mieux ou moins bien que le plan d'origine.
CREATE TABLE IF NOT EXISTS omni_human_decisions (
  id bigserial PRIMARY KEY, ts bigint, uid bigint, token text, zone_id text, symbol text,
  decision text, entry double precision, sl double precision, tp double precision, risk double precision,
  orig_entry double precision, orig_sl double precision, orig_tp double precision,
  result text, created_at timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_omni_human_dec_zone ON omni_human_decisions(zone_id, ts DESC);
"""

# Statuts FINAUX des deux résolveurs (H4 ici, M1 sur le VPS). Une ligne finale AVEC un result_r
# mesuré ne doit plus jamais être réécrite : le M1 (bougie fine) fait foi sur le H4 (grossier).
FINAL_STATUSES = ("TP_HIT", "SL_HIT", "EXPIRED", "CANCELLED", "BOTH_HIT_SAME_BAR",
                  "AMBIGUOUS_FILL_BAR", "PLAN_INCOMPLETE", "ERROR")


def is_final_resolution(status, result_r) -> bool:
    """True si la ligne porte déjà une résolution DÉFINITIVE et chiffrée (statut final + result_r
    non nul). Garde-fou anti-écrasement de la mesure : le résolveur H4 doit alors passer son tour."""
    return bool(status in FINAL_STATUSES and result_r is not None)


class Storage:
    def __init__(self) -> None:
        self.pool = None
        # B11 (intégrité de la mesure) : un échec de DDL ne doit PAS être avalé en silence, sinon les
        # stats seraient calculées sur un schéma périmé sans que personne le sache. `schema_ok=False`
        # marque l'état dégradé ; digest_stats() REFUSE alors de publier un chiffre trompeur.
        self.schema_ok = True

    async def connect(self) -> None:
        if not settings.crypto_database_url:
            log.info("Postgres desactive (CRYPTO_DATABASE_URL vide) — calcul en memoire seulement.")
            return
        import asyncpg
        self.pool = await asyncpg.create_pool(settings.crypto_database_url, min_size=1, max_size=4)
        try:
            async with self.pool.acquire() as con:
                await con.execute(DDL)
            log.info("Postgres connecte + schema order flow pret.")
        except Exception:  # noqa: BLE001 — le service survit, mais l'alerte doit être BRUYANTE
            self.schema_ok = False
            # CRITICAL + traceback complet : un schéma cassé invalide TOUTE mesure « honnête » en aval.
            log.critical("DDL ECHOUE — schema DEGRADE, la mesure est SUSPENDUE (schema_ok=False). "
                         "Ne pas se fier aux stats tant que ce n'est pas corrige.", exc_info=True)

    async def save_candles(self, rows: list[dict]) -> None:
        if not self.pool or not rows:
            return
        async with self.pool.acquire() as con:
            await con.executemany(
                "INSERT INTO crypto_orderflow_candles(exchange,symbol,ts,open,high,low,close,volume,delta,cvd)"
                " VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) ON CONFLICT (exchange,symbol,ts) DO NOTHING",
                [(r["exchange"], r["symbol"], r["ts"], r["open"], r["high"], r["low"], r["close"], r["volume"], r["delta"], r["cvd"]) for r in rows],
            )

    async def save_alert(self, a: dict) -> None:
        if not self.pool:
            return
        async with self.pool.acquire() as con:
            await con.execute(
                "INSERT INTO crypto_orderflow_alerts(exchange,symbol,ts,type,price,value,threshold,message,confidence)"
                " VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)",
                a["exchange"], a["symbol"], a["ts"], a["type"], a.get("price"), a.get("value"),
                a.get("threshold"), a.get("message"), a.get("confidence"),
            )

    # ---- Cerveau stratégie zone-based ----
    async def upsert_of_state(self, s: dict) -> None:
        if not self.pool:
            return
        async with self.pool.acquire() as con:
            await con.execute(
                "INSERT INTO crypto_of_state(exchange,symbol,score,delta,cvd,price,absorption_buy,"
                "absorption_sell,poc,val,vah,ts) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12) "
                "ON CONFLICT (symbol) DO UPDATE SET exchange=$1,score=$3,delta=$4,cvd=$5,price=$6,"
                "absorption_buy=$7,absorption_sell=$8,poc=$9,val=$10,vah=$11,ts=$12,updated_at=now()",
                s["exchange"], s["symbol"], s.get("score"), s.get("delta"), s.get("cvd"), s.get("price"),
                s.get("absorption_buy", 0), s.get("absorption_sell", 0), s.get("poc"), s.get("val"),
                s.get("vah"), s.get("ts"))

    async def load_of_state(self, symbol: str) -> dict | None:
        if not self.pool:
            return None
        async with self.pool.acquire() as con:
            row = await con.fetchrow("SELECT * FROM crypto_of_state WHERE symbol=$1", symbol)
            return dict(row) if row else None

    async def upsert_futures_obs(self, s: dict) -> None:
        """OBSERVATION futures (shadow) : upsert mark/funding/OI + tallies liquidations pour un symbole."""
        if not self.pool:
            return
        async with self.pool.acquire() as con:
            await con.execute(
                "INSERT INTO crypto_futures_obs(symbol,mark,funding,next_funding_ts,open_interest,oi_ts,"
                "last_liq_side,last_liq_qty,last_liq_price,last_liq_ts,liq_buy_qty,liq_sell_qty) "
                "VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12) "
                "ON CONFLICT (symbol) DO UPDATE SET mark=$2,funding=$3,next_funding_ts=$4,open_interest=$5,"
                "oi_ts=$6,last_liq_side=$7,last_liq_qty=$8,last_liq_price=$9,last_liq_ts=$10,"
                "liq_buy_qty=$11,liq_sell_qty=$12,updated_at=now()",
                s.get("symbol"), s.get("mark"), s.get("funding"), s.get("next_funding_ts"),
                s.get("open_interest"), s.get("oi_ts"), s.get("last_liq_side"), s.get("last_liq_qty"),
                s.get("last_liq_price"), s.get("last_liq_ts"), s.get("liq_buy_qty", 0), s.get("liq_sell_qty", 0))

    async def upsert_poi(self, z: dict) -> None:
        if not self.pool:
            return
        cols = ("zone_id", "symbol", "instrument_class", "tf", "kind", "side", "proximal", "distal",
                "impulse_hi", "impulse_lo", "has_fvg", "broke_opposite", "swept", "pd_side", "fib_pos",
                "bias_d1", "bias_h4", "mitigations", "armed", "confirm_mode", "confirm_score",
                "vp_poc", "vp_val", "vp_vah", "absorption", "status", "created_ts", "expiry_ts")
        ph = ",".join(f"${i+1}" for i in range(len(cols)))
        upd = ",".join(f"{c}=EXCLUDED.{c}" for c in cols if c != "zone_id") + ",updated_at=now()"
        async with self.pool.acquire() as con:
            await con.execute(
                f"INSERT INTO omni_poi({','.join(cols)}) VALUES({ph}) "
                f"ON CONFLICT (zone_id) DO UPDATE SET {upd}",
                *[z.get(c) for c in cols])

    async def insert_setup(self, s: dict) -> int | None:
        """Insère un setup (dedup par (fingerprint, jour)). Retourne l'id inséré ou None si doublon."""
        if not self.pool:
            return None
        cols = ("setup_id", "signal_dt", "symbol", "instrument_class", "zone_id", "tf", "kind", "side",
                "dir", "bias_d1", "bias_h4", "pd_side", "fib_pos", "swept", "entry", "sl", "tp", "rr",
                "atr", "risk_pct", "confirm_mode", "confirm_score", "guard_reason", "fingerprint", "tag",
                "shadow")
        ph = ",".join(f"${i+1}::jsonb" if c == "shadow" else f"${i+1}" for i, c in enumerate(cols))
        async with self.pool.acquire() as con:
            row = await con.fetchrow(
                f"INSERT INTO omni_setups({','.join(cols)}) VALUES({ph}) "
                f"ON CONFLICT (fingerprint, date_trunc('day', (coalesce(signal_dt, created_at)) AT TIME ZONE 'UTC')) "
                f"DO NOTHING RETURNING id", *[s.get(c) for c in cols])
            if row:
                return int(row["id"])
        # DOUBLON : la ligne du jour existe déjà. `DO NOTHING` est VOULU — cette ligne porte
        # l'identité « une idée par jour » et c'est elle que le résolveur mesure ; l'écraser
        # corromprait l'observation en cours. Mais elle reste alors figée sur le PREMIER plan de la
        # journée, et c'est un piège réel : le 21/07, la position 2987039912 était OUVERTE alors que
        # son setup était marqué CANCELLED, avec des SL/TP différents de ceux réellement posés.
        # On note donc le plan RÉELLEMENT armé à côté, sans toucher à l'original.
        await self.noter_rearmement(s)
        return None

    async def noter_rearmement(self, s: dict) -> bool:
        """Enregistre le plan COURANT d'un setup déjà inséré aujourd'hui, s'il a changé de niveaux.

        N'écrit QUE `plan_courant` et `rearmements_n` : ni `status`, ni `result_r`, ni `shadow`.
        L'observation d'origine est donc intacte, et l'écart devient visible au lieu d'être muet.
        Ne fait rien tant que les niveaux sont identiques — sinon le compteur s'incrémenterait à
        chaque cycle du cerveau (toutes les 5 s en crypto)."""
        if not self.pool:
            return False
        plan = json.dumps({"entry": s.get("entry"), "sl": s.get("sl"), "tp": s.get("tp"),
                           "guard_reason": s.get("guard_reason") or ""}, ensure_ascii=False)
        async with self.pool.acquire() as con:
            written = await con.fetchval(
                "UPDATE omni_setups SET plan_courant = $3::jsonb, "
                "  rearmements_n = coalesce(rearmements_n, 0) + 1, updated_at = now() "
                "WHERE fingerprint = $1 "
                "  AND date_trunc('day', coalesce(signal_dt, created_at) AT TIME ZONE 'UTC') "
                "      = date_trunc('day', (now() AT TIME ZONE 'UTC')) "
                # le plan armé diffère-t-il de celui que porte la ligne ?
                "  AND (entry IS DISTINCT FROM $2 OR sl IS DISTINCT FROM $4) "
                # ...et n'a-t-on pas déjà noté exactement ce plan-là ? (sinon +1 à chaque cycle)
                "  AND coalesce((plan_courant->>'entry')::double precision, -1e30) "
                "      IS DISTINCT FROM $2 "
                "RETURNING id",
                s.get("fingerprint"), s.get("entry"), plan, s.get("sl"))
            return written is not None

    async def mark_ai_requested(self, row_id: int, model: str) -> bool:
        """Trace l'appel IA avant le réseau pour distinguer absence et échec."""
        if not self.pool:
            return False
        async with self.pool.acquire() as con:
            changed = await con.fetchval(
                "UPDATE omni_setups SET ai_model=$2, ai_requested_at=now(), "
                "updated_at=now() WHERE id=$1 RETURNING id",
                int(row_id), model)
            return changed is not None

    async def save_ai_shadow(self, row_id: int, result: dict, model: str) -> bool:
        """Persiste le verdict DeepSeek Shadow. Il n'est lu par aucun exécuteur."""
        if not self.pool:
            return False
        import json
        payload = json.dumps(result, ensure_ascii=False)
        async with self.pool.acquire() as con:
            changed = await con.fetchval(
                "UPDATE omni_setups SET ai_shadow=$2::jsonb, ai_model=$3, "
                "ai_completed_at=now(), updated_at=now() WHERE id=$1 RETURNING id",
                int(row_id), payload, model)
            return changed is not None

    async def ai_evidence(self, symbol: str, kind: str, tf: str,
                          direction: str, days: int = 90) -> dict:
        """Preuves historiques fournies a DeepSeek avant son avis Shadow.

        Trois populations restent separees : configuration exacte, paire entiere,
        puis famille+unite de temps. Aucun petit echantillon n'est presente comme
        une certitude ; le nombre d'observations accompagne chaque statistique.
        """
        if not self.pool:
            return {"window_days": int(days), "scopes": [], "ai_calibration": []}
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                """
                WITH resolved AS (
                  SELECT symbol, kind, tf, dir, result_r, ai_shadow
                  FROM omni_setups
                  WHERE result_r IS NOT NULL
                    AND coalesce(resolved_at,updated_at,created_at)
                        >= now() - make_interval(days => $5::int)
                ), scoped AS (
                  SELECT 'exact'::text scope, result_r FROM resolved
                   WHERE symbol=$1 AND kind=$2 AND tf=$3 AND dir=$4
                  UNION ALL
                  SELECT 'pair', result_r FROM resolved WHERE symbol=$1
                  UNION ALL
                  SELECT 'family_tf', result_r FROM resolved WHERE kind=$2 AND tf=$3
                )
                SELECT scope, count(*) n,
                  count(*) FILTER (WHERE result_r>0) wins,
                  avg(result_r) avg_r, sum(result_r) sum_r,
                  sum(result_r) FILTER (WHERE result_r>0)
                    / nullif(abs(sum(result_r) FILTER (WHERE result_r<0)),0) pf
                FROM scoped GROUP BY scope ORDER BY
                  CASE scope WHEN 'exact' THEN 1 WHEN 'pair' THEN 2 ELSE 3 END
                """,
                symbol, kind, tf, direction, int(days),
            )
            calibration = await con.fetch(
                """
                SELECT coalesce(ai_shadow->>'verdict','UNKNOWN') verdict,
                  count(*) n, count(*) FILTER (WHERE result_r>0) wins,
                  avg(result_r) avg_r,
                  sum(result_r) FILTER (WHERE result_r>0)
                    / nullif(abs(sum(result_r) FILTER (WHERE result_r<0)),0) pf
                FROM omni_setups
                WHERE result_r IS NOT NULL AND ai_shadow IS NOT NULL
                  AND coalesce(resolved_at,updated_at,created_at)
                      >= now() - make_interval(days => $1::int)
                GROUP BY 1 ORDER BY n DESC
                """,
                int(days),
            )
        by_scope = {str(r["scope"]): dict(r) for r in rows}
        scopes = [
            by_scope.get(name, {
                "scope": name, "n": 0, "wins": 0,
                "avg_r": None, "sum_r": None, "pf": None,
            })
            for name in ("exact", "pair", "family_tf")
        ]
        return {
            "window_days": int(days),
            "scopes": scopes,
            "ai_calibration": [dict(r) for r in calibration],
        }

    async def mark_setup_lifecycle_closed(self, zone_id: str, reason: str, closed_ts: float) -> bool:
        """Fige la fin de validité du dernier setup correspondant avant sa résolution OHLC.

        Le statut reste PENDING jusqu'au résolveur : un ordre peut avoir été rempli avant cette
        fermeture et doit alors continuer d'être évalué jusqu'à son SL/TP. Le timestamp empêche
        seulement de créditer un remplissage survenu après l'annulation du signal.
        """
        if not self.pool:
            return False
        async with self.pool.acquire() as con:
            row_id = await con.fetchval(
                "UPDATE omni_setups SET lifecycle_reason=$2, lifecycle_closed_at=to_timestamp($3), "
                "updated_at=now() WHERE id=(SELECT id FROM omni_setups "
                "WHERE zone_id=$1 AND status IN ('PENDING_FILL','PENDING_MORE_BARS') "
                "ORDER BY coalesce(signal_dt,created_at) DESC, id DESC LIMIT 1) RETURNING id",
                zone_id, reason, float(closed_ts))
            if row_id is not None:
                return True
            # Un résolveur plus rapide peut déjà avoir finalisé la ligne. Dans ce cas la mesure
            # existe bien et la fermeture ne doit pas être rejouée indéfiniment.
            return bool(await con.fetchval(
                "SELECT EXISTS(SELECT 1 FROM omni_setups WHERE zone_id=$1)", zone_id))

    # ---- Ledger trades réels OMNI v2 (mesure honnête) ----
    async def insert_execution_event(self, event_key: str, e: dict) -> bool:
        """Persiste la ligne MQL brute avant tout traitement. Idempotent pour permettre un replay du curseur."""
        if not self.pool:
            return False
        def _num(name: str):
            try:
                return float(e.get(name) or 0)
            except (TypeError, ValueError):
                return None
        async with self.pool.acquire() as con:
            try:
                event_ms = int(e.get("event_ms") or 0) or None
            except (TypeError, ValueError):
                event_ms = None
            reason = str(e.get("reason") or "")
            ref = e.get("setup_id")
            zone_key = e.get("zone_key") or None
            setup_row_id = None
            if reason.startswith("ZONE_PENDING_") and ref:
                setup_row_id = await con.fetchval(
                    "SELECT id FROM omni_setups WHERE setup_id=$1 "
                    "AND coalesce(signal_dt,created_at) <= "
                    "coalesce(to_timestamp($2::bigint::double precision/1000.0),now()) "
                    "+ interval '5 minutes' "
                    "ORDER BY coalesce(signal_dt,created_at) DESC,id DESC LIMIT 1",
                    ref, event_ms)
            elif zone_key:
                setup_row_id = await con.fetchval(
                    "SELECT setup_row_id FROM omni_execution_events "
                    "WHERE zone_key=$1 AND setup_row_id IS NOT NULL "
                    "AND reason LIKE 'ZONE_PENDING_%' "
                    "AND ($2::bigint IS NULL OR event_ms IS NULL OR event_ms<=$2::bigint) "
                    "ORDER BY event_ms DESC NULLS LAST,ingested_at DESC LIMIT 1",
                    zone_key, event_ms)
            row = await con.fetchrow(
                "INSERT INTO omni_execution_events(event_key,event_ms,event_dt,symbol,reason,dir,entry,sl,tp,"
                "lot,ref,risk_pct,zone_key,setup_row_id) "
                "VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14) "
                "ON CONFLICT (event_key) DO NOTHING RETURNING event_key",
                event_key, event_ms, e.get("dt"), e.get("symbol"), reason,
                int(e.get("dir") or 0), _num("entry"), _num("sl"), _num("tp"), _num("lot"),
                ref, _num("risk_pct"), zone_key, setup_row_id)
            return row is not None

    async def insert_trade_open(self, position_id: int, symbol: str, dir_: str,
                                entry: float, sl: float, tp: float, *, lot: float = 0.0,
                                risk_pct: float = 0.0, zone_key: str | None = None,
                                event_ms: int | None = None) -> bool:
        """ENTER : un ordre zone s'est REMPLI → ouvre le trade (idempotent par position_id).
        Retourne True si RÉELLEMENT inséré (nouveau), False si déjà présent (replay) → l'appelant ne re-notifie pas."""
        if not self.pool:
            return False
        async with self.pool.acquire() as con:
            setup_id = None
            setup_row_id = None
            if zone_key:
                matched = await con.fetchrow(
                    "SELECT ref,setup_row_id FROM omni_execution_events WHERE zone_key=$1 "
                    "AND symbol=$2 AND reason LIKE 'ZONE_PENDING_%' "
                    "AND ($3::bigint IS NULL OR event_ms IS NULL OR event_ms<=$3::bigint) "
                    "ORDER BY event_ms DESC NULLS LAST, ingested_at DESC LIMIT 1",
                    zone_key, symbol, event_ms)
                if matched:
                    setup_id = matched["ref"]
                    setup_row_id = matched["setup_row_id"]
            row = await con.fetchrow(
                "INSERT INTO omni_trades(position_id,symbol,dir,entry,sl,tp,lot,risk_pct,zone_key,setup_id,setup_row_id,"
                # $11 servait À LA FOIS de bigint (colonne) et de double precision (to_timestamp) :
                # Postgres n'arrivait pas à en déduire UN type → AmbiguousParameterError, l'insertion
                # échouait, le curseur d'événements repartait en arrière et rejouait la même ligne en
                # boucle (772 fois le 20/07). Un cast explicite de chaque usage lève l'ambiguïté.
                "opened_event_ms,opened_at,status) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12::bigint,"
                "coalesce(to_timestamp($12::bigint::double precision/1000.0),now()),'OPEN') "
                "ON CONFLICT (position_id) DO NOTHING RETURNING position_id",
                position_id, symbol, dir_, entry, sl, tp, lot, risk_pct, zone_key, setup_id,
                setup_row_id, event_ms)
            return row is not None

    async def update_trade_close(self, position_id: int, exit_price: float, profit: float,
                                 symbol: str | None = None, dir_: str | None = None):
        """EXIT : clôt le trade. result_r = (exit-entry)/(entry-sl) — valable LONG ET SHORT.
        AUTO-GUÉRISON : si aucun OPEN (ENTER perdu pendant un arrêt), on INSÈRE une ligne CLOSED (P&L conservé,
        result_r NULL faute d'entry/sl). Retourne {symbol,dir,result_r} SEULEMENT sur une clôture NOUVELLE
        (None si déjà clôturée = replay) → l'appelant ne re-notifie/re-compte pas."""
        if not self.pool:
            return None
        async with self.pool.acquire() as con:
            row = await con.fetchrow(
                "UPDATE omni_trades SET exit_price=$2, profit=$3, closed_at=now(), status='CLOSED', "
                "result_r = ($2 - entry) / NULLIF(entry - sl, 0) "
                "WHERE position_id=$1 AND status='OPEN' RETURNING symbol, dir, result_r",
                position_id, exit_price, profit)
            if row:
                return dict(row)
            if await con.fetchval("SELECT 1 FROM omni_trades WHERE position_id=$1", position_id):
                return None                                   # déjà présente/clôturée → pas de doublon
            if symbol is None:
                return None
            row2 = await con.fetchrow(
                "INSERT INTO omni_trades(position_id,symbol,dir,exit_price,profit,closed_at,status) "
                "VALUES($1,$2,$3,$4,$5,now(),'CLOSED') ON CONFLICT (position_id) DO NOTHING "
                "RETURNING symbol, dir, result_r",
                position_id, symbol, dir_ or "?", exit_price, profit)
            return dict(row2) if row2 else None

    async def digest_stats(self, days: int = 1) -> dict | None:
        """Agrégat des trades zone CLÔTURÉS sur N jours : n, wins, win%, avg_r, total_r, PF, profit.

        B11 (mesure honnête) :
        - si le schéma est dégradé (DDL échouée), on renvoie {'schema_error': True} au lieu d'un PF faux ;
        - on joint le TAUX DE REMPLISSAGE (setups armés vs réellement remplis) et le nombre de setups
          NON RÉSOLUS, pour que le PF ne soit plus « fills réalisés seulement » présenté comme la vérité.
          Un PF calculé sur 8 fills quand 200 setups sont restés non remplis n'est PAS un edge mesuré.
        """
        if not self.pool:
            return None
        if not self.schema_ok:
            log.critical("digest_stats refuse de publier : schema DEGRADE (schema_ok=False).")
            return {"schema_error": True}
        async with self.pool.acquire() as con:
            row = await con.fetchrow(
                # n = trades CLÔTURÉS (activité) ; n_measured = ceux dont le R est MESURABLE (result_r non NULL).
                # Le chemin auto-heal de update_trade_close insère des CLOSED avec result_r NULL : les compter au
                # dénominateur du win% (alors que wins/avg_r/PF les excluent) sous-estimait le win% et faussait le PF.
                # Ancrage honnête : on publie les deux, et le win% se calcule sur l'échantillon mesurable.
                "SELECT count(*) n, count(result_r) n_measured, count(*) FILTER (WHERE result_r>0) wins, "
                " avg(result_r) avg_r, sum(result_r) total_r, "
                " coalesce(sum(result_r) FILTER (WHERE result_r>0),0) gross_win, "
                " coalesce(-sum(result_r) FILTER (WHERE result_r<0),0) gross_loss, "
                " coalesce(sum(profit),0) profit "
                "FROM omni_trades WHERE status='CLOSED' AND closed_at > now() - ($1||' days')::interval",
                str(days))
            out = dict(row) if row else {}
            # --- R PONDÉRÉ PAR IDÉE (21/07) -------------------------------------------------
            # POURQUOI : une idée jouée en DEUX jambes (A repli + B cassure) risque la moitié sur
            # chacune, mais chaque ligne est journalisée ±1,00R. Une idée qui perd UNE unité
            # s'affichait donc « −2R ». C'est ce qui a fait croire à une catastrophe sur USDCHF le
            # 21/07 — et je l'ai répété comme tel. Le compteur par LIGNE surestime les idées à
            # plusieurs jambes, dans les deux sens.
            # La pondération n'a besoin d'aucune donnée nouvelle : le risque réellement porté par
            # une position vaut |profit / result_r| (en devise du compte). Le R d'une IDÉE est donc
            # la somme de ses gains divisée par la somme de ses risques. Exact, et vérifiable.
            irow = await con.fetchrow(
                "WITH t AS ("
                "  SELECT regexp_replace(setup_id, ':B$', '') AS idee, profit,"
                "         abs(profit / nullif(result_r,0)) AS risque_usd"
                "  FROM omni_trades"
                "  WHERE status='CLOSED' AND setup_id IS NOT NULL"
                "    AND closed_at > now() - ($1||' days')::interval"
                "), i AS ("
                "  SELECT idee, sum(profit) profit, sum(risque_usd) risque, count(*) jambes"
                "  FROM t GROUP BY 1"
                ") SELECT count(*) idees, coalesce(sum(jambes),0) positions,"
                "  sum(profit/nullif(risque,0)) total_r_idee,"
                "  coalesce(sum(profit/nullif(risque,0)) FILTER (WHERE profit>0),0) gross_win_idee,"
                "  coalesce(-sum(profit/nullif(risque,0)) FILTER (WHERE profit<0),0) gross_loss_idee"
                " FROM i", str(days))
            if irow:
                i = dict(irow)
                gl = i.get("gross_loss_idee") or 0
                i["pf_idee"] = round((i.get("gross_win_idee") or 0) / gl, 3) if gl else None
                # Combien d'idées ont été jouées en plusieurs jambes : sans ce chiffre, l'écart
                # entre le R par ligne et le R par idée reste inexplicable pour qui lit le rapport.
                i["idees_multi_jambes"] = max(0, int(i.get("positions") or 0) - int(i.get("idees") or 0))
                out.update(i)
            # Contexte de remplissage/résolution des SETUPS (omni_setups) sur la même fenêtre.
            srow = await con.fetchrow(
                "SELECT count(*) setups_total, "
                " count(*) FILTER (WHERE status IN ('PENDING_FILL','PENDING_MORE_BARS')) setups_unresolved, "
                " count(*) FILTER (WHERE status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR')) setups_resolved, "
                " count(*) FILTER (WHERE status='CANCELLED') setups_unfilled "
                "FROM omni_setups WHERE coalesce(signal_dt, created_at) > now() - ($1||' days')::interval",
                str(days))
            if srow:
                s = dict(srow)
                out.update(s)
                total = (s.get("setups_total") or 0)
                filled = total - (s.get("setups_unfilled") or 0) - (s.get("setups_unresolved") or 0)
                out["fill_rate"] = round(filled / total, 3) if total else None
            return out or None

    async def regime_shadow_stats(self, hours: int = 48) -> dict | None:
        """Bilan TREND vs RANGE (shadow) sur N heures : agrège les omni_setups RÉSOLUS par 'engine'
        (tag='RANGE_SHADOW' → range ; moteur principal → trend). n/wins/win%/avg_r/total_r/PF.
        Ne compte que les setups avec result_r non NULL (donc réellement remplis+résolus par le cron).

        Les AUTRES moteurs shadow purs (V1_CHOCH/D1_ZONE/H4_ONLY) sont EXCLUS des deux paniers
        (corrigé 21/07) : ils tombaient dans « trend », et le bilan comparait le moteur range à un
        mélange trend+CHoCH+D1+H4-seul — exactement le fourre-tout que le juge par brique sépare.
        Ils restent mesurés, dans leurs paniers à eux (resolved_outcomes_by_brick)."""
        if not self.pool:
            return None
        if not self.schema_ok:
            return {"schema_error": True}
        _autres_shadow = "('V1_CHOCH_SHADOW','D1_ZONE_SHADOW','H4_ONLY_SHADOW')"
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                "SELECT CASE WHEN tag='RANGE_SHADOW' THEN 'range' ELSE 'trend' END AS engine, "
                " count(*) n, count(*) FILTER (WHERE result_r>0) wins, "
                " avg(result_r) avg_r, sum(result_r) total_r, "
                " coalesce(sum(result_r) FILTER (WHERE result_r>0),0) gross_win, "
                " coalesce(-sum(result_r) FILTER (WHERE result_r<0),0) gross_loss "
                "FROM omni_setups "
                "WHERE result_r IS NOT NULL AND coalesce(resolved_at, updated_at) > now() - ($1||' hours')::interval "
                f"AND coalesce(tag,'') NOT IN {_autres_shadow} "
                "GROUP BY 1", str(hours))
            out = {"hours": hours, "engines": {}}
            for r in rows:
                d = dict(r)
                gl = d.pop("gross_loss") or 0.0
                gw = d.pop("gross_win") or 0.0
                d["win_pct"] = round(100 * (d["wins"] or 0) / d["n"], 1) if d["n"] else 0.0
                d["expectancy_r"] = round((d["avg_r"] or 0.0), 3)
                d["pf"] = round(gw / gl, 3) if gl > 0 else (float("inf") if gw > 0 else 0.0)
                out["engines"][d.pop("engine")] = d
            # combien de contrefactuels range sont encore EN ATTENTE de résolution (transparence de l'échantillon)
            pend = await con.fetchrow(
                "SELECT count(*) FILTER (WHERE tag='RANGE_SHADOW') range_pending, "
                " count(*) FILTER (WHERE tag<>'RANGE_SHADOW') trend_pending "
                "FROM omni_setups WHERE status='PENDING_FILL' "
                f"AND coalesce(tag,'') NOT IN {_autres_shadow}")
            out["pending"] = dict(pend) if pend else {}
            return out

    # ---- Résolution shadow des SETUPS (mesure honnête, B11) ----
    async def load_pending_setups(self, limit: int = 500) -> list[dict]:
        """Setups encore non résolus (PENDING_FILL) à résoudre via OHLC broker.
        Fournit les niveaux + signal_dt + horizon nécessaires au résolveur `omni_setups_resolve.py`."""
        if not self.pool:
            return []
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                "SELECT id, setup_id, symbol, dir, entry, sl, tp, status, result_r, "
                "       coalesce(signal_dt, created_at) AS signal_dt, tag, confirm_mode, "
                # order_kind : sans lui le résolveur simulait un STOP comme une LIMITE (fill fantôme
                # instantané) ; lifecycle_closed_at : la promesse « pas de fill après annulation ».
                "       shadow->>'order_kind' AS order_kind, lifecycle_closed_at "
                "FROM omni_setups WHERE status IN ('PENDING_FILL','PENDING_MORE_BARS') AND entry IS NOT NULL AND sl IS NOT NULL "
                "ORDER BY coalesce(signal_dt, created_at) LIMIT $1", limit)
            return [dict(r) for r in rows]

    async def resolve_setup_row(self, row_id: int, status: str, result_r: float | None,
                                fill_dt, mfe_r: float | None, mae_r: float | None,
                                post_sl_mfe_r: float | None = None) -> bool:
        """Écrit l'issue résolue d'un setup. `status` ∈ FILLED/TP_HIT/SL_HIT/EXPIRED/CANCELLED/BOTH_HIT_SAME_BAR.
        Contrairement à l'ancien état (write-only), CET UPDATE ferme enfin la boucle de mesure du moteur zone.

        GARDE ANTI-ÉCRASEMENT : le résolveur M1 du VPS voit l'intérieur des bougies, celui-ci ne voit
        que des H4. Si la ligne porte déjà une résolution finale chiffrée, on ne la touche PLUS — sinon
        un SL/TP tranché finement serait remplacé par un verdict grossier (mesure corrompue en silence).
        Double garde : test explicite + condition dans le WHERE (course entre les deux résolveurs).
        Retourne True seulement si la ligne a réellement été écrite."""
        if not self.pool:
            return False
        async with self.pool.acquire() as con:
            cur = await con.fetchrow("SELECT status, result_r FROM omni_setups WHERE id=$1", row_id)
            if cur is not None and is_final_resolution(cur["status"], cur["result_r"]):
                log.info("setup %s deja resolu par le resolveur fin (%s, result_r=%s) — H4 ne reecrit pas.",
                         row_id, cur["status"], cur["result_r"])
                return False
            written = await con.fetchval(
                "UPDATE omni_setups SET status=$2, result_r=$3, fill_dt=$4, mfe_r=$5, mae_r=$6, "
                # coalesce : un résolveur qui ne mesure pas l'après-stop (M1 externe) n'EFFACE pas
                # une mesure déjà écrite. Absence de mesure ≠ mesure nulle.
                "post_sl_mfe_r=coalesce($8, post_sl_mfe_r), "
                "resolved_at=now(), updated_at=now() "
                "WHERE id=$1 AND NOT (status = ANY($7::text[]) AND result_r IS NOT NULL) RETURNING id",
                row_id, status, result_r, fill_dt, mfe_r, mae_r, list(FINAL_STATUSES), post_sl_mfe_r)
            return written is not None

    async def load_unfilled_setups(self, limit: int = 500) -> list[dict]:
        """Setups JAMAIS remplis (status CANCELLED) dont le CONTREFACTUEL n'a pas encore été mesuré.

        Pour « et si on avait laissé la limite travailler ? » on IGNORE volontairement
        lifecycle_closed_at : c'est justement l'annulation qu'on RETIRE pour mesurer. On n'inclut donc
        pas cette colonne. Write-once garanti par `cf_status IS NULL`."""
        if not self.pool:
            return []
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                "SELECT id, setup_id, symbol, dir, entry, sl, tp, "
                "       coalesce(signal_dt, created_at) AS signal_dt, "
                "       shadow->>'order_kind' AS order_kind "
                "FROM omni_setups "
                "WHERE status='CANCELLED' AND cf_status IS NULL "
                "  AND entry IS NOT NULL AND sl IS NOT NULL AND tp IS NOT NULL "
                "ORDER BY coalesce(signal_dt, created_at) DESC LIMIT $1", limit)
            return [dict(r) for r in rows]

    async def set_counterfactual(self, row_id: int, cf_status: str, cf_result_r: float | None,
                                 cf_fill_dt) -> bool:
        """Écrit UNIQUEMENT le contrefactuel (cf_*), UNE seule fois (write-once via `cf_status IS NULL`).

        Volontairement séparée de `resolve_setup_row` : elle ne touche NI `status` NI `result_r`. La
        mesure R du juge (PF/espérance) reste donc intacte — un non-trade n'y entre jamais."""
        if not self.pool:
            return False
        async with self.pool.acquire() as con:
            written = await con.fetchval(
                "UPDATE omni_setups SET cf_status=$2, cf_result_r=$3, cf_fill_dt=$4, updated_at=now() "
                "WHERE id=$1 AND cf_status IS NULL RETURNING id",
                row_id, cf_status, cf_result_r, cf_fill_dt)
            return written is not None

    async def pending_stop_audits(self, limit: int = 500) -> list[dict]:
        """Stops touchés dont l'APRÈS-STOP n'a jamais pu être mesuré (post_sl_mfe_r NULL).

        POURQUOI CETTE MÉTHODE EXISTE (21/07) : `post_sl_mfe_r` était NULL sur 383 lignes sur 383 —
        pas « pas encore rempli », mais STRUCTURELLEMENT inatteignable. Le résolveur ne peut le
        calculer qu'au moment où il détecte le stop (omni_setups_resolve:85-92) ; or à cet instant
        aucune bougie ne suit encore celle du stop. La ligne devient alors finale, et les deux gardes
        anti-écrasement (résolveur + `resolve_setup_row`) interdisent définitivement d'y revenir.
        Conséquence : la boucle d'auto-audit que les cours prescrivent — « ont-ils touché le Stop
        Loss ? si oui, sont-ils bien placés ? » (DEEP_ALTI_PLANS_ACTION.md:262) — ne pouvait pas
        exister. C'est elle qui répond à « notre stop a-t-il été chassé ? ».
        """
        if not self.pool:
            return []
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                "SELECT id, setup_id, symbol, tf, dir, entry, sl, tp, "
                "       coalesce(signal_dt, created_at) AS signal_dt, "
                "       shadow->>'order_kind' AS order_kind "
                "FROM omni_setups "
                "WHERE status IN ('SL_HIT','BOTH_HIT_SAME_BAR') AND post_sl_mfe_r IS NULL "
                "  AND entry IS NOT NULL AND sl IS NOT NULL AND tp IS NOT NULL "
                "ORDER BY coalesce(signal_dt, created_at) DESC LIMIT $1", limit)
            return [dict(r) for r in rows]

    async def set_post_sl_mfe(self, row_id: int, value: float) -> bool:
        """Écrit UNIQUEMENT `post_sl_mfe_r`, et seulement s'il est encore vide.

        Volontairement séparée de `resolve_setup_row` : elle ne touche ni `status`, ni `result_r`,
        ni `fill_dt`. Elle ne peut donc PAS corrompre une résolution fine du résolveur M1 — c'est
        ce qui permet de rouvrir une ligne déjà finale sans rouvrir la garde anti-écrasement."""
        if not self.pool or value is None:
            return False
        async with self.pool.acquire() as con:
            written = await con.fetchval(
                "UPDATE omni_setups SET post_sl_mfe_r=$2, updated_at=now() "
                "WHERE id=$1 AND post_sl_mfe_r IS NULL RETURNING id", row_id, float(value))
            return written is not None

    async def stop_audit_rows(self, days: int = 90) -> list[dict]:
        """Lignes des STOPS TOUCHÉS sur la fenêtre : {status, post_sl_mfe_r, symbol, tag, tf}.

        Le CLASSEMENT (bruit / vraie invalidation / inconnu) est fait par `strategy.sl_audit`, pure
        et testable : le SQL ne fait que ramener la mesure brute, il n'invente aucun verdict."""
        if not self.pool or not self.schema_ok:
            return []
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                "SELECT symbol, tf, coalesce(tag,'?') tag, status, post_sl_mfe_r FROM omni_setups "
                "WHERE status IN ('SL_HIT','BOTH_HIT_SAME_BAR') "
                "AND coalesce(resolved_at, updated_at) > now() - ($1||' days')::interval", str(days))
        return [dict(r) for r in rows]

    # ---- Décisions humaines (Telegram) : mesure de la main de l'utilisateur ----
    async def insert_human_decision(self, d: dict) -> bool:
        """Persiste UNE décision humaine (TAKEN/MODIFIED/IGNORED). Retourne True si écrite."""
        if not self.pool:
            return False
        plan = d.get("plan") or {}
        orig = d.get("orig") or {}

        def _num(src: dict, key: str):
            v = src.get(key)
            if v is None or v == "":
                return None
            try:
                return float(v)
            except (TypeError, ValueError):
                return None

        async with self.pool.acquire() as con:
            row = await con.fetchrow(
                "INSERT INTO omni_human_decisions(ts,uid,token,zone_id,symbol,decision,entry,sl,tp,risk,"
                "orig_entry,orig_sl,orig_tp,result) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14) "
                "RETURNING id",
                int(d.get("ts") or 0) or None, int(d.get("uid") or 0) or None, d.get("token"),
                d.get("zone_id"), d.get("symbol"), d.get("decision"),
                _num(plan, "entry"), _num(plan, "sl"), _num(plan, "tp"), _num(plan, "risk"),
                _num(orig, "entry"), _num(orig, "sl"), _num(orig, "tp"), d.get("result"))
            return row is not None

    async def add_setup_variant(self, zone_id: str, name: str, plan: dict) -> bool:
        """Ajoute une VARIANTE mesurable au dernier setup de cette zone (même mécanisme que les
        contrefactuels shadow : variant_results->'plans'->'<name>'). Les vues v_omni_variant_*
        la lisent alors sans modification. Retourne True si un setup a bien été trouvé et enrichi."""
        if not self.pool:
            return False
        import json
        payload = json.dumps(plan, ensure_ascii=False)
        async with self.pool.acquire() as con:
            row_id = await con.fetchval(
                "UPDATE omni_setups SET variant_results = "
                "  coalesce(variant_results,'{}'::jsonb) || jsonb_build_object('plans', "
                "    coalesce(variant_results->'plans','{}'::jsonb) || jsonb_build_object($2::text, $3::jsonb)), "
                "  updated_at=now() "
                "WHERE id=(SELECT id FROM omni_setups WHERE zone_id=$1 "
                "          ORDER BY coalesce(signal_dt,created_at) DESC, id DESC LIMIT 1) RETURNING id",
                zone_id, name, payload)
            return row_id is not None

    async def resolved_outcomes_by_tag(self, days: int = 90) -> dict[str, list[float]]:
        """{tag: [result_r,...]} des setups RÉSOLUS (Étape 1, B1) → alimente gate.gate_map().
        C'est la donnée qui permet enfin à la mesure de gouverner (retirer une brique perdante)."""
        if not self.pool or not self.schema_ok:
            return {}
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                "SELECT coalesce(tag,'?') tag, result_r FROM omni_setups "
                # BOTH_HIT_SAME_BAR = perte tranchée −1R par le résolveur : l'exclure, c'était juger
                # chaque brique SANS ses pertes ambiguës (biais systématiquement optimiste).
                "WHERE status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR') AND result_r IS NOT NULL "
                "AND coalesce(resolved_at, updated_at) > now() - ($1||' days')::interval", str(days))
        out: dict[str, list[float]] = {}
        for r in rows:
            out.setdefault(r["tag"], []).append(float(r["result_r"]))
        return out

    async def resolved_outcomes_by_brick(self, days: int = 90) -> dict[tuple[str, str], list[float]]:
        """{(brique, horizon): [result_r,…]} des setups RÉSOLUS → matière RÉELLE du juge (T2).

        POURQUOI cette méthode remplace `resolved_outcomes_by_tag` pour le juge : 100 % des lignes
        du moteur principal portent le MÊME tag ('SHADOW démo — non prouvé'). Grouper par tag ne
        distinguait donc rien — un seul panier fourre-tout, dans lequel une brique perdante était
        noyée par les autres. On groupe ici sur ce qui décide vraiment : la brique (kind+scénario)
        et l'horizon (l'UT de cartographie ramenée à swing/day/intraday/longterm). Les moteurs
        shadow purs sont préfixés par leur tag → paniers séparés, jamais mêlés au moteur principal.

        Le scénario vient de shadow->>'scenario' ; à défaut (lignes anciennes) il est déduit du
        suffixe ':B' du zone_id — même règle que le runner, aucune invention.
        """
        if not self.pool or not self.schema_ok:
            return {}
        from .strategy import gate_state as gate_state_mod
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                # LE JUGE LIT LE RÉEL QUAND IL EXISTE (22/07). Auparavant il ne lisait que la
                # SIMULATION shadow (omni_setups.result_r) sur bougies, jamais l'exécution réelle.
                # Cas mesuré : AUDUSDm:H1:...0.70029 — plan IDENTIQUE au centième, shadow = TP +1,
                # broker = SL −1 (le prix a chassé le stop puis rebondi ; la sim ne voit que le
                # rebond). Le juge récompensait donc un setup qui, en vrai, s'est fait chasser.
                # Correctif : si le setup a une sortie RÉELLE dans omni_trades (jointure par
                # setup_id), c'est SON résultat qui gouverne ; la sim ne sert plus que de
                # contrefactuel pour les setups JAMAIS exécutés (là où le prix n'est pas venu).
                # `reel_r` = moyenne des sorties réelles de cette idée (un jumeau A+B tous deux
                # remplis = moyenne de ses deux jambes, cohérent avec le R par idée).
                "SELECT coalesce(s.tag,'') tag, coalesce(s.kind,'?') kind, coalesce(s.tf,'H4') tf, "
                "       coalesce(s.shadow->>'scenario','') scenario, coalesce(s.zone_id,'') zone_id, "
                "       coalesce(s.shadow->>'engine','main') engine, "
                "       coalesce(r.reel_r, s.result_r) AS result_r, "
                "       (r.reel_r IS NOT NULL) AS execute_reel "
                "FROM omni_setups s "
                "LEFT JOIN LATERAL ("
                "  SELECT avg(t.result_r) AS reel_r, max(t.closed_at) AS reel_closed_at "
                "  FROM omni_trades t "
                "  WHERE t.setup_row_id = s.id AND t.status='CLOSED' AND t.result_r IS NOT NULL"
                ") r ON true "
                # Compté par le juge si : shadow résolu (contrefactuel) OU exécuté pour de vrai.
                # BOTH_HIT_SAME_BAR = perte tranchée −1R : l'exclure biaisait chaque brique à l'optimiste.
                "WHERE ((s.status IN ('TP_HIT','SL_HIT','EXPIRED','BOTH_HIT_SAME_BAR') "
                "        AND s.result_r IS NOT NULL) OR r.reel_r IS NOT NULL) "
                "AND coalesce(r.reel_closed_at,s.resolved_at,s.updated_at) "
                "    > now() - ($1||' days')::interval", str(days))
        return gate_state_mod.group_by_brick([dict(r) for r in rows])

    async def shadow_real_divergence(self, days: int = 90) -> dict:
        """Combien de fois la SIMULATION shadow et le RÉEL diffèrent de signe, sur les setups exécutés.

        L'indicateur qui dira si le simulateur devient optimiste avec le temps (les stops chassés
        que la sim compte gagnants). Aujourd'hui : 1 sur 41. À surveiller, pas à dramatiser."""
        if not self.pool or not self.schema_ok:
            return {"executes": 0, "divergents": 0}
        async with self.pool.acquire() as con:
            row = await con.fetchrow(
                "WITH j AS ("
                "  SELECT s.result_r shadow_r, avg(t.result_r) reel_r "
                "  FROM omni_setups s JOIN omni_trades t ON t.setup_row_id = s.id "
                "  WHERE t.status='CLOSED' AND t.result_r IS NOT NULL AND s.result_r IS NOT NULL "
                "    AND coalesce(s.resolved_at, s.updated_at) > now() - ($1||' days')::interval "
                "  GROUP BY s.id, s.result_r) "
                "SELECT count(*) executes, "
                "       count(*) FILTER (WHERE sign(shadow_r) <> sign(reel_r)) divergents "
                "FROM j", str(days))
            return {"executes": int(row["executes"]), "divergents": int(row["divergents"])} if row \
                else {"executes": 0, "divergents": 0}

    async def max_forward_id(self) -> int:
        if not self.pool:
            return 0
        async with self.pool.acquire() as con:
            v = await con.fetchval("SELECT coalesce(max(id),0) FROM forward_trades")
            return int(v or 0)

    async def new_zone_fills(self, since_id: int) -> list[dict]:
        """Nouvelles ENTRÉES réellement exécutées par le mode zone (gate_src=ZONE) dans forward_trades."""
        if not self.pool:
            return []
        async with self.pool.acquire() as con:
            rows = await con.fetch(
                "SELECT id, symbol, dir, entry, sl, tp, lot, risk_pct FROM forward_trades "
                "WHERE id > $1 AND reason LIKE 'ENTER%' AND coalesce(ea_context,'') LIKE '%gate_src=ZONE%' "
                "ORDER BY id LIMIT 20", since_id)
            return [dict(r) for r in rows]

    async def purge(self) -> None:
        if not self.pool:
            return
        cutoff_ms_hours = settings.crypto_data_retention_hours
        async with self.pool.acquire() as con:
            await con.execute(
                "DELETE FROM crypto_orderflow_candles WHERE ts < (extract(epoch from now())*1000 - $1*3600*1000)",
                cutoff_ms_hours,
            )
            await con.execute("DELETE FROM crypto_orderflow_alerts WHERE created_at < now() - ($1 || ' hours')::interval", str(cutoff_ms_hours))
