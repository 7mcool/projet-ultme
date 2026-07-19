# ROADMAP_SYSTEME — Architecture complète, mesure-first (synthèse workflow `architecture-roadmap`)

Charte (figée, non négociable) : **backtest/démo UNIQUEMENT, aucun réel**, FIX1R conservé, 1 position/symbole,
max 3 trades/jour, pas de grid/martingale, `AllowDemoOnly` intact, **IA strictement OFFLINE** (jamais dans la
boucle de trade). Toute brique respecte cela ou est rejetée.

## (A) Où en est le projet
- **Côté EDGE : 2 candidats backtest, 0 validé.** CHoCH H4 {EURUSD,USDJPY} et AG+sweep {EURUSD,GBPUSD} sont
  costés OOS-positifs mais **N_TEST minuscule** (EUR=5, GBP=10), winrate AGT ~70 % probablement sur-optimisé.
  **Rien n'avance côté edge tant que la démo n'a pas confirmé backtest ≈ live.** = verrou n°1.
- **Mesuré et clos (ne pas rouvrir)** : seuls **sweep** (AG) et **OB** (CHoCH) tiennent OOS, pair-specific.
  Volume retombe à 0 OOS. ADX/momentum/BOS/session/structure = bruit. Trailing/partiel/RR2/RR3 < FIX1R.
  Poids-égal multi-facteurs = le piège qui a tué V1→V7 (~35 % win).
- **Reste côté edge** : (1) décorréler le portefeuille (concentration EUR/USD + risque instantané 4 % = LA
  faiblesse), (2) séparateur pour USDJPY-AG (sweep=0), (3) news/COT en marginal. Tout MEASURE-FIRST.
- **Côté INFRA** : le levier prouvé (portefeuille +85.8 %/3Y) n'a **pas son plafond de risque** ; le forward-test
  est lu à la main. Observabilité read-only = autorisée (sert la démo) = NOW.

## (B) Phases ordonnées (chaque phase a un GATE mesurable)

### PHASE 0 — Garde-fou de risque + observabilité — **NOW** (~1.5-2 j)
- **Plafond d'exposition agrégée inter-EA** via MT5 Global Variables partagées `RISKLEDGER.<magic>.<symbol>`.
  Insertion dans `ProcessClosedBar` APRÈS la garde 1-position/symbole : `BLOCK_EXPOSURE` si
  `AggregateOpenRiskPct()+RiskPercentBase > MaxAggregateRiskPct` (défaut 2.5). Écriture GV à l'ouverture,
  effacement au CLOSE, purge à OnInit. Le cap **resserre** seulement (jamais le sizing FIX 1 %, jamais un garde-fou).
- **Pipeline lecture seule** CSV→n8n (`n8n-u8fj-n8n-1`)→Postgres (`siresto-pg`)→Telegram : ingest 5 min,
  upsert idempotent (`row_hash UNIQUE`), alertes ENTER/CLOSE/BLOCK_*/dérive, vue `v_forward_kpi`, récap quotidien.
- **GATE** : (1) `EnablePortfolioCap=false` reproduit à l'identique `EXIT_FIX1R_EURUSDm_3Y = 21 tr, +69.04,
  PF 2.62` (non-régression) ; cap 2.5 % → 3e flux concurrent bloqué (`BLOCK_EXPOSURE`, aucun ordre).
  (2) `v_forward_kpi` ≡ `forward_demo_stats_vps.sh` chiffre-à-chiffre ; alerte Telegram < 5 min ; zéro doublon.

### PHASE 1 — Confirmation forward-test démo — **NOW (passif), VERROU BLOQUANT**
- Laisser tourner CHoCH (EUR/JPY) + AGT (EUR/GBP) en démo, instrumenté par Phase 0.
- **GATE** : sur ≥ ~20 trades clôturés/flux, `PF_démo ≥ 0.8 × PF_backtest_cible`, pas de dérive directionnelle,
  spread/slippage conformes aux coûts backtestés. **Tant que ce gate n'est pas franchi, Phases 3-4 gelées.**

### PHASE 2 — Décorrélation (vrai levier d'edge restant) — **MEASURE-FIRST, en parallèle de Phase 1** (offline)
- Étape 0 broker reality : lister symboles réels du compte Zero (suffixe ≠ `m`), relever spread/commission/
  VOLUME_MIN/tick/profondeur H4. Drop si historique < 3 ans ou coût > ~0.4 R.
- Réutiliser `EA_AG_RESEARCH` (observe) + backtest costé, split DEV/TEST. **Seul code neuf : `tools/correlate_streams.ps1`**
  (chevauchement temporel, concordance directionnelle, corrélation P&L mensuelle vs flux existants).
- Ordre : **USDCHF (1)**, **AUDUSD (2, un seul commodity-FX)**, **XAUUSD sur AG+sweep UNIQUEMENT (3** — interdit
  sur CHoCH, déjà échoué DEV+34→TEST−17.5), BTCUSD (4, conditionné coût), indices US (5, suspect doublon),
  EURJPY/NZDUSD (DEFER).
- **GATE (marché RETENU si TOUT vrai)** : E[R] filtré >0 N≥30 ; PF 3Y costé ≥1.15 ; **net TEST OOS >0** ;
  maxDD solo <15 % ; **chevauchement temporel ≤30 %** ET **concordance directionnelle ≤60 %** ET
  **corrélation P&L mensuelle ≤0.30** ; coût ≤ ~0.4 R. (N'ACTIVER en démo qu'APRÈS gate Phase 1.)

### PHASE 3 — Filtres déterministes (news puis COT) + score — **MEASURE-FIRST, APRÈS gate Phase 1**
- **News/calendrier** (priorité 1, 100 % déterministe/backtestable) : CSV `datetime;currency;impact;event`
  (ForexFactory/FRED ou export unique `CalendarValueHistory` MT5), colonne `news_dist_min`, balayage
  X∈{15,30,60,120} min. Effet probable faible sur E[R] H4, **plausible sur maxDD** (slippage NFP).
- **Score pondéré par lift OOS mesuré** : `poids_i = round(3 × lift_OOS_i / lift_OOS_max)`, 0 si TEST E[R]≤0.
  Attendu ≈ sweep-seul sur EUR/GBP → vraie valeur = **ordonnanceur d'exposition** (prioriser plus haut score
  quand le cap Phase 0 recale des flux), jamais boost de risque. Adopté SEULEMENT s'il bat +0.200 R OOS à N conservé.
- **COT CFTC** : priorité basse (facteur lent, attente FAIL), horodaté à la date de **publication** (anti look-ahead).
- **GATE** : facteur gardé seulement si `E[R|sweep=1,X=1] − E[R|sweep=1,X=0] > +0.05 R` en TEST OOS, perte trades
  <25 %, sur ≥2 paires. Sinon DROP.

### PHASE 4 — V2 lourd (dashboard riche, DB analytique, copy-trading) — **DEFER** (base validée + volume)

## (C) Séquence critique (règles d'ordre dures)
1. **Cap de risque AVANT d'élargir le nombre de flux** (jamais un 5e flux démo sans plafond → sinon risque >4 %).
2. **Décorréler AVANT d'empiler du risque** (un marché n'entre en démo qu'après le gate corrélation).
3. **La démo confirme AVANT toute infra lourde / edge externe** : Phase 2 se *mesure* en parallèle mais ne se
   *déploie* (flux démo, news en dur) qu'après le gate Phase 1.

## (D) Verdict par idée
| Idée | Verdict | Pourquoi |
|---|---|---|
| Plafond d'exposition agrégée | **GARDER — NOW** | Chantier #1 mesuré ; risque ×4 non capé ; GV terminal backtestable |
| Observabilité read-only (n8n→PG→Telegram) | **GARDER — NOW** | Sert la démo ; tuyau SSH/iconv déjà éprouvé ; déterministe |
| IA OFFLINE (autopsie, triage, lecture démo) | **GARDER — NOW (déjà là)** | Seul usage légitime ; produit des artefacts mesurables |
| Score multi-facteurs | **MESURER** (pondéré lift OOS) | Poids-égal = piège V1→V7 ; vraie valeur = ordonnanceur d'expo |
| News / calendrier | **MESURER (prio 1)** | 100 % déterministe ; plausible sur maxDD |
| Multi-marché décorrélé | **MESURER (vrai levier)** | Portefeuille = seul levier prouvé, mais concentration EUR/USD |
| Méga-EA multi-régime | **REJETER** | = V2/V5A/V6B/V7 prouvés faux ; régime ne généralise pas OOS |
| IA filtre LIVE par signal (LLM) | **REJETER (ne pas coder)** | Non rejouable (look-ahead), non déterministe, coût → invalidable |
| Sentiment COT | **MESURER basse prio (FAIL probable)** | Hebdo + retard publi = facteur lent |
| Sentiment retail long/short | **DIFFÉRER** | Pas d'historique daté fiable → non backtestable |
| Dashboard web riche / DB analytique | **DIFFÉRER** | Sur-ingénierie au volume actuel |
| Copy-trading observation | **DIFFÉRER** | Hors périmètre tant que base non validée |

Détail technique complet (code GV du cap, schéma Postgres, test news, shortlist marchés) dans le transcript du
workflow `architecture-roadmap`. Conformité charte intégrale ; aucune base « validée réel » : 2 edges candidats démo.
