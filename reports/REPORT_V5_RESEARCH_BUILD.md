# REPORT_V5_RESEARCH_BUILD — Outil de recherche (ne trade jamais)

`src/EA_V5_RESEARCH.mq5` — **compile 0 erreur, 0 warning**. EA de mesure : il detecte des setups
price-action/liquidite et mesure leur **resultat theorique forward** sans passer aucun ordre.

## Garanties dures
- Aucun `OrderSend`, aucun `CTrade`, aucune position (reelle ou demo). Pas de trading, point.
- Mode diagnostic permanent (non desactivable). Compte reel bloque (heritage securite V1A).
- Sortie unique : journal CSV `EA_V5_Research.csv` (Common\Files).

## Ce qu'il detecte (sur bougie cloturee, H1)
Sweep de liquidite (meche au-dela d'un swing + cloture du bon cote), BOS, CHoCH (cassure contre la tendance
etablie), retest apres cassure (machine BOS->retest+rejet, logique V4A), order block simple (derniere bougie
opposee avant l'impulsion), FVG simple (imbalance 3 bougies), bougie de rejet (meche >= 50 % du range),
session, spread, ATR, direction theorique BUY/SELL.

## Comment il mesure l'edge (le coeur)
Pour chaque setup detecte : entree theorique = cloture du bar signal ; SL = 2xATR ; TP 1R/1.5R/2R. Le setup
est mis en **file d'attente** et evalue sur les **50 bougies suivantes** (evaluation differee, pas de
look-ahead) : MFE, MAE, R max atteint, R "chemin" a 5/10/20/50 bougies, invalidation touchee, et **verdict**
WIN_2R / WIN_1_5R / WIN_1R / LOSS / NEUTRAL (hypothese prudente : sur une meme bougie le SL compte avant le TP).
Flags de contexte (BOS/CHoCH/sweep/OB/FVG/rejet) journalises -> permet d'isoler des **combos** a l'analyse.

## Statut / decision
Outil pret et valide a la compilation. **Suite recherche large NON lancee** : sur ta correction de direction
(« ne pas partir dans une recherche trop large et lente »), on bascule directement sur la construction d'un
EA tradeable structure, **V5A_SYNERGY_TRADER**. EA_V5_RESEARCH reste disponible comme instrument de mesure
(diagnostic d'un setup sur 1-2 paires) si on veut trancher une question precise plus tard, sans coût de build.
