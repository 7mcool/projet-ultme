# REGLES_ET_LIMITES_FINALES.md

## Règles générales
Le système final doit rester contrôlé, mesurable et compréhensible. Chaque décision doit pouvoir être
expliquée. Chaque trade doit avoir : une raison d'entrée, une raison de sortie, un score, un risque, un
contexte, un résultat, une leçon.

## Règles de risque (cœur du système)
Risque en pourcentage ; lot calculé automatiquement ; drawdown suivi ; perte journalière suivie ; série de
pertes suivie ; risque réduit après pertes ; risque augmenté seulement après bons résultats ; arrêt
automatique en cas de dérive ; priorité à la survie du capital.

### Gestion des trades (cible)
- **Stop Loss stratégique** : placé au-dessus/en dessous d'une zone logique (liquidité, swing, structure,
  order block, high/low important). Ni trop large, ni trop serré.
- **Take Profit stratégique** : zones de liquidité (Equal High/Low, Asian High/Low, high/low, order block,
  structure). Le marché doit avoir une raison d'aller vers l'objectif.
- **Gestion en cours** : dès que le trade part dans le bon sens, déplacer le SL (réduction risque,
  break-even, sécurisation, suivi de structure).
- **Limites anti-cupidité** : objectif journalier / hebdomadaire / mensuel atteint → on s'arrête.
  Max 3 trades/jour. Prendre seulement les meilleures opportunités.

## Règles de test
Aucune stratégie acceptée sans test. Méthode : 1. backtest court ; 2. moyen ; 3. long ; 4. optimisation ;
5. validation hors optimisation ; 6. démo Windows ; 7. démo VPS ; 8. comparaison backtest vs réel.
Critères : profit net, profit factor, drawdown, stabilité, nombre de trades, série de pertes, performance
par paire / session / période, logique compréhensible.

## Règles d'évolution
On ajoute une fonction seulement si elle améliore : rentabilité, stabilité, sécurité, compréhension,
automatisation utile, qualité des décisions.

### Priorités futures
- **P1** : meilleur EA, meilleurs paramètres, meilleur filtre range, meilleure gestion du risque, meilleure journalisation.
- **P2** : IA filtre, dashboard, analyse post-backtest, rapports automatiques, base de données.
- **P3** : n8n, Telegram, Gmail, calendrier économique, sentiment de marché.
- **P4** : multi-stratégies, multi-paires, futures, copy trading (observation), analyse avancée, optimisation mathématique.

## Règles de discipline
Éviter : complexité inutile, sur-optimisation, overtrading, dépendance à une seule période, résultats
non reproductibles, ajout d'outils sans utilité mesurée.

## Approches & théories de référence (à utiliser au bon moment, pas toutes à la fois)
Stratégies techniques : Fibonacci, Breakout/Reversal patterns, Elliott, FVG, chandeliers, Heikin Ashi,
Renko, Harmoniques, S/R statiques et dynamiques, trend lines, Gann, momentum/trend, oscillateurs,
divergence, volume, supply/demand & order blocks, structure de marché, BOS, CHoCH.
Théories : Dow (tendance principale/secondaire, phases, confirmations) ; Jesse Livermore (21 règles :
discipline, patience, suivre la tendance, pyramider les gagnants).
Indicateurs custom : ne pas réinventer — fusionner des indicateurs essentiels en indicateurs spécialisés
par famille (ex. compléter GainzAlgo/AlphaGo avec volume, liquidité, structure, momentum, contexte).

## CFD / levier
Tentant sur petit capital car « tout semble possible », mais le levier accélère aussi les pertes :
à encadrer avec beaucoup de prudence.

## Environnement de test
Tests et backtests sur Windows d'abord. Passage VPS Linux ensuite, en démo temps réel, machine 24/7.

## Version finale souhaitée
Un laboratoire complet : il cherche, teste, compare, apprend, filtre, améliore, documente, prépare les
versions suivantes. La vraie réussite est un système qui dure, s'améliore et reste mesurable.
