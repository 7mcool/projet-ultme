# RECHERCHE_ETAT.md — État honnête de la recherche (synthèse unique)

> Date : 2026-06-23. Statut : **SPEC / ANALYSE. Aucune exécution VPS, aucun déploiement.**
> Ce document **synthétise** et rend cohérents quatre fichiers de travail, sans les contredire :
> - `reports/AI_APPROACHES_TRIAGE.md` — triage des 10 approches IA + 8 outils nommés.
> - `reports/VALIDATED_BRICKS.md` — accumulateur de briques (PROUVE / EN-ATTENTE / REJETE) + critère de promotion.
> - `reports/RESEARCH_AGENDA.md` — agenda priorisé par ratio décisif/coût.
> - Triage de session (résumé déjà condensé des trois ci-dessus).
> En cas de conflit avec un headline ou un enthousiasme passager, **c'est ce fichier et `VALIDATED_BRICKS.md`
> qui font foi.** « Ça ne marche pas », proprement établi, est un **résultat acceptable** — pas un échec.

> **Cadre matériel (rappel, non négociable)** : bot **MT5 Forex H4 retail mono-compte**, démo → compte cent
> $10 micro-lots, broker **Exness**. **PAS d'accès** à : carnet d'ordres HF, flux baleines/on-chain, sentiment
> social, données tick pour DRL d'exécution. Toute approche qui suppose une de ces sources est **INAPPLICABLE par
> construction**, pas par opinion.

---

## 1. CE QUI EST PROUVÉ ET DÉPLOYABLE MAINTENANT

La base est **réelle, modeste, et non contredite**. Le moteur de croissance mesuré = **compounding × risque dosé
× flux décorrélés**, **pas un PF rêvé**. Six briques ont franchi le standard de rigueur (walk-forward OOS par
paire, permutation+Bonferroni, slippage, robustesse) :

| # | Brique PROUVÉE | Mesure | Caveat honnête |
|---|---|---|---|
| **P1** | **Portefeuille B brut** : EURUSD(OB) + USDJPY(CHoCH) + XAU(AlphaGo, FIX 1R), risque **1 %/flux** plat, `MaxTradesPerDay=3` | **PF 1.16, DD réel 18.3 %, +39.9 %/5 ans costé**, flux décorrélés (EUR↔JPY +0.21, EUR↔XAU +0.08, JPY↔XAU −0.17) | DD plancher **optimiste** (pas de slippage news/gaps/CHF-2015) ; **5 ans = 1 seul régime** (resserrement Fed, yen faible), zéro crise. Le forcer >1.16 = surajustement. |
| **P2** | **Filtre Order Block EURUSD** (confluence **structurelle**, ≠ IA) | sans OB = PF 0.92 (perdant) → avec OB = **PF 1.15** | Règle structurelle transparente, **pas** « trader avec la tendance » (qui, lui, ne généralise pas → REJETÉ). |
| **P3** | **Sizing 1 %/flux + cap agrégé** (`EnablePortfolioCap`) | **PF invariant au risque** ; 1 %→DD 18 %, 10 %→DD 93 %, **ruine à 20 %** | Le levier = compounding, **pas** monter le risque. « +50 %/semaines » = ruine attendue. |
| **P4** | **Filtre ONNX USDJPY** (14 features, **sans `dist_news`**) | **AUC 0.601, p=0.000**, survit permutation+Bonferroni ; PF USDJPY 1.19→1.54 | **CONDITIONNEL — régime-dépendant.** La XAI montre un **pari directionnel sur la tendance yen-faible 2021-2026** (BUY 64 % vs SELL 46 %, RSI haut 65 % vs bas 37 %), **pas un edge intemporel**. À RE-VALIDER sur un retournement (cf. §2). |
| **P5** | **Exits = FIX 1R** | **domine** TRAIL / PARTIAL / 2R / 3R | Edge de **timing court, pas de runner**. Résultat de rejet des alternatives ; la sortie ML (cf. §2) cherche à le battre. |
| **P6** | **Observabilité live** : monitor cron→Telegram + digest + Postgres `trading-pg` | Testé OK en prod VPS | Pas un edge — l'**infrastructure de mesure** sans laquelle rien n'est validable. Zéro risque. |

**Système déployable minimal (démo cent $10)** : **EURUSD (OB, prendre tout) + USDJPY (CHoCH + filtre ONNX)**,
**risque 1 % plat, PAS de news-sizing**. Or/spreads élevés = plus tard. `AllowDemoOnly=true` par défaut ; réel
uniquement sur décision explicite de l'utilisateur (charte 2-zones).

---

## 2. LE SEUL TEST DÉCISIF À FAIRE EN PRIORITÉ

> **Fait central** : la **seule** brique IA qui survit à la rigueur (P4, filtre USDJPY) est, d'après la XAI, un
> **pari directionnel sur la méga-tendance yen-faible 2021-2026**. Elle est **régime-dépendante** et **n'a jamais
> vu un retournement** (l'échantillon entier ≈ 5 ans = UN régime, zéro crise). **La plus haute valeur n'est pas
> d'ajouter une 5e brique : c'est de tenter de casser la seule qu'on a.**

### THREAD (a) — Robustesse du filtre USDJPY sur un régime de retournement [RANG 1, EN PREMIER]
- **Pourquoi** : ce verdict change **directement** ce qu'on met dans l'`.ex5`. Aucun autre thread n'a ce pouvoir
  de tri à ce coût (moyen).
- **H1** : le filtre garde un pouvoir prédictif (AUC > 0.55, p < 0.05 Bonferroni) sur un régime **yen-fort**.
  **H0 (défaut)** : le pouvoir disparaît (AUC ≈ 0.50) ou le signe s'inverse → c'est un **pari de régime**.
- **Données** : **Dukascopy** (tick 2003+, le broker plafonne ~2021) → 2007-2012 (yen fort, post-Lehman) +
  2003-2007 (réplication régime favorable, contrôle). **Limite assumée** : custom-symbol = **spread estimé ≠
  coût Exness** → on teste « signal prédictible hors régime », **PAS** la rentabilité costée.
- **Protocole** : label régime macro **fixé d'avance** (EMA200/niveau, jamais appris sur le P&L) ; walk-forward
  USDJPY **seule** ; test décisif = **transfert entraîné yen-faible → testé yen-fort** ; permutation K≥200 +
  Bonferroni.
- **Décision** : survit → élargir ; échoue/signe inversé → garder le filtre **sous gate de régime** (EMA200
  macro) OU revenir à USDJPY **mécanique** (B brut). Cas « edge inversé propre au régime fort » = trouvaille qui
  motive le Thread (c).

### THREAD (b) — EXITS-AI : logging intra-trade Phase 1 [RANG 2, EN PARALLÈLE IMMÉDIAT]
- **Pourquoi maintenant** : **log-only, zéro sortie modifiée, entrées intactes → zéro risque.** Le chemin
  intra-trade (MFE/MAE/temps/momentum) **n'existe pas** aujourd'hui ; sans lui, **aucune** recherche de sortie
  n'est possible. **Livrable garanti = le dataset** (débloque toute la R&D de sortie), indépendant de tout gain.
- **Phase 1** : hook 1 ligne → `*_Intrabar.csv`, 1 snapshot/barre/position, clé `trade_id`. Accumuler en
  backtest **et** démo.
- **Phase 2 (validation)** : **split par TRADE entier** (jamais par snapshot → sinon fuite intra-trade),
  walk-forward par paire, **juge = P&L net OOS vs FIX1R ET vs la meilleure règle simple**. n effectif = nombre de
  **trades** (~277 USDJPY / 60 EURUSD / 55 XAU), pas snapshots → **XGBoost bridé** (`max_depth ≤ 3`).
- **Issue probable et honnête** : FIX1R reste, mais le **dataset est un gain net**.

### THREAD (c) — Détection de régime propre [RANG 3, APRÈS (a)]
- (a) **est déjà** le cas-test minimal de la détection de régime. On ne bâtit le cadre général **que si (a) montre
  que le régime explique le signal**.
- **Pièges** : label régime **causal et live-disponible** (jamais post-hoc) ; **placebo régime** (l'avantage doit
  disparaître sous labels permutés) ; **Bonferroni sévère** sur paires × régimes ; exiger répétition du régime
  (Dukascopy). **Conditionné à (a).**

### THREAD (d) — Rebalancing dynamique [RANG 4, DIFFÉRABLE]
- Plus faible ratio : **3 flux × 1 régime = sur-ajuster des poids sur du bruit** ; vol-parité a **déjà échoué
  OOS**. Baseline dure = poids fixe 1 %/flux à battre en walk-forward multi-origines.
- **Seul volet à valeur défensive claire = le cap d'exposition agrégée** (le « 1 %/signal → 4 %/marché »).
  Ignorer le reweighting offensif jusqu'à plus de flux/régimes.

---

## 3. CE QU'ON ARRÊTE DE CHERCHER (la majorité de la liste IA)

Sur **18 items** (10 approches IA + 8 outils nommés), la grande majorité est **inapplicable** au setup retail
(pas d'order-book/baleines/social/tick) **ou déjà mesurée échouée/redondante**. Seuls **3 threads** sont
réellement nouveaux et testables sur nos journaux H4 endogènes (ceux du §2 : a/b ≈ Exits-AI + vol-forecast,
plus c conditionnel).

**Triage des 10 approches IA :**
1. Estimation du risque → **REDONDANT** (sizing 1 % plat robuste ; toute version haussière = mirage slippage, réfutée).
2. DRL d'exécution → **INAPPLICABLE** (micro-lots Exness = zéro market-impact, pas de tick/LOB).
3. DRL comportemental → **ÉCHOUÉ par proxy** (DeepSeek-trader = hasard ; machine à surajuster sur 1 régime).
4. Allocation de portefeuille → **REDONDANT** (c'est déjà le cœur : Portefeuille B, flux décorrélés, cap agrégé).
5. **Prédiction de volatilité → APPLICABLE & TESTABLE (candidat #2)** — endogène (OHLC en main), vol prédictible,
   pour **sizing DÉFENSIF** uniquement (réduire le lot, jamais l'augmenter), slippage-robuste car signal lent.
6. **Gestion des pertes / diagnostic → APPLICABLE & TESTABLE (candidat #1)** — c'est **EXITS-AI**, par-paire,
   anti-look-ahead.
7. XAI / SHAP → **DÉJÀ UTILISÉ** (outil de red-team, pas un edge ; c'est lui qui a démasqué P4 comme pari
   directionnel régime-dépendant). À appliquer systématiquement aux candidats #1 et #2.
8. Détection de régime → **APPLICABLE mais BLOQUÉ** (5 ans = 1 régime sans crise ; testable seulement via
   Dukascopy) — candidat #3 conditionnel.
9. Génération d'alpha → **ÉCHOUÉ & DANGER** (= le piège AUC ≈ 0.50, filtrabilité 1/8, multiple-testing).
10. Optimisation offline → **ÉCHOUÉ** (= V1→V7, grid ruine, forcer PF > 1.16 = surajustement).

**Triage des 8 outils nommés — tous INAPPLICABLES ou redondants :**
- **Athena** (baleines/on-chain), **TwinMarket** (sentiment social), **MountainLion** (crypto/HF), **ISEPT**
  (stat-arb actions/tick) = **inapplicables par construction** (aucun accès aux données requises).
- **ContestTrade** + **QuantAgent** = **multiple-testing / génération d'alpha déjà démolis**.
- **TradingAgents** = LLM **offline contexte 1×/jour seulement** (jamais dans la boucle d'entrée — DeepSeek-gate = hasard).
- **AVES** = estimation de risque **redondante**.

**Définitivement clos (ne pas rouvrir) — REJETÉ, mesuré perdant / inapplicable :**
R1 news-sizing/news→2 % (mort à slippage 0.2R, DEV négatif, ruine à 0.5R) · R2 sizing news-aware · R3 « trader
avec la tendance » (ne généralise pas) · R4 filtre poolé générique (AUC 0.50) · R5 filtre USDCHF (p=0.075, bruit
multiple-testing) · R6 scalping (PF 0.54-0.71) · R7 grid/martingale (ruine) · R8 risque ≥10 % (ruine à 20 %) ·
R9 DeepSeek-gate (hasard) · R10 vol-parité (échoue OOS) · R11 DRL-exécution retail · R12 multi-agents /
baleines / order-book / ISEPT (inapplicables) · R13 pooling inter-paires (artefact).

---

## 4. RAPPEL HONNÊTE & CRITÈRE D'ARRÊT

**Après des dizaines de tests, presque tout échoue aux tests rigoureux.** L'edge de base **modeste** (PF 1.16,
DD 18.3 %, décorrélé, risque 1 %) **tient et n'est pas contredit**. C'est la seule chose solide. La seule brique
IA qui passe (P4) est **statistiquement prouvée dans son régime mais en attente de validation multi-régime** :
les deux statuts coexistent honnêtement, et `VALIDATED_BRICKS.md` est l'état de vérité prioritaire sur tout
headline.

**« Accumuler avant de déployer » est sage, MAIS le risque est de chercher indéfiniment.** Il faut un **critère
d'arrêt** : **déployer la base + filtre USDJPY en démo cent MAINTENANT**, et **continuer la recherche en
parallèle** (Thread a, b, c, d), plutôt que tout retarder en attendant une brique parfaite qui n'existera
probablement pas.

### Critère de promotion PROMETTEUR → PROUVÉ (4 barrières, dans l'ordre, toutes obligatoires)
1. **Walk-forward OOS PAR PAIRE** (jamais poolé), split **par trade**, **≥2 fenêtres**, battre **la meilleure
   règle simple** (pas seulement la baseline triviale).
2. **Permutation + Bonferroni** (survivre la correction multi-paires ; triple-confirmation si une seule paire passe).
   C'est ce qui a séparé USDJPY (p=0.000, PROUVÉ) de USDCHF (p=0.075, REJETÉ).
3. **Slippage modélisé ≥ 0.2R AVANT** de croire un edge de timing (et tester 0.5R). Ce qui a tué news→2 %.
4. **Robustesse multi-régime** (> 1 régime via Dukascopy). Un edge **directionnel régime-dépendant** reste
   **CONDITIONNEL** tant que cette barrière n'est pas franchie — déployable dans son régime, jamais présenté comme
   intemporel.

**Garde-fou transverse** : ne JAMAIS pooler des paires hétérogènes ; un seul split = mirage ; le slippage doit
être modélisé là où le backtest ment le plus ; **« ça ne marche pas » est un résultat acceptable et fréquent** —
on l'écrit et on garde la baseline, on ne fabrique pas l'edge. **Aucun modèle non prouvé n'entre dans l'`.ex5`.**
**Aucune exécution VPS ni déploiement réel sans décision explicite de l'utilisateur** sur une config confirmée en
démo (charte 2-zones).
