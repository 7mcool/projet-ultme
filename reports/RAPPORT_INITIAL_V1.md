# RAPPORT_INITIAL_V1.md

Date : 2026-06-16
Périmètre : préparation, inventaire, sélection des bases candidates (avant codage actif).

## 1. Résumé court

Le projet n'était pas vierge : le dossier MQL5 d'origine contient un **vrai travail antérieur** —
une famille d'EA tendance (`EA_MT5_V1_Tendance_Structure_ATR`, itérée jusqu'en v107) et une lignée
d'indicateurs custom **AlphaGo** (reproduction/amélioration de GainzAlgo). Tous les fichiers
personnalisés ont été sauvegardés dans `backups/originals/`, inventoriés et classés.

Conclusion principale : **une base V1 conforme au cadre existe déjà** — la famille
`EA_MT5_V1_Tendance_Structure_ATR`. Elle implémente quasi tout le cahier des charges V1 (tendance,
H1, une position, 3 trades/jour, SL/TP, risque % equity, journal CSV, compte réel bloqué). La V1A est
donc une **consolidation propre** de cette base, à laquelle on ajoute ce qui manque : **journalisation
de la session** et **risque adaptatif** (exigés par le cadre, absents de v107).

## 2. Liste des fichiers analysés

EA personnalisés (12) : famille V1_Tendance (v1.00, v105, v106_DEPOT_TESTEUR, v107_DIAGNOSTIC),
AlphaGo_v11_EA, AlphaGo_v2_EA, AlphaGo_v7_EA, AlphaGo_v7_EA_v2, Diversified_Trend_EA,
EMAcross_3Markets_FINAL-1, Livermore_Forex_EA, jorel (vide).
Indicateurs custom (≈15) : AlphaGo_Gainz, _DTP, _MR, _v2_Indicator, Signals v1–v9, v10, v11, v11_Panel.
Détail complet : `docs/INVENTAIRE_V1.md`.

## 3. Top 3–5 des bases candidates

1. **`EA_MT5_V1_Tendance_Structure_ATR` (famille, base v107) — RETENUE pour V1A.**
   EMA200 + structure + ATR, scoring /100, SL/TP, risque % equity, 3 trades/jour, 1 position, journal CSV.
2. **AlphaGo_v11 (indicateur)** — meilleure brique de confirmation tendance (filtres EMA/ADX/Chop/RSI-dip,
   buffers propres SigBuf[2]/TrailBuf[4]/ExitBuf[5], pas de repaint). Candidat pour V1B via `iCustom`.
3. **AlphaGo_Signals_v1 (indicateur)** — signal + niveaux TP/SL prêts, filtre EMA50, simple.
4. **AlphaGo_DTP (indicateur)** — tendance Ichimoku multi-TF avec sortie auto (Kijun), robuste.
5. **AlphaGo_v2_EA (EA)** — architecture 3 couches (signal/contexte/risque) propre, réservoir d'idées V2.

## 4. Pourquoi ces bases

- La famille V1_Tendance est la **seule** qui coche déjà presque toutes les cases du cadre V1, et la
  **seule avec un journal CSV exploitable** (critère explicite). Code lisible, pas de martingale/grid.
- Les indicateurs AlphaGo (v11 en tête) sont matures, sans repaint, avec filtres de tendance/régime
  intégrés et des buffers pensés pour `iCustom` — parfaits comme **confirmation** une fois la V1A validée.
- Les autres EA sont hors cadre V1 : M15/M1 scalping, D1/W1, pyramidage, multi-position.

## 5. Risques techniques repérés

- **Capital 10 $ vs lot minimum (bloquant).** À 0,5 % de risque sur 10 $ (0,05 $), le lot calculé tombe
  sous le minimum broker → l'EA ne trade pas. C'est documenté dans v107 (`RequiredBalanceForMinLot`).
  → V1A intègre un **risque adaptatif** (0,5 %→20 %) qui peut monter pour atteindre le lot minimum, et
  journalise la raison quand c'est impossible.
- **v107 est en `DiagnosticOnly=true`** (n'envoie aucun ordre). Utile pour auditer, mais il faut une
  version qui trade réellement en backtest. → V1A trade par défaut (réel toujours bloqué).
- **Pas de session journalisée** dans v107 alors que le cadre l'exige. → ajouté dans V1A.
- **`jorel.mq5` vide** → à ignorer/supprimer.
- **Structure swings 2/2** simple : peut être bruitée sur petites UT ; correct sur H1 (à valider).
- Pas de filtre de range en V1 (volontaire, simplicité) : surveiller les marchés plats → backlog.

## 6. Paires à tester en premier

EURUSD, GBPUSD, USDJPY (H1, dépôt 10 $), puis USDCHF, AUDUSD, USDCAD, NZDUSD.

## 7. Plan de test court

Par paire (EURUSD → GBPUSD → USDJPY) : passe 3 mois, puis 12 mois, puis longue (jusqu'à 10 ans selon
données). Comparer profit net, profit factor, drawdown, nombre de trades, stabilité, compatibilité petit
capital. Valider impérativement **hors période d'optimisation**. Détail : `docs/PLAN_TEST_V1.md`.

## 8. Prochaine action recommandée

Construire **`src/EA_V1A.mq5`** à partir de la base v107 + session + risque adaptatif + trading actif,
préparer `sets/EA_V1A_default.set`, compiler dans le terminal, puis lancer les 3 premiers backtests.
→ Voir `reports/REPORT_V1A_BUILD.md`.
