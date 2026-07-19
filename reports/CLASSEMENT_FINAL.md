# CLASSEMENT_FINAL — Piste SLM (Structure + Liquidite + Momentum), risque fixe 1 %

EA_V6C (builds dedies H4 / D1, timeframe compile en dur), sorties simples SL + TP 2R, depot 1000 $.
Net% = (finalBalance-1000)/10. PF/Win/MaxDD/Trades depuis le CSV (lignes CLOSE_FINAL).

## H4 (seul timeframe avec un echantillon exploitable)

| Paire | Periode | Trades | Net% | PF | Win% | MaxDD% |
|-------|---------|------:|-----:|---:|-----:|-------:|
| **EURJPYm** | 12 mois | 20 | **+1.60** | 1.16 | 40.0 | 5.0 |
| **EURJPYm** | 3 ans | 54 | **+7.77** | 1.29 | 42.6 | 5.8 |
| GBPUSDm | 12 mois | 24 | +0.57 | 1.05 | 37.5 | 4.5 |
| GBPUSDm | 3 ans | 56 | -1.94 | 0.93 | 35.7 | 7.7 |
| USDJPYm | 12 mois | 17 | -2.70 | 0.72 | 29.4 | 5.9 |
| USDJPYm | 3 ans | 39 | -2.58 | 0.89 | 35.9 | 10.4 |
| GBPJPYm | 12 mois | 17 | -6.77 | 0.42 | 23.5 | 7.3 |
| GBPJPYm | 3 ans | 44 | -8.47 | 0.72 | 31.8 | 11.7 |
| XAUUSDm | 12 mois | 3 | -12.80 | 0.00 | 0.0 | 12.8 |
| XAUUSDm | 3 ans | 6 | -15.99 | 0.09 | 16.7 | 16.0 |

## D1 (echantillon NON significatif : 1 a 13 trades -> bruit, non concluant)

| Paire | Periode | Trades | Net% | PF | Win% | MaxDD% |
|-------|---------|------:|-----:|---:|-----:|-------:|
| EURJPYm | 12 mois | 4 | +3.04 | 2.25 | 50.0 | 1.3 |
| EURJPYm | 3 ans | 7 | +7.47 | 2.94 | 57.1 | 1.4 |
| GBPUSDm | 3 ans | 13 | +13.62 | 2.32 | 53.8 | 4.5 |
| USDJPYm | 3 ans | 10 | +5.35 | 1.59 | 50.0 | 4.7 |
| GBPUSDm | 12 mois | 5 | -0.14 | 0.97 | 40.0 | 3.4 |
| USDJPYm | 12 mois | 2 | -3.19 | - | - | 3.2 |
| GBPJPYm | 3 ans | 5 | -2.43 | 0.80 | 40.0 | 5.9 |
| GBPJPYm | 12 mois | 1 | -6.07 | - | - | 6.1 |
| XAUUSDm | 3 ans | 4 | -12.70 | 0.36 | 25.0 | 14.9 |
| XAUUSDm | 12 mois | 1 | -13.55 | - | - | 13.6 |

## Lecture
- **D1 : inexploitable** — au mieux 13 trades sur 3 ans, 1-5 trades sur 12 mois. Les positifs D1 sont du
  bruit (echantillon trop petit pour conclure quoi que ce soit).
- **H4 : un seul marche positif sur 12 mois ET 3 ans = EURJPY** (PF 1.16 puis 1.29). Tous les autres
  echouent ; XAU s'effondre (DD 16 %).
- **Critere GARDER (>= 2 marches positifs 12m ET 3 ans, PF > 1.15) : NON rempli** (1 seul marche).

## V7 MULTI-REGIME (H1, risque fixe 1 %) — par regime (aggrege 5 paires)

| Regime | Trades | PF 12m | PF 3 ans | Verdict module |
|--------|------:|-------:|---------:|----------------|
| BREAKOUT | 322 | 0.77 | 0.57 | destructeur |
| LIQUIDITE | 378 | 0.95 | 1.16 | seul biais positif (mince) |
| TREND | 20 | 0.92 | 0.23 | echantillon nul |
| RANGE | 0 | - | - | n'a jamais declenche |

### LIQUIDITE isolee (EA_V7_LIQ) — meilleur cas
| Paire | 12m Net%/PF/DD | 3 ans Net%/PF/DD | Positif 12m ET 3 ans + PF>1.15 ? |
|-------|---------------:|-----------------:|:--------------------------------:|
| USDJPYm | +1.77 / 1.02 / 12.4 | +25.23 / 1.12 / 14.1 | NON (PF < 1.15) |
| EURJPYm | -11.10 / 0.51 / 11.1 | +18.58 / 1.10 / 14.3 | NON (12m negatif) |
| GBPUSDm | -7.77 / 0.84 | -6.88 / 0.80 | NON |
| GBPJPYm | -9.49 / 0.91 | -9.01 / 0.61 | NON |
| XAUUSDm | -13.69 / 0 (4 tr) | -11.06 / 0.61 | NON |

-> **Zero marche** ne remplit le critere GARDER. Phase multi-regime REJETEE. Verdict global : voir FINAL_DECISION.md.
