# CLASSEMENT_V6B — runs comite de signaux (depot 1000 $, H1)

Net% = (finalBalance-1000)/10. PF/Win/MaxDD depuis le CSV (lignes CLOSE_FINAL). Tri par interet decroissant.

## 12 mois (2025.06 -> 2026.06)

| # | Profil | Paire | Trades | Net% | PF | Win% | MaxDD% | Note |
|---|--------|-------|------:|-----:|---:|-----:|-------:|------|
| 1 | SLM (adaptatif) | USDJPY | 61 | +45.3 | 1.86 | 52.5 | 11.3 | net gonfle par risque |
| 2 | SLM (adaptatif) | GBPUSD | 70 | +23.4 | 1.47 | 52.9 | 12.3 | net gonfle par risque |
| 3 | SLM_FIX (1 %) | USDJPY | 61 | +8.5 | 1.31 | 52.5 | 4.0 | **edge propre** |
| 4 | SL | GBPUSD | 64 | +6.7 | 1.17 | 57.8 | 12.7 | structure+liquidite |
| 5 | SL | USDJPY | 107 | +2.5 | 1.04 | 46.7 | 10.5 | structure+liquidite |
| 6 | SLM_FIX (1 %) | GBPUSD | 70 | +1.5 | 1.05 | 52.9 | 10.5 | PF mince |
| 7 | FULL (8 modules) | USDJPY | 0 | 0.0 | - | - | - | ne trade pas (score<75) |
| 8 | FULL (8 modules) | GBPUSD | 0 | 0.0 | - | - | - | ne trade pas |
| 9 | FULL (8 modules) | XAU | 0 | 0.0 | - | - | - | ne trade pas |

## 3 ans (2023.06 -> 2026.06) — robustesse (SLM_FIX)

| # | Profil | Paire | Trades | Net% | PF | Win% | MaxDD% |
|---|--------|-------|------:|-----:|---:|-----:|-------:|
| 1 | SLM_FIX | GBPUSD | 126 | -4.6 | 0.92 | 48.4 | 11.5 |
| 2 | SLM_FIX | USDJPY | 43* | -10.1 | 0.56 | 37.2 | 10.9 |

\* anomalie historique broker USDJPY (peu de bougies). GBPUSD = lecture fiable -> negatif.

## Synthese
- Meilleur signal d'entree du projet = **Structure + Liquidite + Momentum** (12 mois, PF propre 1.31).
- Mais **negatif sur 3 ans** (PF 0.56-0.92) -> non robuste.
- Le comite **complet** ne trade pas (seuil 75 inatteignable).
- Le +45 % = inflation par risque adaptatif, pas edge.
- **Verdict : AMELIORER** (garder l'acquis momentum, tester sur H4/D1). Detail : `REPORT_V6B_RESULTS.md`.
