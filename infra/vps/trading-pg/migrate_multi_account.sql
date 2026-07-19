-- migrate_multi_account.sql — Ajoute la dimension COMPTE/CONTENEUR a l'observabilite.
-- Idempotent : peut etre rejoue sans risque. A appliquer AVANT de deployer monitor_multi.sh.
--
-- POURQUOI : la table forward_trades d'origine n'a pas de colonne 'account'. row_hash est
-- UNIQUE GLOBAL -> si deux comptes/conteneurs produisent une ligne de journal identique
-- (meme dt/symbol/reason, ce qui arrive si le MEME EA tourne sur le MEME symbole sur deux
-- comptes), le 2e trade est SILENCIEUSEMENT jete par ON CONFLICT DO NOTHING. Bug multi-compte.
-- FIX : on ajoute 'account', et le nouveau row_hash inclut le compte (cote monitor_multi.sh).

ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS account text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ea_context text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ai_verdict text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ai_note numeric;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ai_risque text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS ai_reason text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS news_flag text;
ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS news_events text;

-- Backfill : les lignes deja ingerees (mono-compte live 8haa) sont taguees 'live-8haa'.
-- Ajuste si ton historique vient d'ailleurs ; sans tag elles resteraient hors des vues par compte.
UPDATE forward_trades SET account = 'live-8haa' WHERE account IS NULL;

-- Index pour les agregats par compte (digest + KPI live).
CREATE INDEX IF NOT EXISTS idx_forward_trades_account ON forward_trades(account);
CREATE INDEX IF NOT EXISTS idx_forward_trades_acct_reason ON forward_trades(account, reason);

-- ----------------------------------------------------------------------------
-- Vue KPI par COMPTE x EA x SYMBOLE (remplace/complete v_forward_kpi).
-- v_forward_kpi (sans account) reste utilisable pour la compat ; on ajoute v_forward_kpi_acct.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_forward_kpi_acct AS
SELECT account, ea, symbol,
       count(*) FILTER (WHERE reason LIKE 'ENTER%')                          AS signals,
       count(*) FILTER (WHERE reason = 'CLOSE')                              AS closed,
       round(100.0*count(*) FILTER (WHERE reason='CLOSE' AND profit>0)
             / NULLIF(count(*) FILTER (WHERE reason='CLOSE'),0), 1)          AS win_pct,
       round(sum(profit) FILTER (WHERE reason='CLOSE'), 2)                   AS net,
       round( sum(profit) FILTER (WHERE reason='CLOSE' AND profit>0)
            / NULLIF(-sum(profit) FILTER (WHERE reason='CLOSE' AND profit<0),0), 2) AS pf
FROM forward_trades
GROUP BY account, ea, symbol
ORDER BY account, ea, symbol;

-- Vue : liste des comptes vus + capital de depart (parametre par compte via table de config).
-- On garde le depart en table pour pouvoir afficher un solde estime juste par compte
-- (les comptes n'ont pas tous 1000$). NULL => fallback 1000 cote script.
CREATE TABLE IF NOT EXISTS account_meta (
  account      text PRIMARY KEY,
  label        text,         -- libelle humain ("LIVE forward-test", "Banc d'essai")
  deposit      numeric,      -- capital de depart pour le solde estime
  is_live      boolean DEFAULT false
);

INSERT INTO account_meta(account,label,deposit,is_live) VALUES
  ('live-8haa','LIVE forward-test (8haa)',1000,true),
  ('test-umed','Banc d''essai (umed)',1000,false)
ON CONFLICT (account) DO NOTHING;
