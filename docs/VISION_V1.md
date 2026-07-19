# VISION_V1.md

## Vision

Créer une V1 minimaliste d'un robot de trading MT5 pour trouver rapidement une base rentable en backtest, avec une logique simple, mesurable et améliorable.

La V1 n'est pas le robot final.
C'est une base de recherche, de test et de sélection.

## Objectif V1

Identifier un EA ou une combinaison simple EA + indicateurs capable de produire :

- un profit net positif en backtest ;
- un drawdown maîtrisé ;
- des résultats stables sur plusieurs périodes ;
- une logique compréhensible ;
- une compatibilité avec petit capital.

## Principe de départ

Aller vite en utilisant l'existant :

- EA déjà disponibles (famille `EA_MT5_V1_Tendance_Structure_ATR`, déjà itérée jusqu'en v107) ;
- indicateurs natifs MT5/MQL5 (EMA, ATR) ;
- indicateurs personnalisés utiles (famille `AlphaGo` / reproduction GainzAlgo) ;
- stratégies simples de tendance ;
- optimisation contrôlée ;
- comparaison rigoureuse des résultats.

## Pourquoi rester simple

La V1 doit éviter la dispersion.

Le but n'est pas d'ajouter beaucoup de fonctions.
Le but est de tester, mesurer, comparer et garder ce qui fonctionne.

Les idées avancées sont gardées pour plus tard :

- IA (DeepSeek, Gemini) ;
- n8n ;
- MCP avancé ;
- dashboard ;
- Telegram ;
- Gmail ;
- VPS ;
- analyse fondamentale ;
- copy trading.

## Ce que la V1 doit livrer

La V1 doit produire :

- un EA sélectionné ou assemblé (V1A) ;
- des backtests propres ;
- des rapports comparables ;
- une gestion du risque claire ;
- une journalisation exploitable ;
- une version candidate pour test démo Windows.

## Définition de réussite

La V1 est réussie si elle permet de retenir au moins une version :

- rentable en backtest ;
- stable hors période d'optimisation ;
- compréhensible ;
- documentée ;
- améliorable ;
- prête pour démo.

La V1 ne promet pas la rentabilité réelle.
Elle cherche une base sérieuse avant tout test en conditions réelles.

## Cap long terme (rappel, hors périmètre V1)

L'ambition finale est de multiplier fortement le capital et de construire un système durable
(voir `VISION_FINALE.md`). Mais l'objectif n'est pas de sur-optimiser sur le passé : on veut une
logique robuste capable d'affronter le présent et le futur. La V1 sert à trouver cette base saine,
pas à fabriquer une courbe parfaite sur l'historique.
