# PLAN_TEST_V1.md

## Objectif

Trouver une base EA rentable en backtest, avec risque maîtrisé, stabilité suffisante et logique compréhensible.

La méthode doit éviter de valider un robot qui marche seulement par hasard sur une petite période.

---

## Étape 1 — Inventaire

Créer un inventaire des ressources disponibles :

- EA existants ;
- indicateurs natifs MT5 ;
- indicateurs personnalisés ;
- fichiers `.set` ;
- anciens rapports de backtest ;
- notes de stratégie.

Classer chaque élément par rôle : entrée, tendance, filtre, volatilité, sortie, money management, journalisation.

Livrable : `INVENTAIRE_V1.md`. **(FAIT — voir docs/INVENTAIRE_V1.md)**

---

## Étape 2 — Sélection rapide

Retenir uniquement les bases simples à tester.

Priorité aux systèmes qui ont : logique de tendance, peu d'indicateurs, SL obligatoire, TP obligatoire,
règles compréhensibles, compatibilité H1, comportement testable sur Forex majeur.

Écarter provisoirement les bases trop complexes ou trop opaques.

**Résultat : base retenue = famille `EA_MT5_V1_Tendance_Structure_ATR` (voir RAPPORT_INITIAL_V1.md).**

---

## Étape 3 — Test initial par paire

Tester chaque base sur une paire à la fois. Ordre recommandé :

1. EURUSD
2. GBPUSD
3. USDJPY
4. USDCHF
5. AUDUSD
6. USDCAD
7. NZDUSD

Paramètres communs : capital 10 $, timeframe H1, max 3 trades/jour, un trade à la fois,
risque basé sur equity, spread journalisé.

Objectif : éliminer vite les versions faibles, repérer les paires compatibles, conserver les versions prometteuses.

---

## Étape 4 — Test par périodes

Chaque version prometteuse doit être testée sur plusieurs fenêtres.

Minimum : 3 mois (court), 12 mois (moyen), 3 ans si données disponibles (long). On peut aller jusqu'à 10 ans.

Idéal : une période tendance, une période range, une période volatile, une période récente.

But : vérifier la stabilité, éviter les résultats accidentels, repérer les faiblesses par condition de marché.

> **Important (orientation futur, pas passé).** L'objectif n'est PAS d'avoir la plus belle courbe
> sur l'historique. Un EA sur-optimisé sur 10 ans de passé peut s'effondrer demain. On teste sur
> longue période pour mesurer la ROBUSTESSE (la logique tient-elle dans des marchés différents ?),
> pas pour fabriquer une performance passée. La validation hors optimisation (étape 6) est ce qui
> compte le plus.

---

## Étape 5 — Optimisation contrôlée

Optimiser peu de paramètres : période indicateur principal, filtre tendance, SL, TP, trailing si présent,
risque, limites horaires/session si utile.

Règle : ne pas optimiser trop de paramètres en même temps, garder une logique simple, noter chaque
changement, conserver les fichiers `.set`.

Objectif : améliorer une bonne base, pas fabriquer une illusion de performance.

---

## Étape 6 — Validation hors optimisation (la plus importante)

Après optimisation, tester la meilleure configuration sur une période séparée non utilisée pour l'optimisation.

La version est rejetée si : elle s'effondre hors optimisation, elle dépend d'une seule paire,
elle devient instable, le drawdown augmente fortement, le nombre de trades devient trop faible.

---

## Étape 7 — Comparaison des versions

Comparer avec les mêmes critères : profit net, profit factor, drawdown max, nombre de trades,
taux de réussite, gain moyen, perte moyenne, série max de pertes, résultat par paire/période/session,
robustesse hors optimisation.

Tableau simple : version, paire, période, profit, drawdown, profit factor, trades, décision.

---

## Étape 8 — Décision

Pour chaque version : GARDER / AMÉLIORER / REJETER.

- Garder si : profit positif, drawdown maîtrisé, stabilité correcte, logique claire, risque respecté, résultats reproductibles.
- Améliorer si : logique intéressante, résultats irréguliers, faiblesse identifiable.
- Rejeter si : performance accidentelle, sur-optimisation évidente, drawdown excessif, trop peu de trades, stratégie incompréhensible, incompatibilité petit capital.

---

## Étape 9 — Rapport minimum

Chaque version testée doit avoir un mini-rapport : nom de version, source utilisée, paire, timeframe,
période, paramètres, risque, résultat net, drawdown, profit factor, nombre de trades, meilleure période,
pire période, conclusion, décision.

Nom recommandé : `REPORT_VERSION_PAIR_PERIOD.md` — exemple `REPORT_V1A_EURUSD_2023-2025.md`.

---

## Étape 10 — Passage en démo Windows

Une version passe en démo uniquement si : rentable en backtest, stable hors optimisation, respecte le risque,
ne surtrade pas, produit un journal exploitable, est documentée, a une configuration `.set` sauvegardée.

La démo Windows sert à observer : exécution réelle, spread réel, comportement par session, écarts avec le
backtest, stabilité du robot. Aucun passage VPS avant validation démo.

---

## Procédure backtest MT5 (mémo opérationnel)

1. MetaEditor : ouvrir `src/EA_V1A.mq5` → **Compile** (F7). Vérifier 0 erreur.
2. MetaTrader 5 : `Ctrl+R` (Strategy Tester).
3. Expert = `EA_V1A`, Symbole = EURUSD, Période = H1, Dépôt = 10, Levier réaliste broker.
4. Modélisation = « Every tick based on real ticks » pour le test final ; « 1 minute OHLC » pour les passes rapides.
5. Dates : passe courte 3 mois, puis 12 mois, puis longue.
6. Charger le `.set` initial via l'onglet Inputs (« Load »).
7. Lancer, lire le rapport (Profit net, Profit factor, DD, trades), exporter en .html/.xml dans `reports/`.
8. Récupérer le journal CSV de l'EA dans `Common\Files` (ou `MQL5\Files`) → copier dans `logs/`.
