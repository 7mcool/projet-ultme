# SMC backtest — analyse des journaux EA_OMNI

_Genere par `tools/analyze_smc_bt.py` le 2026-07-06 05:28._

## Controles

- SMC_AUDUSDm_H1_20210701_20260601.csv : encodage=utf-16, 8596 lignes, 553 ENTER, 568 CLOSE, 553 trades apparies, somme Profit lignes = -106.49
- SMC_BTCUSDm_H1_20210701_20260601.csv : encodage=utf-16, 11002 lignes, 259 ENTER, 262 CLOSE, 259 trades apparies, somme Profit lignes = +149.31
- SMC_EURUSDm_H1_20210701_20260601.csv : encodage=utf-16, 8412 lignes, 432 ENTER, 445 CLOSE, 432 trades apparies, somme Profit lignes = -268.16
- SMC_GBPUSDm_H1_20210701_20260601.csv : encodage=utf-16, 6112 lignes, 238 ENTER, 247 CLOSE, 238 trades apparies, somme Profit lignes = +92.05
- SMC_NZDUSDm_H1_20210701_20260601.csv : encodage=utf-16, 8552 lignes, 525 ENTER, 538 CLOSE, 525 trades apparies, somme Profit lignes = -305.59
- SMC_USDCADm_H1_20210701_20260601.csv : encodage=utf-16, 8742 lignes, 638 ENTER, 669 CLOSE, 638 trades apparies, somme Profit lignes = +28.04
- SMC_USDCHFm_H1_20210701_20260601.csv : encodage=utf-16, 8247 lignes, 322 ENTER, 324 CLOSE, 322 trades apparies, somme Profit lignes = -332.75
- SMC_USDJPYm_H1_20210701_20260601.csv : encodage=utf-16, 8705 lignes, 612 ENTER, 642 CLOSE, 612 trades apparies, somme Profit lignes = +201.74
- SMC_XAGUSDm_H1_20210701_20260601.csv : encodage=utf-16, 3112 lignes, 228 ENTER, 238 CLOSE, 228 trades apparies, somme Profit lignes = -371.22
- SMC_XAUUSDm_H1_20210701_20260601.csv : encodage=utf-16, 8457 lignes, 484 ENTER, 499 CLOSE, 484 trades apparies, somme Profit lignes = -1093.53
- TOTAL : 4291 ENTER -> 4291 trades apparies (4283 fermes, 8 sans CLOSE)
- Somme Profit (trades fermes) = -2006.60 ; somme Profit (toutes lignes) = -2006.60
- Somme R (base prix, hors couts) = -90.94 ; R net moyen (couts inclus) = -0.027
- Trades avec signe R incoherent vs profit : 2
- Anomalies detectees : 387 (voir ci-dessous)
- ANOMALIE — [SMC_AUDUSDm_H1_20210701_20260601.csv] ENTER 2026.01.23 16:00 BUY sans aucun CLOSE (ENTER suivant)
- ANOMALIE — [SMC_AUDUSDm_H1_20210701_20260601.csv] ENTER 2026.05.29 16:00 BUY sans aucun CLOSE (fin de fichier)
- ANOMALIE — [SMC_AUDUSDm_H1_20210701_20260601.csv] INCOHERENCE trade 2026.01.25 22:05 : R=-0.36 mais profit=27.73
- ANOMALIE — [SMC_NZDUSDm_H1_20210701_20260601.csv] ENTER 2026.05.29 12:00 BUY sans aucun CLOSE (fin de fichier)
- ANOMALIE — [SMC_NZDUSDm_H1_20210701_20260601.csv] trade 2024.05.16 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.08.16 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.08.17 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.08.19 04:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.08.19 12:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.08.19 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.08.20 04:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.08.23 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.08.25 20:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.09.03 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.09.08 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.10.08 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.10.14 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.10.15 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.10.21 04:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.11.04 00:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.11.18 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.11.26 12:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.12.15 12:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.12.16 12:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.12.23 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.12.27 16:00 : lot residuel 0.02 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.12.31 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2021.12.31 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.01.12 04:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.01.13 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.03.24 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.04.06 20:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.04.07 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.04.12 20:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.05.30 12:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.05.31 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.06.02 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.06.07 20:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.06.14 12:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.07.08 04:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.08.05 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.08.15 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.08.15 12:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.08.25 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.09.01 04:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.09.13 16:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.09.14 12:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.09.16 08:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.09.20 20:00 : lot residuel 0.01 apres dernier CLOSE
- ANOMALIE — [SMC_USDCADm_H1_20210701_20260601.csv] trade 2022.09.21 20:00 : lot residuel 0.01 apres dernier CLOSE
- ... (337 anomalies supplementaires)

## Stats globales par fichier / symbole

| fichier | symbole | n | winrate% | avgR | sumR | PF | max losing streak | profit (devise) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SMC_AUDUSDm_H1_20210701_20260601.csv | AUDUSDm | 551 | 49% | -0.03 | -16.35 | 0.94 | 10 | -106.49 |
| SMC_BTCUSDm_H1_20210701_20260601.csv | BTCUSDm | 259 | 53% | +0.05 | +12.84 | 1.11 | 5 | +149.31 |
| SMC_EURUSDm_H1_20210701_20260601.csv | EURUSDm | 432 | 49% | -0.04 | -16.59 | 0.92 | 9 | -268.16 |
| SMC_GBPUSDm_H1_20210701_20260601.csv | GBPUSDm | 238 | 51% | -0.02 | -4.01 | 0.97 | 12 | +92.05 |
| SMC_NZDUSDm_H1_20210701_20260601.csv | NZDUSDm | 524 | 48% | -0.06 | -33.51 | 0.88 | 11 | -305.59 |
| SMC_USDCADm_H1_20210701_20260601.csv | USDCADm | 638 | 53% | +0.01 | +4.72 | 1.02 | 7 | +28.04 |
| SMC_USDCHFm_H1_20210701_20260601.csv | USDCHFm | 320 | 45% | -0.11 | -35.72 | 0.79 | 8 | -332.75 |
| SMC_USDJPYm_H1_20210701_20260601.csv | USDJPYm | 611 | 53% | +0.03 | +17.60 | 1.06 | 8 | +201.74 |
| SMC_XAGUSDm_H1_20210701_20260601.csv | XAGUSDm | 227 | 48% | -0.05 | -10.43 | 0.91 | 8 | -371.22 |
| SMC_XAUUSDm_H1_20210701_20260601.csv | XAUUSDm | 483 | 50% | -0.02 | -9.49 | 0.96 | 10 | -1093.53 |

_R = somme des fractions fermees ponderees (base prix, hors couts) ; PF en R = somme R gagnants / |somme R perdants|. Le R net couts (base profit devise) est dans `smc_bt_trades.csv` colonne `R_net`._

## Par setup_family

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| TREND | 1971 | 51% | -0.01 | -20.12 | 0.98 |
| SCALP | 1615 | 48% | -0.06 | -92.63 | 0.88 |
| CHOCH | 553 | 54% | +0.05 | +27.17 | 1.11 |
| MEANREV | 144 | 47% | -0.04 | -5.36 | 0.92 |

## Par regime

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| TENDANCE | 3587 | 51% | -0.01 | -50.90 | 0.97 |
| MEAN-REVERSION | 662 | 47% | -0.06 | -41.62 | 0.88 |
| VOLATILITE | 34 | 56% | +0.05 | +1.58 | 1.11 |

## Par session

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| NewYork | 1926 | 50% | -0.03 | -63.57 | 0.93 |
| Asia_Sydney_Tokyo | 1045 | 50% | -0.02 | -17.57 | 0.97 |
| Overlap_London_NewYork | 672 | 54% | +0.04 | +26.45 | 1.09 |
| London | 599 | 48% | -0.05 | -32.52 | 0.89 |
| Sydney | 41 | 46% | -0.09 | -3.72 | 0.81 |

## Par htf_bias

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| UP | 2096 | 51% | -0.00 | -7.71 | 0.99 |
| DOWN | 1735 | 49% | -0.05 | -88.69 | 0.90 |
| FLAT | 452 | 52% | +0.01 | +5.46 | 1.03 |

## Par fvg x fvg_near

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| BULL/near=N | 2073 | 51% | -0.00 | -4.34 | 1.00 |
| BEAR/near=N | 1800 | 50% | -0.03 | -58.79 | 0.93 |
| BULL/near=Y | 233 | 43% | -0.13 | -29.33 | 0.76 |
| BEAR/near=Y | 171 | 50% | +0.00 | +0.02 | 1.00 |
| NONE/near=N | 6 | 67% | +0.25 | +1.50 | 1.90 |

## Par fvg_mit

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| 0 | 2045 | 51% | -0.01 | -12.52 | 0.99 |
| 1 | 1175 | 46% | -0.09 | -103.23 | 0.83 |
| 2 | 1063 | 52% | +0.02 | +24.81 | 1.05 |

## Par fvg_size_atr (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| <0.5 | 2962 | 51% | -0.01 | -40.54 | 0.97 |
| 0.5-1 | 935 | 49% | -0.04 | -32.96 | 0.93 |
| 1-2 | 330 | 49% | -0.04 | -12.26 | 0.92 |
| >=2 | 50 | 44% | -0.13 | -6.68 | 0.74 |
| - | 6 | 67% | +0.25 | +1.50 | 1.90 |

## Par ob_ctx

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| Y | 4259 | 50% | -0.02 | -89.14 | 0.96 |
| N | 24 | 46% | -0.07 | -1.80 | 0.86 |

## Par ob_age (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| 2-3 | 4255 | 50% | -0.02 | -90.35 | 0.96 |
| - | 24 | 46% | -0.07 | -1.80 | 0.86 |

_Omis (n<5) : 4-6 (n=4)_

## Par ote

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| N | 4046 | 50% | -0.02 | -73.56 | 0.96 |
| Y | 237 | 46% | -0.07 | -17.38 | 0.86 |

## Par amd

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| DIST | 2598 | 51% | -0.01 | -37.13 | 0.97 |
| ACCUM | 1086 | 50% | -0.02 | -21.29 | 0.96 |
| NEUTRAL | 599 | 48% | -0.05 | -32.52 | 0.89 |

## Par whiplash

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| N | 4089 | 50% | -0.02 | -96.09 | 0.95 |
| Y | 194 | 52% | +0.03 | +5.15 | 1.06 |

## Par liq min(up,dn) (buckets)

| groupe | n | winrate% | avgR | sumR | PF |
|---|---:|---:|---:|---:|---:|
| <0.5 | 1872 | 50% | -0.01 | -19.05 | 0.98 |
| >=2 | 1418 | 50% | -0.02 | -22.13 | 0.97 |
| 0.5-1 | 571 | 49% | -0.04 | -24.85 | 0.91 |
| 1-2 | 422 | 49% | -0.06 | -24.91 | 0.88 |
