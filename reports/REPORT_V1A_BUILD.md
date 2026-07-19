# REPORT_V1A_BUILD.md

Date : 2026-06-16
Statut : **EA_V1A compilé sans erreur (0 erreur, 0 warning)**, `.set` initial prêt. Backtests à lancer.

## 1. Base choisie

`EA_MT5_V1_Tendance_Structure_ATR` (famille existante, version la plus aboutie : **v107_DIAGNOSTIC**).
C'est la seule base de l'inventaire qui couvre déjà presque tout le cadre V1 (tendance, H1, une position,
3 trades/jour, SL/TP obligatoires, risque % equity, journal CSV, compte réel bloqué) avec un code lisible
et sans martingale/grid. V1A = consolidation propre de cette base + ajout des éléments manquants du cadre.

## 2. Fichiers utilisés / produits

- Source de base lue : `backups/originals/Experts/EA_MT5_V1_Tendance_Structure_ATR_v107_DIAGNOSTIC.mq5`
- **Produit** : `src/EA_V1A.mq5` (version 1.10) + `src/EA_V1A.ex5` (compilé)
- **Produit** : `sets/EA_V1A_default.set`
- Déploiement terminal : `...\MQL5\Experts\EA_V1A.mq5/.ex5`, `...\MQL5\Profiles\Tester\EA_V1A.set`
- Indicateurs : aucun externe requis (EMA et ATR natifs via `iMA`/`iATR`).

## 3. Logique de stratégie

À chaque **nouvelle bougie H1 clôturée** (décision sur bougie fermée, pas de répétition intrabar) :
1. Tendance : prix de clôture vs **EMA 200**.
2. Structure : **swings 2/2** → Bullish (HH+HL), Bearish (LH+LL), sinon Neutral.
3. Volatilité : **ATR 14** dans une plage acceptable.
4. **Scoring /100** : EMA 40 + Structure 35 + ATR 25.
   - BUY si `scoreBuy ≥ 70` et `> scoreSell` ; SELL si `scoreSell ≥ 70` et `> scoreBuy`.
5. SL = `1.5 × ATR`, TP = `1.5 × risque` (1.5R). SL et TP toujours posés.
6. Filtres de blocage (journalisés) : compte réel, perte journalière max, drawdown max, 3 trades/jour,
   position déjà ouverte, spread (optionnel), lot < lot minimum.

## 4. Indicateurs utilisés

- EMA 200 natif (`iMA`, MODE_EMA, PRICE_CLOSE).
- ATR 14 natif (`iATR`).
- Structure : calcul interne (swings), pas d'indicateur externe.
- (Les indicateurs custom AlphaGo NE sont PAS utilisés en V1A — réservés à V1B/backlog comme confirmation
  via `iCustom` ; AlphaGo_v11 expose SigBuf[2]/TrailBuf[4]/ExitBuf[5].)

## 5. Paramètres disponibles (inputs)

- Général : `SymbolToTrade`, `Timeframe` (H1), `MagicNumber`, `AllowDemoOnly`, `MaxTradesPerDay`,
  `OnePositionOnly`, `DiagnosticOnly` (false = trade réellement), `MaxSpreadPoints`.
- Stratégie : `EMA_Period`, `ATR_Period`, `ATR_Min_Points`, `ATR_Max_Points`, `Swing_Left/Right_Bars`,
  `EntryScoreMin`, `EMA_Points`, `Structure_Points`, `ATR_Points`.
- **Risque adaptatif** : `RiskMode` (FIXED/ADAPTIVE), `RiskPercentBase` (0,5 % = plancher),
  `RiskPercentMax` (20 %), `RiskStepWinPercent`, `RiskLossFactor`, `DrawdownResetPercent`,
  `BoostRiskToMinLot`, `MaxDailyLossPercent`, `MaxDrawdownPercent`, `SL_ATR_Multiplier`, `RiskReward`.
- Sessions (heures serveur) : `AsiaStartHour`, `LondonStartHour`, `OverlapStartHour`,
  `NewYorkStartHour`, `NewYorkEndHour`.
- Journal : `EnableCSVJournal`, `CSVFileName`, `UseCommonCSVFolder`.

## 6. Gestion du risque

- Risque basé sur l'**equity/balance réelle** (testeur ou démo).
- **Mode adaptatif** : risque = base, augmenté de `RiskStepWinPercent` par gain consécutif, réduit
  (`× RiskLossFactor`) par perte consécutive, **ramené au plancher** au-delà de `DrawdownResetPercent`
  de drawdown. Bornage strict `[RiskPercentBase ; RiskPercentMax]`.
- **Lot calculé** automatiquement à partir du risque en argent / perte par lot (via `OrderCalcProfit`,
  fallback tickValue). Jamais forcé sous le minimum.
- **Boost petit capital** (`BoostRiskToMinLot`) : sur 10 $, si le lot calculé est sous le minimum broker,
  le risque monte (sans dépasser `RiskPercentMax`) jusqu'à atteindre le lot minimum ; sinon pas de trade
  et la raison (`LOT_TOO_SMALL` + `RequiredBalanceForMinLot`) est journalisée.
- Sécurités : compte réel bloqué hors backtest, perte journalière max, drawdown max.

## 7. Limites connues (assumées en V1)

- Pas de trailing stop / break-even (SL/TP fixes) → candidat P1 backlog (trail ATR d'AlphaGo réutilisable).
- Pas de filtre de range/ADX → peut sur-trader en marché plat (à surveiller dans le journal).
- Structure swings 2/2 simple (pas d'order blocks / liquidité).
- `BoostRiskToMinLot` peut pousser le risque assez haut sur 10 $ : **c'est expérimental, backtest/démo
  uniquement**. Pour un test « risque pur » mettre `BoostRiskToMinLot=false` et un capital plus réaliste.
- Sessions calculées en **heure serveur** : ajuster les bornes selon le fuseau du broker (Exness).
- `OnTradeTransaction` journalise la sortie (SL/TP/profit) : fiable en démo/réel ; en backtest la sortie
  apparaît aussi via les lignes `CLOSE` du CSV et le rapport du testeur.

## 8. Compiler (étapes)

Option A — MetaEditor (GUI) : ouvrir `MQL5\Experts\EA_V1A.mq5` → **F7** (Compile). Vérifier « 0 error ».
Option B — ligne de commande (déjà validée) :
```
"C:\Program Files\MetaTrader 5\MetaEditor64.exe" /compile:"...\MQL5\Experts\EA_V1A.mq5" /log:"...\EA_V1A_compile.log"
```
Résultat obtenu : **0 errors, 0 warnings**. Le `.ex5` est dans `MQL5\Experts\` et copié dans `src/`.

> Pour tester sur le terminal **Exness** : copier `src\EA_V1A.mq5` dans le dossier
> `MQL5\Experts` de la data-folder Exness (MT5 → Fichier → Ouvrir le dossier de données), puis F7.

## 9. Lancer les 3 premiers backtests

Dans MT5 : `Ctrl+R` (Strategy Tester).
- Expert : `EA_V1A` | Modélisation : « Real ticks » (ou « 1 min OHLC » pour aller vite).
- Dépôt : **10** | Levier : celui du broker.
- Inputs : onglet « Inputs » → **Load** → `EA_V1A.set` (ou `sets/EA_V1A_default.set`).
- Période : **3 mois** d'abord.

Trois passes (période courte 3 mois) :
1. **EURUSD** H1, dépôt 10 $.
2. **GBPUSD** H1, dépôt 10 $.
3. **USDJPY** H1, dépôt 10 $.

Puis recommencer chaque paire en 12 mois, puis longue durée. Exporter le rapport (.html/.xml) dans
`reports/`, récupérer le CSV (`Common\Files\EA_V1A_Journal.csv`) dans `logs/`.

Pour chaque passe, renseigner un mini-rapport `REPORT_V1A_<PAIRE>_<PERIODE>.md` (voir PLAN_TEST_V1.md §9).

> **Note importante (capital 10 $).** Si une passe affiche 0 trade, ouvrir le CSV : si la raison est
> `LOT_TOO_SMALL` avec `RequiredBalanceForMinLot` élevé, c'est la contrainte lot-minimum. Vérifier que
> `BoostRiskToMinLot=true`, ou tester avec un dépôt plus réaliste pour mesurer la **stratégie** seule.

## 10. Prochaine amélioration recommandée

1. Lancer les 3 backtests et remplir les mini-rapports (boucle test → rapport → décision).
2. Si la base est saine mais sur-trade en range : ajouter un **filtre ADX/Choppiness** (P1).
3. Ajouter un **trailing/break-even ATR** (réutiliser la logique d'AlphaGo_Signals_v9/v10).
4. Tester une **confirmation de signal AlphaGo_v11** via `iCustom` (V1B) une fois la V1A validée.
5. Valider impérativement **hors période d'optimisation** avant tout passage démo.
