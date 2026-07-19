# REPORT_PHASE_C_FINAL — Test final de la piste SLM (Structure + Liquidite + Momentum)

EA fige : `src/EA_V6C_SLM_ROBUSTNESS_LAB.mq5` (+ builds dedies `EA_V6C_H4`, `EA_V6C_D1`, timeframe compile
en dur car les inputs ne sont PAS injectables via /config). Risque FIXE 1 % (jamais adaptatif), sorties
simples SL + TP 2R, compte reel bloque. 5 paires x {H4, D1} x {12 mois, 3 ans}. `sets/EA_V6C_default.set`.

## Critere GARDER (rappel)
Positif H4/D1, positif 12 mois ET 3 ans, PF > 1.15, DD < 15 %, **>= 2 marches solides**, non dependant
du risque eleve. Sinon : REJETER la piste.

## Resultats (detail chiffre : voir CLASSEMENT_FINAL.md)
- **D1 : echantillon non significatif** (1 a 13 trades par run ; 12 mois = 1-5 trades). Les positifs D1
  (GBPUSD +13.6 %/13 tr, EURJPY +7.5 %/7 tr) sont **statistiquement du bruit**, pas une preuve d'edge.
- **H4 : un seul marche positif sur 12 mois ET 3 ans = EURJPY** (PF 1.16 -> 1.29, 20 -> 54 trades, DD < 6 %).
  GBPUSD frole (12m +0.6 % PF 1.05 mais 3 ans negatif). USDJPY/GBPJPY negatifs. XAU s'effondre (DD 16 %).

## Application du critere
| Exigence GARDER | Constat | OK ? |
|---|---|---|
| Positif 12 mois ET 3 ans | seul EURJPY (H4) | ❌ |
| PF > 1.15 sur >= 2 marches | seul EURJPY | ❌ |
| >= 2 marches solides | 1 seul (EURJPY) | ❌ |
| Drawdown < 15 % | OK sauf XAU (16 %) | ⚠️ |
| Significatif sur D1 | NON (<= 13 trades) | ❌ |
| Non dependant du risque eleve | OK (risque fixe 1 %) | ✅ |

## VERDICT PHASE C : **REJETER la piste SLM**
La piste ne produit, au mieux, qu'**un seul marche positif et robuste (EURJPY en H4)**. C'est exactement le
**meme phenomene mono-paire** que V4A (USDJPY) : une instrument chanceux, pas un edge generalisable. Le
critere « >= 2 marches solides, positif 12m ET 3 ans, PF > 1.15 » n'est pas rempli. D1 est inexploitable
(trop peu de trades). **Pas de base deployable.**

## Mise en perspective (4 architectures, 3 timeframes)
| Version | Idee | Resultat 3 ans / generalisation |
|---------|------|----------------------------------|
| V4A | structure (retest) H1 | mono-paire (USDJPY), pas robuste |
| V5A | scoring synergie H1 | pire que V4A (score souple dilue) |
| V6B | comite 8 modules H1 | complet=0 trade ; SLM +momentum bon 12m mais negatif 3 ans |
| **V6C** | **SLM fige H4/D1, risque fixe** | **mono-paire (EURJPY), D1 non significatif** |

**Conclusion transversale : l'entree price-action (structure/liquidite/retest), meme aidee par le momentum,
n'a PAS d'edge robuste generalisable sur ce broker/marche, sur AUCUN des timeframes testes (H1, H4, D1).**
A chaque fois : 1 paire chanceuse, jamais >= 2 marches stables sur 12 mois ET 3 ans.

## Note honnete sur EURJPY
EURJPY est positif sur H4 (12m+3y) ET D1 (12m+3y) — c'est la seule constance. Mais : (1) un seul marche ne
fait pas un edge (V4A nous a deja eu avec USDJPY) ; (2) optimiser/deployer sur une seule paire = parier sur
la chance d'un instrument. **On ne sauve pas une strategie sur 1 paire.**

## Stress spread/slippage
Non execute : on ne stress-teste pas une strategie deja rejetee (negative/mono-paire). Le build supporte
`StressSlippagePoints` si une piste future passe d'abord le critere de base.
