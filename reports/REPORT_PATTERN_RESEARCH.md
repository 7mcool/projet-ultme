# REPORT_PATTERN_RESEARCH — Mesure forward de 10 familles techniques (+ contrôle Lune)

Recherche libre demandée sur une longue liste de techniques. Méthode : **mesurer sans trader**. EA
`src/EA_RESEARCH_PATTERNS.mq5` (compile 0 erreur, **ne passe AUCUN ordre**, compte réel bloqué) détecte
chaque famille bougie par bougie et mesure son **résultat forward** sur 50 bougies (entrée = clôture du
signal, SL = 2×ATR, cibles 1R/1.5R/2R, hypothèse prudente SL-avant-TP). 5 instruments × 3 ans (2023→2026),
H1. **~127 000 setups** au total. Sortie : `logs/runs/EA_RESEARCH_PATTERNS_*.csv`.

## Familles testées
Structure (BOS, CHoCH, retest), liquidité (sweep), rejet, **chandeliers (engulfing, pin bar)**,
**Heikin Ashi**, **divergence RSI**, **pullback Fibonacci 0.5–0.618**, et **Lune** (nouvelle/pleine lune,
mois synodique) comme **contrôle de bruit**.
Non testées (non codables objectivement sans arbitraire) : Elliott Wave, Harmoniques, Gann, Renko (barres
non temporelles). Documenté comme limite.

## Résultats (agrégé 5 instruments, 3 ans) — % d'atteinte avant invalidation

| Famille | N | %1R | %2R | %LOSS | E[R @ cible/stop 1R] |
|---------|--:|----:|----:|------:|---------------------:|
| Divergence RSI | 2 969 | 50.2 | 29.1 | 48.4 | +0.018 |
| BOS | 25 471 | 49.8 | 31.1 | 49.0 | +0.009 |
| Pin bar | 15 114 | 49.7 | 30.6 | 49.0 | +0.006 |
| Rejet | 8 578 | 49.4 | 29.9 | 49.0 | +0.005 |
| Retest | 11 912 | 49.1 | 30.8 | 50.0 | -0.009 |
| Sweep | 13 046 | 48.9 | 29.5 | 50.2 | -0.013 |
| CHoCH | 4 054 | 48.4 | 29.8 | 50.4 | -0.020 |
| **LUNE (contrôle)** | 329 | 47.4 | 25.8 | 49.8 | **-0.024** |
| Engulfing | 13 358 | 48.1 | 29.9 | 50.7 | -0.026 |
| Heikin Ashi | 23 586 | 48.1 | 29.4 | 50.7 | -0.026 |
| Fibonacci | 713 | 47.5 | 29.6 | 51.2 | -0.036 |

`E[R@1:1]` = espérance par trade à cible 1R / stop 1R (+1 si 1R atteint avant SL, −1 si LOSS, 0 si neutre).

## Lecture (le contrôle Lune est décisif)
1. **Toutes les familles se regroupent à 49–50 % d'atteinte de 1R et ~30 % de 2R.** C'est exactement la
   signature d'**entrées aléatoires** (1R-avant-1R ≈ 50 % ; 2R-avant-1R ≈ 33 % pour un prix ~random walk).
2. **Le contrôle Lune (−0.024) est en plein milieu du classement**, indistinguable d'Engulfing/Heikin/CHoCH.
   Si un pattern « réel » avait un edge, il se détacherait nettement du timing lunaire (qui n'a aucune
   raison de marcher). Ce n'est pas le cas → **la dispersion entre familles est du bruit, pas de l'edge.**
3. Les positifs minuscules (Divergence +0.018, BOS +0.009) sont : (a) dans le bruit statistique vu l'écart
   du contrôle Lune à zéro ; (b) **avant coûts** — le spread/slippage à 1R (≈2×ATR) efface tout edge
   < ~0.05 ; (c) avec un %2R parfaitement aléatoire (~30 %). Aucun n'est exploitable.

## Conclusion
**Sur ~127 000 setups, aucune des 10 familles techniques ne montre d'edge directionnel forward en H1.**
Elles se comportent toutes comme des entrées aléatoires, à hauteur du contrôle Lune. Cela **explique
mécaniquement** pourquoi tous les EA (V1→V7) ont échoué : le **signal d'entrée lui-même est un pile-ou-face**,
donc une fois les coûts (spread) appliqués, l'espérance devient négative. **Aucune ingénierie d'EA ne corrige
une entrée à 50 %.** Empiler/combiner ces familles ne crée pas d'edge (déjà confirmé par V5A/V6B/V7).

## Implication pour la suite (confirme la clôture)
- La prédiction directionnelle par patterns techniques sur H1, ces instruments, ce broker = **sans edge**.
- Pistes restantes (cf. `docs/NEXT_EDGE_RESEARCH.md`) : **changer de marché** (où la microstructure diffère),
  **changer d'horizon avec plus d'historique** (le H1 noie tout signal sous les coûts ; tester si un edge
  apparaît sur des horizons plus longs avec un échantillon suffisant), ou **déplacer la valeur vers
  l'exécution / le risk** (non prédictif). Toute nouvelle idée se mesure d'abord avec cet outil, sans trader.
- **Aucun trade, aucun réel** dans cette recherche. Garde-fous intacts.
