# SMC backtest — analyse des journaux EA_OMNI

_Genere par `tools/analyze_smc_bt.py` le 2026-07-06 06:10._

## Controles

- SCALPM15_AUDUSDm_M15_20210701_20260601.csv : encodage=utf-16, 125706 lignes, 3320 ENTER, 3519 CLOSE, 3320 trades apparies, somme Profit lignes = -4928.30
- SCALPM15_BTCUSDm_M15_20210701_20260601.csv : encodage=utf-16, 175025 lignes, 3266 ENTER, 3451 CLOSE, 3266 trades apparies, somme Profit lignes = -4731.34
- SCALPM15_EURUSDm_M15_20210701_20260601.csv : encodage=utf-16, 125179 lignes, 2975 ENTER, 3119 CLOSE, 2975 trades apparies, somme Profit lignes = -4921.15
- SCALPM15_GBPUSDm_M15_20210701_20260601.csv : encodage=utf-16, 125286 lignes, 3013 ENTER, 3158 CLOSE, 3013 trades apparies, somme Profit lignes = -4878.04
- SCALPM15_USDJPYm_M15_20210701_20260601.csv : encodage=utf-16, 125974 lignes, 3483 ENTER, 3699 CLOSE, 3483 trades apparies, somme Profit lignes = -4898.50
- SCALPM15_XAUUSDm_M15_20210701_20260601.csv : encodage=utf-16, 118700 lignes, 2906 ENTER, 3015 CLOSE, 2906 trades apparies, somme Profit lignes = -4546.06
- TOTAL : 18963 ENTER -> 18963 trades apparies (18950 fermes, 13 sans CLOSE)
- Somme Profit (trades fermes) = -28903.39 ; somme Profit (toutes lignes) = -28903.39
- Somme R (base prix, hors couts) = -2150.88 ; R net moyen (couts inclus) = -0.104
- Trades avec signe R incoherent vs profit : 14
- Anomalies detectees : 137 (voir ci-dessous)
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] ENTER 2022.11.30 01:30 SELL sans aucun CLOSE (ENTER suivant)
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.08.19 19:15 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.09.06 11:15 : lot residuel 0.20 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] INCOHERENCE trade 2021.09.07 00:15 : R=-0.17 mais profit=87.11
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.09.08 23:45 : lot residuel 0.12 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.09.16 19:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.09.17 17:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.11.04 14:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.11.10 20:45 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.11.11 20:00 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.11.16 23:15 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2021.11.22 18:15 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.06.09 20:45 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_AUDUSDm_M15_20210701_20260601.csv] trade 2022.09.21 23:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_BTCUSDm_M15_20210701_20260601.csv] INCOHERENCE trade 2023.01.20 23:15 : R=0.10 mais profit=-0.07
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] ENTER 2022.08.18 16:45 SELL sans aucun CLOSE (ENTER suivant)
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] ENTER 2023.01.06 20:30 BUY sans aucun CLOSE (ENTER suivant)
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] ENTER 2023.05.23 19:00 SELL sans aucun CLOSE (ENTER suivant)
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] ENTER 2023.06.29 14:45 SELL sans aucun CLOSE (ENTER suivant)
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.08.05 14:45 : lot residuel 0.07 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.08.24 17:00 : lot residuel 0.03 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.08.30 15:00 : lot residuel 0.04 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.09.01 14:45 : lot residuel 0.06 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.09.02 22:30 : lot residuel 0.21 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.10.13 19:00 : lot residuel 0.09 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.10.20 22:15 : lot residuel 0.12 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.10.22 18:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.11.26 18:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.12.10 15:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.12.15 20:30 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.12.20 18:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.12.22 23:30 : lot residuel 0.04 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.12.27 16:15 : lot residuel 0.04 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2021.12.29 17:30 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.01.12 22:50 : lot residuel 0.37 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.02.01 21:30 : lot residuel 0.10 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.02.08 19:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.02.15 16:15 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.03.29 18:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.03.30 14:00 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.05.25 19:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.05.26 21:45 : lot residuel 0.06 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.05.27 18:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] INCOHERENCE trade 2022.08.18 21:01 : R=-0.52 mais profit=15.66
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2022.12.12 23:45 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.01.25 21:00 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.04.11 21:30 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] INCOHERENCE trade 2023.04.12 14:15 : R=0.05 mais profit=-0.07
- ANOMALIE — [SCALPM15_EURUSDm_M15_20210701_20260601.csv] trade 2023.07.12 22:15 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SCALPM15_GBPUSDm_M15_20210701_20260601.csv] ENTER 2022.06.29 16:15 SELL sans aucun CLOSE (ENTER suivant)
- ... (87 anomalies supplementaires)

## Stats globales par fichier / symbole

| fichier | symbole | n | winrate% | avgR | sumR | PF | max losing streak | profit (devise) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SCALPM15_AUDUSDm_M15_20210701_20260601.csv | AUDUSDm | 3319 | 46% | -0.13 | -433.01 | 0.76 | 11 | -4928.30 |
| SCALPM15_BTCUSDm_M15_20210701_20260601.csv | BTCUSDm | 3266 | 48% | -0.09 | -294.04 | 0.83 | 14 | -4731.34 |
| SCALPM15_EURUSDm_M15_20210701_20260601.csv | EURUSDm | 2971 | 46% | -0.14 | -404.82 | 0.75 | 12 | -4921.15 |
| SCALPM15_GBPUSDm_M15_20210701_20260601.csv | GBPUSDm | 3011 | 46% | -0.13 | -398.71 | 0.75 | 14 | -4878.04 |
| SCALPM15_USDJPYm_M15_20210701_20260601.csv | USDJPYm | 3478 | 47% | -0.12 | -404.18 | 0.78 | 11 | -4898.50 |
| SCALPM15_XAUUSDm_M15_20210701_20260601.csv | XAUUSDm | 2905 | 49% | -0.07 | -216.13 | 0.85 | 9 | -4546.06 |

_R = somme des fractions fermees ponderees (base prix, hors couts) ; PF en R = somme R gagnants / |somme R perdants|. Le R net couts (base profit devise) est dans `smc_bt_trades.csv` colonne `R_net`._

## Par setup_family

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| SCALP | 18950 | 47% | -0.11 | -2150.88 | 0.78 |

## Par regime

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| SCALP | 18950 | 47% | -0.11 | -2150.88 | 0.78 |

## Par session

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| Asia_Sydney_Tokyo | 5583 | 46% | -0.11 | -631.82 | 0.79 |
| London | 4686 | 47% | -0.09 | -404.77 | 0.84 |
| Overlap_London_NewYork | 3998 | 50% | -0.06 | -240.71 | 0.88 |
| NewYork | 2781 | 50% | -0.15 | -425.92 | 0.69 |
| Sydney | 974 | 36% | -0.31 | -304.04 | 0.50 |
| Tokyo | 928 | 42% | -0.15 | -143.61 | 0.73 |

## Par htf_bias

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| UP | 8809 | 47% | -0.12 | -1053.12 | 0.77 |
| DOWN | 8385 | 47% | -0.11 | -918.44 | 0.79 |
| FLAT | 1756 | 48% | -0.10 | -179.32 | 0.80 |

## Par fvg x fvg_near

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| BULL/near=N | 8028 | 47% | -0.11 | -854.16 | 0.80 |
| BEAR/near=N | 7418 | 47% | -0.11 | -806.54 | 0.79 |
| BEAR/near=Y | 1782 | 45% | -0.16 | -286.07 | 0.70 |
| BULL/near=Y | 1680 | 47% | -0.12 | -208.18 | 0.76 |
| NONE/near=N | 42 | 57% | +0.10 | +4.07 | 1.23 |

## Par fvg_mit

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| 0 | 8004 | 47% | -0.11 | -868.34 | 0.79 |
| 2 | 5545 | 47% | -0.10 | -565.90 | 0.80 |
| 1 | 5401 | 46% | -0.13 | -716.64 | 0.75 |

## Par fvg_size_atr (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| <0.5 | 13627 | 47% | -0.11 | -1474.30 | 0.79 |
| 0.5-1 | 3927 | 46% | -0.12 | -487.89 | 0.77 |
| 1-2 | 1190 | 45% | -0.16 | -185.08 | 0.72 |
| >=2 | 164 | 51% | -0.05 | -7.68 | 0.90 |
| - | 42 | 57% | +0.10 | +4.07 | 1.23 |

## Par ob_ctx

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| Y | 18865 | 47% | -0.11 | -2143.50 | 0.78 |
| N | 85 | 47% | -0.09 | -7.38 | 0.83 |

## Par ob_age (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| 2-3 | 18842 | 47% | -0.11 | -2145.54 | 0.78 |
| - | 85 | 47% | -0.09 | -7.38 | 0.83 |
| 4-6 | 23 | 61% | +0.09 | +2.04 | 1.23 |

## Par ote

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| N | 17516 | 47% | -0.11 | -2011.86 | 0.78 |
| Y | 1434 | 48% | -0.10 | -139.03 | 0.81 |

## Par amd

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| ACCUM | 7485 | 44% | -0.14 | -1079.47 | 0.74 |
| DIST | 6779 | 50% | -0.10 | -666.64 | 0.80 |
| NEUTRAL | 3071 | 47% | -0.09 | -265.69 | 0.84 |
| MANIP | 1615 | 47% | -0.09 | -139.08 | 0.84 |

## Par whiplash

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| N | 18863 | 47% | -0.11 | -2161.46 | 0.78 |
| Y | 87 | 59% | +0.12 | +10.58 | 1.30 |

## Par liq min(up,dn) (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| <0.5 | 8341 | 47% | -0.11 | -931.54 | 0.79 |
| >=2 | 5567 | 47% | -0.09 | -511.52 | 0.82 |
| 0.5-1 | 2919 | 46% | -0.14 | -402.57 | 0.74 |
| 1-2 | 2123 | 46% | -0.14 | -305.25 | 0.73 |
