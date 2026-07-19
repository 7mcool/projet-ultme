# RESEARCH_AGENDA — agenda de recherche priorisé (mode « accumuler avant de déployer »)

> Date : 2026-06-23. Statut : SPEC / ANALYSE. **Aucune exécution VPS, aucun déploiement.** Produit des
> fichiers, protocoles et critères de décision uniquement.
> Sources : `reports/PORTFOLIO_B_LOCKED.md`, `reports/REDTEAM_FINDINGS.md`, `reports/ROADMAP_NEXT.md`,
> `reports/EXITS_AI_DESIGN.md`, memory `ai-news-architecture.md`, `backtest-data-depth.md`,
> `exits-portfolio-findings.md`.

## 0. Cadrage — ce que cet agenda sert et ne sert pas

**Vérité de départ (non contredite)** : l'edge réel et robuste = **Portefeuille B brut**
(EURUSD-OB + USDJPY + Or-AlphaGo), **PF ~1.16, DD 18.3 %, +39.9 %/5 ans costé, flux décorrélés, risque 1 % plat**.
C'est la base. Tout le reste est R&D à prouver, pas un acquis.

**Ce qui a survécu à la rigueur, et son talon d'Achille** : le **filtre USDJPY** (XGBoost AUC 0.601,
permutation p=0.000, survit Bonferroni sur 8 actifs). MAIS le XAI (2026-06-23) montre que ce filtre est un
**pari directionnel sur la méga-tendance yen faible 2021-2026** (BUY 64 % vs SELL 46 %, RSI haut 65 % vs bas
37 %). Il est **régime-dépendant**, pas intemporel. Or l'échantillon entier (~5 ans, ~2021→2026) est **UN seul
régime macro** (resserrement Fed, USD fort) **sans aucune crise**. **La seule brique IA qui passe n'a jamais
vu un retournement.** C'est le risque central du projet.

**Conséquence pour l'ordre de priorité** : le test de plus haute valeur n'est pas d'ajouter une nouvelle brique,
c'est de **tenter de casser la seule qu'on a**. Un edge qu'on n'a pas réussi à falsifier sur un régime adverse
vaut infiniment plus qu'un 5e candidat validé sur le même régime favorable. **On classe par ratio
décisif/coût**, et « décisif » = « change ce qu'on déploie / arrête de dépenser sur une fausse piste ».

**Garde-fous méthodo (non négociables, hérités, valables pour TOUS les threads)** :
- Walk-forward OOS **par paire**, jamais pooler (leçon AUC 0.498 poolé vs USDJPY 0.60).
- **Permutation + Bonferroni** dès qu'on sélectionne parmi plusieurs paires/seuils/features.
- **Modéliser le slippage AVANT** de croire un edge de timing (leçon news→2 % : mirage mort à 0.2R).
- **Multi-régime exigé** : un seul split = mirage. Battre la **meilleure règle simple**, pas seulement FIX1R.
- n **effectif** = nombre de **trades**, jamais de snapshots/barres (corrélation intra-trade).

---

## Tableau de priorité (par ratio décisif/coût décroissant)

| Rang | Thread | Décisif ? | Coût | Ratio | Verdict d'ordre |
|---|---|---|---|---|---|
| **1** | (a) **Robustesse du filtre USDJPY sur un régime de retournement** (Dukascopy depth) | **MAXIMAL** — teste la seule brique IA qui passe, sur son point faible exact | Moyen | **Très élevé** | **À FAIRE EN PREMIER** |
| **2** | (b) **EXITS-AI — logging intra-trade (Phase 1)** | Élevé indirect — débloque TOUTE recherche de sortie ; livrable garanti = le dataset manquant | Faible | **Élevé** | **En parallèle, tout de suite** (log-only, zéro risque) |
| **3** | (c) **Détection de régime faite proprement** (label régime → filtre contextuel par paire, OOS) | Moyen-élevé — généralise (a) si (a) casse ; mais dépend de (a) pour le sens | Moyen-élevé | Moyen | **Après (a)** — (a) en est le cas-test minimal |
| **4** | (d) **Rebalancing dynamique du portefeuille** (reweight des flux) | Faible — petit échantillon (3 flux, 1 régime), gain spéculatif | Moyen | **Faible** | **En dernier / différable** |

Logique : (a) peut **invalider la brique centrale** (énorme valeur, peu cher) → rang 1. (b) ne prouve rien seul
mais **rend tout le reste possible** et ne coûte presque rien et zéro risque → rang 2, en parallèle. (c) est la
généralisation propre de (a), mais (a) en est déjà le test minimal le moins cher → après. (d) a le plus faible
ratio (petit échantillon, gain non démontré, risque de sur-ajuster des poids sur 1 régime) → dernier.

---

## THREAD (a) — Robustesse du filtre USDJPY sur un RÉGIME DE RETOURNEMENT  [RANG 1]

### Pourquoi en premier
C'est **le test décisif de la seule brique IA validée**. Si le filtre USDJPY ne survit pas à un régime de yen
**fort** (retournement), alors ce qu'on a mesuré n'est pas « USDJPY filtrable » mais « 2021-2026 yen faible
était shortable-long » — un fait d'histoire, pas un edge déployable. Ce verdict **change directement ce qu'on
met dans l'.ex5**. Aucun autre thread n'a ce pouvoir de tri à ce coût.

### Hypothèse falsifiable
**H1** : « Le filtre USDJPY (XGBoost 14 features, sans `dist_news`) conserve un pouvoir prédictif
(AUC significativement > 0.50, permutation p < 0.05) sur une période où USDJPY est en **tendance baissière /
range** (yen fort), distincte du régime 2021-2026 (yen faible). »
**H0 (à privilégier comme défaut)** : « Le pouvoir prédictif disparaît hors du régime yen-faible (AUC ≈ 0.50
sur le régime adverse, ou direction du pari inversée) → le filtre est un pari de régime, non un edge intemporel. »

### Données (le verrou)
Le broker ne donne pas > ~2021 (memory `backtest-data-depth`). Il faut donc **Dukascopy** (tick OHLC depuis
2003) pour atteindre des régimes USDJPY adverses documentés :
- **2007-2012** : yen **fort** (carry-trade unwind 2008, post-Lehman, USDJPY 124→76). Régime opposé pur.
- **2015-2016** : range / risk-off (Chine, Brexit). Mixte.
- **2003-2007** : carry yen-faible (sert de **réplication** du signal sur un AUTRE régime favorable — contrôle).
> **Limite assumée (memory `backtest-data-depth`)** : Dukascopy = custom-symbol, **spread estimé ≠ coût Exness**.
> Donc ce thread répond à la question ML **« le signal est-il prédictible hors régime ? »**, PAS à
> « est-ce rentable costé Exness ? ». C'est exactement le bon usage : on teste la **généralisation du signal**,
> pas la rentabilité nette (qui restera mesurée sur le broker réel 2021-2026).

### Protocole exact
1. **Construire H4 USDJPY Dukascopy** 2003→2021 (custom-symbol MT5 ou reconstruction OHLC offline). Vérifier
   l'absence de « daily fallback » (signe = toutes entrées à 00:00, cf. EURUSDm cassé).
2. **Rejouer la détection CHoCH** identique (mêmes params que l'EA validé) → générer les signaux + les 14
   features d'entrée **par signal**, sur chaque sous-période de régime.
3. **Labelliser les régimes** *a priori* et *indépendamment du modèle* (pour éviter le data-snooping) :
   pente EMA200 H4/daily du yen + niveau USDJPY → {yen-faible, yen-fort, range}. Le label régime est **macro**,
   pas appris sur le P&L.
4. **Walk-forward par régime, par paire (USDJPY seule)** :
   - (i) **Réplication** : ré-entraîner le pipeline sur 2003-2007 (yen-faible n°2), tester OOS dedans. Le signal
     doit **réapparaître** si c'est un edge de régime cohérent.
   - (ii) **Transfert adverse — le test décisif** : entraîner sur yen-faible (2021-2026 **et/ou** 2003-2007),
     **tester sur yen-fort (2007-2012)**. Mesurer AUC OOS + direction des top-features (dir/RSI).
   - (iii) **Entraînement natif sur régime adverse** : entraîner ET tester en walk-forward **dans** 2007-2012.
     Y a-t-il un edge *propre au régime fort* (possiblement de **signe inversé**) ?
5. **Permutation test** (K≥200 shuffles du label `win`) sur CHAQUE régime → AUC sous H0, p-value. Bonferroni
   sur le nombre de régimes testés.
6. **Slippage** : le signal n'est pas un edge de **timing** d'exécution (c'est un filtre de sélection), donc le
   slippage news n'est pas le risque dominant ici — MAIS reporter quand même le P&L net avec un coût générique
   (spread estimé Dukascopy + marge) pour ne pas se mentir sur un AUC qui ne se traduit pas en argent.

### Critère de succès / décision
- **Le filtre survit** (déployable plus largement) **SI** : AUC OOS > 0.55 avec p < 0.05 (Bonferroni) sur le
  **transfert adverse** (ii) **ET** la direction du pari est cohérente (pas un retournement de signe qui
  prouverait la dépendance au régime).
- **Le filtre est un pari de régime** (verdict probable, et acceptable) **SI** : (ii) donne AUC ≈ 0.50 OU les
  features inversent de signe entre régimes. → Conséquence opérationnelle : **garder le filtre USDJPY en
  production UNIQUEMENT sous condition de régime** (gate « yen-faible » via EMA200 macro), OU le **retirer** et
  revenir à USDJPY mécanique (prendre tout). On déploierait alors B brut, pas B+.
- Cas (iii) edge inversé propre au régime fort = **trouvaille de valeur** → motive le thread (c).

### Risque de surajustement
- **Choix des bornes de régime** = degré de liberté → les fixer par règle macro publiée (pente EMA200 + niveau),
  pas par recherche du meilleur découpage. Documenter avant de regarder le P&L.
- **Dukascopy ≠ Exness** : ne JAMAIS reconvertir un AUC Dukascopy en « PF déployable ». Question = signal, pas €.
- **Multiple regimes testés** → Bonferroni obligatoire ; un seul régime qui passe = suspect.

### Coût / valeur
Coût **moyen** (construction données Dukascopy H4 + replay CHoCH + ré-entraînement ; tout offline, pas de VPS
live). Valeur **maximale** : c'est le seul test qui peut **invalider la brique centrale** ou la **promouvoir
d'edge-de-régime à edge-robuste**. **À faire en premier.**

---

## THREAD (b) — EXITS-AI : logging intra-trade (Phase 1)  [RANG 2, EN PARALLÈLE]

### Pourquoi tout de suite, en parallèle de (a)
Spec déjà complète (`EXITS_AI_DESIGN.md`). **Log-only, zéro sortie modifiée, entrées intactes → zéro risque.**
Le chemin intra-trade (MFE/MAE/R/temps) **n'existe pas aujourd'hui** ; sans lui, AUCUNE recherche de sortie
(ML *ou* règle simple) n'est possible. C'est un **livrable garanti** (le dataset) indépendant de tout résultat.
Le faire tôt débloque le reste sans rien risquer ni présumer d'un gain.

### Hypothèse falsifiable (Phase 2, après accumulation)
**H1** : « Il existe dans le chemin intra-trade (MFE/MAE/bar_idx/momentum) un signal absent de l'entrée qui
permet une politique de sortie battant **FIX1R ET la meilleure règle simple**, net de coûts, OOS, par paire. »
**H0 (probable, et acceptable)** : « Le chemin n'informe pas la sortie mieux que tenir 1R → on garde FIX1R. »
(FIX1R domine déjà, edge « court, pas runner » — `exits-portfolio-findings`.)

### Protocole exact
- **Phase 1 (maintenant)** : appliquer le logger `*_Intrabar.csv` (§4 de `EXITS_AI_DESIGN.md`) — 1 snapshot/barre
  H4/position, clé `trade_id`, hook 1 ligne dans `OnTick`. Accumuler en backtest **et** démo.
- **Étiquetage sans look-ahead** : `should_exit_now = 1 si r_now[N] > r_final + marge_couts (0.05–0.10 R)`.
  `r_final` connu offline (légitime) ; features = uniquement ce qui est dispo à la barre N.
- **Phase 2 (validation)** :
  - **Split par TRADE entier ET par temps** (jamais par snapshot aléatoire — sinon fuite intra-trade → AUC bidon).
  - **Walk-forward par paire**, AUC agrégée sur fenêtres OOS (pas un holdout unique).
  - **Juge = P&L net OOS vs FIX1R**, chaque sortie anticipée paie spread+commission.
  - **Baseline règles triviales obligatoire** : « sortir si bar_idx>K », « si mae_r>0.7 », « 1er reflux après
    mfe_r>0.5 ». Le ML doit battre **la meilleure règle simple**, pas seulement FIX1R.

### Critère de succès / décision
- **Déployer un ExitMode=ML/règle SI** : amélioration OOS **stable sur ≥2 fenêtres** ET ≥1 paire indépendante,
  marge au-delà du bruit, et **bat la meilleure règle simple**. Si une règle 1-paramètre suffit → **garder la
  règle** (transparente, pas de modèle).
- **Sinon** : garder FIX1R, documenter le verdict. **Le dataset reste un gain net** (débloque toute future R&D
  de sortie). « Ça ne marche pas » = succès méthodologique.

### Risque de surajustement
**Plus élevé** que pour les entrées : n effectif = **nombre de trades** (USDJPY ~277, XAU ~55, EURUSD ~60),
PAS milliers de snapshots. → XGBoost `max_depth ≤ 3`, régularisation forte, split par trade, walk-forward,
marge_couts non nulle, comparaison à la règle simple. Pas de LSTM tant que l'arbre bridé n'a rien montré.

### Coût / valeur
Coût **faible** (1 ligne de hook + logger CSV ; spec écrite). Valeur **élevée et garantie** côté infrastructure
(dataset), **incertaine** côté gain PF (probablement nul, et c'est honnête). **À builder tôt** car indépendant
et zéro risque.

---

## THREAD (c) — Détection de régime faite proprement  [RANG 3, APRÈS (a)]

### Pourquoi après (a)
(a) **est déjà** le cas-test minimal de la détection de régime (yen-faible vs yen-fort sur USDJPY). On ne
construit le cadre général **que si (a) montre que le régime explique le signal** (edge de régime, possiblement
inversé). Sans ce verdict, (c) risque de chercher des régimes là où le seul signal réel est intemporel —
gaspillage. (a) informe le **sens** de (c).

### Hypothèse falsifiable
**H1** : « Conditionner le filtre/sélection par un **label de régime macro** (calculé causalement, dispo en
live) améliore la prédiction OOS **par paire** au-delà du filtre non-conditionnel — c.-à-d. il existe des
régimes où une paire devient filtrable et d'autres non, et on peut le savoir **à l'avance**. »
**H0** : « Le conditionnement régime n'ajoute rien OOS (le label régime est du bruit rétro-ajusté), ou n'est
qu'un re-nommage du pari directionnel déjà capté. »

### Protocole exact
1. **Label régime CAUSAL et live-disponible** : défini uniquement à partir d'infos passées à l'instant t
   (pente EMA200, ATR-percentile, niveau vs range 1-an, éventuellement spread taux). **Jamais** appris sur le
   P&L futur, **jamais** un label « post-hoc » qui regarde si la période a été gagnante. C'est LE piège ici.
2. **Walk-forward par paire** : pour chaque paire du banc (USDJPY d'abord, puis EURUSD/GBPUSD/USDCHF/Or), comparer
   trois politiques sur les **mêmes signaux OOS** :
   (A) prendre tout (baseline) ; (B) filtre non-conditionnel (l'actuel) ; (C) filtre conditionné régime.
3. **Permutation + Bonferroni** sur (paires × régimes) — c'est un espace de test large → correction sévère
   obligatoire, sinon multiple-testing garanti d'inventer un « régime gagnant ».
4. **Placebo régime** : permuter aléatoirement les labels de régime → l'avantage de (C) doit **disparaître**.
   S'il survit au placebo, le « régime » ne portait aucune info → rejet.
5. **Multi-régime via Dukascopy** (réutilise les données de (a)) pour avoir > 1 occurrence de chaque régime —
   sinon « régime » = « une seule période » = mirage du split unique déguisé.

### Critère de succès / décision
- **Adopter le conditionnement régime SI** : (C) bat (B) **et** (A) OOS, sur **≥2 paires** ou **≥2 occurrences
  du même régime**, p < seuil Bonferroni, **et meurt sous placebo**. Sinon : **rejet**, on garde le filtre
  non-conditionnel (ou prendre-tout) — résultat honnête.

### Risque de surajustement
**Le plus élevé de l'agenda après (b)** : l'espace (paires × régimes × seuils) est grand → multiple-testing
massif. Mitigations : label régime **macro fixé d'avance** (pas optimisé), Bonferroni sévère, **placebo
obligatoire**, exiger répétition du régime (Dukascopy). Le « régime » qui n'apparaît qu'une fois = rejeté par
construction.

### Coût / valeur
Coût **moyen-élevé** (dépend des données (a) + cadre de labelling rigoureux + gros budget de correction
statistique). Valeur **moyenne** : haute SI (a) révèle un edge de régime généralisable ; faible si (a) montre
que le signal est purement régime-yen-faible (alors (c) = juste un gate on/off, pas un cadre riche). **D'où :
conditionné à (a).**

---

## THREAD (d) — Rebalancing dynamique du portefeuille  [RANG 4, DIFFÉRABLE]

### Pourquoi en dernier
Le levier de croissance **mesuré** est déjà connu : **compounding × risque dosé × flux décorrélés**, PAS un
PF rêvé (`exits-portfolio-findings`, `ROADMAP_NEXT`). Le portefeuille n'a que **3 flux** sur **1 seul régime
sans crise** : reweighter dynamiquement sur si peu de données revient à **sur-ajuster des poids sur du bruit**.
Le red-team a déjà montré qu'un PF flatteur (1.31) venait d'une seule fenêtre TEST favorable — un rebalancing
appris risque d'amplifier exactement ce biais. Faible ratio décisif/coût.

### Hypothèse falsifiable
**H1** : « Un reweighting dynamique des 3 flux (selon vol récente / corrélation glissante / momentum d'équité)
améliore le Calmar OOS du portefeuille au-delà du **poids fixe égal-risque 1 %/flux**, net de coûts, et survit
en walk-forward multi-origines. »
**H0 (très probable)** : « Sur 3 flux et 1 régime, tout reweighting dynamique ≤ poids fixe OOS (gain in-sample
= artefact d'optimisation), ou augmente le DD/la concentration. »

### Protocole exact
1. **Baseline dure = poids fixe 1 %/flux** (l'actuel, robuste). Toute alternative doit la **battre OOS**, sinon rejet.
2. **Règles candidates simples et transparentes UNIQUEMENT** (pas de modèle appris vu le n) :
   vol-targeting par flux, inverse-vol, downscale d'un flux en drawdown, cap d'exposition agrégée (`EnablePortfolioCap`).
   > Note : **vol-parité a DÉJÀ échoué OOS** (memory) → re-confirmer, ne pas y revenir sans raison.
3. **Walk-forward portefeuille MULTI-ORIGINES** (4-5 splits glissants, pas le split unique 2025-02-01 réfuté par
   le red-team). Rapporter la **distribution** de Calmar/PF/DD, pas un point.
4. **Slippage / coûts de rebalancing** inclus (chaque reweight a un coût implicite d'exposition).
5. **Petit échantillon explicite** : 3 flux × ~5 ans = très peu de degrés de liberté indépendants → tout résultat
   « beau » est suspect par défaut.

### Critère de succès / décision
- **Adopter SI** : Calmar OOS médian (multi-origines) **> poids fixe**, DD non dégradé, **et** la règle est
  **transparente à 1 paramètre** (pas un optimiseur de poids). Sinon : **garder poids fixe 1 %/flux**.
- Le **cap d'exposition agrégée** (réduire le « 1 % par signal → 4 % par marché » identifié dans
  `exits-portfolio-findings`) est le seul sous-chantier à **valeur défensive claire** — le prioriser **dans**
  ce thread au-dessus du reweighting offensif.

### Risque de surajustement
**Élevé relativement à l'info disponible** : peu de flux, un régime → optimiser des poids = fitter du bruit.
Mitigation : règles à 1 paramètre, baseline fixe dure à battre, multi-origines obligatoire, refuser tout
optimiseur de poids data-driven.

### Coût / valeur
Coût **moyen** (simulation portefeuille multi-origines). Valeur **faible** en offensif (gain spéculatif sur petit
n), **modérée** en défensif (le cap d'exposition agrégée). **Différable** ; ne faire que le volet **cap
d'exposition** si le temps manque, ignorer le reweighting offensif jusqu'à plus de données/flux/régimes.

---

## Synthèse de l'ordonnancement

1. **(a) en premier** — peut invalider/promouvoir la seule brique IA validée, à coût moyen ; test décisif du projet.
2. **(b) en parallèle, immédiatement** — log-only, zéro risque, livre le dataset intra-trade manquant qui
   débloque toute la R&D de sortie ; gain PF non présumé.
3. **(c) après (a)** — généralise (a) seulement si (a) révèle un edge de régime ; espace de test large →
   placebo + Bonferroni obligatoires.
4. **(d) en dernier / volet défensif seul** — petit échantillon, gain offensif spéculatif ; ne garder que le cap
   d'exposition agrégée.

**Discipline rappelée pour tout l'agenda** : par paire, jamais pooler ; permutation + Bonferroni ; slippage
modélisé avant tout edge de timing ; multi-régime exigé ; battre la **meilleure règle simple** ; un split unique
n'est jamais un juge. **« Ça ne marche pas » proprement établi = succès**, pas échec. Aucun déploiement réel sans
décision explicite de l'utilisateur sur une config confirmée en démo.
