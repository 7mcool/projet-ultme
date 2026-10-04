# IA de trading autonome — paper, apprentissage continu sur le présent

Une IA qui **trade seule sur GitHub** (GitHub Actions, toutes les heures), **en paper / shadow** sur les
11 instruments de la charte (BTC, ETH, 7 majors forex, or, argent), et qui **s'entraîne en continu sur les
données du présent** pour devenir rentable le plus vite possible — **si un edge existe**. Stdlib Python
seule, aucune clé, aucun ordre réel.

## Comment elle apprend (préquentiel = « prédire puis apprendre »)
À chaque bougie H1 close, elle **prédit d'abord** l'espérance nette (en R) de chaque façon de trader, puis
n'apprend de cette bougie **qu'une fois le résultat connu** (triple barrière : SL / TP / temps). Toute
sa performance est donc **hors-échantillon**, y compris le rattrapage initial (*backfill*). Elle apprend
de **toutes** les bougies, pas seulement des trades pris : l'apprentissage n'attend pas qu'elle ose trader.
Le pas d'apprentissage constant lui donne une **mémoire glissante** : le présent pèse plus que le passé.

## Liberté totale (Zone 1 de la charte)
Elle choisit seule : le **style** (`court_1R`, `charte_1R`, `large_1R`, `swing_2R`, y compris le gros R:R
mesuré perdant autrefois, pour re-vérifier), le **sens**, l'**instrument**, le **moment**, et peut choisir
de **ne pas trader**. Les briques des cours (biais H4/D1 HH/HL du cerveau OMNI, premium/discount, sweep,
displacement, heure/killzones) sont ses **entrées** : elle apprend seule leur poids, y compris zéro.

Ce qu'elle **ne touche pas** :
1. **Le juge** : coûts déduits, SL avant TP si les deux sont dans la même bougie, gaps au pire prix, ordre
   du temps strict. Une IA « qui fait tout pour atteindre son objectif » et qui pourrait toucher au juge
   apprendrait à tricher sur la mesure (lookahead, remplissages flatteurs) au lieu de gagner.
2. **L'argent réel** : Zone 2 = décision explicite de l'utilisateur, jamais automatique.
3. **Les garde-fous compte** (−2 %/j, +1 %/j, 3 pertes, 2 positions, cluster 2/h) : **actifs par défaut**
   (charte). L'utilisateur peut les couper : variable de dépôt `AI_TRADER_GUARDS = 0`.

## Lancer
```bash
cd services/ai_trader
python -m ai_trader run --state-dir state      # un cycle (le 1er fait le backfill, ~20 s)
python -m ai_trader report --state-dir state   # rapport Markdown
python -m pytest -q tests                      # dont : aucun faux edge sur marche aléatoire
```
Sur GitHub : `.github/workflows/ai-trader.yml` tourne toutes les heures **une fois fusionné sur `main`**
(GitHub n'exécute les crons que depuis la branche par défaut ; bouton « Run workflow » aussi disponible).
L'état vit sur la branche **`ai-trader-state`** : `ai_trader/REPORT.md` (le rapport), `trades.csv`
(journal), `state.json` (cerveau + compte). Le rapport s'affiche aussi dans le résumé de chaque run.

## Lire le résultat honnêtement
- **Seul le live fait foi.** Verdict automatique : rien avant 30 trades live ; ensuite « positif » seulement
  si l'IC95 du R net moyen est au-dessus de 0.
- **R² OOS** > 0 = le modèle prédit mieux que la moyenne naïve. **Justesse du sens** ≈ 50 % = hasard.
- Pour distinguer +0.05 R/trade de zéro, il faut de l'ordre de **1 000+ trades** : « le plus vite » est
  borné par la statistique, pas par la vitesse d'apprentissage.

## Données (vérifiées le 2026-10-04)
Crypto : `data-api.binance.vision` (`api.binance.com` renvoie 451 depuis les IP US des runners).
Forex/métaux : Yahoo `v8/finance/chart` 60m ; or/argent = futures COMEX `GC=F`/`SI=F` (proxy du CFD).
Coûts aller-retour prudents : crypto 10 pb, forex 1.5 pb, métaux 3 pb.

## Journal des changements de configuration
- 2026-10-04 : configuration initiale fixée a priori (aucun réglage sur résultats).
