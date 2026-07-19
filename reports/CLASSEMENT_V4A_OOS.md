# CLASSEMENT_V4A_OOS — EA_V4A_STRUCTURE, runs out-of-sample

Depot 1000 $, H1. DEV = 2023.06.01->2025.06.01 (2 ans). TEST = 2025.06.01->2026.06.01 (1 an, non vue).
Metriques depuis les journaux CSV (logs\runs\), via tools\rank_results.ps1. Tri par Net% decroissant.

| # | Paire | Phase | Net% | PF | Win% | Trades | MaxDD% | GainMoy$ | PerteMoy$ | Sessions |
|---|-------|-------|-----:|---:|-----:|------:|-------:|---------:|----------:|----------|
| 1 | GBPUSDm | DEV  | +6.47 | 1.09 | 36.1 | 208 | 7.19 | 10.43 | 5.39 | LDN 134 / OVL 75 |
| 2 | USDJPYm | TEST | +3.82 | 1.11 | 41.7 | 72  | 7.07 | 13.00 | 8.38 | LDN 47 / OVL 25 |
| 3 | USDJPYm | DEV  | +2.38 | 1.05 | 34.8 | 138 | 10.45 | 10.56 | 5.37 | LDN 72 / OVL 66 |
| 4 | AUDJPYm | TEST | -0.10 | 0.99 | 36.7 | 60  | 6.34 | 8.50 | 4.95 | LDN 34 / OVL 26 |
| 5 | EURJPYm | TEST | -2.28 | 0.91 | 28.6 | 70  | 7.93 | 11.97 | 5.24 | LDN 41 / OVL 29 |
| 6 | GBPUSDm | TEST | -2.50 | 0.90 | 35.6 | 87  | 8.60 | 7.12 | 4.39 | LDN 52 / OVL 35 |
| 7 | GBPJPYm | TEST | -4.30 | 0.81 | 33.3 | 72  | 6.68 | 7.69 | 4.74 | LDN 45 / OVL 27 |
| 8 | EURJPYm | DEV  | -5.27 | 0.89 | 32.1 | 159 | 7.85 | 8.22 | 4.37 | LDN 94 / OVL 65 |
| 9 | GBPJPYm | DEV  | -5.39 | 0.88 | 34.0 | 103 | 9.80 | 11.32 | 6.62 | LDN 60 / OVL 43 |
| 10| AUDJPYm | DEV  | -5.67 | 0.78 | 28.1 | 64  | 9.48 | 11.14 | 5.59 | LDN 33 / OVL 31 |

## Synthese par paire (DEV -> TEST)

| Paire | DEV | TEST | Tient OOS ? |
|-------|----:|-----:|:-----------:|
| **USDJPYm** | +2.38 | +3.82 | ✅ OUI (seule) |
| GBPUSDm | +6.47 | -2.50 | ❌ non (faux positif) |
| EURJPYm | -5.27 | -2.28 | ❌ non |
| GBPJPYm | -5.39 | -4.30 | ❌ non |
| AUDJPYm | -5.67 | -0.10 | ❌ non |

- **Paires retenues (positif DEV+TEST)** : USDJPYm uniquement.
- **Paires rejetees** : GBPUSDm (s'effondre hors-echantillon), EURJPYm, GBPJPYm, AUDJPYm (negatives partout).
- **Edge generalisable ? NON** : 1 paire sur 5. Critere "non dependant d'une seule paire" non rempli.

Verdict detaille : voir `REPORT_V4A_OOS_VALIDATION.md`.
