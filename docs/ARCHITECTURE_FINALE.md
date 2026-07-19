# ARCHITECTURE_FINALE.md

Le système final est composé de plusieurs couches. La V1 ne construit que le strict nécessaire des
couches 1 et 2 ; les autres sont la cible long terme.

## 1. Couche MT5
Exécuter les EA, tester les stratégies, lire les prix, gérer les positions (test/démo), produire rapports
et journaux. Composants : EA principal, indicateurs natifs, indicateurs custom, scripts, `.set`, journaux
CSV, rapports HTML/XML/CSV.

## 2. Couche stratégie
Détecter les opportunités, calculer un score, sélectionner les meilleurs setups, éviter les trades faibles.
Familles possibles : tendance, breakout, retournement, support/résistance, structure de marché, volume,
liquidité, order blocks, Fair Value Gap, chandeliers, momentum, divergence, Fibonacci, Renko, Heikin Ashi.
On choisit selon le contexte, on ne les utilise pas toutes en même temps.

## 3. Couche scoring
Chaque opportunité reçoit une note sur 100. Blocs possibles : tendance, structure, volatilité, volume,
liquidité, session, momentum, spread, contexte fondamental, sentiment, qualité du setup.
Règle : score faible = ignoré ; moyen = observé ; fort = éligible ; très fort = risque éventuellement
augmenté (test/démo). (La V1A implémente déjà un scoring /100 : EMA + structure + ATR.)

## 4. Couche IA filtre
Éviter faux signaux et ranges, détecter contextes dangereux, noter la qualité du setup, comparer avec les
anciens trades, proposer ACCEPT / REJECT / WAIT. Priorité : filtre local, API si nécessaire seulement.

## 5. Couche fondamentale et sentimentale
Événements majeurs, périodes dangereuses, contexte global : taux, inflation, NFP, PIB, banques centrales,
news, sentiment, volatilité anormale, corrélations.

## 6. Couche automatisation n8n
Récupérer des données externes, préparer alertes, déclencher rapports, envoyer notifications, organiser les
workflows, connecter dashboard, Gmail, Telegram, bases de données.

## 7. Couche MCP
Connecter l'IA / Claude Code aux fichiers, lire les rapports, interagir avec les outils locaux, accélérer
tests et corrections, centraliser le travail sur Windows.

## 8. Couche VPS
Héberger MT5 en continu, tester en démo temps réel, comparer backtest et marché réel, surveiller stabilité,
spread, latence, exécution. Le passage VPS vient après validation Windows.

## 9. Couche dashboard
Suivre performance, trades, pertes, scores, sessions ; comparer stratégies ; suivre drawdown et croissance.

## 10. Couche amélioration continue
Chaque version produit : code versionné, `.set`, rapport, décision, amélioration proposée.
Décisions : garder / améliorer / rejeter / archiver.
