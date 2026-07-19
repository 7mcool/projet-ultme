# TRIAGE SANS COMPLAISANCE — 10 approches IA + 8 outils nommés (2026-06-23)

> Setup réel : bot **MT5 Forex H4 retail mono-compte**, démo→compte cent 10 $, micro-lots, broker Exness.
> **PAS d'accès** à : carnet d'ordres HF, flux baleines/on-chain, sentiment social, données tick pour DRL d'exécution.
> Toute approche qui suppose une de ces sources est **INAPPLICABLE par construction**, pas par opinion.
>
> Sources mesurées : memory `ai-news-architecture.md`, `backtest-data-depth.md`, `exits-portfolio-findings.md` ;
> rapports `PORTFOLIO_B_LOCKED.md`, `REDTEAM_FINDINGS.md`, `ROADMAP_NEXT.md`, `EXITS_AI_DESIGN.md`.
> Données réellement en main : journaux H4 par paire = **1 ligne ENTER (features statiques) + 1 ligne CLOSE (issue)** par trade,
> ~2208 signaux 12 paires 2021-2026 (UN seul régime, zéro crise). Le **chemin intra-trade n'existe pas encore** (logger spec'd, pas buildé).

## Légende des verdicts

- **[INAPPLICABLE]** — exige order-book / baleines / social / tick que le setup n'a pas. Mort par construction.
- **[DÉJÀ TESTÉ & ÉCHOUÉ]** — on l'a mesuré chez nous, résultat négatif/hasard cité.
- **[REDONDANT]** — c'est ce qu'on fait déjà, ou un re-emballage d'une brique mesurée.
- **[LLM-ASSISTANT OFFLINE]** — utile seulement hors boucle d'entrée, en observation/contexte 1×/jour.
- **[APPLICABLE & TESTABLE]** — réellement nouveau, exécutable sur nos journaux H4, mérite un walk-forward OOS par paire.

---

## A. Les 10 approches IA

### 1. Estimation du risque (risk estimation) — **[REDONDANT / partiellement APPLICABLE]**
Prédire le risque/DD attendu par trade ou par régime pour moduler le sizing.
- **Déjà fait et mesuré** : sizing 1 % plat = robuste ; risque scalé mesuré (`portfolio_risk_scale.py` : +45 %/5Y à 1 %, ruine à 20 %) ;
  vol-parité sizing **échoue OOS** (bruit) ; news→2 % et sizing news-aware = **mirage qui meurt au slippage 0.2R** (red-team #3/#4).
- Ce qui resterait neuf : un estimateur de DD/vol **conditionnel au régime** purement pour *réduire* le downside (jamais l'augmenter).
  Mais c'est exactement la brique « risque/contexte » déjà identifiée comme seul rôle IA défendable.
- **Verdict** : pas un thread nouveau. Tout estimateur de risque qui *monte* l'exposition est déjà réfuté (slippage). Garder 1 % plat ;
  l'unique marge ouverte = sizing **défensif** (baisser près des événements), à mesurer net de slippage, pas y croire d'avance.

### 2. DRL d'exécution (execution DRL) — **[INAPPLICABLE]**
Apprendre à découper/router un ordre pour minimiser l'impact marché.
- **Mort par construction** : retail micro-lots sur Exness = fills broker, **zéro market-impact**, pas de données tick-niveau ni de carnet.
  Il n'y a littéralement rien à optimiser : on envoie 0,01 lot, c'est rempli au prix broker. DRL d'exécution suppose un LOB et de l'impact qu'on n'a pas.
- **Verdict** : inapplicable. À ne plus jamais reconsidérer dans ce setup.

### 3. DRL comportemental / policy de trading (behavioral DRL) — **[DÉJÀ TESTÉ & ÉCHOUÉ (proxy) / à haut risque surajustement]**
Un agent RL qui apprend une politique entrée/sortie de bout en bout.
- **Proxy déjà mesuré** : DeepSeek-trader = **hasard** ; le filtrage de signaux généralisable échoue (AUC ≈ 0.50 poolé) ;
  V1→V7 = paramètres optimisés in-sample morts OOS. Un DRL end-to-end sur ~2208 trades 1 régime = la **machine à surajuster** par excellence
  (espace d'états énorme, n effectif = nb de trades, zéro crise dans l'échantillon).
- **Verdict** : pas applicable de façon crédible. Le n et le mono-régime tuent toute policy apprise avant même l'OOS. Rejeté.

### 4. Allocation de portefeuille (portfolio allocation) — **[REDONDANT]**
Pondérer dynamiquement les flux (EURUSD-OB / USDJPY / XAU).
- **Déjà le cœur du système** : Portefeuille B = flux décorrélés, risque 1 %/flux, cap agrégé (`EnablePortfolioCap`). C'est LE levier mesuré
  (compounding × breadth, corrélations faibles Or↔FX −0.17/+0.08). Pooling/allocation « apprise » = artefact mesuré.
- Ce qui resterait neuf : pondération dynamique régime-dépendante — mais avec **3 flux** et **un seul régime de 5 ans**, il n'y a pas de quoi
  estimer une matrice d'allocation stable. Toute pondération « optimisée » serait du fit sur 5 ans calmes.
- **Verdict** : redondant avec ce qu'on fait. Garder l'allocation statique 1 %/flux + cap. Pas de thread neuf testable (trop peu de flux/régimes).

### 5. Prédiction de volatilité (volatility forecasting) — **[APPLICABLE & TESTABLE — candidat #2]**
Prédire la vol H4 à venir (GARCH / HAR-RV / gradient-boosting sur features ATR/ADX/realized-range).
- **Pourquoi c'est neuf** : on n'a **jamais** modélisé la vol comme cible. C'est purement **endogène** (OHLC H4 qu'on a déjà), zéro source externe,
  donc applicable par construction. La vol est l'une des rares choses **réellement prédictibles** en finance (clustering vol bien documenté).
- **À quoi ça sert honnêtement** : PAS à trader la vol (on n'a pas d'instrument), mais à **alimenter un sizing défensif** et un **filtre de régime** (#8).
  Lien direct avec la seule marge IA ouverte (risque/contexte). Un bon forecast de vol H4 permettrait de *réduire* le lot quand l'expansion de vol
  est prévue (≈ ce que le sizing news-aware tentait, mais via une cible mesurable et **slippage-robuste** car c'est un signal lent, pas event-driven).
- **Garde-fous** : walk-forward par paire ; juge = **le sizing dérivé bat-il 1 % plat net de coûts/slippage, OOS** (pas la R²/QLIKE du forecast seul).
  Battre la baseline triviale « ATR(14) d'hier = vol de demain » — si un GARCH n'y arrive pas, garder la baseline.
- **Verdict** : **testable maintenant sur nos OHLC**. À cadrer comme « réduit le DD », pas « augmente le rendement ». Candidat sérieux n°2.

### 6. Gestion des pertes / diagnostic (loss management & diagnostics) — **[APPLICABLE & TESTABLE — candidat #1, = EXITS-AI]**
Modèle qui, *en cours de trade*, diagnostique les trades en train de mourir et décide une sortie anticipée.
- **C'est exactement EXITS-AI** (`EXITS_AI_DESIGN.md`), le **seul** chantier déjà spec'd, par-paire, anti-look-ahead. La donnée requise
  (chemin intra-trade MFE/MAE/temps/momentum par barre) **n'existe pas encore** mais le logger est écrit et déployable (log-only, entrées intactes).
- **Pourquoi neuf et légitime** : on n'a jamais testé un signal de **sortie** (tout le travail passé portait sur le **filtrage d'entrée**, mesuré rare/pair-specific).
  Le chemin intra-trade contient peut-être une info que l'entrée n'avait pas — **pari à falsifier, pas à supposer**. Issue la plus probable = « le chemin
  n'informe pas mieux que FIX1R », ce qui est un succès méthodologique acceptable.
- **Garde-fous (déjà dans la spec)** : split **par trade** (snapshots non i.i.d.), walk-forward par paire, juge = **P&L net OOS vs FIX1R ET vs la meilleure
  règle simple** (« sortir si mae_r>0.7 », « sortir au reflux après mfe_r>0.5 »). n effectif = nb de **trades** (USDJPY ~277), pas de snapshots.
- **Verdict** : **le thread le plus prioritaire et le mieux cadré.** Phase 0 = builder le logger intra-barre (zéro risque, log seulement). Candidat n°1.

### 7. XAI / SHAP — **[DÉJÀ TESTÉ — outil, pas un edge]**
Expliquer les modèles (importances, SHAP).
- **Déjà utilisé** (`explain_filter.py`) : le XAI du filtre USDJPY a révélé que l'« edge » est un **pari directionnel** sur la grosse tendance yen-faible
  2021-2026 (BUY 64 % vs SELL 46 %, RSI haut 65 % vs bas 37 %) → **régime-dépendant, fragile à un retournement**. C'est précisément XAI qui a démasqué
  la fragilité — sa valeur est **diagnostique**, pas génératrice d'edge.
- **Verdict** : **garder comme outil obligatoire** de red-team sur tout nouveau modèle (#5, #6), jamais comme « approche » qui produit du rendement.
  Pas un thread d'edge ; un garde-fou. (À appliquer systématiquement aux candidats #1 et #2.)

### 8. Détection de régime (regime detection) — **[APPLICABLE mais SOUS CAVEAT FORT — candidat #3 conditionnel]**
Classer le marché (tendance/range, vol haute/basse, risk-on/off) via HMM, clustering, change-point.
- **Pourquoi tentant** : le filtre USDJPY est mesuré **régime-dépendant** ; un détecteur de régime pourrait dire « ce filtre n'est plus valide ».
  Endogène (OHLC), donc applicable par construction. Lié à #5 (vol = dimension clé du régime).
- **Le caveat qui tue presque** : on a **5 ans = UN régime macro** (resserrement Fed, yen faible), **zéro crise** (pas de 2008/2015-CHF/2020).
  Entraîner/valider un détecteur de régime qui n'a vu **qu'un régime** = définition même du surajustement non falsifiable. On ne peut pas prouver
  qu'un classifieur de régime généralise quand l'échantillon ne contient pas la diversité de régimes.
- **Voie honnête** : ne l'utiliser que comme **garde-fou défensif non appris** (règles transparentes : vol-expansion → couper le risque ;
  drawdown-flux > X → désactiver le flux), pas comme un modèle ML « de régime » qu'on prétendrait validé. Dukascopy (tick depuis 2003, spread estimé)
  pourrait fournir 2008/2015/2020 pour **tester la robustesse multi-régime** d'un détecteur — c'est la SEULE manière de le rendre crédible, et seulement
  pour la question « le signal tient-il hors 2021-2026 ? », pas pour re-valider la rentabilité costée.
- **Verdict** : **testable seulement si on importe des régimes hors-échantillon (Dukascopy)**. Sinon = fit sur 1 régime, à refuser. Candidat n°3 **conditionnel**
  (conditionné à des données multi-régime). En l'état (Trial10 seul), inapplicable proprement.

### 9. Génération d'alpha (alpha generation / feature/signal mining) — **[DÉJÀ TESTÉ & ÉCHOUÉ — danger maximal]**
Mining automatisé de signaux/features prédictifs.
- **Le piège démoli toute la session** : 3 méthodes de filtrage (DeepSeek, news, XGBoost sur 2208 signaux) → **AUC ≈ 0.50** ; filtrabilité **rare = 1/8**
  (seul USDJPY survit permutation+Bonferroni) ; « trader avec la tendance » **ne généralise pas** ; pooling = artefact. Le mining automatisé sur 1 régime
  **fabrique** des faux positifs par multiple-testing — c'est exactement ce que permutation+Bonferroni a servi à abattre.
- **Verdict** : **rejeté.** Plus on mine, plus on génère du bruit qui passe pour de l'alpha. Toute génération de signal doit franchir permutation+Bonferroni
  par paire AVANT d'être crue — barre que ~rien ne franchit. Pas un thread, un champ de mines.

### 10. Optimisation de stratégie offline (offline strategy optimization) — **[DÉJÀ TESTÉ & ÉCHOUÉ — = V1→V7]**
Optimiser les paramètres de la stratégie hors-ligne (grid-search, bayésien, génétique).
- **C'est littéralement V1→V7**, toutes rejetées : paramètres optimisés in-sample qui meurent OOS. Le grid **ruine le compte**. Forcer le PF au-delà de
  ~1.16 = surajustement (mesuré et clos). Un seul split = mirage (red-team).
- **Verdict** : **rejeté.** L'optimisation offline est le mode d'échec historique du projet. Acceptable uniquement sous walk-forward multi-origines avec
  plateau (pas pic) — et l'expérience dit que les plateaux n'existent pas au-delà de 1.16. Ne pas rouvrir.

---

## B. Les 8 outils nommés

> Tous sont des frameworks « papier » conçus pour des marchés/sources que le setup retail MT5 H4 n'a pas.
> Aucun n'est applicable tel quel ; au mieux on en retient une **idée** déjà couverte par nos briques.

| Outil | Hypothèse de conception | Verdict | Pourquoi |
|---|---|---|---|
| **AVES** | Estimation de valeur/risque multi-agents | **[INAPPLICABLE / REDONDANT]** | La partie « estimation de risque » = #1 (déjà couverte, sizing défensif seul). Le reste suppose un cadre multi-agents inutile en mono-compte H4. |
| **TradingAgents** | Équipe de LLM-agents (analyste/risk/trader) débattant | **[LLM-ASSISTANT OFFLINE]** | LLM **jamais dans la boucle d'entrée** (DeepSeek-gate = hasard mesuré). Au mieux : un LLM = **contexte 1×/jour** en observation. Multi-agents = coût sans edge. |
| **ContestTrade** | Agents en compétition sélectionnés sur performance | **[DÉJÀ TESTÉ & ÉCHOUÉ]** | « Sélectionner le meilleur agent/paire » sur historique = exactement le **multiple-testing** que permutation+Bonferroni a démoli (2/12 par hasard). Mort. |
| **TwinMarket** | Simulation marché / agents synthétiques (sentiment social) | **[INAPPLICABLE]** | Suppose sentiment social + simulation d'acteurs qu'on n'a pas. Aucune donnée d'entrée chez nous. |
| **QuantAgent** | LLM génère/code des facteurs quant | **[DÉJÀ TESTÉ & ÉCHOUÉ → #9]** | = génération d'alpha automatisée. Sur 1 régime = usine à faux positifs. Rejeté par permutation+Bonferroni. |
| **MountainLion** | (Crypto/HF multi-signal) | **[INAPPLICABLE]** | Conçu crypto/HF (on-chain, order-book). Aucune de ces sources en Forex retail H4. |
| **Athena** | Suivi de baleines / flux on-chain | **[INAPPLICABLE]** | Exige flux baleines/on-chain. **Aucun accès.** Mort par construction. |
| **ISEPT** | Stat-arb actions (paniers, cointégration intraday) | **[INAPPLICABLE]** | Conçu pour un univers d'actions et du tick stat-arb. On a 3 instruments macro H4, pas de panier cointégrable exploitable retail. |

---

## C. SYNTHÈSE — les 2-3 SEULS threads réellement nouveaux et testables

Sur 18 items (10 approches + 8 outils), **la grande majorité est inapplicable au setup retail (pas d'order-book/baleines/social/tick) ou déjà mesurée
échouée/redondante**. Restent **trois** threads exécutables sur nos journaux H4 endogènes, par ordre de priorité :

1. **EXITS-AI = gestion des pertes / diagnostic intra-trade (#6).** **Candidat n°1.** Le seul déjà spec'd, par-paire, anti-look-ahead.
   Phase 0 = builder le logger intra-barre (log-only, entrées intactes, zéro risque). Question neuve jamais posée : **le chemin intra-trade
   informe-t-il la sortie mieux que FIX1R ?** Juge = P&L net OOS par paire vs FIX1R **et** vs la meilleure règle simple. Issue probable = non,
   et c'est un résultat propre. **Action : builder le logger, accumuler le dataset.**

2. **Prédiction de volatilité (#5).** **Candidat n°2.** Purement endogène (OHLC qu'on a), la vol est l'une des rares grandeurs réellement
   prédictibles. À utiliser **uniquement** pour un **sizing défensif** (réduire le lot en expansion de vol prévue) — slippage-robuste car signal lent.
   Juge = le sizing dérivé bat-il 1 % plat net de slippage, OOS par paire, vs baseline « ATR d'hier ». **Action : walk-forward forecast vol → sizing défensif.**

3. **Détection de régime (#8) — CONDITIONNEL.** **Candidat n°3, bloqué.** Utile en principe (le filtre USDJPY est régime-dépendant) mais
   **non validable sur 5 ans = 1 régime sans crise**. Ne devient testable que si on importe des régimes hors-échantillon (**Dukascopy tick 2003+**,
   spread estimé, pour la question « le signal tient-il hors 2021-2026 ? » uniquement). En l'état, à n'utiliser que comme **garde-fou défensif non appris**
   (règles transparentes vol/DD), pas comme modèle ML « validé ». **Action : ne pas y croire sans données multi-régime.**

**Garde-fou transverse (XAI/SHAP, #7)** = outil de red-team obligatoire sur les candidats 1 et 2, jamais une approche d'edge en soi.

### Ce qui est définitivement clos (ne pas rouvrir)
- DRL d'exécution (#2), Athena, TwinMarket, MountainLion, ISEPT = **inapplicables** (pas d'order-book/baleines/social/tick).
- DRL comportemental (#3), génération d'alpha (#9 / QuantAgent), optimisation offline (#10 / ContestTrade) = **machines à surajuster sur 1 régime**,
  déjà réfutées (V1→V7, AUC ≈ 0.50, permutation+Bonferroni, DeepSeek-trader = hasard).
- Allocation (#4), estimation de risque haussière (#1 / AVES), LLM dans la boucle (TradingAgents) = **redondants ou déjà mesurés perdants**.

### Discipline non négociable (rappel, s'applique aux 3 candidats)
Walk-forward OOS **par paire** (jamais pooler) · permutation + Bonferroni · **modéliser le slippage AVANT** de croire un edge de timing ·
exiger robustesse **multi-régime** · un seul split = mirage · battre la **meilleure règle simple**, pas juste la baseline ·
**produire fichiers/specs/analyses seulement — ne pas exécuter sur le VPS ni déployer.**

> Base inchangée et non contredite : **Portefeuille B brut (EURUSD-OB + USDJPY + XAU), PF 1.16, DD 18.3 %, décorrélé, risque 1 %.**
> Les 3 candidats sont de la R&D à falsifier, pas des promesses. Le moteur de croissance reste compounding × risque dosé × flux décorrélés, pas un PF rêvé.
</content>
</invoke>
