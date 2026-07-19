# REPORT_HORIZON_RESEARCH — Effet de l'horizon + première piste : CHoCH H4

Suite de `REPORT_PATTERN_RESEARCH.md` (H1 = tout aléatoire). On a re-mesuré les mêmes 10 familles + contrôle
Lune sur **H4 et D1** (EA `EA_RESEARCH_PATTERNS_H4/_D1`, ne tradent pas), 5 instruments × 3 ans. Puis
validation **out-of-sample** du meilleur candidat. Mesure = résultat forward à cible/stop 1R (E[R@1:1]).

## 1. Effet de l'horizon (agrégé 5 instruments, 3 ans)

| Horizon | Constat |
|---------|---------|
| **H1** | Toutes familles à 49-50 % (E ≈ 0). Lune (contrôle) en plein peloton → **bruit pur, aucun edge.** |
| **H4** | Familles légèrement positives ; **CHoCH +0.090 (N=957)** se détache ; Lune tombe en bas (mais N=165). |
| **D1** | Positifs épars mais **échantillons trop petits** (FIBO +0.21 sur N=33 = bruit) ; non concluant seul. |

Lecture : plus l'horizon monte, moins les coûts/le bruit dominent. Le signal qui émerge proprement est
**CHoCH (Change of Character = retournement) en H4** — négatif en H1 (-0.020), positif en H4 (+0.090).
L'**horizon** était bien une variable décisive.

## 2. CHoCH H4 — test de généralisation par paire (3 ans, in-sample)
| Paire | N | %1R | E[R@1:1] |
|-------|--:|----:|---------:|
| USDJPYm | 189 | 55.0 | +0.116 |
| EURUSDm | 186 | 54.8 | +0.113 |
| EURJPYm | 201 | 54.7 | +0.104 |
| XAUUSDm | 181 | 52.5 | +0.077 |
| GBPUSDm | 200 | 51.5 | +0.040 |

**Positif sur 5/5 instruments.** À comparer à **BOS H4** qui ÉCHOUE ce test (mixte : EURUSD/GBPUSD négatifs,
porté seulement par XAU/USDJPY) → le test par paire **discrimine** : CHoCH n'est pas une paire chanceuse.

## 3. CHoCH H4 — validation OUT-OF-SAMPLE (DEV 2023-2025 vs TEST 2025-2026 non vue)
| Fenêtre | N | %1R | E[R@1:1] | Paires positives |
|---------|--:|----:|---------:|:----------------:|
| DEV 2023-2025 | 628 | 53.7 | **+0.094** | **5/5** |
| TEST 2025-2026 (non vue) | 326 | 53.1 | **+0.080** | 3/5 (EURUSD/USDJPY/EURJPY ; XAU plat ; GBPUSD -0.04) |

**L'edge tient hors-échantillon** : espérance quasi stable (+0.094 → +0.080), win rate stable (53.7 → 53.1 %).
EURUSD/USDJPY/EURJPY positifs dans **les deux** fenêtres. C'est la **première fois du projet** qu'un signal
passe à la fois la généralisation multi-marchés ET l'out-of-sample.

## 4. Honnêteté (ce que ça n'est PAS encore)
- Échantillons TEST petits par paire (~60-76) ; l'agrégat (N=326, 53.1 %) est ~1.1 σ au-dessus de 50 %
  isolément — c'est la **consistance** (DEV 5/5 + OOS stable + 3/5) qui fait la force, pas un seul chiffre.
- Mesure **avant coûts**. Sur H4, 1R ≈ 2×ATR (≈50-80 pips majeures) ≫ spread (~0.8 pip) → un +0.08R brut
  devrait survivre net, mais **ça doit être confirmé par un backtest réellement chiffré** (spread inclus).
- 1 pattern sur 11 testés (comparaisons multiples) — mais il a passé des filtres (par-paire + OOS) que
  d'autres (BOS, Lune) ont échoués, ce qui réduit fortement le risque de hasard.

## 5. Statut de la piste
**CHoCH H4 = première hypothèse candidate sérieuse du projet.** Elle franchit la barre fixée par
`NEXT_EDGE_RESEARCH.md` pour passer de la *mesure* au *codage d'un trader* : signal mesuré, généralisé
(5/5), et validé OOS. 

## 6. Prochaine étape (justifiée)
Construire un **trader CHoCH-H4** (risque FIXE 1 %, SL 2×ATR, TP testés 1R puis 1.5R/2R, sorties simples),
et le backtester **avec coûts réels** sur les 5 instruments × {12 mois, 3 ans} + OOS DEV/TEST. Critère de
maintien inchangé : **PF > 1.15 sur ≥ 2 marchés, positif 12m ET 3 ans, DD < 15 %, échantillon suffisant.**
Si l'edge mesuré (+0.08R) survit aux coûts en P&L réel → premier candidat **démo d'observation**. Sinon →
l'edge brut existe mais est mangé par les coûts → retour mesure (horizon plus haut / autre marché).
**Toujours : backtest/démo uniquement, aucun réel.**
