# REPORT_V1A_SUITE_2026Q2 — Premiers backtests automatisés

Date : 2026-06-16 · EA : `EA_V1A` (EMA200 + structure + ATR, scoring /100, SL 1.5×ATR, TP 1.5R).
Méthode : suite 100 % automatisée (`tools\auto_backtest.ps1`), modélisation « 1 minute OHLC ».
Période : **2026.03.01 → 2026.06.01** (3 mois). Source métriques : journal CSV de l'EA.

## Résultats (dépôt 1000 $ = évaluation stratégie)

| Paire | Trades | Win % | Net | Net % | Profit Factor | Max DD % | Décision |
|-------|-------:|------:|----:|------:|--------------:|---------:|----------|
| USDJPYm | 52 | 32.7 | -36.31 | **-3.63 %** | 0.82 | 9.84 | AMÉLIORER |
| EURUSDm | 67 | 40.3 | -55.57 | **-5.56 %** | 0.78 | 9.78 | AMÉLIORER |
| GBPUSDm | 78 | 34.6 | -85.29 | **-8.53 %** | 0.67 | 9.29 | AMÉLIORER/REJETER |

Dépôt 10 $ (faisabilité) : EURUSDm/GBPUSDm = **0 trade** (marge 1 micro-lot ≈ 11,66 $ > 10 $),
USDJPYm = 1 trade (perte). Confirme la contrainte capital documentée.

## Lecture

- **La chaîne fonctionne** : compilation, backtests headless, journal exploitable, classement — tout
  est automatisé et reproductible. L'EA prend des trades, pose SL/TP, respecte 1 position et le DD max.
- **La stratégie est nette négative** sur ce trimestre, sur les 3 majeures. PF < 1 partout.
- **Cause probable** : win rate 33–40 % avec TP 1.5R → seuil de rentabilité = 40 % (1/(1+1.5)).
  On est **au seuil (EURUSD) ou en-dessous** → l'edge est marginal/négatif sur cette fenêtre.
  Le `MaxDD 10 %` a été atteint (blocages `DRAWDOWN_LIMIT`) → le garde-fou risque a bien stoppé la dérive.
- **Sessions** : entrées surtout New York / Londres / overlap (cohérent tendance), un peu d'Asie.
  Pas de session clairement gagnante sur cet échantillon (à réanalyser sur plus de données).

## Décision (cadre V1) : **AMÉLIORER**

La logique est saine et mesurable mais pas rentable telle quelle sur Q2-2026. Avant de juger,
tester d'autres périodes ; puis améliorer la **sélectivité des entrées**.

## Prochaines améliorations recommandées (V1B)

1. **Filtre de régime / anti-range** : ADX (>20-25) + Choppiness — éviter les entrées en marché plat
   (réutiliser la logique d'`AlphaGo_Signals_v5/v9/v10`). Devrait remonter le win rate.
2. **Filtre tendance multi-TF H4** (`HtfTrend()` d'AlphaGo_v10/v11) : n'entrer que dans le sens H4.
3. **Trailing / break-even ATR** : laisser courir les gains (améliore le R moyen, donc le PF).
4. **Tester sur 12 mois** puis période longue (walk-forward) avant toute décision finale.
5. Optionnel : confirmation par `AlphaGo_v11` via `iCustom` (SigBuf[2]).

## Comment reproduire / étendre
```powershell
# Tout : compile + suite + classement
powershell -ExecutionPolicy Bypass -File tools\auto_backtest.ps1 `
  -Symbols "EURUSDm,GBPUSDm,USDJPYm" -Deposits "1000,10" `
  -FromDate 2026.03.01 -ToDate 2026.06.01 -Reopen
# Autre période (12 mois) :
powershell -ExecutionPolicy Bypass -File tools\run_suite.ps1 `
  -Symbols "EURUSDm,GBPUSDm,USDJPYm" -Deposits "1000" -FromDate 2025.06.01 -ToDate 2026.06.01 -Reopen
powershell -ExecutionPolicy Bypass -File tools\rank_results.ps1
```
Artefacts : `logs\runs\*.csv` (journaux par run), `reports\CLASSEMENT.md`, `reports\classement.csv`.
