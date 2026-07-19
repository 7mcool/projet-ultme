# REPORT_COMPARE_V1A_V1B — Comparatif et décision

Date : 2026-06-16 · Dépôt 1000 $ · H1 · modélisation 1-min OHLC · métriques depuis journaux CSV.
Périmètre : 7 majeures + XAUUSDm. Périodes fiables : 12 mois (2025-06→2026-06) et 3 ans (données Exness
trial limitées ; les fenêtres « 10 ans » n'ont que 19–29 trades → ignorées).

## Tête-à-tête 12 mois (2025-06 → 2026-06)

| Paire | V1A Net% | V1A PF | V1A Win% | V1B Net% | V1B PF | V1B Win% | V1B vs V1A |
|-------|--------:|------:|--------:|--------:|------:|--------:|-----------|
| EURUSDm | -4.31 | 0.86 | 36.4 | -8.51 | 0.64 | 26.9 | pire |
| GBPUSDm | -8.94 | 0.69 | 36.0 | -9.15 | 0.59 | 24.3 | pire |
| USDJPYm | -8.02 | 0.71 | 36.4 | -8.97 | 0.60 | 26.9 | pire |
| USDCHFm | **+0.47** | 1.01 | 32.9 | -7.86 | 0.57 | 23.0 | pire |
| AUDUSDm | -8.68 | 0.78 | 34.7 | -8.67 | 0.70 | 23.9 | égal |
| USDCADm | -8.49 | 0.79 | 40.2 | -5.77 | 0.87 | 32.1 | un peu mieux |
| NZDUSDm | -5.61 | 0.75 | 31.4 | -7.85 | 0.72 | 24.3 | pire |
| XAUUSDm | -4.43 | 0.91 | 38.0 | **-2.62** | 0.94 | 28.4 | mieux (mais négatif) |

## Constats

1. **Aucune base rentable.** Sur ~30 runs (8 paires × périodes), une seule est positive (USDCHF 12m,
   +0,47 %, PF 1,01) — statistiquement du bruit. Tout le reste : PF 0,42–0,94.
2. **V1B est une régression.** Le **trailing ATR (2×) + break-even (1×)** convertit des gagnants en
   petites pertes → win rate 24–28 % (contre 33–40 % pour V1A). Les filtres ADX/H4 réduisent le nombre
   de trades mais ne relèvent pas la qualité. V1B n'aide marginalement que sur l'or et USDCAD.
3. **Problème structurel.** À 33–40 % de réussite, le seuil de rentabilité d'un TP 1,5R est ~40 %.
   La logique EMA200+structure+ATR n'a pas d'edge directionnel suffisant sur Forex H1 dans ces données.
4. **Garde-fous OK.** Chaque run touche la limite de drawdown 10 % (`DRAWDOWN_LIMIT`) → le risque est
   bien borné ; c'est l'**edge d'entrée** qui manque, pas la gestion du risque.

## Décision (cadre V1)

- **EA_V1A : REJETER comme base rentable** (négatif et stable-négatif sur 12 m et 3 ans, toutes paires).
- **EA_V1B : REJETER** (aggrave V1A ; le trailing tel quel nuit).
- À conserver : l'**infrastructure** (EA propre, journal, risque adaptatif, garde-fous, chaîne auto) —
  elle est saine et réutilisable pour la suite.

## Suite (Étape 4 du plan : « les deux, dans l'ordre »)

1. **Optimisation ciblée à fort a priori (pas de grille aveugle)** : tester un **RiskReward plus élevé**
   (2,0–3,5R) — un système de tendance à ~35 % de réussite a besoin de gros R. Test peu coûteux : si ça
   flippe positif, on tient une direction ; sinon l'edge d'entrée est bien le problème.
2. **Si insuffisant → V1C = confirmation `AlphaGo_v11` via `iCustom`** (SigBuf[2]) : exploiter VOS
   indicateurs custom matures comme filtre d'entrée. C'est le levier le plus prometteur sur le fond.

## Test complémentaire — RiskReward élevé (optimisation à fort a priori)

EA_V1A_RR3 (TP = 3R au lieu de 1.5R), 12 mois, dépôt 1000 :
- GBPUSDm : -8.94 % → **-0.10 %** (win 22.4 %) — quasi breakeven.
- USDCHFm : +0.47 % → -2.16 % · EURUSDm : -4.31 % → -7.30 % · XAUUSDm : -4.43 % → -7.04 %.

Lecture : un gros R rapproche les pires du **point mort** mais **ne crée pas d'edge positif** (best ≈ 0).
→ **V1 plafonne au breakeven** : le problème est l'**edge d'entrée**, pas le R:R ni la gestion.
**Décision finale V1 : clos. Pivot vers V2 (fusion multi-indicateurs + scoring).** L'infrastructure
(risque adaptatif, journal, garde-fous, chaîne auto) est conservée et réutilisée par V2.

## Données / artefacts
`logs/runs/*.csv` (runs étiquetés `EA_V1A_*` / `EA_V1B_*` + anciens 3-majeures non étiquetés),
`reports/CLASSEMENT.md`, `reports/classement.csv`.
