# ROADMAP_VERSIONS.md — De V1 au laboratoire autonome

Feuille de route maîtresse (vision utilisateur). Principe directeur : **ne plus dépendre d'un seul
indicateur / d'une seule logique** — combiner indicateurs MT5, price action, structure, Fibonacci,
liquidité, volumes, patterns et indicateurs propriétaires dans un **moteur unique avec scoring**.
Chaque version : code versionné → compile → backtest → comparaison → décision → amélioration.

## Étapes

- **V1 — socle simple (FAIT).** EMA200 + structure de marché + ATR. Objectif : base robuste, testable vite.
  *Résultat mesuré : pas d'edge directionnel sur Forex H1 (PF < 1 sur 8 paires × 12 m/3 ans). V1B
  (ADX+H4+trailing) n'améliore pas. → Confirme la nécessité de la fusion (V2+).*
- **V2 — fusion d'indicateurs MT5 natifs + scoring.** RSI, MACD, ADX, MFI, CCI, Bollinger, Stochastic,
  ATR, EMA → score pondéré, filtrage des faux signaux. (Prochaine étape recommandée.)
- **V3 — indicateurs propriétaires.** À partir d'AlphaGo, GainzAlgo, Livermore, patterns chandeliers
  (Engulfing, Harami, Bullish/Bearish) + découvertes maison, via `iCustom`.
- **V4 — analyse graphique automatique.** Détection support/résistance, canal, range, trendline,
  breakout, pullback, double top/bottom, triangle, drapeau, wedge.
- **V5 — outils manuels reconstruits automatiquement.** Fibonacci (retr./ext./exp.), pivots, Andrews
  Pitchfork, Gann, Volume Profile, market structure, order blocks, FVG, zones de liquidité.
- **V6 — fusion multi-timeframe.** MN/W1/D1/H4/H1/M15 avec pondération.
- **V7 — moteur de score global 0–1000.** Tendance + structure + volatilité + momentum + volume +
  patterns + Fibonacci + liquidité.
- **Version finale — laboratoire autonome.** Lecture marché → analyses (technique/fondamentale/
  sentimentale/graphique) → indicateurs fusionnés → scoring → filtre IA → gestion du risque → décision
  → backtest → apprentissage → amélioration continue.

## Briques transverses (architecture finale, cf ARCHITECTURE_FINALE.md)
Moteur d'analyse universel · bibliothèque de stratégies · créateur d'indicateurs (fusionner/tester/
élaguer) · système de scoring · IA d'analyse (ranges, comparaison historique, explications) ·
laboratoire de recherche (générer/compiler/backtester/comparer/classer/améliorer) · gestion du risque
autonome · automatisation (MT5/Claude Code/MCP/n8n/VPS/dashboard/Telegram/Gmail) · apprentissage continu.

## Garde-fous (inchangés, cf REGLES_ET_LIMITES_FINALES.md)
Mesurer avant d'ajouter · une amélioration à la fois · valider hors-optimisation · pas de surajustement ·
survie du capital d'abord · démo/backtest only tant que non validé · pas de martingale/grid.

## Où nous en sommes
V1 livrée et mesurée (base sans edge → rejetée comme telle, infra conservée). Chaîne automatisée
(compile/backtest/classement) opérationnelle. **Prochaine brique : V2 — moteur multi-indicateurs +
scoring**, qui attaque la cause racine identifiée (manque d'edge d'entrée). Détail décision :
`reports/REPORT_COMPARE_V1A_V1B.md`. Une dernière vérif V1 (RiskReward élevé) est en cours avant pivot.
