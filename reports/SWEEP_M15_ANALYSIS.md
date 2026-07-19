# SMC backtest — analyse des journaux EA_OMNI

_Genere par `tools/analyze_smc_bt.py` le 2026-07-06 08:24._

## Controles

- SWEEPM15_AUDUSDm_M15_20210701_20260601.csv : encodage=utf-16, 123710 lignes, 1736 ENTER, 1907 CLOSE, 1736 trades apparies, somme Profit lignes = -4506.86
- SWEEPM15_BTCUSDm_M15_20210701_20260601.csv : encodage=utf-16, 173963 lignes, 2126 ENTER, 2353 CLOSE, 2126 trades apparies, somme Profit lignes = -4244.01
- SWEEPM15_EURUSDm_M15_20210701_20260601.csv : encodage=utf-16, 123803 lignes, 1754 ENTER, 1923 CLOSE, 1754 trades apparies, somme Profit lignes = -4677.73
- SWEEPM15_GBPUSDm_M15_20210701_20260601.csv : encodage=utf-16, 123883 lignes, 1737 ENTER, 1922 CLOSE, 1737 trades apparies, somme Profit lignes = -4592.27
- SWEEPM15_USDJPYm_M15_20210701_20260601.csv : encodage=utf-16, 123947 lignes, 1842 ENTER, 2030 CLOSE, 1842 trades apparies, somme Profit lignes = -4723.76
- SWEEPM15_XAUUSDm_M15_20210701_20260601.csv : encodage=utf-16, 117122 lignes, 1482 ENTER, 1624 CLOSE, 1482 trades apparies, somme Profit lignes = -3741.73
- TOTAL : 10677 ENTER -> 10677 trades apparies (10676 fermes, 1 sans CLOSE)
- Somme Profit (trades fermes) = -26486.36 ; somme Profit (toutes lignes) = -26486.36
- Somme R (base prix, hors couts) = -1276.64 ; R net moyen (couts inclus) = -0.113
- Trades avec signe R incoherent vs profit : 2
- Anomalies detectees : 128 (voir ci-dessous)
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.08.06 17:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.08.09 19:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.08.16 15:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.08.17 18:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.09.16 23:15 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.11.17 23:30 : lot residuel 0.09 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.01.26 23:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.02.04 20:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.04.26 23:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.04.27 22:15 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.06.09 23:30 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.06.10 19:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.08.05 17:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.10.10 22:45 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.10.19 18:45 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2023.03.08 21:15 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2023.03.09 22:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2023.09.05 22:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2023.09.06 14:15 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2023.09.21 22:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2024.01.24 23:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2024.02.27 23:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2024.03.19 23:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2024.10.23 22:15 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2024.11.13 19:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2025.01.09 12:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2025.07.28 23:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2025.10.22 22:30 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2025.11.17 22:05 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] ENTER 2025.07.10 18:00 SELL sans aucun CLOSE (ENTER suivant)
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.07.28 22:00 : lot residuel 0.05 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] INCOHERENCE trade 2021.09.01 21:15 : R=0.28 mais profit=-0.42
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.10.20 20:00 : lot residuel 0.04 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.11.08 18:00 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.01.13 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.08.30 18:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.09.12 14:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.10.17 19:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.01.10 16:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.01.11 22:15 : lot residuel 0.04 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.01.12 20:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.01.23 23:30 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.03.30 23:00 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.04.12 19:45 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.04.13 19:00 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.04.26 17:00 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.10.23 20:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.11.03 19:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.11.20 18:15 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SWEEPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.11.27 23:00 : lot residuel 0.03 apres dernier CLOSE
- ... (78 anomalies supplementaires)

## Stats globales par fichier / symbole

| fichier | symbole | n | winrate% | avgR | sumR | PF | max losing streak | profit (devise) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SWEEPM15_AUDUSDm_M15_20210701_20260601.csv | AUDUSDm | 1736 | 45% | -0.15 | -251.91 | 0.73 | 13 | -4506.86 |
| SWEEPM15_BTCUSDm_M15_20210701_20260601.csv | BTCUSDm | 2126 | 48% | -0.09 | -183.07 | 0.83 | 15 | -4244.01 |
| SWEEPM15_EURUSDm_M15_20210701_20260601.csv | EURUSDm | 1753 | 46% | -0.14 | -240.40 | 0.74 | 16 | -4677.73 |
| SWEEPM15_GBPUSDm_M15_20210701_20260601.csv | GBPUSDm | 1737 | 46% | -0.14 | -237.45 | 0.74 | 13 | -4592.27 |
| SWEEPM15_USDJPYm_M15_20210701_20260601.csv | USDJPYm | 1842 | 45% | -0.16 | -288.43 | 0.71 | 15 | -4723.76 |
| SWEEPM15_XAUUSDm_M15_20210701_20260601.csv | XAUUSDm | 1482 | 51% | -0.05 | -75.38 | 0.90 | 10 | -3741.73 |

_R = somme des fractions fermees ponderees (base prix, hors couts) ; PF en R = somme R gagnants / |somme R perdants|. Le R net couts (base profit devise) est dans `smc_bt_trades.csv` colonne `R_net`._

## Par setup_family

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| SWEEP | 10676 | 47% | -0.12 | -1276.64 | 0.77 |

## Par regime

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| SWEEP | 10676 | 47% | -0.12 | -1276.64 | 0.77 |

## Par session

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| Asia_Sydney_Tokyo | 3116 | 45% | -0.13 | -405.47 | 0.76 |
| Overlap_London_NewYork | 2160 | 50% | -0.04 | -80.85 | 0.92 |
| London | 2159 | 48% | -0.07 | -159.58 | 0.86 |
| NewYork | 1753 | 50% | -0.15 | -267.23 | 0.69 |
| Sydney | 863 | 36% | -0.34 | -290.67 | 0.47 |
| Tokyo | 625 | 44% | -0.12 | -72.84 | 0.79 |

## Par htf_bias

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| UP | 5467 | 46% | -0.14 | -745.75 | 0.75 |
| DOWN | 4303 | 48% | -0.10 | -423.33 | 0.81 |
| FLAT | 906 | 47% | -0.12 | -107.56 | 0.78 |

## Par fvg x fvg_near

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| BEAR/near=N | 3130 | 46% | -0.12 | -389.23 | 0.77 |
| BULL/near=N | 3101 | 48% | -0.09 | -267.55 | 0.83 |
| BEAR/near=Y | 2242 | 44% | -0.17 | -384.98 | 0.69 |
| BULL/near=Y | 2167 | 48% | -0.10 | -221.20 | 0.80 |
| NONE/near=N | 36 | 33% | -0.38 | -13.68 | 0.43 |

## Par fvg_mit

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| 2 | 4086 | 47% | -0.11 | -454.73 | 0.79 |
| 1 | 3544 | 46% | -0.14 | -504.40 | 0.73 |
| 0 | 3046 | 48% | -0.10 | -317.51 | 0.80 |

## Par fvg_size_atr (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| <0.5 | 8083 | 47% | -0.11 | -860.65 | 0.80 |
| 0.5-1 | 1993 | 45% | -0.14 | -284.56 | 0.74 |
| 1-2 | 508 | 43% | -0.21 | -104.65 | 0.64 |
| >=2 | 56 | 41% | -0.23 | -13.10 | 0.59 |
| - | 36 | 33% | -0.38 | -13.68 | 0.43 |

## Par ob_ctx

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| Y | 10645 | 47% | -0.12 | -1260.59 | 0.78 |
| N | 31 | 26% | -0.52 | -16.05 | 0.29 |

## Par ob_age (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| 2-3 | 10639 | 47% | -0.12 | -1260.03 | 0.78 |
| - | 31 | 26% | -0.52 | -16.05 | 0.29 |
| 4-6 | 5 | 60% | +0.09 | +0.44 | 1.22 |

_Omis (n<5) : >6 (n=1)_

## Par ote

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| N | 9014 | 47% | -0.12 | -1088.99 | 0.77 |
| Y | 1662 | 46% | -0.11 | -187.66 | 0.79 |

## Par amd

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| ACCUM | 4604 | 43% | -0.17 | -768.98 | 0.70 |
| DIST | 3913 | 50% | -0.09 | -348.08 | 0.82 |
| NEUTRAL | 1861 | 48% | -0.08 | -140.00 | 0.86 |
| MANIP | 298 | 48% | -0.07 | -19.58 | 0.87 |

## Par whiplash

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| N | 10669 | 47% | -0.12 | -1277.31 | 0.77 |
| Y | 7 | 57% | +0.10 | +0.67 | 1.22 |

## Par liq min(up,dn) (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| <0.5 | 8902 | 47% | -0.12 | -1079.95 | 0.77 |
| 0.5-1 | 1379 | 46% | -0.11 | -150.00 | 0.79 |
| 1-2 | 254 | 43% | -0.19 | -47.87 | 0.67 |
| >=2 | 141 | 52% | +0.01 | +1.17 | 1.02 |
