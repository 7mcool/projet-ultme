# REGLES_V1.md

## Marché

Forex uniquement.

## Paires prioritaires

Tester d'abord les paires majeures :

- EURUSD ;
- GBPUSD ;
- USDJPY ;
- USDCHF ;
- AUDUSD ;
- USDCAD ;
- NZDUSD.

Chaque paire est testée séparément.

## Capital de référence

Capital backtest : 10 $.

Ce capital sert à tester la faisabilité avec petit compte.

Vérifier systématiquement :

- lot minimum ;
- lot step ;
- spread ;
- levier ;
- marge requise ;
- taille réelle du risque.

> **Contrainte critique identifiée (capital 10 $).** À 0,5 % de risque sur 10 $, le risque
> par trade vaut 0,05 $. Or le lot minimum broker (0,01) sur EURUSD avec un SL de ~150 points
> risque ~1,5 $. Conséquence : à faible risque, le lot calculé tombe sous le minimum et l'EA
> ne prend **aucun** trade. C'est exactement pourquoi l'EA existant journalise
> `RequiredBalanceForMinLot` et propose des sets `DEPOT_TESTEUR` / `REFERENCE_5000`.
> La V1 traite ce point par le **risque adaptatif** (voir plus bas) : sur petit capital, le
> risque doit monter (jusqu'au plafond expérimental) pour atteindre le lot minimum, sinon
> l'EA reste en diagnostic et journalise pourquoi il ne trade pas.

## Timeframe

Timeframe principal : H1.

Les autres timeframes sont gardés pour plus tard sauf nécessité de comparaison simple.

## Mode de trading

- une paire à la fois ;
- un seul trade à la fois ;
- maximum 3 trades par jour ;
- priorité à la qualité des trades ;
- pas d'objectif de sur-trading.

## Style stratégique

Priorité aux stratégies de tendance.

Les stratégies acceptées doivent rester lisibles :

- tendance ;
- filtre volatilité ;
- entrée claire ;
- SL clair ;
- TP clair ;
- sortie claire.

## Gestion du risque

Le risque est basé sur l'equity actuelle.

Risque minimum : 0,5 %.

Risque maximum expérimental : 20 % uniquement en backtest/démo.

Règle adaptative :

- après gain : hausse progressive possible ;
- après perte : réduction du risque ;
- en drawdown : retour vers le minimum ;
- après série de pertes : prudence renforcée ;
- sur très petit capital : le risque monte si nécessaire pour atteindre le lot minimum,
  dans la limite du plafond, sinon pas de trade (et la raison est journalisée).

## Sessions

Toutes les sessions peuvent être testées.

Chaque trade doit enregistrer sa session :

- Asie ;
- Londres ;
- New York ;
- chevauchement Londres/New York ;
- hors session principale.

## Spread

Le spread est journalisé.

Il n'est pas bloquant en V1.

Il sert à analyser si une paire ou une session dégrade les résultats.

## Journalisation obligatoire

Chaque trade ou signal important doit être enregistré avec :

- date/heure ;
- paire ;
- timeframe ;
- session ;
- nom de version ;
- stratégie ;
- paramètres principaux ;
- sens du trade ;
- prix d'entrée ;
- prix de sortie ;
- SL ;
- TP ;
- lot ;
- risque ;
- spread ;
- profit/perte ;
- drawdown ;
- raison d'entrée ;
- raison de sortie.

## Critères de réussite

Une version peut être gardée si elle montre :

- profit net positif ;
- drawdown acceptable ;
- profit factor correct ;
- nombre de trades suffisant ;
- stabilité sur plusieurs périodes ;
- résultats non dépendants d'une seule période ;
- logique claire ;
- paramètres raisonnables.

## Discipline

Chaque idée hors V1 est notée dans `BACKLOG_V2.md`.

La V1 cherche une base rentable et stable, pas un système parfait.
