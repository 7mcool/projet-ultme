# LIVE_TEST_ROADMAP — Passage en forward-test LIVE, observable et honnête

> Date : 2026-06-24. Statut : **plan d'orchestration / synthèse.** Les agents ne touchent PAS au VPS :
> tout ici est plan, spec et code à **déployer après revue par l'orchestrateur**.
>
> Cette roadmap agrège trois livrables détaillés :
> - **Déploiement EA + garde-équité** → [`reports/LIVE_DEPLOY_PLAN.md`](LIVE_DEPLOY_PLAN.md)
> - **Observabilité multi-comptes (Telegram/email)** → [`reports/OBSERVABILITY_MULTI.md`](OBSERVABILITY_MULTI.md)
> - **R&D détecteur de régime macro + multi-TF + AlphaGo** → [`reports/MACRO_REGIME_DESIGN.md`](MACRO_REGIME_DESIGN.md)

---

## ANCRAGE HONNÊTE (à répéter avant tout passage réel — non négociable)

- L'edge est **réel mais petit et régime-favorable**. Portefeuille B costé 2021-2026 = **PF ~1.16** (régime
  clément, zéro crise dans la fenêtre). USDJPY mesuré **PF 1.18 (clément) → 0.86 (crise 2008)**.
- **Périmètre validé** = **EURUSD (filtre Order Block)** + **USDJPY (CHoCH mécanique)**. Les autres majeures
  n'ont **pas d'edge**. AlphaGo/Or = complémentaire mais basse fréquence (n≈15-55, « trop peu »).
- **Espérances de risque MESURÉES** : 1 %→DD ~18 % calme (≤33 % crise avec garde) ; 2 %→DD ~34 % ;
  **5 %→DD 56 % ; 10 %→DD 93 % ; 20 %→ruine en ~9 mois ; 50 %→ruine en jours.** Au-delà de ~2 %, on
  n'accélère pas la croissance, on augmente la probabilité de ruine. **20 %/50 % = profils de ruine à OBSERVER,
  pas un chemin de croissance.**
- Le **garde-équité MARCHE** (halve le DD de crise : USDJPY 2008 −64 %→−31 %, DD 66.8 %→33.2 %). C'est la
  **première brique de protection** qui survit au test crise. Caveat : mesuré sur proxy CHoCH, à reconfirmer en démo.
- La **vraie preuve = le live forward-test observé.** L'observabilité ne change PAS l'espérance ; elle rend la
  réalité (y compris la ruine des profils haut risque) **lisible en temps réel**.

---

## ORDRE D'ACTION PRIORISÉ (les 4 chantiers)

| # | Chantier | Objectif | Livrable détaillé | Bloque… |
|---|---|---|---|---|
| **1** | **Corriger l'attache EA** | EA_FOREX sur **EURUSDz + USDJPYz** (plus EURJPYz seul) | `LIVE_DEPLOY_PLAN.md` §1 | rien (prérequis #3) |
| **2** | **Garde-équité + observabilité** | protection DD + Telegram/email **tous comptes** | `LIVE_DEPLOY_PLAN.md` §2, `OBSERVABILITY_MULTI.md` | #3 |
| **3** | **Forward-test live + OBSERVER** | lancer, mesurer, ne rien décider à chaud | `LIVE_DEPLOY_PLAN.md` §1.5/§3 | — |
| **4** | **R&D détecteur macro (parallèle)** | mieux protéger la crise que le garde seul | `MACRO_REGIME_DESIGN.md` | — (R&D, succès improbable) |

> Séquence : **#1 → #2 → #3** en série (chaque étape valide la suivante en **démo `umed`** avant la
> **promotion live `8haa`**). **#4 tourne en parallèle**, hors chemin critique du live.

---

## CHANTIER 1 — Attache EA correcte (banc d'essai `umed` d'abord)

**Cause du bug** : en MT5, **une instance d'EA ne trade QUE le symbole de son graphique** (`g_symbol=_Symbol`
au `OnInit`). `EA_FOREX` est attaché à `EURJPYz` seul → ne trade qu'EURJPY (**hors périmètre**). Pour trader
2 paires il faut **2 graphiques + 2 `.set`**.

**Cible** (3 graphiques H4) :

| Graphique | EA | `.set` | Clés |
|---|---|---|---|
| `EURUSDz` | `EA_FOREX` | `EA_FOREX_EURUSD_OB.set` (nouveau) | `RequireOBContext=true`, magic **2026061790** |
| `USDJPYz` | `EA_FOREX` | `EA_FOREX_USDJPY.set` (nouveau) | `RequireOBContext=false`, magic **2026061791** |
| `XAUUSD`  | `EA_AG_TRADER` | `EA_AG_TRADER_validated.set` | inchangé |

> Magics **distincts par paire** (les routines `HasOpenPositionOnSymbol`/`CountTradesToday`/registre
> `RISKLEDGER.<magic>.<symbol>` filtrent par (symbol, magic)). Contenu complet des deux `.set` dans
> `LIVE_DEPLOY_PLAN.md` §1.1.

**Procédure** (détail §1.2-1.5) :
1. **Pré-requis broker** : ajouter `EURUSDz`/`USDJPYz`/`XAUUSD` au Market Watch (suffixe `z` Exness Zero, sinon
   `INIT_FAIL|SELECT`) ; ouvrir chaque graphique en **H4** (le `.set` injecte tout SAUF le Timeframe).
2. **Compile headless** MetaEditor (chemin **absolu** obligatoire, piège connu) → vérifier `0 errors`.
3. **Attache GUI VNC** sur `umed` (9 étapes) : Algo Trading ON, 3 graphiques + bons `.set`, vérifier les
   `CHOCH|INIT_OK|sym=...` + `mode=DEMO`, **sauver le profil `forward_validated`** (= parade au bug 1-graphique).
4. **Limite documentée** : pas d'API CLI pour attacher un EA à un graphique → l'attache se fait en GUI VNC.
5. **Promotion `8haa` LIVE** (après revue) : reproduire `forward_validated`, **détacher l'EURJPYz seul**,
   **NE JAMAIS tuer le terminal `8haa`**. Si compte réel + `AllowDemoOnly=true` → l'EA **journalise seulement**.

---

## CHANTIER 2 — Garde-équité + observabilité multi-comptes

### 2A. Garde-équité (`LIVE_DEPLOY_PLAN.md` §2)

Anti-martingale sur la courbe d'équité : on suit le **pic d'équité** (`GlobalVariable` persistant
`EQPEAK.<magic>.<symbol>`), DD courant = `(peak−equity)/peak`, et on **réduit le lot** :

| DD courant | Multiplicateur | Risque effectif (base 1 %) |
|---|---|---|
| `< 8 %` | ×1.00 | 1.00 % |
| `8–16 %` | ×0.50 | 0.50 % |
| `≥ 16 %` | ×0.25 | 0.25 % |

- Nouveaux inputs : `EquityGuard` / `EquityGuardDD1=8` / `Mult1=0.5` / `DD2=16` / `Mult2=0.25` / `EquityPeakPrefix`.
- Helpers `UpdateEquityDrawdownPct()` + `EquityGuardMultiplier()` codés (§2.4).
- Branché dans `CalculateLot` : scale le **volume**, SL/TP en prix inchangés.
- **Point load-bearing** : le garde doit **PRIMER sur `BoostRiskToMinLot`** (sinon le boost min-lot
  remonte le risque et **annule** la protection ; cap au risque scalé, §2.5).

### 2B. BUG ANNEXE — fuite du registre de risque (PRIORITAIRE, `LIVE_DEPLOY_PLAN.md` §2.7)

Le registre `RISKLEDGER.<magic>.<symbol>` est **écrit à l'ouverture** mais **jamais purgé à la fermeture**
(seulement au `OnInit`). En live, après le 1er trade fermé, le cap croit qu'un risque reste ouvert →
**sur-blocage `BLOCK_EXPOSURE`**. Correctif : purge à 0 dans `OnTradeTransaction` quand plus de position.
**Prérequis** au cap d'exposition du chantier multi-positions. Corriger aussi le `GlobalVariableSet`
d'ouverture pour enregistrer le `riskPct` **effectif (scalé)** au lieu de `RiskPercentBase` brut (§2.6).

### 2C. Multi-positions + cap (`LIVE_DEPLOY_PLAN.md` §4)

- **1 position/paire** déjà imposé (`OnePositionOnly` → `HasOpenPositionOnSymbol`). **Plusieurs paires en
  parallèle** (EURUSD+USDJPY+Or, flux décorrélés = le levier validé).
- **Cap agrégé `MaxAggregateRiskPct` ramené de 20→4** (le 20 ne plafonnait rien à 1 %/paire). Aligné sur le
  risque **effectif scalé** (dépend du correctif 2B).

### 2D. Observabilité multi-comptes (`OBSERVABILITY_MULTI.md`)

**Désirs utilisateur** : Telegram à **chaque trade de chaque compte** + email de **tous les comptes**.

- **Vrai trou diagnostiqué** : `forward_trades` n'a **pas de colonne `account`** et `row_hash` est
  **UNIQUE GLOBAL** → (1) **collision** : même EA/symbole sur 2 comptes (CHoCH EURUSD sur 8haa **et** umed) →
  ligne identique → 2e compte **silencieusement jeté** (pas de Telegram) ; (2) **solde/DD/KPI faux** (calculés
  `1000+SUM(profit)` global → un compte ruine-50 % polluerait le solde du live).
- **Corrections** :
  - **Schéma** : `migrate_multi_account.sql` ajoute `account` (+ backfill `'live-8haa'`), table `account_meta`
    (label/deposit/is_live), `row_hash` devient **par compte** (`account|dt|reason|symbol|profit|exit_price`).
  - **Telegram** : `monitor_multi.sh` — config `JOURNALS_MULTI="account|container|journal|ea"` (rétro-compat
    `JOURNALS`), chaque message porte `🏦 Compte : <label>`, solde/DD/KPI recalculés **`WHERE account=...`**,
    conteneur down sauté proprement (`docker inspect … Running`).
  - **Email** : `digest_html_multi.sh` — **un email stylé par compte**, badge LIVE/DEMO, pied honnête
    (« ARGENT REEL — espérance mesurée » si live).

**Fichiers** : `infra/vps/trading-pg/migrate_multi_account.sql`, `infra/vps/mt5-monitor/monitor_multi.sh`,
`tools/digest_html_multi.sh` (les 2 scripts bash passent `bash -n`).

**À confirmer avant déploiement** : noms exacts des journaux par conteneur (`JOURNALS_MULTI`) ; cible du
backfill (`'live-8haa'`) ; volume Telegram du banc `umed` (scalping/risque élevé → rate-limit ~20 msg/min).

### 2E. Profils de risque en sécurité (`LIVE_DEPLOY_PLAN.md` §3)

Comptes **réels séparés sacrifiables** (5/10/20/50 %), **cloisonnés** du compte principal 1 %, idéalement
conteneur `observation` dédié. Chaque profil ne change que `RiskPercentBase`. Espérance MESURÉE affichée à côté
de chaque profil. Cadrés comme **observations de ruine**, conformes au désir utilisateur de voir la courbe de
mort lui-même — **pas un chemin de croissance**.

---

## CHANTIER 3 — Forward-test LIVE + OBSERVER

1. **Démo `umed`** : laisser tourner 2-4 semaines, vérifier CSV journal + Telegram (1 msg/trade/compte) + email.
2. **Promotion `8haa` LIVE** (orchestrateur, après revue) : profil `forward_validated`, EURJPYz détaché,
   terminal `8haa` **jamais tué**.
3. **Profils de risque** : sur **comptes sacrifiables séparés** uniquement, brancher 5/10/20/50 % → **OBSERVER**
   la ruine mesurée (50 %=ruine en jours), ne rien décider à chaud, dire la vérité dans chaque rapport.
4. **EA réel** : ne passe en ordres réels que sur **décision explicite de l'utilisateur** (`AllowDemoOnly=false`
   en conscience) — l'EA ne bascule jamais le réel de lui-même (charte 2-zones).

---

## CHANTIER 4 — R&D détecteur de régime macro (parallèle, `MACRO_REGIME_DESIGN.md`)

> **Probabilité honnête de succès : faible.** La détection de régime par PRIX a échoué **3 fois**
> (vol-percentile se normalise en crise, EMA200/SMA300 whipsawent). Hypothèse neuve à **falsifier** : une
> variable MACRO **exogène** classerait le régime avant le whipsaw.

- **Données** : **DXY synthétique H4** reconstruit depuis les majeures Dukascopy déjà téléchargées (profondeur
  2003+, couvre crise 2008 ET 2021-26) = **seule** donnée macro intraday profonde. Différentiel de taux
  **exclu V1** (APIs journalières rejetées, colinéaire au prix) ; VIX phase 2 optionnelle.
- **Classifieur TRANSPARENT** (règle causale, **PAS de LLM/XGBoost**) : le risk-off se reconnaît à la
  **SYNCHRONISATION des paires** (dollar monte contre tout), qui — contrairement au percentile de vol — ne se
  normalise pas en crise. 3 états × 3 politiques (NORMAL/PAUSE/INVERSÉ ; INVERSÉ avec méfiance maximale).
- **Protocole 4 barrières** : walk-forward (seuils calés 2003-07/2012-18, testés 2021-25 **ET** 2007-11) ;
  battre take-all dans **les deux** régimes ; permutation test + Bonferroni ; slippage de transition modélisé.
- **VERDICT PRÉ-ENGAGÉ** : le baseline à battre **n'est pas take-all mais le GARDE-ÉQUITÉ qui marche déjà**.
  Si le macro ne fait pas mieux → **REJET documenté** (issue la plus probable). Même en succès, le gain réaliste
  = mieux protéger la crise, **PAS un PF plus haut** (plafond honnête ~1.16).
- **Multi-TF / AlphaGo** : D1-trend a la même faiblesse régime qu'EMA200 (pronostic réservé) ; H1 =
  raffinement d'entrée (le plus défendable). **AlphaGo Or contre-indiqué en multi-TF** : l'Or souffre d'un
  **déficit de données** (n≈15-55), pas de filtres → le multi-TF réduit encore le n. Direction : profondeur
  Dukascopy XAU d'abord, multi-TF seulement si l'edge survit avec n≥~100/régime.
- **Fichiers à coder (pas à exécuter)** : `tools/macro_regime.py`, `macro_regime_wf.py`,
  `multitf_confluence.py`, `alphago_gold_depth.py` (réutilisent `crisis_reval.py`, `chochsim.py`,
  `permutation_test.py`).

---

## SÉQUENCE DE DÉPLOIEMENT (orchestrateur, après revue)

1. **Code EA** : appliquer garde-équité (§2A) + correctif fuite registre (§2B) + cap=4 (§2C) à `EA_FOREX.mq5` ;
   créer les 2 `.set`. Compile headless.
2. **DB** : `migrate_multi_account.sql` (idempotent), ajuster `account_meta` (label/deposit/is_live).
3. **Monitor/digest** : déployer `monitor_multi.sh` (cron `*/5`) + `digest_html_multi.sh`, renseigner
   `JOURNALS_MULTI` (vrais noms de journaux).
4. **Attache `umed`** : profil 3 graphiques + `.set`, sauver `forward_validated`, observer 2-4 sem.
5. **Smoke test** : 1 Telegram/compte avec en-tête `🏦 Compte`, `SELECT account,count(*) … GROUP BY 1`.
6. **Promotion `8haa`** : reproduire le profil, détacher EURJPYz, **terminal jamais tué**.
7. **Profils de risque** : uniquement sur comptes sacrifiables séparés, pour **OBSERVER** la ruine.
8. **R&D macro** : en parallèle dans `mt5-backtest-mt5-1` (venv `/config/mlenv`), hors chemin critique.

---

## RAPPEL FINAL (ancrage)

L'edge est **modeste et régime-favorable**. Le garde-équité est la seule protection prouvée en crise.
**50 % = ruine mesurée**, à observer sur capital sacrifiable seulement — jamais vendu comme croissance.
La vraie preuve est le **live observé**, pas un PF rêvé. Aucun détecteur de régime ne rend un sizing
suicidaire survivable.
