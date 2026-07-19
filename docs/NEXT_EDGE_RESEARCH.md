# NEXT_EDGE_RESEARCH.md — Les seules prochaines pistes autorisées

Le tâtonnement « empiler des EA techniques sur H1 majeures » est **clos** (V1 → V7 rejetées). On ne repart
**que** sur une vraie nouvelle hypothèse, **mesurée avant d'être codée**. Pas de V8 trader maintenant.

## Règle d'or
**Mesurer d'abord, coder ensuite.** Toute idée passe par `EA_V5_RESEARCH` (qui ne trade pas : il détecte
des setups et mesure leur résultat forward MFE/MAE/R/verdict) ou par un backtest d'observation, **avant**
d'écrire le moindre trader. On ne construit un EA que si la mesure montre un edge candidat sérieux.

## Pistes autorisées (et comment les tester sans risque)

### A. Changer de MARCHÉ
- Hypothèse : l'edge price-action peut exister là où la structure/les coûts diffèrent (indices, crypto,
  autres FX). 
- Test : `EA_V5_RESEARCH` sur le nouvel instrument → mesurer si un setup gagne **avant** tout trader.
- Garde-fou : mêmes critères de validation (≥ 2 marchés, 12m ET 3 ans, PF > 1.15, DD < 15 %).

### B. Changer d'HORIZON / utiliser PLUS d'HISTORIQUE
- Constat : H1 = coûts relatifs écrasants ; D1 = trop peu de trades sur l'historique trial.
- Test : obtenir **plus d'historique** (5–10 ans) pour un vrai test swing (H4/D1/W1) statistiquement
  significatif ; vérifier d'abord la profondeur de données réellement disponible chez le broker.
- Garde-fou : un résultat n'est retenu que si l'échantillon est suffisant (≥ ~30 trades/période/paire).

### C. Comprendre POURQUOI USDJPY (et un peu EURJPY) réagissent mieux
- Fait : sur toute la recherche, USDJPY est la seule paire à répondre régulièrement à l'entrée
  liquidité/structure (EURJPY positif 3 ans mais pas 12 mois). Ce n'est **pas** un edge (1 paire), mais
  c'est un **indice**.
- Test : `EA_V5_RESEARCH` sur USDJPY/EURJPY pour disséquer quel sous-type de setup gagne, à quelle session,
  dans quel régime. Chercher une **cause structurelle** (carry, volatilité JPY, heures Tokyo, etc.).
- Décision : n'avancer que si la cause identifiée se **retrouve sur ≥ 1 autre marché** (sinon = chance).

### D. Déplacer la valeur vers l'EXÉCUTION / le RISK MANAGEMENT
- Ce qui marche déjà dans le projet : garde-fous, sizing par risque, contrôle DD. La prédiction
  directionnelle, non.
- Piste : un edge peut venir d'une **meilleure exécution** (timing d'entrée intra-bar, gestion de sortie,
  réduction des coûts) plutôt que d'une meilleure prédiction. À cadrer comme hypothèse mesurable.

## Ce qui est INTERDIT comme « recherche »
- Re-empiler des indicateurs/modules en espérant un edge (prouvé faux : V2, V5A, V6B FULL, V7).
- Optimiser une seule paire pour « faire un chiffre » (surajustement).
- Juger en risque adaptatif (gonfle les résultats).
- Coder un trader avant d'avoir **mesuré** l'hypothèse.
- Toucher au compte réel (cf. `docs/CLAUDE_SAFE_FINAL.md`).

## Workflow d'une nouvelle hypothèse
1. Énoncer l'hypothèse en une phrase falsifiable.
2. La **mesurer** (EA_V5_RESEARCH / backtest d'observation), sans trader.
3. Si signal candidat → backtest 12 mois + 3 ans + OOS DEV/TEST, ≥ 2 marchés, risque fixe.
4. Si critères de validation atteints → forward-test **démo d'observation**.
5. Documenter (garder / améliorer / rejeter). **Aucun réel.**
