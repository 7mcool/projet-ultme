# Carte du Code — PROJET_ULTME

> Prise en main exhaustive du système de trading MT5. Généré le 2026-06-26.
> Charte : `CLAUDE.md` (politique 2 zones — démo/backtest = liberté totale ; réel = décision consciente user, `AllowDemoOnly`).

---

## 1. Vue d'ensemble

**PROJET_ULTME** est un système de recherche + déploiement de stratégies de trading Forex/Or sur MetaTrader 5 (retail, broker Exness). L'objectif mesuré et clos : trouver un edge réel, le valider en démo costée + OOS, puis (sur décision user) le passer en réel sous garde-fous choisis. Verdict actuel : V1→V7 rejetées ; seuls **CHoCH H4** (EURUSD+OB, USDJPY) et **AlphaGo+sweep sur XAU** survivent. **Portefeuille B verrouillé** : PF 1.16, DD 18.3 %, +39.9 %/5 ans (1 seul régime macro, zéro crise).

### EA live de production
**`src/EA_OMNI.mq5`** — Expert Advisor multi-régimes (routeur 5 stratégies : CHoCH/Trend/MeanRev/Scalp/AUTO) × multi-marché (7 majeures + XAU) × pile IA (sizing via fichiers-ponts). Déployé sur le conteneur VPS démo `metatrader-5-umed-mt5-1` (compte Trial). Les EAs « dédiés » (un edge par EA) servent de juge de paix isolé.

### Flux de données end-to-end

```
                         ┌─────────────── VPS Ubuntu (Docker) ───────────────┐
                         │                                                    │
 APIs externes           │  Daemons (cron)            MT5 COMMON/Files        │
 ─────────────           │  ───────────────           ───────────────        │
 DeepSeek API ───────────┼─► ai_regime.sh ──────────► AI_RISK.txt ──────┐     │
 FairEconomy cal. ───────┼─► ai_news_window.sh ─────► AI_NEWS.txt ───┐  │     │
 FRED / Dukascopy/yf ────┼─► macro_live.py(.sh) ────► AI_MACRO.txt ─┐ │  │     │
 Trading Central(Exness)─┼─► tc_signals.py(.sh) ────► AI_TC_<SYM>.txt│ │  │    │
 Postgres state ─────────┼─► ai_pairs.sh ───────────► AI_RISK_<PAIR>.txt│ │   │
                         │                                            │ │ │ │  │
                         │                            ┌───────────────▼─▼─▼─▼┐ │
                         │   EA_OMNI.mq5 (démo) ◄──────┤ lit comme multiplic. │ │
                         │        │                    │ de sizing (CalcLot)  │ │
                         │        │ écrit              └──────────────────────┘ │
                         │        ▼                                             │
                         │   EA_*_Journal.csv (UTF-16LE) ──┐                    │
                         │   GlobalVariables (RISKLEDGER/   │                   │
                         │     EQPEAK/HALT.DAY/PTP/TRL)     │                   │
                         └──────────────────────────────────┼───────────────────┘
                                                            │
       monitor.sh / monitor_multi.sh (cron /5min) ◄────────┘
            │  iconv UTF-16→UTF-8, awk -F';', row_hash
            ├─► Postgres trading-pg (forward_trades, account_meta, v_forward_kpi)
            ├─► Telegram (alerte par trade : entrée/clôture/block)
            └─► digest.sh / digest_html*.sh (cron quotidien) ─► email SMTP
```

L'EA **ne fait jamais d'appel réseau en démo** (sauf mode embarqué DeepSeek, désactivé) : toute l'IA arrive par **fichiers-ponts** écrits par les daemons. En backtest les daemons n'existent pas → les fichiers sont absents (multiplicateurs = 1.0) et le check de fraîcheur est court-circuité (`MQL_TESTER==true`).

---

## 2. Graphe d'interactions

### 2.1 Fichiers-ponts (MT5 COMMON/Files)

| Fichier | Écrit par | Lu par | Plage | Rôle |
|---|---|---|---|---|
| `AI_RISK.txt` (+ `AI_RISK_<SYM>.txt`) | `ai_regime.sh` (1×/jour) ; `ai_pairs.sh` écrit `AI_RISK_<PAIR>.txt` (toutes 3 h) | `EA_OMNI::AIRiskMultiplier` (fallback `AI_RISK.txt`) | [0.2..2.0], cap 1.0 si `AICanIncrease=false` sinon 1.5 | IA macro régime jour (sizing) |
| `AI_NEWS.txt` | `ai_news_window.sh` (toutes 10 min) | `EA_OMNI::NewsMultiplier` | [0.2..2.0], cap 1.0 si `AIDefensiveOnly=true` | proximité annonce HIGH |
| `AI_MACRO.txt` | `macro_live.py` via `macro_live.sh` (toutes 2 h) | `EA_OMNI::MacroMultiplier` | [0.2..1.5] | DXY synthé + stress FRED/VIX |
| `AI_TC_<SYM6>.txt` | `tc_signals.py` via `tc_signals.sh` (toutes 2-3 h) | `EA_OMNI::TCBias` / `TCConfMultiplier` | bias [-1..+1] → mult 1.2/1.0/0.5 | Trading Central (log-only par défaut, `UseTCConfluence=false`) |
| `AIWHY_<PAIR>.txt` | `ai_pairs.sh` | (audit, non lu par EA) | texte | justification IA par paire |
| `CLOSE_ALL.txt` | manuel / remote | `EA_OMNI::KillSwitch` | ==1 → ferme tout | kill switch d'urgence |

> Note : `AI_RISK_<PAIR>.txt` est écrit par `ai_pairs.sh` mais **pas encore lu** par la version courante d'EA_OMNI (intégration pendante). Les EAs V1-V7 et research **ne lisent aucun fichier-pont**.

### 2.2 GlobalVariables MT5 (inter-EA)

| GlobalVariable | Écrit par | Lu par | Rôle |
|---|---|---|---|
| `EQPEAK.ACCOUNT` | `EquityGuardMultiplier` (suit le pic) | idem | gardien anti-DD (0.5× à 8 %, 0.25× à 16 %) |
| `RISKLEDGER.<magic>.<symbol>` | `OpenTrade` après entrée (si `EnablePortfolioCap`) | `AggregateOpenRiskPct` (cap 4 %/20 %) | registre risque agrégé inter-EA |
| `HALT.DAY` | `CheckGlobalSL` (après Global SL 20 %) | `GlobalHalted` (reset au nouveau jour) | pause journalière |
| `PTP.<ticket>` | `ManageOpenPositions` (partial TP pris) | idem | anti-reprocess TP partiel |
| `TRL.<ticket>` | `ManageOpenPositions` (trailing pris) | idem | anti-reprocess trailing |

### 2.3 Journaux CSV

- **Produits par** : chaque EA via `LogRow`/`OnTradeTransaction` (UTF-16LE, séparateur `;`, colonnes fixes : `$1=DateTime $2=Symbol $11=Spread $13=Reason $14=ExitReason $15=Profit … Context`).
- **Lus par** : `monitor.sh`/`monitor_multi.sh` (→ Postgres), `forward_demo_stats*.sh`, `build_dataset.py`, `rank_*.ps1`, `analyze_*.sh`.

### 2.4 Chaîne cron (VPS)

| Daemon | Fréquence | Cible |
|---|---|---|
| `ai_regime.sh` | 1×/jour | `AI_RISK.txt` (démo `umed`) |
| `ai_news_window.sh` | 10 min | `AI_NEWS.txt` |
| `ai_pairs.sh` | 3 h | `AI_RISK_<PAIR>.txt` + `AIWHY_*` (lit Postgres) |
| `macro_live.sh` | 2 h | `AI_MACRO.txt` (exécute `macro_live.py` dans `mt5-backtest`) |
| `tc_signals.sh` | 2-3 h | `AI_TC_*.txt` (Playwright Exness→TC) |
| `monitor.sh` / `monitor_multi.sh` | 5 min | Postgres + Telegram |
| `digest.sh` / `digest_html*.sh` / `digest_periodic.sh` | quotidien | email SMTP |

**Conteneurs** : `metatrader-5-umed-mt5-1` (démo, reçoit tous les ponts), `mt5-backtest-mt5-1` (R&D, exécute py daemons + backtests), `metatrader-5-8haa-mt5-1` (live, lecture seule), `trading-pg-db-1` (Postgres 16-alpine).

---

## 3. EA_OMNI en détail (`src/EA_OMNI.mq5`)

### 3.1 Routeur multi-stratégie (`ProcessClosedBar`)
Détecte une barre clôturée (`t != g_lastBarTime`) puis route selon l'input `Strategy` :
- **0 = CHoCH** (`DetectCHoCH`) : casse close[1] > lastHigh+buffer (dir +1) ou < lastLow-buffer (dir -1), exige changement de `g_trendDir`, swings confirmés (shift ≥ `Swing_Right_Bars`+1, anti-look-ahead).
- **1 = Trend** (`DetectTrend`) : breakout Donchian (`Donchian_Period`=20) + filtre EMA.
- **2 = MeanRev** (`DetectMeanRev`) : fade Bollinger + RSI (`RSI_Buy`=30/`RSI_Sell`=70).
- **3 = Scalp** (`DetectScalp`) : momentum gros corps (M5/M15), filtre EMA.
- **5 = AUTO** : `g_autoMode` (0=CHoCH / 1=meanrev / 3=breakout volatilité).
- **4 = Grid : ORPHELIN** (`ProcessGrid` jamais appelé — code mort).

### 3.2 Chaîne de sizing (`CalculateLot`, ~ligne 520)
`lot = RiskPercentBase(1.0%) × 7 multiplicateurs`, puis clamp min/max, `BoostRiskToMinLot`, check marge libre :

1. **EquityGuardMultiplier** (0.25–1.0) — gardien DD via `EQPEAK.ACCOUNT` (8 %→0.5×, 16 %→0.25×).
2. **AIRiskMultiplier** (0.2–1.5) — `AI_RISK_<SYM>.txt` ; cap 1.0 si `AICanIncrease=false`.
3. **NewsMultiplier** (0.2–2.0) — `AI_NEWS.txt` ; cap 1.0 si `AIDefensiveOnly=true`.
4. **MultiTFConfMultiplier** (0.0–1.2) — confluence EMA50 M15/H1/H4 ; **-1 (un TF contra) = BLOCK**.
5. **StreakMult** (≥0.3) — série W/L sur 30 j : `1.0 + StreakStep×streak`, clamp ±StreakMax.
6. **MacroMultiplier** (0.2–1.5) — `AI_MACRO.txt`.
7. **TCConfMultiplier** (0.5–1.2, souvent 1.0) — `AI_TC_*.txt` ; **log-only par défaut** (`UseTCConfluence=false`).

### 3.3 Gates (8 conditions, `ProcessClosedBar`)
MultiTF score, OB context (CHoCH+EURUSD only), nombre de positions, perte journalière (`MaxDailyLossPercent`=2 %), drawdown (`MaxDrawdownPercent`=12 %), limite trades/jour (`MaxTradesPerDay`=3), portfolio cap (`AggregateOpenRiskPct` vs `MaxAggregateRiskPct`), compatibilité stratégique. Bloc → journalisé avec code raison.

### 3.4 Gardes charte
- `IsRealAccountBlocked` : si `AllowDemoOnly=true` (défaut) ET compte REAL (hors backtest) → observation seule (utilisé 5× : init, ManageOpenPositions, LogSignalObservation, ProcessGrid, OpenTrade en défense profondeur).
- `DiagnosticOnly=false` (force log-only si true).
- `CheckGlobalSL`/`GlobalHalted` : DD global ≥ 20 % → ferme tout + `HALT.DAY`.

### 3.5 Sorties intelligentes (`ManageOpenPositions`)
Mode TENDANCE (ADX≥seuil + IA calme + pas news) → trailing ; mode SÉCURISER → partial TP + breakeven. 3 ordres possibles (PartialTP@`PartialTP_R` → Breakeven@`Breakeven_R` → Trailing@`Trail_Start_R`) ; AI cut losers si profitR ≤ -`AICutLossR` et IA ≤ 0.45.

### 3.6 Journal
`LogRow` écrit chaque signal/entrée/sortie/block (DateTime, Symbol, TF, Session, Dir, Entry, SL, TP, Lot, RiskPct, Spread, ATR, Reason, ExitReason, Profit, ExitPrice, Context). `OnTradeTransaction` capture les clôtures (profit + raison SL/TP/SO).

---

## 4. Composants par zone

| Zone | Rôle | Fichiers clés |
|---|---|---|
| **EA live (prod)** | EA fusion multi-régimes + sizing IA + smart exits + gardes globaux | `src/EA_OMNI.mq5` |
| **EAs dédiés (juge de paix)** | 1 edge isolé/EA, risque FIXE 1 %, SL=2×ATR, TP=1R | `EA_FOREX`/`EA_CHOCH_H4` (CHoCH, magic 2026061790), `EA_GOLD`/`EA_AG_TRADER` (AG+sweep), `EA_TREND` (Donchian+EMA200+ADX), `EA_MEANREV` (BB+RSI) |
| **Famille AlphaGo** | logique native (EA_AG) vs iCustom ; filtre sweep validé OOS | `EA_AG.mq5`, `EA_AG_RESEARCH.mq5` (ne trade jamais), `EA_AG_SESSION_FILTER.mq5`, `EA_AG_INTRA.mq5` |
| **Research/patterns** | mesure exhaustive setups + forward-test MFE/MAE | `EA_RESEARCH_PATTERNS{,_H4,_D1}.mq5`, `EA_CHOCH_INTRA.mq5`, `EA_MONSTER_TEST.mq5` (grid lab), `Prep_MarketWatch_V1.mq5` |
| **Lignée rejetée V1-V3** | EMA200+structure+ATR → ADX/HTF → multi-indicateurs → AlphaGo iCustom | `EA_V1A{,_RR3}`, `EA_V1B`, `EA_V2`, `EA_V3{,_HTF,_LOOSE,T}` (magic commun 2026061610 = collision) |
| **Lignée rejetée V4-V7** | BOS+retest → synergie → comité 8 modules → routage régime | `EA_V4A_STRUCTURE`, `EA_V5{_RESEARCH,A_*}`, `EA_V6B_*`, `EA_V6C_*`, `EA_V7_{LIQ,MULTI_REGIME_LAB}` |
| **Indicateur** | moteur signal EMA21/50+ADX+Choppiness+breakout/pullback/squeeze, SigBuf[2] | `indicators/AlphaGo_v11T.mq5` ; ancêtres `backups/originals/Indicators/AlphaGo_v11.mq5`, `AlphaGo_Signals_v9.mq5` |
| **Pipeline ML (clos)** | dataset→XGBoost→ONNX + validations (AUC≈0.50, abandonné comme filtre) | `tools/build_dataset.py`, `train_filter.py`, `export_onnx.py`, `replay_ai{,_oos}.py`, `permutation_test.py`, `news_filter_test.py`, `trend_filter_test.py`, `regime_*_test.py` |
| **Portfolio/macro/TC (py)** | validation portefeuille, détection macro, daemon TC | `portfolio_*.py`, `regime_siz*.py`, `macro_{live,regime}.py`, `chochsim.py`, `crisis_reval.py`, `download_dukascopy.py`, `fetch_news_history.py`, `tc_signals.py`, `tc_login.py` |
| **Daemons VPS (sh)** | écrivent ponts + observabilité | `tools/ai_regime.sh`, `ai_news_window.sh`, `ai_pairs.sh`, `ai_grid_run.sh`, `macro_live.sh`, `tc_signals.sh` |
| **Backtest orchestration (sh)** | génèrent tester.ini, lancent Wine headless, parsent CSV | `bench_8pairs.sh`, `breadth_{oos,test}.sh`, `gold_*.sh`, `meanrev_oos.sh`, `ml_10y.sh`, `run_zero_suite.sh`, `vps_choch_breadth.sh`, `vps_depth_probe.sh`, etc. |
| **Backtest local (ps1)** | compile/backtest/rank Windows MT5 Exness | `compile.ps1`, `backtest.ps1`, `auto_backtest.ps1`, `run_suite.ps1`, `sweep_choch.ps1`, `backtest_{ob,ag_research}.ps1`, `rank_{choch,results}.ps1` |
| **Observabilité** | monitor→Telegram, digest→email, Postgres | `infra/vps/mt5-monitor/{monitor,monitor_multi,digest}.sh`, `tools/digest_*.sh`, `forward_demo_stats{,_vps}.sh`, `analyze_{ag,confluence}.sh`, `rank_ob.sh` |
| **Infra** | conteneurs + schéma DB | `infra/vps/mt5-backtest/docker-compose.yml`, `infra/vps/trading-pg/{docker-compose.yml,schema.sql,migrate_multi_account.sql}` |
| **Config (.set)** | paramètres déployés | `sets/EA_OMNI_ALL.set`, `EA_FOREX*.set`, `EA_GOLD.set`, `EA_CHOCH_H4_{validated,OB}.set`, `EA_AG_TRADER_validated.set`, `EA_V{1A,6B,6C}_default.set` |
| **Docs/reports** | charte, verdicts, plans | `CLAUDE.md`, `docs/*.md`, `reports/PORTFOLIO_B_LOCKED.md`, `REDTEAM_FINDINGS.md`, etc. |

---

## 5. Config live réelle (.set déployés)

EA_OMNI déployé en 3 graphiques H4 démo (EURUSDz / USDJPYz / XAUUSD). Deux formats : `KEY=VALUE` simple et `KEY=VALUE||def||min||max||opt`.

| Paramètre | Valeur live | Note |
|---|---|---|
| `AllowDemoOnly` | **true** | bloque réel ; à passer false en conscience pour réel |
| `RiskPercentBase` | 1.0 % | plat, jamais adaptatif en jugement |
| `SL_ATR_Multiplier` / `RiskReward` | 2.0 / 1.0 | R=2×ATR, TP=1R (cible validée) |
| `RequireOBContext` | **true EURUSD, false USDJPY** | OB concentre l'edge CHoCH (EURUSD PF 1.32→1.49 costé) |
| `RequireSweepContext` | true (AG/XAU) | seul filtre AlphaGo robuste OOS |
| `EquityGuard` / DD1 / DD2 | true / 8 %→0.5× / 16 %→0.25× | gardien anti-DD |
| `EnablePortfolioCap` / `MaxAggregateRiskPct` | true / **4.0** | (descendu de 20 inerte) |
| `MaxDailyLossPercent` / `MaxDrawdownPercent` | 2 % / 12 % | circuit-breakers |
| `MaxTradesPerDay` / `OnePositionOnly` / `MaxPositionsPerSymbol` | 3 / true / 1 | limites |
| `AICanIncrease` / `AIDefensiveOnly` | true / false | autorise amplification IA/News (mesurée inutile) |
| `UseTCConfluence` | false | TC log-only (audit) |
| `Commission` | 0.0 (démo) / 3.5 (backtest costé) | incohérence selon .set |
| Magic | EURUSD 2026061790, USDJPY 2026061791, XAU distinct | `MagicBase=0` → auto-hash dans OMNI |

---

## 6. Pièges, code mort, incohérences, bugs (consolidés)

### Bugs / corrections
- **GetDrawdownPercent (FIX 2026-06-26)** : ancien bug utilisait `STAT_EQUITY_DDREL_PERCENT` (pire DD jamais atteint) → BLOCK permanent. Corrigé en DD courant depuis pic. Reste risqué sur micro-capital.
- **Registre RISKLEDGER non purgé à la clôture** : écrit à l'OPEN, jamais remis à 0 au CLOSE (seulement à OnInit) → cap croit `BLOCK_EXPOSURE` over-fire. Fix recommandé : remettre 0.0 dans `OnTradeTransaction` DEAL_OUT.
- **RISKLEDGER race condition** : check agrégat AVANT entrée, écriture APRÈS → 2 EAs simultanés dépassent le cap.
- **EA_CHOCH_INTRA OnDeinit** : manque `IndicatorRelease` sur EMA/ADX/RSI → fuite de handles.
- **SL ×10 non documenté** (`AlphaGo_v11_EA` + `EMAcross_3Markets` ligne ~465) : `req.sl = price - slPips*pt*10.0`.
- **EMAcross_3Markets** : TP calculé mais passé 0.0 à `trade.Buy` → ordres sans TP.
- **portfolio_analyze.py:57** : `ddate` potentiellement non assigné → `UnboundLocalError`.

### Code mort / orphelin
- **Grid** (`ProcessGrid`/`GridLot`/`GridOpen` dans OMNI, `EA_MONSTER_TEST`) : Strategy==4 jamais déclenchée, « grid retiré, a coûté -20 % ».
- **ML/ONNX** : pipeline complet mais AUC≈0.50, abandonné ; modèles `.onnx` introuvables (export jamais tourné ?). `export_onnx.py` exporte 14 features vs `train_filter.py` entraîne sur 15 (incohérence `dist_news`).
- **`jorel.mq5`** : fichier vide, à supprimer.
- **News-aware sizing double paramétrage** : 1.3/0.9 (`portfolio_sizing.py`) vs 2.0/1.0 (`regime_sizing.py`) — un des deux est mort.
- **V2/V3 DetectStructure** : calculé mais non utilisé pour le signal (contexte CSV seulement).

### Incohérences de risque / charte
- **MagicNumber non unique** : V1-V3 partagent 2026061610 ; V6B_ABL_SL = SIGNAL_COMMITTEE (2026061761) → collision si même symbole.
- **Risk scaling divergent** : AG/CHOCH/FOREX utilisent RISKLEDGER (cap global) ; TREND/MEANREV utilisent multis locaux (Equity Guard + AI Risk) sans cap → risque agrégé décontrôlé.
- **Multi-TF confluence** : présente FOREX/CHOCH_H4/OMNI, absente TREND/MEANREV → entrées sur TF contradictoires non détectées.
- **NewsMultiplier / AICanIncrease** : amplification réactivée 2026-06-26 (demande user) mais mesurée FAIL (slippage) → code amplifie encore si `AIDefensiveOnly=false` : conflit intention/mesure.
- **AIFileStaleH bypass backtest** : `MQL_TESTER==true` → skip fraîcheur ; en backtest les daemons n'existent pas → fichiers traités frais → résultats artificiellement bons.
- **RegimeMode==2 inversion expérimentale** (OMNI ligne 440) : inverse le signal si AIRisk≤0.45 (« rejeté en backtest, à observer en live ») — dangereux.
- **EURUSD hard-codé** (`ComputeOBContext`, ligne 295) : casse sur variantes `EURUSD.xyz`.
- **Commission** : 0.0 (démo) vs 3.5 (backtest costé) mélangées entre .set → comparaisons portefeuille biaisées.

### Pièges infra / parsing
- **UTF-16LE obligatoire** sur tous les journaux CSV (`iconv -f UTF-16LE | tr -d '\r\000'`) — grep/awk échoue silencieusement sinon. `.set` aussi en UTF-16LE+BOM.
- **Colonnes CSV fixes** (`$11`,`$13`,`$15`…) sans header : tout changement d'ordre casse les parsers en silence. Champ Reason non-quoté → casse si virgule.
- **Credentials hard-codés** : `ai_grid_run.sh` (login/pass Exness en clair), UUID Exness `53785E099C927DB68A545C249CDBCE06` dans les .ps1 (non portable), Postgres `-U trading -d trading` hard-codé.
- **`set +e` partout** : conteneur down / psql / curl échouent silencieusement, scripts continuent.
- **Facteurs de risque divergents** entre daemons : `ai_regime.sh` (0.4/0.7/1.0) vs `macro_live.sh` (0.5/0.8/1.0).
- **Liste de paires hard-codée** (`ai_pairs.sh` 8 paires) ; regex mult `0\.4|0\.7|1\.0|1\.3` rate `1,3`/`1.30`.
- **STORAGE_STATE Trading Central** expire ~30 min → 0 signal écrit → EA neutralisé via stale-guard.
- **Capital 10 $** : marge micro-lot EURUSD ~11.66 $ > equity → 0 trade. Recommandé ≥500-1000 $.
- **Headless `/config`** échoue si terminal déjà ouvert ou symboles pas en Market Watch (`Prep_MarketWatch_V1` requis une fois) ; suffixes Exness critiques (`m`/`z`).
- **Drawdown O(n)** : `HistorySelect` depuis 2000.01.01 → lent sur comptes anciens.
- **Mirage split-unique** : PF 1.31 « OOS » = DEV 1.10 + TEST 2.10 (fenêtre juge+choix) → revenir au walk-forward multi-origines.
- **5 ans = 1 seul régime macro** (yen faible, Fed tightening) : tout edge fragile hors ce régime ; filtre ONNX USDJPY = pari yen-faible non testé yen-fort.

---

## 7. Index fichiers

### `src/` (Experts MQL5)
- `EA_OMNI.mq5` — EA live multi-régimes (prod).
- `EA_FOREX.mq5` / `EA_CHOCH_H4.mq5` — CHoCH H4 dédié (magic 2026061790, alias probables).
- `EA_GOLD.mq5` / `EA_AG_TRADER.mq5` — AlphaGo+sweep (XAU), exit mode flex.
- `EA_TREND.mq5` — Donchian breakout + EMA200 + ADX, trailing ATR.
- `EA_MEANREV.mq5` — Bollinger fade + RSI, TP=BB mid.
- `EA_AG.mq5` — port natif AlphaGo (sans iCustom).
- `EA_AG_RESEARCH.mq5` — diagnostic forward-test (ne trade jamais).
- `EA_AG_SESSION_FILTER.mq5` — AG + gate session Londres.
- `EA_AG_INTRA.mq5` — AG + filtre sweep obligatoire (1R fixe).
- `EA_RESEARCH_PATTERNS{,_H4,_D1}.mq5` — mesure exhaustive 11 familles patterns.
- `EA_CHOCH_INTRA.mq5` — exécution CHoCH (réplique research) + OB optionnel.
- `EA_MONSTER_TEST.mq5` — grid EMA (lab).
- `Prep_MarketWatch_V1.mq5` — setup symboles + téléchargement historique.
- `EA_V1A{,_RR3}.mq5`, `EA_V1B.mq5`, `EA_V2.mq5`, `EA_V3{,_HTF,_LOOSE,T}.mq5` — lignée rejetée V1-V3.
- `EA_V4A_STRUCTURE.mq5`, `EA_V5{_RESEARCH,A_DIAG_FIXED2R,A_SYNERGY_TRADER}.mq5`, `EA_V6B_{ABL_SL,ABL_SLM,ABL_SLM_FIX,SIGNAL_COMMITTEE}.mq5`, `EA_V6C_{D1,H4,SLM_ROBUSTNESS_LAB}.mq5`, `EA_V7_{LIQ,MULTI_REGIME_LAB}.mq5` — lignée rejetée V4-V7.

### `indicators/`
- `AlphaGo_v11T.mq5` — moteur signal (7 buffers, SigBuf[2] consommé par EAs).

### `backups/originals/`
- `Experts/AlphaGo_v11_EA.mq5` — EA ancêtre (iCustom v11 + DeepSeek optionnel).
- `Experts/EA_MT5_V1_Tendance_Structure_ATR_v107_DIAGNOSTIC.mq5` — ancêtre V1 strict.
- `Experts/EMAcross_3Markets_FINAL-1.mq5` — multi-marché EMA cross (bug SL×10, pas de TP).
- `Indicators/AlphaGo_v11.mq5`, `AlphaGo_Signals_v9.mq5` — indicateurs ancêtres.

### `tools/` (Python)
- `build_dataset.py`, `train_filter.py`, `export_onnx.py` — pipeline ML.
- `replay_ai.py`, `replay_ai_oos.py` — validation DeepSeek.
- `explain_filter.py`, `permutation_test.py` — XAI + significativité.
- `news_filter_test.py`, `news_risk_limit.py`, `trend_filter_test.py`, `regime_switch_test.py`, `regime_year_test.py` — validations filtres/régime.
- `portfolio_{analyze,filtered,risk_scale,sizing}.py` — validation portefeuille.
- `regime_sizer.py`, `regime_sizing.py`, `macro_regime.py`, `crisis_reval.py`, `chochsim.py` — démonstrateurs macro/crise.
- `macro_live.py` — facteur risque global → `AI_MACRO.txt`.
- `tc_signals.py`, `tc_login.py` — daemon Trading Central → `AI_TC_*.txt`.
- `download_dukascopy.py`, `fetch_news_history.py` — données.

### `tools/` (Shell — daemons)
- `ai_regime.sh`, `ai_news_window.sh`, `ai_pairs.sh`, `ai_grid_run.sh`, `macro_live.sh`, `tc_signals.sh`.

### `tools/` (Shell — backtest/observabilité)
- `bench_8pairs.sh`, `breadth_oos.sh`, `breadth_test.sh`, `gold_h1_improve.sh`, `gold_oos.sh`, `intraday_test.sh`, `meanrev_oos.sh`, `ml_10y.sh`, `multipos_test.sh`, `phase2_probe.sh`, `portfolio_final.sh`, `portfolio_fix.sh`, `regime_grid_test.sh`, `regime_test.sh`, `scalp_test.sh`, `run_zero_suite.sh`, `standard_retest.sh`, `standard_scalp.sh`, `vps_choch_breadth.sh`, `vps_depth_probe.sh` — orchestrateurs backtest.
- `forward_demo_stats.sh`, `forward_demo_stats_vps.sh` — stats forward.
- `analyze_ag.sh`, `analyze_confluence.sh`, `rank_ob.sh` — analyse segments.
- `digest_html.sh`, `digest_html_multi.sh`, `digest_periodic.sh` — digests email.

### `tools/` (PowerShell)
- `compile.ps1`, `backtest.ps1`, `auto_backtest.ps1`, `run_suite.ps1`, `sweep_choch.ps1`, `backtest_ag_research.ps1`, `backtest_ob.ps1`, `rank_choch.ps1`, `rank_results.ps1`.

### `sets/`
- `EA_OMNI_ALL.set`, `EA_FOREX.set`, `EA_FOREX_EURUSD.set`, `EA_FOREX_USDJPY.set`, `EA_GOLD.set`, `EA_CHOCH_H4_validated.set`, `EA_CHOCH_H4_OB.set`, `EA_AG_TRADER_validated.set`, `EA_V1A_default.set`, `EA_V6B_default.set`, `EA_V6C_default.set`.

### `infra/vps/`
- `mt5-backtest/docker-compose.yml` — conteneur MT5 R&D (VNC).
- `trading-pg/docker-compose.yml`, `schema.sql`, `migrate_multi_account.sql` — Postgres (forward_trades, account_meta, vues KPI).
- `mt5-monitor/monitor.sh`, `monitor_multi.sh`, `digest.sh` — observabilité.

### `reports/`
- `PORTFOLIO_B_LOCKED.md` (spec verrouillée), `REDTEAM_FINDINGS.md`, `EXITS_AI_DESIGN.md`, `LIVE_DEPLOY_PLAN.md`, `LIVE_TEST_ROADMAP.md`, `MACRO_REGIME_DESIGN.md`, `OBSERVABILITY_MULTI.md`, `ONNX_FILTER_INTEGRATION.md`, `AI_APPROACHES_TRIAGE.md`, `RESEARCH_AGENDA.md`, `RECHERCHE_ETAT.md`, `ROADMAP_NEXT.md`, `ROADMAP_SYSTEME.md`, `VALIDATED_BRICKS.md`, `REPORT_CONFLUENCE_CHOCH.md`, `REPORT_EXITS_PORTFOLIO.md`, `REPORT_AG_FILTER.md`, `REPORT_CHOCH_H4_COSTED.md`, `PROJECT_CLOSURE_REPORT.md`, `SYNTHESE_FINALE_CHOCH.md`.
- `reports/raw/*.ini` (327 configs tester) ; `logs/runs/*.csv` (339 logs, UTF-16LE, sous-dossiers `ag/`, `sweep/`, `ob/`, `exit/`).

### `docs/`
- `CLAUDE.md` (charte 2 zones), `README.md`, `ARCHITECTURE_FINALE.md`, `AUTOMATION_BACKTEST.md`, `BACKLOG_V2.md`, `BACKTEST_GUI_REQUIRED.md`, `CLAUDE_SAFE_FINAL.md`, `DEPLOY_VPS_FORWARD.md`, `ENV_MT5.md`, `FINAL.md`, `FORWARD_TEST_DEMO.md`, `INVENTAIRE_V1.md`, `NEXT_EDGE_RESEARCH.md`, `PLAN_TEST_V1.md`, `REGLES_ET_LIMITES_FINALES.md`, `REGLES_V1.md`, `ROADMAP_VERSIONS.md`, `VISION_FINALE.md`, `VISION_V1.md`.