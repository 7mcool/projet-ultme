# BILAN_GLOBAL — Phase de recherche « indicateurs »

Document de référence consolidé. Conditions communes : H1 (sauf EA_TREND = H4), dépôt 1000 $,
modélisation 1-min OHLC, métriques depuis le journal CSV de chaque EA.

## Comparatif principal — Net % sur 12 mois (2025-06 → 2026-06)

| Paire | V1A | V1B | V2 (fusion) | **EA_AG (AlphaGo)** |
|-------|----:|----:|-----------:|--------------------:|
| EURUSDm | -4.31 | -8.51 | -3.83 | **-3.27** |
| GBPUSDm | -8.94 | -9.15 | -9.04 | **+0.64** |
| USDJPYm | -8.02 | -8.97 | -5.58 | **-3.44** |
| USDCHFm | **+0.47** | -7.86 | -9.08 | -5.65 |
| AUDUSDm | -8.68 | -8.67 | -7.62 | -8.24 |
| USDCADm | -8.49 | -5.77 | -8.72 | **-3.91** |
| NZDUSDm | -5.61 | -7.85 | -5.92 | **-4.45** |
| XAUUSDm | -4.43 | -2.62 | -8.11 | -6.49 |

Profit Factor : V1A/V1B/V2 ≈ 0.6–0.9 ; **EA_AG ≈ 0.90–1.01 sur 5 majeures** (le meilleur). Drawdowns
EA_AG 7–8 % (vs ~10 % ailleurs). Win rate 30–40 % partout (insuffisant pour les R:R utilisés).

## Test de robustesse — EA_AG sur 3 ans (2023-06 → 2026-06)
EURUSDm **-8.7 %** · GBPUSDm **-4.4 %** · USDCADm **-7.3 %**.
→ Le quasi-breakeven de 12 mois **ne tient pas** sur 3 ans. **Pas d'edge robuste.**

## Lecture / diagnostic
- Win rate ~30–40 % récurrent, quelle que soit la logique d'entrée → entrées proches de l'aléatoire ;
  spread/coûts (~0,8 pip × 100–240 trades) font basculer en négatif.
- Monter le R:R (RR3, EA_TREND 4R) rapproche du point mort sans créer d'edge.
- Empiler des indicateurs (V2 fusion) n'aide pas. AlphaGo (price-action + régime) fait un peu mieux mais
  ne survit pas à 3 ans.
- Les garde-fous risque fonctionnent (drawdown borné ~10 %) : le maillon faible est **l'edge d'entrée**.

## Décisions (cadre V1)
| EA | Décision |
|----|----------|
| V1A, V1B, V1A_RR3, V2, EA_TREND | **REJETÉS** (négatifs / pas d'edge) |
| EA_V3 (AlphaGo via iCustom) | **ABANDONNÉ** (intestable en tester) |
| EA_AG (AlphaGo porté) | **REJETÉ comme base** (meilleur mais non robuste 3 ans) ; ne PAS optimiser (surajustement) |
| Laboratoire (tools/) + infra EA | **CONSERVÉS** (acquis durable) |

## Leçons capitalisées
1. Tester systématiquement **plusieurs périodes** (12 m ET 3 ans) — un edge 12 m peut être de la chance.
2. Un PF ~1,0 sur 1 an mais < 1 sur 3 ans = pas d'edge → ne pas optimiser.
3. Les coûts (spread × fréquence) tuent les systèmes H1 à edge marginal → viser moins de trades, mieux ciblés.
4. La valeur d'un labo n'est pas de « trouver un gagnant » mais de **rejeter vite les perdants**.

## Suite
Orientation **V4/V5 : structure & liquidité** (price action réelle). Même rigueur de test.
Voir `docs/ROADMAP_VERSIONS.md` et `README.md`.
