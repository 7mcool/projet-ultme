# OBSERVABILITY_MULTI — Observabilité multi-comptes (Telegram par trade + email par compte)

> Spec + code, **à déployer après revue par l'orchestrateur**. Aucune exécution VPS ici.
> Ancrage honnête : l'observabilité ne change pas l'espérance. Le live forward-test mesure des
> edges **régime-favorables** (USDJPY PF 1.18 en régime clément → 0.86 en crise). Pousser le
> risque (5-10 % = DD 56-93 %, 20 %+ = ruine mesurée) reste **à OBSERVER**, pas à recommander.

## Objectif (demandé par l'utilisateur)

1. **Telegram à CHAQUE trade** (ENTER **et** CLOSE) de **CHAQUE compte/conteneur** — pas seulement
   le live 8haa, mais aussi le banc d'essai umed et tout compte futur.
2. **Email** : rapport HTML **par compte** (le digest actuel agrège tout en un seul $1000).
3. **Robustesse** : pas de doublons ; comptes qui apparaissent/disparaissent gérés proprement.

## État actuel (mesuré dans le code lu)

- `monitor.sh` boucle déjà sur `JOURNALS="conteneur:journal:label ..."` et envoie **déjà** un
  Telegram par ENTER/CLOSE. Il insère dans `forward_trades` avec `row_hash UNIQUE` +
  `ON CONFLICT DO NOTHING` → **dédup déjà résolue au niveau DB** (le journal est relu en boucle).
- **MAIS** : la table `forward_trades` n'a **pas de colonne `account`**, et `row_hash` est
  **UNIQUE GLOBAL**. Conséquences multi-compte :
  - **Bug de collision** : si le même EA tourne sur le même symbole sur deux comptes (ex. CHoCH
    EURUSD sur 8haa **et** umed), une ligne de journal identique (même `dt|symbol|reason|profit`)
    produit le **même `row_hash`** → le 2e compte est **silencieusement jeté**. Trade perdu, pas
    de Telegram. C'est le vrai trou multi-compte.
  - **Solde/DD/KPI faux** : `monitor.sh` calcule `bal=1000+SUM(profit)` sur **toute** la table et
    le DD global → mélange les comptes. Un compte risque-50 % (ruine) polluerait le solde du live.
- `digest_html.sh` agrège **tout** sur un seul capital 1000 $, sans découpage par compte.

## Conception

### 1. Schéma : ajouter la dimension `account`

`infra/vps/trading-pg/migrate_multi_account.sql` (idempotent) :
- `ALTER TABLE forward_trades ADD COLUMN IF NOT EXISTS account text;` + backfill `'live-8haa'`.
- Index `(account)` et `(account, reason)`.
- Vue **`v_forward_kpi_acct`** = KPI par `account × ea × symbol`.
- Table **`account_meta(account, label, deposit, is_live)`** : libellé humain + capital de départ
  (les comptes n'ont pas tous 1000 $) + drapeau live/démo. Préremplie 8haa (live) + umed (démo).

> Le `row_hash` devient **`account|dt|reason|symbol|profit|exit_price`** → unique **par compte**.
> La collision inter-comptes disparaît, la dédup intra-journal reste (relecture en boucle).

### 2. Monitor multi-compte : `infra/vps/mt5-monitor/monitor_multi.sh`

Remplace `monitor.sh` (même logique news + IA DeepSeek observation + formatage, **inchangés**) :
- **Config étendue** dans `monitor.env` via `JOURNALS_MULTI` (un flux par ligne) :
  ```
  JOURNALS_MULTI="
  live-8haa|metatrader-5-8haa-mt5-1|EA_CHOCH_journal.csv|CHOCH
  live-8haa|metatrader-5-8haa-mt5-1|EA_AG_journal.csv|AGT
  test-umed|metatrader-5-umed-mt5-1|EA_CHOCH_journal.csv|CHOCH
  "
  ```
  Format `account|container|journal|ea_label`. **Rétro-compat** : si `JOURNALS_MULTI` est vide, on
  retombe sur l'ancien `JOURNALS` en taguant `DEFAULT_ACCOUNT` (défaut `live-8haa`).
- **Telegram par trade, toujours avec le compte** : chaque message porte une ligne
  `🏦 Compte : <label>` en tête (ENTER, CLOSE, BLOCK). L'utilisateur sait **toujours** quel compte.
- **Solde / DD / "aujourd'hui" / KPI calculés PAR COMPTE** (`WHERE account=...`), départ lu dans
  `account_meta.deposit`. Un compte ruine-50 % ne pollue plus le solde du live.
- **Robustesse comptes volatils** : avant de lire un conteneur, `docker inspect ... Running` →
  s'il est **down/absent, on saute** (pas d'échec, pas de spam). Un nouveau compte = ajouter une
  ligne `JOURNALS_MULTI` + une ligne `account_meta` (ou laisser le fallback label=account).
- **Dédup** : inchangée et renforcée (row_hash inclut le compte ; `ON CONFLICT DO NOTHING` +
  `RETURNING` → on n'alerte **que** sur les lignes réellement nouvelles).

### 3. Email par compte : `tools/digest_html_multi.sh`

Reprend la carte HTML stylée de `digest_html.sh`, mais **un email par compte** :
- Itère sur `account_meta` **∪** comptes ayant tradé dans la fenêtre (gère apparition/disparition).
- Solde/%/best/worst/détail-par-marché calculés `WHERE account=...`, départ = `account_meta.deposit`.
- En-tête : libellé du compte + **badge LIVE/DEMO** ; pied de page **honnête** : si `is_live`,
  « ARGENT REEL — espérance mesurée, pas de promesse ».
- Sujet : `[Trading][<label>] <période> : <net> $ (<win>% réussite)` → un mail identifiable/compte.
- Périodes inchangées : `daily|weekly|monthly|yearly`.

## Snippets clés

**row_hash par compte (anti-collision) + tag account — monitor_multi.sh, fonction `process`** :
```bash
tsv=$(printf '%s\n' "$data" | awk -F';' -v ea="$ea" -v acct="$account" 'BEGIN{OFS="\t"}
  $13 ~ /^ENTER/ || $13=="CLOSE" || $13 ~ /^BLOCK_(DRAWDOWN|DAILY_LOSS|EXPOSURE)/ {
    h=acct"|"$1"|"$2"|"$13"|"$8"|"$15"|"$16; print h,acct,ea,$1,$2,... }')
```

**Solde/DD/KPI scopés par compte (CLOSE)** :
```bash
tot=$(PG -c "SELECT coalesce(round(sum(profit) FILTER (WHERE reason='CLOSE'),2),0)
             FROM forward_trades WHERE account='$r_acct';")
bal=$(awk -v t="$tot" -v dep="$deposit" 'BEGIN{printf "%.2f", dep+t}')
dd=$(PG -c "WITH c AS (SELECT id,sum(profit) OVER (ORDER BY id) eq
              FROM forward_trades WHERE reason='CLOSE' AND account='$r_acct'),
            m AS (SELECT eq, max(eq) OVER (ORDER BY id) pk FROM c)
            SELECT coalesce(round(max(CASE WHEN pk>0 THEN (pk-eq)/($deposit+pk)*100 ELSE 0 END),1),0) FROM m;")
```

**Conteneur volatil — on saute proprement** :
```bash
docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null | grep -q true \
  || { echo "skip: $container down"; return; }
```

**Boucle multi-compte + rétro-compat** :
```bash
if [ -n "${JOURNALS_MULTI:-}" ]; then
  printf '%s\n' "$JOURNALS_MULTI" | while IFS='|' read -r A C F L; do
    A="$(printf '%s' "$A"|tr -d '[:space:]')"; [ -z "$A" ] && continue
    process "$A" "$C" "$F" "$L"
  done
else
  for j in $JOURNALS; do IFS=':' read -r C F L <<< "$j"; process "$DEFAULT_ACCOUNT" "$C" "$F" "$L"; done
fi
```

**Email : liste des comptes (apparition/disparition) — digest_html_multi.sh** :
```bash
ACCOUNTS=$(PG "SELECT account FROM account_meta
               UNION
               SELECT DISTINCT account FROM forward_trades
                 WHERE account IS NOT NULL AND ingest_at >= now() - interval '$INT'
               ORDER BY 1;")
```

## Déploiement (après revue — l'orchestrateur exécute)

1. **DB** : appliquer la migration (idempotente) :
   `docker exec -i trading-pg-db-1 psql -U trading -d trading < migrate_multi_account.sql`
   — vérifier les libellés/`deposit`/`is_live` dans `account_meta` (ajuster par compte).
2. **Fichiers** : copier `monitor_multi.sh` dans `/opt/mt5-monitor/`, `digest_html_multi.sh` à côté
   des digests ; `chmod +x`. Réutilisent `monitor.env` (mêmes secrets).
3. **monitor.env** : ajouter `JOURNALS_MULTI` (lister 8haa + umed ; **confirmer les vrais noms de
   fichiers journaux** par conteneur, ex. `EA_CHOCH_journal.csv` / `EA_AG_journal.csv`). Optionnel :
   `DEFAULT_ACCOUNT`, `DEFAULT_DEPOSIT`.
4. **Cron** : pointer le `*/5` sur `monitor_multi.sh` (remplace `monitor.sh`) ; les digests email
   sur `digest_html_multi.sh {daily|weekly|monthly|yearly}` (remplace/complète `digest_html.sh`).
5. **Smoke test** : lancer `monitor_multi.sh` une fois à la main, vérifier 1 Telegram par compte
   avec le bon en-tête `🏦 Compte`, et `psql -c "SELECT account,count(*) FROM forward_trades GROUP BY 1"`.

## Points de vérification / hypothèses à confirmer avant déploiement

- **Noms exacts des fichiers journaux** par conteneur (le code lit `COMMON/<journal>` ; à confirmer
  côté EA `EnableCSVJournal` / `OpenCSV`). `JOURNALS_MULTI` doit refléter les vrais noms.
- **Volume Telegram** : umed est un banc d'essai → s'il teste du scalping/risque élevé, il peut
  générer **beaucoup** de messages. Prévu mais à surveiller (rate-limit Telegram ~20 msg/min/chat).
  Option future : router le banc d'essai vers un 2e chat/topic. Non implémenté ici (pas demandé).
- **Backfill** : la migration tague l'historique existant `'live-8haa'` ; si une partie venait
  d'umed, ré-étiqueter avant de se fier au solde par compte.
- Le `row_hash` change de forme → l'historique d'avant-migration garde l'ancien hash, mais comme
  on ne réinsère pas le passé, aucun doublon n'est créé (dédup reste correcte en avant).
```
