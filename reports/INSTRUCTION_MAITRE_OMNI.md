# INSTRUCTION MAÎTRE — GROSSE MISE À JOUR, CORRECTION ET AMÉLIORATION D'OMNI

> **Document unique et vivant.** Tous les rapports (audit, matrice, corrections, backtest, shadow, bot Telegram)
> atterrissent ici. Dernière mise à jour : **2026-07-17**.
> Politique : Zone 1 (démo/backtest) = liberté totale mesurée ; Zone 2 (réel) = **jamais activé sans décision explicite de l'utilisateur** ; `AllowDemoOnly=true` par défaut.

---

## 0. JOURNAL D'EXÉCUTION

### ✅ Phase 0 — Corrections des notifications (TERMINÉE, déployée, vérifiée le 2026-07-17)

**Fichiers modifiés** (repo `infra/vps/mt5-monitor/`, déployés sur VPS `/opt/mt5-monitor/`) :
- `monitor.sh` — envoi des notifications (cron `*/5`).
- `cron_summary.sh` — résumé matin/soir.

**Sauvegardes VPS** : `monitor.sh.bak.20260717020419`, `cron_summary.sh.bak.20260717020419` (rollback = recopier ces fichiers).

**Correction #1 — « aucun signal » → résumé 1×/jour** *(décision utilisateur)*
- Supprimé : le message « SHADOW OMNI — AUCUN SIGNAL » **par bougie** (trompeur : la ligne « Pourquoi cette notification » était un motif anti-spam, pas la vraie cause).
- Ajouté : un **bilan clair** dans `cron_summary.sh` (matin/soir), agrégé 24 h depuis Postgres, **raisons traduites en français simple**. Les lignes `NO_SIGNAL`/`BLOCK_*` **restent en base** (rien perdu).

**Correction #2 — « signal observé » → interne** *(décision utilisateur)*
- Supprimé : l'envoi Telegram du bloc `OBS_SIGNAL` (`monitor.sh`).
- Conservé : INSERT `forward_trades` + avis IA + digests email/HTML. **Zéro donnée perdue** (649+ lignes déjà en base).

**Correction #3 — notifs de trades : vraies + sans jargon** *(décision utilisateur : vrai solde, regroupé)*
- **Vrai solde** : lu en direct depuis le log EA (`MQL5/logs/*.log`, UTF-16LE, ligne `…ACCOUNT… bal=`), **cache 15 min rafraîchi à chaque cycle**. Vérifié : **9929.00 $** (fini le **1000 $ codé en dur** → qui affichait ~552 $, faux d'un facteur ~18×).
- **$ exacts pour TOUT instrument** via l'invariant de sizing (perte au SL = risque % × solde) → corrige les pips/$ **absurdes pour XAG/BTC/ETH** (ne sont plus traités en FX 5-chiffres).
- **Drawdown** recalculé sur la vraie base (dépôt réel) et non plus sur 1000 $.
- **Zéro jargon** : le dump « Technique » (regime=, TCbias=, smc_ver=, ob_ctx=, mult_*…) est traduit en clair (« tendance de fond baissière, mouvement fort, momentum vendeur, Trading Central baissier »).

**Vérifications faites** : `bash -n` local + VPS OK ; `monitor.sh` 1 cycle rc=0 sans erreur ; cache solde = 9929.00 ; bilan quotidien renvoyé et rendu correct.

**Découvertes de la vérification** (documentées, pas encore corrigées) :
- **Réconciliation `DiagnosticOnly`** : le `.set` du repo indique `DiagnosticOnly=true` (shadow) **mais le live exécute de vrais ordres démo** (48 h : ENTER_BUY 10, ENTER_SELL 8, CLOSE 20). → La config chargée sur les 11 charts **diffère du `.set` repo**. L'EA **trade réellement le démo**.
- **Performance** : sur 24 h, 9 ouverts / 8 fermés / **1 seul gagnant**, −135.62 $ ; `BLOCK_LOSS_STREAK` déclenché 7×. C'est le **comportement de trading** (large H1 multi-symboles), traité en Phase 3+ — hors périmètre des corrections de messages.

### ✅ Phase T (v1) — Bot Telegram DeepSeek + supervision LECTURE SEULE (code-complet le 2026-07-17)

Nouveau service `services/omni-telegram-bot/` (aiogram 3, Python 3.12, Docker) :
- **Discussion DeepSeek** (conversation, historique/utilisateur, contexte limité, « en train d'écrire », découpage messages, erreurs claires) + actions guidées (résumer la journée, analyser, expliquer un trade / un signal refusé).
- **Lecture seule** : tableau de bord, dernières entrées, historique, signaux (statut + raison), état système — depuis `trading-pg-db-1`.
- Rôles **admin/lecture-seule**, anti-spam, aucune clé dans les logs, `.env`/`data` gitignorés.
- **Actions qui modifient les trades = NON incluses** (différées après validation ; pont de commande vers l'EA + confirmation).
- Vérifié : `py_compile` OK ; logique `texts` testée ; image Docker construite (Python 3.12).

### ✅ Phase T (v1) — DÉPLOYÉE ET EN LIGNE (2026-07-17, 05:19 UTC)

- Conteneur `omni-telegram-bot` **Up**, polling sur **@AITradingcoolBot** (le même bot que les notifs OMNI), aucune erreur.
- Admin = `8641117832`. Token + clé DeepSeek lus depuis `monitor.env` (jamais exposés). `.env` en `chmod 600`.
- **DeepSeek testé end-to-end depuis le conteneur = OK** → la discussion fonctionne.
- **Actif** : discussion DeepSeek + menus. **Débranché pour l'instant** : tableau de bord trading (`TRADING_DATABASE_URL` vide → à câbler en joignant le réseau Postgres). **Non inclus** : actions qui modifient les trades (staged).

### ✅ Phase T+ — Tableau de bord câblé (2026-07-17)
Bot joint au réseau `trading-pg_default` (déclaratif dans le compose = persistant) + `TRADING_DATABASE_URL` renseignée (mot de passe jamais exposé). Testé : `dashboard()`/`signals()`/`recent_closes()` renvoient de vraies données. Le bot montre désormais solde cumulé, 24 h, positions, historique, signaux (statut + raison).

### ✅ Phase 1 (partie 1/3) — Watchdog anti-crash EN LIGNE (2026-07-17)
`infra/vps/mt5-monitor/mt5_watchdog.sh` déployé + cron `*/5`. Détecte : conteneur arrêté / marqueur crash-deadlock récent (log terminal) / journal figé >90 min (marché ouvert) → **`docker restart` + alerte Telegram**, avec cooldown 30 min + garde marché + mode `WATCHDOG_DRY_RUN`. Essai à blanc = « OK age=1768s » (sain). **Le trou aveugle du 16/07 19:24 ne peut plus se reproduire silencieusement.**

### ✅ Phase 1 (parties 2/3 et 3/3) — DÉPLOYÉES sur l'EA live (2026-07-17, ~05:57 UTC)

Recompilation de `EA_OMNI.mq5` v2.16 (1875→1919 lignes), **7 edits strictement log-only** — aucun chemin d'exécution touché.
- Backup conteneur : `EA_OMNI.mq5/.ex5.bak-p1-20260717054837`.
- **Compilation : 0 erreur, 0 warning** (MetaEditor headless). Redémarrage conteneur → INIT_OK sur tous les charts, `mode=DEMO ORDRES AUTORISES`, aucune erreur de chargement, AlphaGo `iCustom` chargé.
- **SIGNAL_DECISION_TRACE** ✅ vérifié en direct : lignes NO_SIGNAL portent désormais `no_signal_reason=pas_de_cassure_structure dec_status=NO_SIGNAL` (dans le Context, col Reason inchangée → compatible monitor/Postgres).
- **AlphaGo shadow** ✅ vérifié en direct : chaque bougie logge `ag_sig / ag_dir / ag_val / ag_repaint / ag_exec`. `ag_exec=N` (AlphaGoCanExecute=false → **jamais tradé**). `ag_repaint` = « na » sur la 1re bougie post-restart (normal), passe à Y/N dès la clôture suivante.
- Non-régression : INIT_OK identique, ordres inchangés (edits log-only).
- Nouveaux inputs : `UseAlphaGoShadow=true`, `AlphaGoCanExecute=false`.

### ✅ Phase 2 — Instrumentation log-only DÉPLOYÉE (2026-07-17, ~06:12 UTC)
Recompile 0/0. Ajouté au Context (log-only, vérifié en direct) :
- **Ichimoku** (`iIchimoku` 9/26/52) : `ichi_pos` (above/inside/below Kumo), `ichi_kumo` (bull/bear), `ichi_tk_kj`, `ichi_price_kj`, `ichi_kijun_pts`. *(NB : position vs Kumo lue au shift 1 — à valider contre le graphe avant de la trader.)*
- **Points Pivots** journaliers : `piv_pp/piv_r1/piv_s1/piv_zone/piv_up_pts/piv_dn_pts`.
- **3 unités de temps** : `mtf_m15/mtf_h1/mtf_h4` + `mtf_conv` (STRONG_ALIGNED / MEDIUM_01/02 / WEAK / CONFLICT / UNCLEAR).
- (SL-plans / exit-variants / Breakeven contrefactuel = Phase 2b, nécessitent des hooks de cycle de vie du trade.)

### ✅ Phase 3 — Garde-fous DÉPLOYÉS mais INERTES par défaut (2026-07-17)
Recompile 0/0. Code en place, **comportement identique à l'actuel** tant que non activé (non-régression exacte confirmée : aucune garde ne se déclenche aux défauts). Nouveaux inputs :
- `StopWinDailyPct=0.0` (0=off) — arrêt des entrées si gain du jour ≥ X% (par symbole). ALTI: +1%. → `BLOCK_DAILY_TARGET`.
- `DailyLossIncludesFloating=false` — inclut le P&L flottant dans la perte du jour.
- `MaxCorrelatedPositions=0` (0=off) — plafond de positions partageant une devise. → `BLOCK_CORRELATED`.
- `OBApplySymbols="EURUSD"` (=actuel) — élargir à `"EURUSD,EURJPY,XAU"` pour l'edge OB mesuré.
- (Rappel : `MaxConsecutiveLosses` et `RiskPercentMax` sont déjà des inputs → ajustables en .set.)

**Activation = décision consciente de l'utilisateur** (change le trading démo). Valeurs recommandées à confirmer avant application.

### ⏳ En attente
- **Activation Phase 3** (valeurs de garde-fous à choisir par l'utilisateur).
- Phase 2b (SL-plans / sorties / Breakeven contrefactuel) ; affiner `ag_repaint` et le shift Kumo.
- Phase 4+ (shadow/backtest comparatifs, démo élargie, réel jamais auto).
- Phase 1 (watchdog anti-crash, SIGNAL_DECISION_TRACE, AlphaGo shadow) — non démarrée.
- Phase 2 (instrumentation Ichimoku/3UT/pivots/SL/sorties/BE) — non démarrée.
- **Checkpoint obligatoire avant Phase 3** (change le comportement de trading, même en démo).

---

## 1. Priorité 1 — RÉSOLU : signal EURUSD BUY « étoilé » de ~19h00 (16/07)

**Verdict : le bot était HORS LIGNE (crash), et même en ligne il n'aurait pas acheté.**
- **Crash** terminal MT5 à **19:24:07 UTC** (crashlog + deadlock réseau), **offline ~4h37** jusqu'à 00:01. Aucune clôture de bougie ≥ 20:00 évaluée.
- À 19:00 : biais **baissier** (NO_SIGNAL) **et** une position **SELL EUR/USD déjà ouverte** → tout achat = `BLOCK_POSITION_OPEN` (`EA_OMNI.mq5:416`).
- L'« étoile » vient de **AlphaGo_v11T sur le MT5 local** de l'utilisateur : **pas installé sur le VPS**, l'EA live tourne sur un moteur **SMC + Trading Central** et **ne lit aucun `iCustom`**. → par conception, le bot ne trade pas une étoile AlphaGo.
- **Décision** : brancher AlphaGo dans le bot (Phase 1, **shadow d'abord**) + watchdog anti-crash.

---

## 2. État live vérifié (audit)

- **EA** : `EA_OMNI.mq5` v2.16 ; compte **DEMO** `436506275 / Exness-MT5Trial9`, **solde ~9929 $** ; `AllowDemoOnly=true` ; **11 graphiques** ; set live H1 (AUTO, RiskBase 2/Max 8, cap 16).
- **Modules présents** (à conserver) : CHoCH/Trend/MeanRev/Scalp + AUTO ; OB (gate EURUSD only) ; SMC log-only (liq/FVG/OB/sweep/OTE/AMD) ; `CalculateLot` ; 8 multiplicateurs ; `EquityGuard` ; RISKLEDGER ; `CheckGlobalSL` ; DD depuis pic ; portes IA/macro/news/TC/TV ; CSV 17 colonnes.
- **CSV** : `DateTime;Symbol;TF;Session;Dir;Entry;SL;TP;Lot;RiskPct;Spread;ATR;Reason;ExitReason;Profit;ExitPrice;Context`.

### Matrice formation → OMNI (détail dans `formations/BACKLOG_OMNI*.md`)

| Concept | État | Action |
|---|---|---|
| Ichimoku (Tenkan9/Kijun26/SB52/Chikou/Kumo) | absent | logger l'état puis A/B vs CHoCH (log-only) |
| 3 unités de temps | partiel | corriger shift 0→1 ; A/B convergence H4+D1 |
| Points Pivots | absent | calculer + logger distances→R1/R2 ; A/B TP partiel |
| Plans SL techniques | partiel | ajouter SL structurel log-only puis A/B |
| Variantes de sortie | présent | FIX 1R domine ; tester cassure-Kijun / R1-R2 sur XAU |
| Breakeven 1R contrefactuel | partiel | logger issue avec/sans BE ; A/B |
| Sizing exact + perte SL=% | présent | vérifier `risk_final=%intention` portes neutres |
| Garde-fous compte | partiel | +1%/j ; option 3 pertes ; flottant dans perte du jour ; expo corrélée |
| SIGNAL_DECISION_TRACE | partiel | enum unifié RECEIVED…VISUAL_ONLY |
| Journal enrichi | présent | + colonnes pivots/Ichimoku/statut |
| Fiche pré-trade / Étoile trader | absent | observabilité pure (offline / digest) |

### Bugs actifs confirmés (à traiter dans les phases suivantes)

| Bug | Fichier | Gravité |
|---|---|---|
| Fuite GlobalVariables gestion (`PTP./TRL./AICUT.`) non purgées au CLOSE | `EA_OMNI.mq5:288/295/304` | faible |
| Filtre OB câblé **EURUSD only** (EURJPY/XAU jamais filtrés) | `:381` | moyenne |
| Perte journalière **ignore le flottant** | `:1477` | moyenne |
| `RegimeMode==2` (inversion expérimentale) présent, inerte (défaut 0) | `:546` | faible |
| `.ex5` local périmé vs source | `src/EA_OMNI.ex5` | faible |

---

## 3. Phases (Bloc A = après approbation, sans re-validation ; checkpoint avant Phase 3)

- **Phase 0** ✅ Corrections notifs (fait).
- **Phase 1** — Watchdog anti-crash + SIGNAL_DECISION_TRACE (log-only) + **chantier AlphaGo** (déployer l'indicateur, câbler `iCustom`, miroiter en shadow, repaint tick vs clôture ; `AlphaGoCanExecute` off par défaut).
- **Phase 2** — Instrumentation log-only : Ichimoku, 3UT, pivots, plans SL, variantes de sortie, Breakeven 1R contrefactuel, journal enrichi (I1–I20) + migrations/vues Postgres.
- **Phase 3** *(checkpoint requis)* — Risque & garde-fous : sizing vérifié ; perte du jour incluant le flottant ; +1 %/jour ; option 3 pertes ; cap exposition corrélée ; corriger cap 20 % vs ALTI [0,125 % ; 2 %] ; élargir OB (EURJPY/XAU). Formule ALTI = `Nb_lots = ROUNDDOWN((Capital × Risque%)/(Valeur_point × Stop_pts), 0)`.
- **Phase 4** — Shadow & comparaison (seuils : PF ≥ 1,25 ; +0,10R ; t-jour ≥ 2 ; DD ≤ 14R).
- **Phase 5** — Démo contrôlée (candidats ayant passé les seuils).
- **Phase 6** — Préparation du réel (jamais activé sans accord explicite).

---

## T. Phase T — Bot Telegram interactif (DeepSeek + contrôle du système) — demandée le 2026-07-17

**Contexte** : le « bot actuel » est aujourd'hui **à sens unique** (`monitor.sh` envoie via curl ; aucun processus interactif). Discuter avec DeepSeek + piloter le système = **nouveau service bot** (aiogram 3, polling/webhook, Docker) sur le **même token**. Clé DeepSeek déjà présente (`DEEPSEEK_KEY`).

**Principe de sécurité** (aligné avec la demande §14 de l'utilisateur) :
1. **Version LECTURE SEULE d'abord** : tableau de bord, positions, historique, signaux, discussion DeepSeek.
2. **Actions sensibles ensuite** (fermer une position, déplacer un SL, changer le risque, activer le réel) : **uniquement après validation**, avec rôles (admin/lecture seule), **confirmation par action**, et **jamais** de bascule réelle autonome. L'IA **explique/propose**, elle **n'exécute jamais** seule ; le plafond de risque final reste absolu.

**À cadrer avec l'utilisateur** : quel token/bot exact (`monitor.sh` en pousse **et** un conteneur `romeo-hodigibot` existe déjà sur le VPS), périmètre du premier livrable.

---

## Règles non négociables

Conserver les capacités acceptées ; ne pas simplifier (IA/news/macro/TC/TV/SMC/PostgreSQL) ; ne pas remplacer une mesure par une promesse de cours ; **ne rien modifier silencieusement** ; ne pas réactiver `AICutLosers` ; toute nouveauté en **observation/shadow** d'abord ; jamais forcer le lot minimum ; **plafond de risque final absolu** ; tout ordre/refus **explicable** ; **aucune activation réelle** sans accord ; backup + compilation 0/0 + non-régression avant déploiement ; ne jamais inventer un résultat.

## ⚡ Bascule SHADOW → LIVE (demande utilisateur 17/07, Zone 1 démo)

**Motif utilisateur** : perte de confiance dans le shadow (« la dernière fois j'ai perdu une semaine, il ne mesurait pas correctement »). Décision : **tout exécuter réellement sur le DÉMO** pour mesurer sur de vrais fills. Conforme charte Zone 1 (« mesurer les courbes de ruine, apprendre où ça casse »).
- **Le compte RÉEL n'est jamais touché** : `AllowDemoOnly=true` intact. « Live » = exécution réelle sur démo.
- Attendu honnête : **plus de trades, plus de drawdown** sur le démo — c'est le prix de la vraie mesure, pas une phase de profit.
- Implémenté via un interrupteur unique `ExecuteEverything=true` : supprime les OBS_SIGNAL (mesure-edge + gardes stale/spread/cluster ne renvoient plus au shadow), et **AlphaGo exécute** (`AlphaGoCanExecute=true` + chemin d'ordre câblé, reason=`ALPHAGO_LIVE`).
- **Gardes de risque ÉLARGIES en mode mesure** (demande user « plus larges pour bien mesurer ») : `MeasureMaxDailyLossPct=40`, `MeasureMaxDrawdownPct=45`, série de pertes désactivée, `MeasureMaxTradesPerDay=999`, expo agrégée 60 %, **SL global plancher 50 %** (évite le zéro pur tout en laissant voir la ruine). Réversibles.
- **DÉPLOYÉ + CONFIRMÉ (2026-07-17, 06:52 UTC)** : recompile 0/0, INIT_OK = `exec_all=Y(shadow vide->tout execute) ag_exec=Y … mode=DEMO`. Backup `EA_OMNI.mq5.bak-live-20260717064804`.
- Réversible : `ExecuteEverything=false` restaure le comportement mesuré-edge + gardes serrées.

## ✅ Module Order Flow crypto — moteur Python DÉPLOYÉ + EN DIRECT (2026-07-17, 07:07 UTC)

`services/orderflow/` (Python 3.12, Docker), conteneur `orderflow` sur le VPS. Décision : moteur d'abord, UI web ensuite.
- **Adaptateur Binance public** (spot) : REST `exchangeInfo`/`depth`/`trades` + WS combiné `aggTrade` + `depth20`, reconnexion + backoff, résolution de l'agresseur. Endpoints vérifiés 2026-07-17 (`endpoints.py`), interface `CryptoMarketDataProvider` pour brancher Bybit/OKX ensuite.
- **Indicateurs purs testés** (7 tests verts) : Delta, CVD, Order-Book-Imbalance, Volume-Profile (POC/VAH/VAL), Footprint, VWAP, gros-trade par **percentile**, vitesse ; **score de pression [-100,+100]** pondéré.
- **Alertes** (score/carnet/gros-trade, cooldown) + Telegram optionnel ; **Postgres optionnel** (bougies+alertes, rétention).
- **Vérifié en direct** : `Binance WS connecte` + battement `BTCUSDT score=4 delta=377221 cvd=377221 obi=-0.57 tps=6.7`, `ETHUSDT score=-21 …`. Compute-only pour l'instant (DB/Telegram vides).
- **À câbler quand tu veux** : `CRYPTO_DATABASE_URL` (réseau `trading-pg_default`) + `CRYPTO_TELEGRAM_*` → persistance + alertes Telegram. Extensions : Bybit/OKX, carnet complet (séquence), futures (OI/funding/liquidations), UI web.

## ✅ Phase 2b — Plans SL + contrefactuel de sortie DÉPLOYÉS (2026-07-17, 09:49 UTC)

Recompile 0/0 + **revue adverse 3 angles = SAFE_TO_DEPLOY** (non-régression / look-ahead / cycle GV). Log-only.
- **Plans de SL candidats** au signal : `slplan_atr_pts / slplan_candle_pts / slplan_swing_pts / slplan_kijun_pts` (comparer les placements de stop). Vérifié en direct.
- **Contrefactuel de sortie** à la clôture : `cf_mfe_r` (max favorable en R), `cf_mae_r` (max adverse), `cf_be_would` (le prix a-t-il atteint +1R → BE-1R aurait déclenché). Via GV `OF_*` par symbole (OnePositionOnly), balayage bougies entrée→sortie.
- Caveats mineurs (log-only, sans effet ordre) : entrée = prix visé (pas fill exact), plafond 500 bougies, fuite GV possible si clôture manuelle.

## ✅ Order Flow — notifs coupées + utilité clarifiée (2026-07-17)
Le moteur Order Flow **ne nourrit PAS OMNI** (analyse crypto séparée). Notifs Telegram **coupées** (moteur + Postgres continuent). **Vrai levier à venir : brancher le score Order Flow dans les trades crypto d'OMNI (BTC/ETH) comme confluence mesurée.** Refresh shadow (`mt5-shadow-audit` cron) **désactivé** (vestigial en mode LIVE, source du bug de vue).

## ✅ Order Flow → OMNI + BLOCK_POSITION_OPEN élargi (2026-07-17, ~10:40 UTC)

- **Order Flow branché dans OMNI (crypto)** : le moteur écrit `OF_<BTC/ETH>.txt` (score) dans Common/Files ; l'EA le lit (`of_score/of_dir/of_fresh` au Context) et l'applique en **sizing crypto léger** (`UseOFCryptoSizing` : aligné fort +15 %, contra fort −15 %, neutre sinon / hors crypto / pont périmé). Vérifié en direct : `of_score=36 of_dir=1 of_fresh=Y`. **Bug corrigé** : MQL5 lisait l'UTF-8 en UTF-16 → `FILE_ANSI` + fraîcheur robuste (abs, 5 min).
- **BLOCK_POSITION_OPEN élargi** à `MeasureMaxPositionsPerSymbol=4` sous ExecuteEverything (plus de trades pour mesurer), plafond de marge par ordre intact.
- **Registre de risque corrigé (3 tours de revue adverse)** : clé par **ticket** (fin du sous-comptage 4×), garde **clôture-totale** (partiel conservateur), cast **pleine largeur** (long), et **auto-correctif** (`ReconcileLedger` à chaque bougie). Contrefactuel Phase 2b re-clé par ticket. Verdict final : **SAFE_TO_DEPLOY**.
- Caveats mineurs notés (log-only / edge async réel) : fuite lente GV OF_* si clôture-totale mal détectée ; `_pid==0` en exécution asynchrone réelle (négligeable sur démo synchrone) ; clés AICUT./PTP./TRL. encore en (int) (hors périmètre risque).

## ✅ Bilan mesure + retour à la porte qualité (2026-07-18)

**Bilan vendredi 17/07 (mode « tout exécuter »)** : 20 clôtures, **18 au SL / 2 au TP**, win rate **15 %**, **P&L −685,86 $**. `gate_src` vide sur ~tous les trades = flux **hors segment mesuré** (non TC-aligné). Contrefactuel BE-1R : 1 seul SL-perdant avait atteint +1R → **le Breakeven ne réglerait presque rien** (les trades perdaient dès le départ). Seule famille positive : MEANREV (+49).

**Verdict mesuré** : le flux **non filtré perd** (la porte qualité TC-aligné, PF 1.49, servait). La bascule « tout exécuter » a répondu à sa question.

**Correction (demande user « trop de SL, respecter les stratégies »)** : `ExecuteEverything=false` → porte qualité réactivée (`exec_all=N`, `exec_gate=EDGE_ONLY`), pause-pertes/1-pos-paire/gardes serrées restaurées. **Seul le segment TC-aligné trade en vrai** ; le reste reste mesuré (OBS_SIGNAL), pas tradé. Effet à la réouverture forex. Réversible. Compile 0/0, revue non requise (retour au chemin éprouvé).

## ✅ PIVOT D1 + test-everything restauré (2026-07-18, ~10:42 UTC) — supersede la section ci-dessus

**Recadrage utilisateur** : « j'ai dit de tout tester dans l'objectif d'atteindre un objectif raisonnable pour commencer puis viser plus haut ». Mon `ExecuteEverything=false` de la veille **contredisait** cet objectif (protéger un démo inutilement + renvoyer le reste au shadow non-fiable). Corrigé.

**Décision utilisateur (2 questions tranchées)** :
1. **On ne trade plus sur H1. Signaux sur chaque bougie D1** — les **11 symboles** (forex + BTC/ETH/XAG) passent en D1.
2. **Tout exécuter sur D1** (`ExecuteEverything=true` restauré). Sur D1 c'est sain : ~1 signal/symbole/jour → **supprime structurellement l'arrosoir H1** (flip-flop intraday, empilement multi-positions — ex. 3 XAU stoppés dans la même minute vendredi).

**Pourquoi le SL en série de vendredi** : pas un bug d'exécution (SL placé+déclenché correctement), mais **discipline non respectée** = rythme H1 + tout-exécuter → flot de signaux bruts, quasi tous en VENTE, hors segment validé. D1 attaque la racine.

**Honnêteté (ancrage)** : l'edge validé l'était en **H4** ; **D1 n'est pas encore mesuré** → on MESURE, on ne promet pas. Plausiblement plus propre (moins de bruit). Stops D1 plus larges → lots plus petits pour le **même % risque** (invariant tient), trades tenus plusieurs jours (overnight/weekend).

**Mise en œuvre technique (durable)** : le TF est un input EA. Le défaut source ne suffisait PAS (valeur `Timeframe=16385` **persistée par graphique** l'écrasait — les profils `.chr` ne contiennent pas la config 11-charts, elle vit dans un état non trivial). Solution : **renommer l'input `Timeframe` → `WorkTF`** (67 occ.). Un **nom d'input neuf n'a aucune valeur persistée** → il prend le défaut source `PERIOD_D1` sur les 11 charts (même mécanisme qui a fait prendre `ExecuteEverything`). L'ancien `Timeframe=16385` devient orphelin ignoré. Réversible.

**Vérifié** : compile **0/0**, restart, `INIT_OK` des **11 charts = `TF=PERIOD_D1 exec_all=Y`**, aucune erreur barres/handles D1, `AllowDemoOnly` intact (compte démo, réel bloqué). Backups : `EA_OMNI.mq5.bak-d1-*` (VPS) + `EA_OMNI.mq5.pre-worktf` (scratchpad). **Premiers signaux D1 à la réouverture forex (dim ~22:00 UTC / lun)** — 1 éval/jour/symbole à la clôture D1 broker.

## Décisions prises (utilisateur, 2026-07-17)

1. « Aucun signal » → **résumé 1×/jour** (fait).
2. Notifs de trades → **vrai solde, résultat global regroupé** (fait).
3. Étoile AlphaGo → **branchée dans le bot**, mesurée en shadow d'abord (Phase 1).
4. Bot Telegram DeepSeek + contrôle → **à construire**, lecture seule d'abord (Phase T).
5. Garde-fous Phase 3 → **déployés mais laissés INERTES** (choix utilisateur) : observer d'abord les mesures Phase 2, activer plus tard. Aucun changement de comportement de trading pour l'instant.
