# REPORT_FINAL_DECISION — Verdict definitif de la phase de recherche EA technique

## Decision : **REJETER la piste Structure + Liquidite + Momentum (SLM)**

Apres test final rigoureux (V6C, risque fixe 1 %, sorties simples, H4 et D1, 5 paires, 12 mois + 3 ans),
la piste SLM **ne remplit pas** le critere GARDER : un seul marche (EURJPY, H4) est positif sur 12 mois ET
3 ans ; il en faut au moins deux. D1 est statistiquement inexploitable (1-13 trades). Detail :
`REPORT_PHASE_C_FINAL.md` + `CLASSEMENT_FINAL.md`.

## La verite, sans chercher a sauver le robot

L'ensemble de la recherche (8 EA, 4 architectures distinctes, 3 timeframes) converge vers **une seule
conclusion honnete** :

> Il n'existe pas, sur ce broker (Exness, majeures Forex + or) et avec ces outils (price action :
> structure / liquidite / retest, indicateurs natifs, momentum), **d'edge technique robuste et
> generalisable**. A chaque version, le meilleur resultat est **une seule paire chanceuse** (USDCHF, puis
> USDJPY, puis EURJPY) qui ne se reproduit pas sur les autres marches ni sur toutes les periodes.

| Version | Approche | Meilleur cas | Robuste 3 ans / >=2 paires ? |
|---------|----------|--------------|------------------------------|
| V1A/V1B/V2/EA_TREND/EA_AG | indicateurs / tendance / AlphaGo | ~breakeven 12m | NON |
| V4A | structure retest (H1) | USDJPY +2.4 % 3 ans | NON (mono-paire) |
| V5A | scoring synergie (H1) | USDCHF +7.6 % 12m | NON (1/8, pire que V4A) |
| V6B | comite 8 modules (H1) | SLM +momentum, PF 1.31 12m | NON (negatif 3 ans) |
| **V6C** | **SLM fige, H4 + D1, risque fixe** | **EURJPY H4 +7.8 % 3 ans** | **NON (1 seul marche)** |

**Ce qui a ete reellement acquis (et qui reste vrai) :**
1. Une chaine de backtest 100 % automatisee, honnete, reproductible (compile -> suite -> metriques CSV).
2. Une methode anti-illusion : OOS strict, ablation par module, risque fixe pour juger (le risque adaptatif
   gonflait V6B de +8 % a +45 % — un mirage demasque).
3. Un fait robuste : le **momentum (RSI+MACD) en confirmation** ameliore les entrees structure 12 mois —
   mais ne suffit pas a creer un edge qui tient 3 ans sur >= 2 marches.
4. Les garde-fous risque marchent (DD borne, compte reel bloque, pas de martingale/grid).

## Ce qu'on NE fait pas
- On n'optimise pas EURJPY pour « faire un chiffre » sur 1 paire = surajustement (le projet l'interdit).
- On ne passe pas en reel (interdit V1, et aucune base ne le merite).
- On ne re-empile pas d'indicateurs : prouve inefficace (V2, V5A, V6B FULL).

## Le point de decision (instructions utilisateur en tension)
Tes consignes contiennent deux fins differentes pour « si Phase C echoue » :
- **(A)** « rejeter cette piste et ARRETER la recherche EA technique actuelle » ;
- **(B)** « PHASE MULTI-REGIME : creer EA_V7_MULTI_REGIME_LAB ... si les deux echouent, arreter ».

Mon devoir (chercher la verite) m'oblige a dire ceci clairement : **V7 multi-regime recombine les MEMES
briques** (trend / range / liquidite / breakout) qui, prises une a une, n'ont montre aucun edge robuste.
La probabilite qu'un assemblage de briques sans edge cree un edge est faible. V7 est surtout utile comme
**dernier test de confirmation** — pas comme espoir realiste de sauver la piste.

-> La suite (construire V7, ou arreter et changer d'approche) est documentee dans
`ROADMAP_AFTER_DECISION.md` et tranchee avec toi.
