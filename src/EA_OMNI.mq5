//+------------------------------------------------------------------+
//| EA_OMNI.mq5                                                      |
//| PREMIER trader justifie post-cloture : entree sur CHoCH en H4.   |
//| Signal mesure (EA_RESEARCH_PATTERNS_H4) : positif 5/5 instruments|
//| in-sample + tient out-of-sample. Ce trader teste s'il survit aux |
//| COUTS reels (spread) en P&L.                                     |
//|                                                                  |
//| Entree = Change of Character : cloture[1] casse le dernier swing |
//| oppose a la tendance etablie -> retournement, dans le sens casse.|
//| SL = SL_ATR_Multiplier x ATR ; TP = RiskReward x R (defaut 1R).  |
//| Risque FIXE (jamais adaptatif pour juger). Sortie simple SL/TP.  |
//| Compte reel = OBSERVATION (journalise signaux theoriques, AUCUN  |
//| ordre - cf charte CLAUDE.md). Ordres : DEMO uniquement.          |
//| Pas martingale/grid. 1 position, max 3 trades/jour.              |
//|                                                                  |
//| Anti look-ahead : decisions sur bougie CLOTUREE (shift 1) et     |
//| swings CONFIRMES (shift >= Swing_Right+1, tous dans le passe).   |
//+------------------------------------------------------------------+
#property strict
#property version   "2.16"
#property description "Cerveau unique multi-strategies (CHoCH/Trend/MeanRev/Scalp/AUTO) - shadow instrumente"

#include <Trade/Trade.mqh>
CTrade trade;

//====================================================================
// PARAMETRES
//====================================================================
input string          SymbolToTrade       = "";          // Vide = symbole du graphique
input string          ExternalSymbolKey   = "";          // optionnel: cle fichiers IA/TC, ex BTCUSDT, US500, XAUUSD. Vide = auto depuis le symbole broker
input ENUM_TIMEFRAMES WorkTF           = PERIOD_D1;    // 18/07 : passe H1/H4 -> D1 (decision user). 1 signal/bougie D1 = supprime l'arrosoir H1 (flip-flop, empilement). D1 non encore mesure -> on MESURE, on ne promet pas.
input int             Strategy             = 0;            // FUSION : 0=CHoCH / 1=TREND / 2=MEANREV / 3=SCALP / 4=GRID / 5=AUTO (range->grid, tendance->trend)
input bool            AutoFallbackSignals  = false;        // AUTO frequence : si le detecteur primaire ne donne rien, essaie Trend/MeanRev/Scalp/CHoCH avant d'attendre
input int             Donchian_Period      = 20;           // [TREND] canal de breakout
input int             BB_Period            = 20;           // [MEANREV] Bollinger
input double          BB_Dev               = 2.0;          // [MEANREV]
input int             RSI_Buy              = 30;           // [MEANREV] survente -> BUY
input int             RSI_Sell             = 70;           // [MEANREV] surachat -> SELL
input double          ScalpBodyFrac        = 0.6;          // [SCALP] corps mini de la bougie momentum (fraction du range)
// [inputs GRID retirés 2026-06-26 — code mort supprimé]
input bool            UsePartialTP         = true;         // GESTION : fermer une partie au 1er objectif. REACTIVE 2026-06-26 (demande user, Zone1). NB mesuré : partiel perd en OOS vs FIX 1R.
input double          PartialTP_R          = 1.0;          // a combien de R on prend le profit partiel
input double          PartialTP_Pct        = 50.0;         // % de la position ferme au partiel
input bool            UseBreakeven         = true;         // remonter le stop a l'entree (securise) une fois en profit
input double          Breakeven_R          = 1.0;          // a combien de R on passe au breakeven
input bool            UseTrailing          = true;         // trailing stop (le stop suit le prix)
input double          Trail_ATR            = 1.5;          // distance du trailing (en ATR)
input double          Trail_Start_R        = 1.0;          // commence a trailer apres ce profit (en R)
input bool            IntelligentExits     = true;         // GESTION INTELLIGENTE : la bonne brique au BON moment (tendance->trailing, hesitation/news->securise), pas les 3 a chaque trade
input double          IntelTrendADX        = 25.0;         // ADX au-dessus = tendance forte -> laisser courir ; en-dessous = securiser
input double          VolATRMult           = 1.6;          // AUTO : si ATR > ce x sa moyenne(20) = regime VOLATILITE (on trade le breakout)
input bool            UseStreakSizing      = true;         // SIZING ADAPTATIF : serie de gains -> +risque, serie de pertes -> -risque
input double          StreakStep           = 0.15;         // variation de taille par trade consecutif (15%)
input int             StreakMax            = 3;            // plafond de la serie (borne +/-)
input bool            UseConsecutiveLossStop = true;       // coupe-circuit: pause apres X pertes consecutives reelles
input int             MaxConsecutiveLosses = 5;            // nombre de pertes consecutives avant pause temporaire
input int             LossStreakPauseHours = 24;           // duree de pause; 0 = jusqu'au lendemain
input bool            UseGlobalSL          = true;         // PROTECTION GLOBALE : ferme TOUT si l'equite chute trop
input double          GlobalSL_Pct         = 20.0;         // % de chute d'equite (depuis le pic) -> ferme tout + pause du jour
input bool            AICanIncrease        = true;         // l'IA peut AUSSI augmenter la taille (jusqu'a +50%). REACTIVE 2026-06-26 (demande user, Zone1). NB mesure : amplifier = refute par slippage.
input bool            AICutLosers          = false;        // 2026-07-16 (demande user, mesure) : DESACTIVE=log-only "AI_WOULD_CUT" (laisse courir, mesure le contrefactuel SL/TP). Mesure: coupes IA passees = -188$/11 trades. true=l'IA coupe le perdant en regime dangereux
input double          AICutLossR           = 0.5;          // coupe si la perte depasse ce nombre de R et que l'IA est en danger
input double          AISafeMultOnFail     = 0.7;          // FAIL-SAFE (B9): sur panne/staleness/valeur invalide de l'IA, REDUIT le risque (0.7) au lieu de 1.0 (risque plein). fail-to-reduced, pas fail-to-full.
input ulong           MagicBase           = 0;            // 0 = magic AUTO-derive du symbole -> UN SEUL .set pour toutes les paires
input bool            AllowDemoOnly       = true;         // Bloque compte reel
input bool            DiagnosticOnly      = true;         // défaut sûr : aucun ordre, journalise seulement
input bool            ExecOnlyMeasuredEdge = false;       // v2.13 : n'EXECUTE que le segment mesure gagnant (TC aligne, jamais contre-biais H4) ; le reste reste journalise en OBS_SIGNAL
input double          ExecTCBiasMin        = 0.5;         // seuil |TCbias| minimal pour "TC aligne" (regle du bilan 14/07 : PF 1.49 n=115)
input bool            ExecBlockStalePipelines = true;     // v2.15 (etape 2 plan de niveau) : skip EXECUTION si news ET macro tous deux STALE (0 gagnant/16 mesure, week-end/pipeline mort) ; l'observation continue. ATTENTION : inerte si NewsSizing=false ou UseMacro=false (les statuts restent OFF, jamais STALE)
input double          ExecMaxSpreadATRPct  = 10.0;        // v2.15 : skip EXECUTION si spread > X% de (2xATR) (avg -0.37R mesure n=67, dimanche/rollover) ; 0 = off
input int             MaxSimultaneousPositions = 0;       // v2.15 : plafond de positions TOTAL compte a l'execution ; 0 = ILLIMITE (decision utilisateur 14/07 : observer les clusters, pas les brider) — l'exposition est journalisee via acct_pos
input bool            ExecTVGate           = false;       // v2.16 (decision utilisateur 15/07 "les faire partie de l'orchestre") : 2e porte OR — execute aussi si note TradingView fortement alignee ; chaque trade etiquete gate_src=TC|TV|BOTH (jugement par flux a n>=50)
input double          ExecTVBiasMin        = 0.5;         // seuil |note TV| pour la porte TV (0.5 = bande "strong buy/sell" OFFICIELLE TradingView, pre-enregistre avant les donnees)
input int             MaxTradesPerDay     = 3;
input bool            OnePositionOnly     = true;
input int             MaxPositionsPerSymbol = 1;            // plafond REEL de positions par paire si OnePositionOnly=false (fix C2)

input int             ATR_Period          = 14;
input double          ATR_Min_Points      = 1.0;          // filtre volatilite leger
input int             Swing_Left_Bars     = 2;
input int             Swing_Right_Bars    = 2;
input double          BOS_BufferATR       = 0.10;         // marge de cassure (x ATR)

input double          RiskPercentBase     = 1.0;          // risque FIXE par trade (%)
input double          RiskPercentMax      = 10.0;         // plafond final dur demande utilisateur (demo); a reduire apres cloture de la cohorte
input bool            BoostRiskToMinLot   = true;
input double          MaxDailyLossPercent = 2.0;
input double          MaxDrawdownPercent  = 12.0;
input double          MaxSpreadPoints     = 0.0;          // 0 = pas de blocage (journalise)
input double          SL_ATR_Multiplier   = 2.0;          // R = X x ATR
input double          RiskReward          = 1.0;          // TP = RiskReward x R (1R = cible validee)
input double          CommissionPerLotPerSide = 0.0;      // Zero : vraie commission deja appliquee par le compte/testeur
input bool            RequireOBContext    = false;        // true = n'entrer que sur CHoCH en contexte Order Block (filtre confluence mesure)
input int             OB_ScanBars         = 6;            // profondeur recherche order block (replique EA_RESEARCH_PATTERNS_H4)

input bool            EnablePortfolioCap   = true;        // plafond de risque OUVERT agrege (inter-EA, via GlobalVariables)
input double          MaxAggregateRiskPct  = 20.0;        // risque ouvert simultane max (tous EA confondus), en %. REACTIVE 20% 2026-06-26 (demande user, Zone1). NB mesure : 1%/signal -> ~4%/marche en exposition reelle.
input string          RiskLedgerPrefix     = "RISKLEDGER."; // prefixe des GlobalVariables du registre de risque
input group "─── LE GARDIEN (reduction de lot sur drawdown equite) ───"
input bool            EquityGuard          = true;         // reduit le lot quand l'equite du compte est en drawdown
input double          EquityGuardDD1       = 8.0;          // DD% seuil 1 -> Mult1
input double          EquityGuardMult1     = 0.5;          // a partir de DD1 : risque x0.5
input double          EquityGuardDD2       = 16.0;         // DD% seuil 2 -> Mult2
input double          EquityGuardMult2     = 0.25;         // a partir de DD2 : risque x0.25
input string          EquityPeakPrefix     = "EQPEAK.";    // GlobalVariable du pic d'equite (partage par compte)
input bool            UseAIRisk            = true;         // L'IA macro (DeepSeek 1x/jour) scale le lot via AI_RISK.txt
input bool            UseMacro             = true;         // DETECTEUR MACRO (DXY/synchronisation) scale le lot via AI_MACRO.txt
input string          MacroFile            = "AI_MACRO.txt";
input string          AIRiskFile           = "AI_RISK.txt"; // [mode demon] fichier Common ecrit par ai_regime.sh
input bool            UseEmbeddedAI        = false;        // FUSION : true = l'EA appelle DeepSeek lui-meme (WebRequest), plus de demon. Exige autoriser l'URL dans MT5 (Outils>Options>EA).
input string          DeepSeekKey          = "";           // cle API DeepSeek (mode embarque)
input int             AIRefreshHours       = 12;           // frequence de rafraichissement du regime IA (heures)
input int             RegimeMode           = 0;            // multi-regime sur signal IA RISK_OFF : 0=defensif seul / 1=PAUSE / 2=INVERSION (experimental, rejete en backtest, a OBSERVER en live)
input bool            NewsSizing           = true;         // sizer selon proximite news (lit AI_NEWS.txt). REACTIVE 2026-06-26 (demande user, Zone1). NB mesure : news-sizing = mirage slippage rejete en backtest.
input string          NewsFile             = "AI_NEWS.txt";
input int             MultiTFMode          = 1;            // 0=off / 1=mise +/- selon confluence H1+D1 (2 alignes=x1.5, 0=x0.5)
input group "─── IA : robustesse (péremption + DeepSeek flash/pro) ───"
input bool            AIDefensiveOnly      = false;        // false = l'IA peut AMPLIFIER le lot (macro<=1.5 / news<=2.0) ; true = réduction seule (<=1.0). User veut que l'IA AGISSE -> false.
input bool            AIStaleGuard         = true;         // OPTIM : neutralise un fichier IA périmé (daemon mort) -> 1.0 (live uniquement)
input int             AIStaleMaxHours      = 6;            // âge max (heures) d'un fichier-pont IA avant neutralisation
input string          DeepSeekModel        = "deepseek-chat";     // DeepSeek "flash" (rapide/éco) par défaut
input string          DeepSeekModelPro     = "deepseek-reasoner"; // DeepSeek "pro" (raisonnement) pour grosses positions
input double          DeepSeekProRiskUSD   = 0.0;          // 0 = toujours flash ; >0 = passe en pro quand le risque/trade ($) >= ce seuil
input group "─── TC : confluence Trading Central (LOG-ONLY par défaut) ───"
input bool            UseTCConfluence      = false;        // false = LOG-ONLY (biais TC journalisé, AUCUN effet sur le lot) ; true = TC dose le lot
input double          TCContraMult         = 0.5;          // TC contredit Omni -> lot x0.5 (défensif)
input double          TCAgreeMult          = 1.2;          // TC d'accord avec Omni -> lot x1.2 (seulement si AIDefensiveOnly=false)
input double          TCNeutralBand        = 0.15;         // |biais TC| < ce seuil = neutre (aucun effet)
input bool            AmplifyNeedsConfirm  = true;         // #2 : grossir le lot (mult>1) UNIQUEMENT si la direction est CONFIRMEE (TC d'accord OU 3 TF alignés)
input double          AmplifyConfirmTCMin  = 0.30;         // seuil de confirmation TC (|biais| et même sens que le trade)
input bool            StrictAmplifyAllGreen = true;        // acceleration forte seulement si les briques actives sont fraiches, valides et non defensives
input bool            TCUseLevelsInShadow  = true;         // shadow: journalise/recalcule le plan theorique avec niveaux TC si confluence forte
input double          TCStrongBiasMin      = 0.70;         // biais TC minimum pour utiliser les niveaux en shadow
input double          TCEntryMaxATRDistance = 1.20;        // si le prix est trop loin de l'entree TC, on journalise TC_FAR et garde ATR

input int             AsiaStartHour       = 0;
input int             LondonStartHour     = 8;
input int             OverlapStartHour    = 13;
input int             NewYorkStartHour     = 17;
input int             NewYorkEndHour       = 22;
input bool            UseSessionContext   = true;         // shadow: enrichit les logs selon Sydney/Tokyo/London/NY, sans bloquer
input bool            SessionUseGMTClock  = true;         // utilise GMT+offset au lieu de l'heure broker
input int             SessionGMTOffsetHours = 1;          // GMT+1 par defaut
input int             SydneyStartHour     = 22;           // heures dans le fuseau SessionGMTOffsetHours
input int             SydneyEndHour       = 7;
input int             TokyoStartHour      = 0;
input int             TokyoEndHour        = 9;
input int             LondonEndHour       = 17;
input int             NewYorkActiveStartHour = 13;

input bool            EnableCSVJournal    = true;
input string          CSVFileName         = "EA_FOREX_Journal.csv";
input bool            UseCommonCSVFolder  = true;
input bool            WhiplashContextLog  = true;         // MESURE : ajoute whiplash=Y|N flip_bars=<n> au Context de chaque signal (aucun blocage)
input bool            SMCContextLog       = true;         // MESURE : ajoute le bloc SMC (liquidite/FVG/OB/OTE/AMD) au Context (aucun blocage)
input bool            HTFBiasContextLog   = true;         // MESURE : ajoute htf_bias=UP|DOWN|FLAT (close H4 vs EMA200 H4, bande neutre 0.2 pct) au Context (aucun blocage)
input bool            UseAlphaGoShadow    = true;         // SHADOW (Phase 1) : miroite le signal AlphaGo_v11T (buffers Sig/Dir) dans le Context. LOG-ONLY, aucun ordre.
input bool            AlphaGoCanExecute   = false;        // option conservée, mais jamais active par défaut en Shadow
input bool            IchimokuContextLog  = true;         // MESURE (Phase 2) : etat Ichimoku (Tenkan9/Kijun26/Kumo) dans le Context, log-only
input bool            PivotContextLog     = true;         // MESURE (Phase 2) : Points Pivots journaliers (PP/S1/R1 + distances) dans le Context, log-only
input bool            MTF3UTContextLog    = true;         // MESURE (Phase 2) : convergence 3 unites de temps (M15/H1/H4) dans le Context, log-only
input bool            SLPlansContextLog   = true;         // MESURE (Phase 2b) : plans de SL candidats (ATR/bougie/swing/Kijun) au signal, log-only
input bool            ExitCFContextLog    = true;         // MESURE (Phase 2b) : contrefactuel de sortie a la cloture (MFE/MAE en R, BE-1R aurait-il declenche), log-only
input int             MeasureMaxPositionsPerSymbol = 4;   // MODE MESURE (ExecuteEverything) : max positions/paire (elargit BLOCK_POSITION_OPEN). Evite l'appel de marge instantane.
input bool            UseOFCryptoLog      = true;         // OF->OMNI : journalise le score Order Flow (OF_<BTC/ETH>.txt) pour BTC/ETH. Mesure de l'alignement.
input bool            UseOFCryptoSizing   = true;         // OF->OMNI : sizing crypto leger selon le score OF (aligne fort +15%, contra fort -15%). Zone 1, reversible.
input double          StopWinDailyPct        = 1.0;        // GARDE (Phase 3) ACTIVE : arrete les entrees si gain du jour >= 1% (par symbole). Anti-overtrading ALTI.
input bool            DailyLossIncludesFloating = true;    // GARDE (Phase 3) ACTIVE : inclut le P&L FLOTTANT des positions ouvertes dans la perte du jour.
input int             MaxCorrelatedPositions = 0;          // GARDE (Phase 3) : 0=off (compteur a affiner en Phase 3b : meme sens / hors USD avant activation).
input string          OBApplySymbols         = "EURUSD,EURJPY,XAU";  // GARDE (Phase 3) ACTIVE : filtre Order Block sur l'edge mesure (n'agit que si RequireOBContext=true).
input bool            ExecuteEverything      = false;     // option avancée conservée ; défaut Shadow/qualité
input group "─── ZONE-BASED (méthode des cours, piloté par le cerveau Python) ───"
input bool            UseZoneFeed            = true;      // 2026-07-18 : true = stratégie zone-based (cerveau omni-strategy via POI_<SYM>.txt) ; l'ancien CHoCH-sur-clôture est bypassé. Exporte BARS/ACCT, pose des ordres LIMITE aux zones armées (SL distal, TP 1R). PRISE D'ORDRE contrôlée par le fichier Common ZONE_LIVE.txt (="1" => démo live ; absent => DRY-RUN, aucun ordre). DiagnosticOnly=true force aussi le dry-run.
input double          ZoneRiskPercentMax     = 1.0;       // plafond DUR propre au moteur zone, appliqué APRES le multiplicateur IA défensif
input double          ZoneMaxDailyLossPct    = 2.0;       // perte zone réalisée + flottante du jour : annule les pending et bloque les nouvelles entrées
input double          ZoneMaxDrawdownPct     = 12.0;      // drawdown compte depuis le pic réel : ferme les positions zone et bloque les entrées
input double          ZoneMaxAggregateRiskPct = 10.0;     // risque SL total (decision utilisateur 19/07 : 10%, a REDUIRE progressivement) ; 0 = aucune nouvelle exposition
input bool            ZoneIncludeAllAccountExposure = true; // compte aussi positions/ordres legacy ; sans SL = blocage
input int             ZoneMaxPositionsPerSymbol = 1;      // positions/pending zone simultanés par symbole
input int             ZoneMaxEntriesPerHour  = 2;         // après N fills zone dans l'heure, annule les autres pending (anti-cluster)
input int             ZoneFeedMaxAgeMinutes  = 15;        // feed POI trop ancien/invalide : annulation fail-closed
input bool            ZoneLimitOrdersOnly    = true;      // méthode des cours : pas de conversion silencieuse d'une zone dépassée en breakout STOP
input double          MeasureMaxDailyLossPct = 40.0;      // MODE MESURE (si ExecuteEverything) : gardes de risque ELARGIES pour ne pas couper la mesure (perte/jour large).
input double          MeasureMaxDrawdownPct  = 45.0;      // MODE MESURE : drawdown large.
input int             MeasureMaxTradesPerDay = 999;       // MODE MESURE : max trades/jour quasi illimite.
input double          MeasureMaxAggRiskPct   = 60.0;      // MODE MESURE : exposition agregee large.
input double          MeasureGlobalSLPct     = 50.0;      // MODE MESURE : SL global (plancher) large — evite le zero pur tout en laissant voir la ruine.
input bool            EntryPlansContextLog = true;        // MESURE v2.12 : plans d'entree theoriques B/C (pullback ATR) journalises au Context des OBS_SIGNAL (AUCUN ordre, ni marche ni pending)
input double          PullbackATR_B        = 0.35;        // plan B : distance de pullback (x ATR) depuis l'entree A (BUY en-dessous, SELL au-dessus)
input double          PullbackATR_C        = 0.70;        // plan C : distance de pullback (x ATR) depuis l'entree A
input int             PlanExpiryBars       = 6;           // nombre de bougies H1 sans fill avant annulation du plan theorique (resolveur offline)
input double          BreakoutATR_D        = 0.35;        // plan D (v2.14, PRE-ENREGISTRE) : distance de cassure (x ATR) AU-DELA de l'entree A (BUY au-dessus, SELL en-dessous) — ordre STOP theorique, miroir du plan B
input bool            ZoneRegistryLog      = true;        // MESURE v2.12 : registre circulaire (10) des zones signalees -> zone_retest=Y|N sig_gap_bars=<n> (aucun blocage)

//====================================================================
// GLOBALS
//====================================================================
string   g_symbol="";
ulong    MagicNumber=0;   // magic EFFECTIF (auto-derive du symbole si MagicBase=0) -> 1 .set universel
int      g_atrHandle=INVALID_HANDLE;
int      g_emaHandle=INVALID_HANDLE, g_adxHandle=INVALID_HANDLE, g_rsiHandle=INVALID_HANDLE;  // contexte technique (pour l'IA)
int      g_emaM15=INVALID_HANDLE, g_emaH1=INVALID_HANDLE, g_emaH4=INVALID_HANDLE;  // SCORING multi-TF (M15+H1+H4)
int      g_bbHandle=INVALID_HANDLE;                       // Bollinger (strategie MEANREV)
int      g_ema200H4=INVALID_HANDLE;                       // HTF BIAS (mesure) : EMA200 sur H4, cree paresseusement au premier usage
int      g_alphaGoHandle=INVALID_HANDLE;                  // SHADOW : iCustom AlphaGo_v11T (buffers 2=Sig, 3=Dir)
int      g_agFormingDir=0;                                // repaint : direction AlphaGo de la bougie EN FORMATION au cycle precedent
bool     g_agFormingSet=false;                            // vrai une fois qu'une direction en formation a ete memorisee
int      g_ichiHandle=INVALID_HANDLE;                     // MESURE Ichimoku (Tenkan9/Kijun26/SenkouB52)
bool     g_agSigActive=false;                             // SHADOW->LIVE : AlphaGo a un signal sur la bougie cloturee
int      g_agSigDir=0;                                    // direction du signal AlphaGo (+1 achat / -1 vente)
int      g_ofScore=0; int g_ofDir=0; long g_ofFresh=-1;  // OF->OMNI : score/dir/age(ms) du pont Order Flow (crypto)
double   g_aiMultCache=1.0;                               // FUSION : cache du multiplicateur IA embarque
datetime g_lastAIRefresh=0;
string   g_ctx="";              // snapshot tendance/ADX/RSI au signal
double   g_tcBias=0.0;          // biais Trading Central courant (lu dans ComputeContext -> journalisé en colonne Context)
string   g_riskCtx="";          // trace du calcul de risque final (brut, multiplicateurs, plafond)
string   g_tcDetail="";         // details TC enrichis AI_TC_DETAIL_<PAIR>.txt
string   g_tcPlanCtx="";        // decision shadow sur l'utilisation des niveaux TC
string   g_setupCtx="";         // strategie interne / famille / fallback qui a produit le signal
string   g_aiStatus="AI_INIT";
string   g_newsStatus="NEWS_INIT";
string   g_macroStatus="MACRO_INIT";
string   g_tcStatus="TC_INIT";
string   g_externalEvents="";
datetime g_lastBarTime=0;
int      g_autoMode=0;    // AUTO multi-regime : 0=CHoCH (tendance ET range-calme) / 1=range-extreme(MeanRev) / 3=volatilite(breakout)
int      g_closedStreak=0; // serie recente reelle: positif=gains, negatif=pertes
int      g_totalTradesOpened=0;
int      g_trendDir=0;          // +1 / -1 / 0 (derniere cassure)
int      g_lastSigDir=0;        // WHIPLASH (mesure) : direction du dernier signal decide
datetime g_lastSigBarTime=0;    // WHIPLASH (mesure) : heure de bougie du dernier signal decide
string   g_whiplashCtx="";      // WHIPLASH (mesure) : champ par-signal ajoute au Context via LogRow
double   g_tcLastBias=0.0;      // v2.15 (etape 1 plan de niveau) : dernier biais TC PARSE, conserve MEME si STALE (mesure fraicheur ; g_tcBias reste 0 sur stale pour le gate/sizing)
double   g_tcLastAgeH=-1.0;     // v2.15 : age du fichier bias en heures (-1 = fichier absent)
double   g_tvBias=0.0;          // v2.16 : note TradingView H1 [-1;+1] (fichier AI_TV_* ecrit par le VPS chaque heure ; 0 si absent/perime)
string   g_tvStatus="TV_INIT";  // v2.16 : TV_OK / TV_STALE / TV_MISSING / TV_INVALID
string   g_gateCtx="";          // v2.16 : gate_src=TC|TV|BOTH|- du signal courant (etiquette d'attribution, jointe au Context)
// --- PLANS D'ENTREE + ZONES (mesure seule, v2.12) ---
string   g_entryPlansCtx="";    // plans theoriques B/C + zone_retest/sig_gap_bars, appendes au Context sur OBS_SIGNAL uniquement
double   g_fvgZHi=0.0;          // borne haute du FVG le plus recent expose par ComputeSMCContext (0 si NONE)
double   g_fvgZLo=0.0;          // borne basse du FVG le plus recent (0 si NONE)
int      g_fvgDir=0;            // direction du FVG expose : +1 BULL / -1 BEAR / 0 NONE
struct ZoneRec { datetime sigTime; int dir; double zHi; double zLo; };
ZoneRec  g_zoneReg[10];         // registre circulaire des zones signalees (taille fixe 10, par instance)
int      g_zoneRegCount=0;      // nombre de zones valides dans le registre (max 10)
int      g_zoneRegNext=0;       // prochain slot d'ecriture du registre circulaire
datetime g_zoneLastSigBarTime=0; // heure de bougie du dernier OBS_SIGNAL (datetime dedie : g_lastSigBarTime du whiplash est deja mis a jour avant nous)

//====================================================================
// INIT / DEINIT
//====================================================================
int OnInit()
{
   g_symbol = (SymbolToTrade==""?_Symbol:SymbolToTrade);
   long mh=0; for(int i=0;i<StringLen(g_symbol);i++) mh=(mh*131+(long)StringGetCharacter(g_symbol,i))%1000000000;
   MagicNumber=(MagicBase!=0)?MagicBase:(ulong)(2000000000+mh);   // magic unique par paire si MagicBase=0 (1 .set universel)
   if(!SymbolSelect(g_symbol,true)){ Print("CHOCH|INIT_FAIL|SELECT"); return INIT_FAILED; }
   trade.SetExpertMagicNumber(MagicNumber);
   trade.SetDeviationInPoints(30);
   g_atrHandle = iATR(g_symbol,WorkTF,ATR_Period);
   if(g_atrHandle==INVALID_HANDLE){ Print("CHOCH|INIT_FAIL|ATR"); return INIT_FAILED; }
   g_emaHandle = iMA(g_symbol,WorkTF,50,0,MODE_EMA,PRICE_CLOSE);   // contexte (non bloquant)
   g_adxHandle = iADX(g_symbol,WorkTF,14);
   g_rsiHandle = iRSI(g_symbol,WorkTF,14,PRICE_CLOSE);
   g_emaM15 = iMA(g_symbol,PERIOD_M15,50,0,MODE_EMA,PRICE_CLOSE);  // SCORING multi-TF M15/H1/H4
   g_emaH1  = iMA(g_symbol,PERIOD_H1,50,0,MODE_EMA,PRICE_CLOSE);
   g_emaH4  = iMA(g_symbol,PERIOD_H4,50,0,MODE_EMA,PRICE_CLOSE);
   g_bbHandle = iBands(g_symbol,WorkTF,BB_Period,0,BB_Dev,PRICE_CLOSE);   // MEANREV (non bloquant)
   if(UseAlphaGoShadow){ g_alphaGoHandle = iCustom(g_symbol,WorkTF,"AlphaGo_v11T"); if(g_alphaGoHandle==INVALID_HANDLE) Print("CHOCH|ALPHAGO|handle KO -> shadow off pour ",g_symbol); }  // SHADOW log-only (jamais bloquant)
   if(IchimokuContextLog) g_ichiHandle = iIchimoku(g_symbol,WorkTF,9,26,52);   // MESURE Ichimoku (Phase 2, log-only, non bloquant)
   EnsureCSVHeader();
   if(EnablePortfolioCap) ReconcileLedger();  // purge les reservations orphelines (positions fermees / ancien format par symbole)
   long tm=AccountInfoInteger(ACCOUNT_TRADE_MODE);
   string tmStr=(tm==ACCOUNT_TRADE_MODE_DEMO?"DEMO":(tm==ACCOUNT_TRADE_MODE_CONTEST?"CONTEST":"REAL"));
   Print("CHOCH|ACCOUNT|login=",AccountInfoInteger(ACCOUNT_LOGIN)," server=",AccountInfoString(ACCOUNT_SERVER),
         " mode=",tmStr," bal=",DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE),2),
         " freeMargin=",DoubleToString(AccountInfoDouble(ACCOUNT_MARGIN_FREE),2),
         " -> ",(IsRealAccountBlocked()?"BLOQUE(observation seule)":"ORDRES AUTORISES"));
   Print("CHOCH|INIT_OK|sym=",g_symbol," TF=",EnumToString(WorkTF)," RR=",RiskReward," diag=",(DiagnosticOnly?"Y":"N")," exec_gate=",(ExecOnlyMeasuredEdge?"EDGE_ONLY":"OFF")," guards=",(ExecBlockStalePipelines?"S":"-"),(ExecMaxSpreadATRPct>0?"P":"-"),(MaxSimultaneousPositions>0?"C":"-")," exec_all=",(ExecuteEverything?"Y(shadow vide->tout execute)":"N")," ag_exec=",(AlphaGoCanExecute?"Y":"N")," tv_gate=",(ExecTVGate?"ON":"OFF"));
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason)
{
   if(g_atrHandle!=INVALID_HANDLE) IndicatorRelease(g_atrHandle);
   if(g_emaM15!=INVALID_HANDLE) IndicatorRelease(g_emaM15);
   if(g_emaH1!=INVALID_HANDLE) IndicatorRelease(g_emaH1);
   if(g_emaH4!=INVALID_HANDLE) IndicatorRelease(g_emaH4);
   if(g_bbHandle!=INVALID_HANDLE) IndicatorRelease(g_bbHandle);
   if(g_ema200H4!=INVALID_HANDLE) IndicatorRelease(g_ema200H4);
   if(g_alphaGoHandle!=INVALID_HANDLE) IndicatorRelease(g_alphaGoHandle);
   if(g_ichiHandle!=INVALID_HANDLE) IndicatorRelease(g_ichiHandle);
   Comment(""); Print("OMNI|DEINIT|reason=",reason," strat=",Strategy," trades=",g_totalTradesOpened);
}
double OnTester()
{
   double t=TesterStatistics(STAT_TRADES); if(t<20) return 0.0;
   double p=TesterStatistics(STAT_PROFIT), pf=TesterStatistics(STAT_PROFIT_FACTOR);
   double dd=TesterStatistics(STAT_EQUITY_DDREL_PERCENT);
   if(p<=0||pf<=0) return p;
   double ddPen=(dd>0)?MathMax(0.2,1.0-dd/20.0):1.0;
   return p*MathMin(pf,3.0)*ddPen*MathMin(1.0,t/50.0);
}

//====================================================================
// BOUCLE : decision a chaque bougie cloturee
//====================================================================
void ManageOpenPositions(){   // TP partiel + breakeven + trailing sur les positions ouvertes de cet EA
   if(IsRealAccountBlocked() || DiagnosticOnly) return;
   double atr[1]; if(CopyBuffer(g_atrHandle,0,1,1,atr)!=1 || atr[0]<=0) return; double a=atr[0];
   double R=SL_ATR_Multiplier*a; if(R<=0) return;
   int digits=(int)SymbolInfoInteger(g_symbol,SYMBOL_DIGITS);
   // GESTION INTELLIGENTE : decide une fois si on est en "tendance" (laisser courir) ou en "securiser"
   double adxb[1]; double adxv=0; if(g_adxHandle!=INVALID_HANDLE && CopyBuffer(g_adxHandle,0,1,1,adxb)==1) adxv=adxb[0];
   bool trending=(adxv>=IntelTrendADX) && (AIRiskMultiplier()>=1.0) && (NewsMultiplierSafe()<=1.0);  // tendance forte + IA calme + pas de news (Safe = news perimee -> 1.0, coherent avec le chemin d'entree)
   bool secure = (!IntelligentExits) || (!trending);   // mode securiser : partiel + breakeven
   bool runner = (!IntelligentExits) || ( trending);   // mode laisser courir : trailing
   for(int i=PositionsTotal()-1;i>=0;i--){
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=g_symbol || (ulong)PositionGetInteger(POSITION_MAGIC)!=MagicNumber) continue;
      int dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)?1:-1;
      double entry=PositionGetDouble(POSITION_PRICE_OPEN), sl=PositionGetDouble(POSITION_SL), tp=PositionGetDouble(POSITION_TP), vol=PositionGetDouble(POSITION_VOLUME);
      double px=(dir==1)?SymbolInfoDouble(g_symbol,SYMBOL_BID):SymbolInfoDouble(g_symbol,SYMBOL_ASK);
      double profitR=(dir==1)?(px-entry)/R:(entry-px)/R;
      // AICutLosers : l'IA coupe le perdant en regime dangereux. Quand DESACTIVE -> LOG-ONLY (mesure du contrefactuel en live) :
      // on trace "AI_WOULD_CUT" une seule fois par position puis on LAISSE COURIR jusqu'au SL/TP naturel, pour juger si couper aide.
      if(profitR<=-AICutLossR && AIRiskMultiplier()<=0.45){
         if(AICutLosers){
            if(trade.PositionClose(tk)){ LogRow("AI_CUT",dir,entry,sl,tp,vol,0,0,a); continue; }
         } else {
            string cutKey="AICUT."+IntegerToString((int)tk);
            if(!GlobalVariableCheck(cutKey)){ GlobalVariableSet(cutKey,profitR); LogRow("AI_WOULD_CUT",dir,entry,sl,tp,vol,0,0,a); }  // trace la decision, ne ferme pas
         }
      }
      string ptpKey="PTP."+IntegerToString((int)tk);
      if(UsePartialTP && secure && profitR>=PartialTP_R && !GlobalVariableCheck(ptpKey)){   // 1) TP PARTIEL (mode securiser)
         double step=SymbolInfoDouble(g_symbol,SYMBOL_VOLUME_STEP), minLot=SymbolInfoDouble(g_symbol,SYMBOL_VOLUME_MIN);
         double cv=vol*PartialTP_Pct/100.0; if(step>0) cv=MathFloor(cv/step)*step;
         if(cv>=minLot && vol-cv>=minLot && trade.PositionClosePartial(tk,cv)){ GlobalVariableSet(ptpKey,1); LogRow("PARTIAL_TP",dir,entry,sl,tp,cv,0,0,a); }
      }
      if(UseBreakeven && secure && profitR>=Breakeven_R && ((dir==1 && (sl<entry||sl==0.0)) || (dir==-1 && (sl>entry||sl==0.0)))){   // 2) BREAKEVEN (mode securiser)
         if(trade.PositionModify(tk,NormalizeDouble(entry,digits),tp)) LogRow("BREAKEVEN",dir,entry,entry,tp,vol,0,0,a);
      }
      if(UseTrailing && runner && profitR>=Trail_Start_R){   // 3) TRAILING (mode laisser courir ; notifie 1x)
         double nsl=(dir==1)?px-Trail_ATR*a:px+Trail_ATR*a; nsl=NormalizeDouble(nsl,digits);
         if((dir==1 && nsl>sl) || (dir==-1 && (nsl<sl||sl==0.0))){ if(trade.PositionModify(tk,nsl,tp)){
            string trlKey="TRL."+IntegerToString((int)tk);
            if(!GlobalVariableCheck(trlKey)){ GlobalVariableSet(trlKey,1); LogRow("TRAILING",dir,entry,nsl,tp,vol,0,0,a); } } }
      }
   }
}
bool KillSwitch(){   // ARRET D'URGENCE a distance : fichier Common CLOSE_ALL.txt contient 1 -> ferme tout, n'ouvre rien
   int h=FileOpen("CLOSE_ALL.txt",FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return false;
   string s=FileReadString(h); FileClose(h);
   return (StringToInteger(s)==1);
}
bool LegacyOff(){   // ARCHIVAGE v1 (decision utilisateur 19/07) : fichier Common LEGACY_OFF.txt = 1
   // -> le flux legacy passe en OBSERVATION PURE (signaux toujours detectes et JOURNALISES pour
   // la mesure shadow, mais plus AUCUN ordre legacy). Le moteur zone v2 n'est PAS concerne.
   // Reversible : supprimer le fichier ou mettre 0. Meme pattern que ZONE_LIVE/CLOSE_ALL
   // (insensible a la persistance des inputs par chart).
   int h=FileOpen("LEGACY_OFF.txt",FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return false;
   string s=FileReadString(h); FileClose(h);
   return (StringToInteger(s)==1);
}
bool IsTgManualMagic(ulong m){ return m>=4000000000 && m<4100000000; }  // trades MANUELS Telegram
void CloseAllMine(){
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(tk==0)continue;
      ulong m=(ulong)PositionGetInteger(POSITION_MAGIC);
      // ARRET D'URGENCE : positions legacy + trades MANUELS Telegram (fix revue 19/07 :
      // le kill-switch ignorait les positions du pont manuel).
      if(m==MagicNumber || IsTgManualMagic(m)) trade.PositionClose(tk); }
   // ARRET D'URGENCE : supprimer aussi les ordres LIMITE en attente (zone-based) — sinon ils survivent
   // au kill-switch et peuvent se remplir après. (fix review : CloseAllMine ne fermait que les positions)
   for(int i=OrdersTotal()-1;i>=0;i--){ ulong ot=OrderGetTicket(i); if(ot==0)continue;
      ulong m=(ulong)OrderGetInteger(ORDER_MAGIC);
      if(m==MagicNumber || IsTgManualMagic(m)) trade.OrderDelete(ot); }
}
void OnTick()
{
   if(KillSwitch()){
      if(UseZoneFeed) ZX_EmergencyCloseAllZone("REMOTE_KILL");
      CloseAllMine();
      return;
   }                                             // ARRET D'URGENCE (CLOSE_ALL.txt=1) : ferme tout + n'ouvre rien
   CheckGlobalSL();                              // PROTECTION GLOBALE (ferme tout si chute d'equite)
   { MqlDateTime t0; TimeToStruct(TimeCurrent(),t0); if(GlobalVariableCheck("HALT.DAY") && (int)GlobalVariableGet("HALT.DAY")!=t0.day_of_year) GlobalVariableDel("HALT.DAY"); }  // reset pause au nouveau jour
   // ZONE-BASED (méthode des cours) : bypass complet de l'ancien CHoCH-sur-clôture + de la gestion
   // trailing/partiel/BE (contredit FIX 1R). Les positions courent au SL/TP naturel. dry-run si DiagnosticOnly.
   // Appelé MÊME en halt : ZX_SyncOrders annule alors les pending zone (le halt ne doit pas laisser un
   // ordre limite résident se remplir). La pose de nouveaux ordres reste bloquée en halt/garde.
   if(UseZoneFeed){ OmniZoneExec_OnTick(); return; }
   ManageOpenPositions();                        // gestion des positions ouvertes (toujours active)
   if(GlobalHalted()) return;                    // en pause apres Global SL -> on ne rouvre rien aujourd'hui
   if(Strategy==5){   // AUTO MULTI-REGIME : volatilite->breakout / tendance->CHoCH / range-extreme->mean-rev / range-calme->CHoCH (ne JAMAIS attendre = frequence ++)
      double adxb[1]; double adxv=0; if(g_adxHandle!=INVALID_HANDLE && CopyBuffer(g_adxHandle,0,1,1,adxb)==1) adxv=adxb[0];
      if(IsVolatile())             g_autoMode=3;   // VOLATILITE -> breakout
      else if(adxv>=IntelTrendADX) g_autoMode=0;   // TENDANCE -> CHoCH
      else if(AtBandExtreme())     g_autoMode=1;   // RANGE + extreme -> mean-reversion
      else                         g_autoMode=0;   // RANGE calme -> CHoCH (capte les cassures, fini l'attente)
   }
   datetime t=iTime(g_symbol,WorkTF,0);
   if(t<=0 || t==g_lastBarTime) return;
   g_lastBarTime=t;
   ProcessClosedBar();
}

void ProcessClosedBar()
{
   g_ctx="";
   g_setupCtx="";
   ResetExternalStatus();
   if(EnablePortfolioCap) ReconcileLedger();   // auto-correctif : purge les reservations de risque orphelines a chaque bougie

   // Mode OBSERVATION (charte) : compte reel detecte OU DiagnosticOnly
   //  -> on DETECTE et on JOURNALISE le signal theorique, mais AUCUN ordre.
   //  Conforme CLAUDE.md : en reel, "journaliser les signaux theoriques" est AUTORISE,
   //  l'execution (ordre) est INTERDITE. Voir aussi le garde-fou redondant dans OpenTrade().
   bool observeOnly = (DiagnosticOnly || IsRealAccountBlocked() || LegacyOff());   // LEGACY_OFF : v1 archivee = observation pure

   // --- ROUTEUR MULTI-STRATEGIE (fusion CHoCH / Trend / MeanRev) ---
   int dir=0; double atr=0.0; string reason="";
   bool got=false, usedMeanRev=false;
   if(Strategy==1)      got=DetectTrend(dir, atr, reason);     // tendance Donchian (manuel)
   else if(Strategy==2){ got=DetectMeanRev(dir, atr, reason); usedMeanRev=got; } // retour a la moyenne (Bollinger+RSI)
   else if(Strategy==3) got=DetectScalp(dir, atr, reason);     // scalp momentum (mettre WorkTF en M5/M15)
   else if(Strategy==5)
   {
      if(g_autoMode==1){ got=DetectMeanRev(dir,atr,reason); usedMeanRev=got; }
      else if(g_autoMode==3) got=DetectTrend(dir,atr,reason);
      else got=DetectCHoCH(dir,atr,reason);

      if(!got && AutoFallbackSignals)
      {
         int fd=0; double fa=0.0; string fr="";
         if(DetectTrend(fd,fa,fr)){ got=true; dir=fd; atr=fa; reason="AUTO_FB_TREND_"+fr; usedMeanRev=false; }
         else if(DetectMeanRev(fd,fa,fr)){ got=true; dir=fd; atr=fa; reason="AUTO_FB_MEANREV_"+fr; usedMeanRev=true; }
         else if(DetectScalp(fd,fa,fr)){ got=true; dir=fd; atr=fa; reason="AUTO_FB_SCALP_"+fr; usedMeanRev=false; }
         else if(DetectCHoCH(fd,fa,fr)){ got=true; dir=fd; atr=fa; reason="AUTO_FB_CHOCH_"+fr; usedMeanRev=false; }
      }
   } // AUTO : extreme->meanrev, volatilite->breakout, sinon CHoCH
   else                 got=DetectCHoCH(dir, atr, reason);     // CHoCH (defaut)
   g_setupCtx=BuildSetupContext(reason,got,usedMeanRev);
   ComputeContext();   // snapshot technique pour l'IA (tendance/ADX/RSI), meme quand aucun signal n'est trouve
   // SHADOW->LIVE : si OMNI n'a rien mais AlphaGo a un signal sur la bougie cloturee, AlphaGo devient le signal executable
   if(!got && AlphaGoCanExecute && g_agSigActive){ got=true; dir=g_agSigDir; reason="ALPHAGO_LIVE"; g_setupCtx=BuildSetupContext(reason,true,false); if(atr<=0.0){ double aa[1]; if(CopyBuffer(g_atrHandle,0,1,1,aa)==1) atr=aa[0]; } }
   if(!got || dir==0){ g_ctx+=" no_signal_reason="+NoSignalReason()+" dec_status=NO_SIGNAL"; LogRow("NO_SIGNAL",0,0,0,0,0,0,0,atr); return; }
   if(SLPlansContextLog) g_ctx+=" "+SLPlansContext(dir,atr);   // MESURE Phase 2b : plans de SL candidats (signal confirme), log-only

   // SCORING MULTI-TF (M15/H1/H4) : si les timeframes se CONTREDISENT -> piege -> on ne prend pas (sauf mean-reversion)
   bool isMeanRev=usedMeanRev;
   if(MultiTFMode>0 && !isMeanRev && MultiTFScore(dir)<0){ LogRow("BLOCK_MTF_CONTRA",dir,0,0,0,0,0,0,atr); return; }

   // Filtre de confluence Order Block : UNIQUEMENT pour la strategie CHoCH (mesure validee sur EURUSD)
   if((Strategy==0 || (Strategy==5 && g_autoMode==0)) && RequireOBContext && OBAppliesHere() && !ComputeOBContext(dir)) { LogRow("BLOCK_NO_OB",dir,0,0,0,0,0,0,atr); return; }  // OB : symboles de OBApplySymbols (defaut EURUSD = actuel ; edge mesure EURUSD/EURJPY/XAU)

   if(observeOnly) { LogSignalObservation(dir, atr); return; }  // signal theorique seul, JAMAIS d'ordre

   // PORTE D'EXECUTION MESUREE (v2.13, bilan 14/07, decision utilisateur "tout ce qui marche") :
   // seuls TC aligne (PF 1.49, n=115) ET pas contre-biais H4 (toxique -0.20R/180) s'executent ;
   // tout signal hors segment RESTE journalise en OBS_SIGNAL -> la mesure continue sur TOUT le flux.
   // v2.16 (decision utilisateur 15/07) : 2e porte OR TradingView — CHAQUE trade est etiquete
   // gate_src=TC|TV|BOTH pour juger les deux flux SEPAREMENT (l'erreur a ne pas refaire, c'est
   // le melange sans etiquette, pas le test). Le veto contre-biais H4 s'applique aux deux portes.
   if(ExecOnlyMeasuredEdge && !ExecuteEverything){
      bool tcPass=MeasuredEdgePass(dir);
      bool tvPass=false;
      if(ExecTVGate && g_tvStatus=="TV_OK" && MathAbs(g_tvBias)>=ExecTVBiasMin && g_tvBias*dir>0.0){
         string hbTV=ComputeHTFBias();
         tvPass=!((hbTV=="UP" && dir<0) || (hbTV=="DOWN" && dir>0));
      }
      g_gateCtx=StringFormat("gate_src=%s",(tcPass&&tvPass?"BOTH":(tcPass?"TC":(tvPass?"TV":"-"))));
      if(!tcPass && !tvPass){ LogSignalObservation(dir, atr); return; }
   }

   // GARDES v2.15 (etape 2 du plan de niveau, EXECUTION seulement — l'observation OBS_SIGNAL continue) :
   // (a) pipeline degrade : news ET macro STALE = 0 gagnant/16 mesure (week-end crypto / pipeline mort)
   if(!ExecuteEverything && ExecBlockStalePipelines && g_newsStatus=="NEWS_STALE" && g_macroStatus=="MACRO_STALE")
      { MarkExternalEvent("EXEC_SKIP_STALE"); LogSignalObservation(dir, atr); return; }
   // (b) spread anormal : > X% de (2xATR) = avg -0.37R mesure (n=67, NZD/CHF/CAD dimanche-lundi)
   if(!ExecuteEverything && ExecMaxSpreadATRPct>0.0 && atr>0.0){
      MqlTick gTick;
      if(SymbolInfoTick(g_symbol,gTick) && (gTick.ask-gTick.bid) > (ExecMaxSpreadATRPct/100.0)*(2.0*atr))
         { MarkExternalEvent("EXEC_SKIP_SPREAD"); LogSignalObservation(dir, atr); return; }
   }
   // (c) plafond de positions total compte : 0 = illimite (decision utilisateur — on MESURE les clusters via acct_pos)
   if(!ExecuteEverything && MaxSimultaneousPositions>0 && PositionsTotal()>=MaxSimultaneousPositions)
      { MarkExternalEvent("EXEC_SKIP_CLUSTER"); LogSignalObservation(dir, atr); return; }

   if(CountPosOnSymbol() >= (ExecuteEverything?MeasureMaxPositionsPerSymbol:(OnePositionOnly?1:MaxPositionsPerSymbol))) { LogRow("BLOCK_POSITION_OPEN",dir,0,0,0,0,0,0,atr); return; }  // MODE MESURE : plafond elargi a MeasureMaxPositionsPerSymbol
   if(GetDailyLossPercent() >= (ExecuteEverything?MeasureMaxDailyLossPct:MaxDailyLossPercent)) { LogRow("BLOCK_DAILY_LOSS",dir,0,0,0,0,0,0,atr); return; }   // MODE MESURE : seuil elargi
   if(GetDrawdownPercent()  >= (ExecuteEverything?MeasureMaxDrawdownPct:MaxDrawdownPercent))  { LogRow("BLOCK_DRAWDOWN",dir,0,0,0,0,0,0,atr); return; }        // MODE MESURE : seuil elargi
   if(!ExecuteEverything && ConsecutiveLossPauseActive())                  { LogRow("BLOCK_LOSS_STREAK",dir,0,0,0,0,0,0,atr); return; }   // MODE MESURE : serie de pertes desactivee
   if(CountTradesToday()    >= (ExecuteEverything?MeasureMaxTradesPerDay:MaxTradesPerDay))     { LogRow("BLOCK_MAX_TRADES",dir,0,0,0,0,0,0,atr); return; }     // MODE MESURE : quasi illimite
   if(EnablePortfolioCap && AggregateOpenRiskPct()+RiskPercentBase > (ExecuteEverything?MeasureMaxAggRiskPct:MaxAggregateRiskPct)) { LogRow("BLOCK_EXPOSURE",dir,0,0,0,0,0,0,atr); return; }   // MODE MESURE : expo elargie
   if(!ExecuteEverything && StopWinDailyPct>0.0 && GetDailyProfitPercent()>=StopWinDailyPct) { LogRow("BLOCK_DAILY_TARGET",dir,0,0,0,0,0,0,atr); return; }        // MODE MESURE : StopWin desactive (ne pas couper la mesure)
   if(MaxCorrelatedPositions>0 && CountCorrelatedPositions()>=MaxCorrelatedPositions) { LogRow("BLOCK_CORRELATED",dir,0,0,0,0,0,0,atr); return; }  // GARDE Phase 3 : exposition correlee

   OpenTrade(dir, atr);
}

// v2.13 : segment "mesure gagnant" du bilan 14/07 (749 resolus) — TC aligne (|bias|>=seuil,
// meme sens, fichier frais) et JAMAIS contre le biais H4 (EMA200 H4). NA/FLAT ne bloquent pas.
bool MeasuredEdgePass(int dir)
{
   if(g_tcStatus!="TC_OK") return false;                          // TC absent/perime/invalide -> pas d'execution
   if(MathAbs(g_tcBias)<ExecTCBiasMin) return false;              // TC sans opinion -> pas d'execution
   if(g_tcBias*dir<=0.0) return false;                            // TC contre le sens -> jamais (PF 0.42 mesure)
   string hb=ComputeHTFBias();
   if((hb=="UP" && dir<0) || (hb=="DOWN" && dir>0)) return false; // contre-biais H4 : -0.20R/trade mesure (n=180)
   return true;
}

string SetupFamily(string reason,bool got,bool usedMeanRev)
{
   if(!got) return "NONE";
   if(usedMeanRev || StringFind(reason,"MEANREV")>=0) return "MEANREV";
   if(StringFind(reason,"SCALP")>=0) return "SCALP";
   if(StringFind(reason,"TREND")>=0) return "TREND";
   if(StringFind(reason,"CHOCH")>=0) return "CHOCH";
   return "OTHER";
}

string BuildSetupContext(string reason,bool got,bool usedMeanRev)
{
   string family=SetupFamily(reason,got,usedMeanRev);
   string autoFb=(StringFind(reason,"AUTO_FB_")>=0?"Y":"N");
   string r=(reason==""?"NONE":reason);
   return StringFormat("setup_family=%s setup_reason=%s strategy_mode=%d auto_mode=%d auto_fb=%s meanrev=%s mtf_mode=%d",
      family,r,Strategy,g_autoMode,autoFb,(usedMeanRev?"Y":"N"),MultiTFMode);
}

//====================================================================
// DETECTION CHoCH (sur bougie cloturee shift 1 ; swings confirmes)
//====================================================================
bool DetectCHoCH(int &dirOut, double &atrOut, string &reasonOut)
{
   dirOut=0; atrOut=0; reasonOut="";
   int needed = 50 + Swing_Left_Bars + Swing_Right_Bars + ATR_Period;
   if(Bars(g_symbol,WorkTF) < needed) return false;

   double a[1]; if(CopyBuffer(g_atrHandle,0,1,1,a)!=1) return false;
   double atr=a[0]; if(atr<=0.0 || atr/_Point < ATR_Min_Points) return false;
   atrOut=atr;
   double buf=BOS_BufferATR*atr;
   double c1=iClose(g_symbol,WorkTF,1);

   double lastHigh,prevHigh,lastLow,prevLow;
   bool okH=FindLastTwoSwingHighs(lastHigh,prevHigh);
   bool okL=FindLastTwoSwingLows(lastLow,prevLow);

   int choch=0;
   if(okH && c1 > lastHigh + buf)
   {
      if(g_trendDir < 0) { choch=1; reasonOut="CHOCH_UP"; }   // cassure haussiere contre tendance baissiere
      g_trendDir=1;
   }
   else if(okL && c1 < lastLow - buf)
   {
      if(g_trendDir > 0) { choch=-1; reasonOut="CHOCH_DN"; }  // cassure baissiere contre tendance haussiere
      g_trendDir=-1;
   }
   dirOut=choch;
   return (choch!=0);
}
//==================== STRATEGIE TREND (breakout Donchian) ====================
bool DetectTrend(int &dirOut,double &atrOut,string &reasonOut){
   double a[1]; if(CopyBuffer(g_atrHandle,0,1,1,a)!=1) return false; atrOut=a[0]; if(atrOut<=0) return false;
   double hh=-DBL_MAX, ll=DBL_MAX;
   for(int i=2;i<=Donchian_Period+1;i++){ double h=iHigh(g_symbol,WorkTF,i),l=iLow(g_symbol,WorkTF,i); if(h>hh)hh=h; if(l<ll)ll=l; }
   double c1=iClose(g_symbol,WorkTF,1); int dir=0;
   if(c1>hh) dir=1; else if(c1<ll) dir=-1;
   if(dir==0) return false;
   double ema[1]; if(g_emaHandle!=INVALID_HANDLE && CopyBuffer(g_emaHandle,0,1,1,ema)==1){ if(dir==1&&c1<ema[0])return false; if(dir==-1&&c1>ema[0])return false; } // filtre tendance
   dirOut=dir; reasonOut="TREND_BREAKOUT"; return true;
}
//==================== STRATEGIE MEAN-REVERSION (fade Bollinger+RSI) ====================
bool DetectMeanRev(int &dirOut,double &atrOut,string &reasonOut){
   double a[1]; if(CopyBuffer(g_atrHandle,0,1,1,a)!=1) return false; atrOut=a[0]; if(atrOut<=0) return false;
   if(g_bbHandle==INVALID_HANDLE) return false;
   double up[1],lo[1],rs[1];
   if(CopyBuffer(g_bbHandle,1,1,1,up)!=1) return false;   // buffer 1 = bande haute
   if(CopyBuffer(g_bbHandle,2,1,1,lo)!=1) return false;   // buffer 2 = bande basse
   if(g_rsiHandle==INVALID_HANDLE || CopyBuffer(g_rsiHandle,0,1,1,rs)!=1) return false;
   double c1=iClose(g_symbol,WorkTF,1); int dir=0;
   if(c1>up[0] && rs[0]>=RSI_Sell) dir=-1;        // extreme haut -> SELL (fade)
   else if(c1<lo[0] && rs[0]<=RSI_Buy) dir=1;     // extreme bas  -> BUY (fade)
   if(dir==0) return false;
   dirOut=dir; reasonOut="MEANREV_FADE"; return true;
}
bool AtBandExtreme(){   // AUTO : le prix est-il a un extreme de Bollinger ? (condition du mode mean-reversion)
   if(g_bbHandle==INVALID_HANDLE) return false;
   double up[1],lo[1]; if(CopyBuffer(g_bbHandle,1,1,1,up)!=1 || CopyBuffer(g_bbHandle,2,1,1,lo)!=1) return false;
   double c1=iClose(g_symbol,WorkTF,1);
   return (c1>up[0] || c1<lo[0]);
}
//==================== STRATEGIE SCALP (bougie momentum, mettre WorkTF en M5/M15) ====================
bool DetectScalp(int &dirOut,double &atrOut,string &reasonOut){
   double a[1]; if(CopyBuffer(g_atrHandle,0,1,1,a)!=1) return false; atrOut=a[0]; if(atrOut<=0) return false;
   double o=iOpen(g_symbol,WorkTF,1),c=iClose(g_symbol,WorkTF,1),h=iHigh(g_symbol,WorkTF,1),l=iLow(g_symbol,WorkTF,1);
   double rng=h-l; if(rng<=0) return false;
   if(MathAbs(c-o) < ScalpBodyFrac*rng) return false;   // exige une bougie a gros corps (momentum)
   int dir=(c>o)?1:-1;
   double ema[1]; if(g_emaHandle!=INVALID_HANDLE && CopyBuffer(g_emaHandle,0,1,1,ema)==1){ if(dir==1&&c<ema[0])return false; if(dir==-1&&c>ema[0])return false; } // sens tendance
   dirOut=dir; reasonOut="SCALP_MOMENTUM"; return true;
}
//==================== GRID retiré (code mort supprimé 2026-06-26 : mesuré ruineux, jamais appelé) ====================

//====================================================================
// OUVERTURE (risque FIXE + marge verifiee)
//====================================================================
void OpenTrade(int dir, double atr)
{
   UpdateWhiplashContext(dir);   // MESURE whiplash (aucun effet sur la decision)
   // GARDE-FOU REDONDANT (defense en profondeur) : aucun ordre ne peut JAMAIS partir
   // sur un compte reel, meme si la logique amont changeait. Charte = journalisation seule.
   if(IsRealAccountBlocked()){ LogSignalObservation(dir, atr); return; }

   // MULTI-REGIME (sur signal IA RISK_OFF = multiplicateur bas) : a OBSERVER en live malgre l'echec backtest
   if(RegimeMode>0 && AIRiskMultiplier()<=0.45){
      if(RegimeMode==1){ LogRow("REGIME_PAUSE",dir,0,0,0,0,0,0,atr); return; }   // pause en crise detectee par l'IA
      if(RegimeMode==2) dir=-dir;                                                // inversion EXPERIMENTALE (sell sur cassure haussiere en risk-off)
   }

   ENUM_ORDER_TYPE ot=(dir==1)?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   MqlTick tick; if(!SymbolInfoTick(g_symbol,tick)){ LogRow("NO_TICK",dir,0,0,0,0,0,0,atr); return; }
   int digits=(int)SymbolInfoInteger(g_symbol,SYMBOL_DIGITS);
   double spread=(tick.ask-tick.bid)/_Point;
   double R=SL_ATR_Multiplier*atr;
   if(R<=0.0){ LogRow("INVALID_R",dir,0,0,0,0,0,spread,atr); return; }

   double entry = (dir==1)?tick.ask:tick.bid;
   double sl    = (dir==1)?(entry-R):(entry+R);
   double tp    = (dir==1)?(entry+RiskReward*R):(entry-RiskReward*R);
   entry=NormalizeDouble(entry,digits); sl=NormalizeDouble(sl,digits); tp=NormalizeDouble(tp,digits);

   if(MaxSpreadPoints>0.0 && spread>MaxSpreadPoints){ LogRow("SPREAD_TOO_HIGH",dir,entry,sl,tp,0,0,spread,atr); return; }

   double lot, riskPct, margin;
   if(!CalculateLot(ot,entry,sl,R,lot,riskPct,margin)){ LogRow("LOT_OR_MARGIN",dir,entry,sl,tp,0,riskPct,spread,atr); return; }
   if(EnablePortfolioCap && AggregateOpenRiskPct()+riskPct > (ExecuteEverything?MeasureMaxAggRiskPct:MaxAggregateRiskPct)){ LogRow("BLOCK_EXPOSURE",dir,entry,sl,tp,0,riskPct,spread,atr); return; }  // cap sur le risque effectif (mode mesure : elargi, coherent avec le pre-gate)

   if(DiagnosticOnly){ LogRow("DIAG_NO_ORDER",dir,entry,sl,tp,lot,riskPct,spread,atr); return; }

   // Reservation du risque APRES envoi, clee par TICKET de position -> AggregateOpenRiskPct somme
   // CORRECTEMENT toutes les positions (fix du sous-comptage en multi-positions/paire). Course inter-EA
   // negligeable ici (magic par symbole, 1 EA/symbole).
   string comment=StringFormat("CHOCH %s", (dir==1?"BUY":"SELL"));
   bool sent=(dir==1)?trade.Buy(lot,g_symbol,0.0,sl,tp,comment):trade.Sell(lot,g_symbol,0.0,sl,tp,comment);
   if(!sent){ LogRow("ORDER_FAIL_"+IntegerToString((int)trade.ResultRetcode()),dir,entry,sl,tp,lot,riskPct,spread,atr); return; }
   g_totalTradesOpened++;
   ulong _pid=0; { ulong _d=trade.ResultDeal(); if(_d>0 && HistoryDealSelect(_d)) _pid=(ulong)HistoryDealGetInteger(_d,DEAL_POSITION_ID); }
   string pk=(_pid>0?IntegerToString((long)_pid):g_symbol);
   if(EnablePortfolioCap && _pid>0) GlobalVariableSet(RiskLedgerPrefix+IntegerToString((long)_pid), riskPct);   // registre clee par TICKET pleine largeur (agregat exact en multi-positions)
   if(ExitCFContextLog){ double ir=MathAbs(entry-sl); GlobalVariableSet("OF_IR."+pk,ir>0?ir:_Point); GlobalVariableSet("OF_IEP."+pk,entry); GlobalVariableSet("OF_IET."+pk,(double)TimeCurrent()); GlobalVariableSet("OF_IDIR."+pk,(double)dir); }  // Phase 2b : contrefactuel par TICKET
   LogRow((dir==1?"ENTER_BUY":"ENTER_SELL"),dir,entry,sl,tp,lot,riskPct,spread,atr);
}

//====================================================================
// CONTEXTE ORDER BLOCK (replique exacte de ctxOB de EA_RESEARCH_PATTERNS_H4)
// OB = derniere bougie opposee a dir dans shift 2..(1+OB_ScanBars) avant la bougie
// d'entree ; ctxOB = la bougie d'entree (shift 1) chevauche cette zone [obLow, obHigh].
// (g_obDir==dir est toujours vrai au bar de cassure -> condition implicite.)
//====================================================================
// Surcharge MESURE : meme logique, expose en plus le shift de la bougie OB (obBarIndex, -1 si aucun OB valide).
// La semantique de retour est STRICTEMENT identique a l'appel de decision (RequireOBContext).
bool ComputeOBContext(int dir,int &obBarIndex)
{
   obBarIndex=-1;
   double obLow=0.0, obHigh=0.0; bool valid=false; int obShift=-1;
   for(int s=2; s<=1+OB_ScanBars; s++)
   {
      double os=iOpen(g_symbol,WorkTF,s), cs=iClose(g_symbol,WorkTF,s);
      bool opposite=(dir==1)?(cs<os):(cs>os);   // cassure haussiere -> derniere bougie baissiere, et inversement
      if(opposite){ obLow=iLow(g_symbol,WorkTF,s); obHigh=iHigh(g_symbol,WorkTF,s); obShift=s; valid=true; break; }
   }
   if(!valid) return false;
   double h1=iHigh(g_symbol,WorkTF,1), l1=iLow(g_symbol,WorkTF,1);
   bool ok=(h1>=obLow && l1<=obHigh);
   if(ok) obBarIndex=obShift;
   return ok;
}
bool ComputeOBContext(int dir)
{
   int dummy=-1;
   return ComputeOBContext(dir,dummy);
}

//====================================================================
// WHIPLASH (MESURE seule) : flip de direction rapide entre deux signaux
// Appele a chaque signal decide avec une direction (OBS_SIGNAL et OpenTrade).
// Idempotent par bougie (OpenTrade bloque -> LogSignalObservation ne recompte pas).
// Aucun blocage, aucun effet sur la decision : journalisation uniquement.
//====================================================================
void UpdateWhiplashContext(int dir)
{
   if(dir==0) return;
   datetime barTime=g_lastBarTime;
   if(barTime<=0) barTime=iTime(g_symbol,WorkTF,0);
   if(barTime==g_lastSigBarTime && dir==g_lastSigDir) return;   // deja calcule pour ce signal sur cette bougie
   bool flip=(g_lastSigDir!=0 && dir!=g_lastSigDir);
   int barsSince=0;
   int ps=PeriodSeconds(WorkTF);
   if(g_lastSigBarTime>0 && ps>0 && barTime>g_lastSigBarTime) barsSince=(int)(((long)barTime-(long)g_lastSigBarTime)/ps);
   bool whiplash=(flip && barsSince<=3);
   if(WhiplashContextLog)
      g_whiplashCtx=StringFormat("whiplash=%s flip_bars=%d",(whiplash?"Y":"N"),(flip?barsSince:0));
   g_lastSigDir=dir;
   g_lastSigBarTime=barTime;
}

//====================================================================
// PLANS D'ENTREE THEORIQUES B/C (MESURE seule, v2.12)
// Pullback ATR depuis l'entree A : BUY -> en-dessous, SELL -> au-dessus.
// SL_X = planX_entry -+ SL_ATR_Multiplier*ATR (meme cote que le SL A) ;
// TP_X = planX_entry +- RiskReward*(distance SL_X). Meme ATR que le plan A.
// AUCUN ordre (ni marche ni pending) : journalisation Context uniquement,
// resolution offline (shadow_outcomes). Prix formates avec les digits du symbole.
//====================================================================
string BuildEntryPlansContext(int dir,double entry,double atr)
{
   int digits=(int)SymbolInfoInteger(g_symbol,SYMBOL_DIGITS);
   double slDist=SL_ATR_Multiplier*atr;
   double bEntry=(dir==1)?(entry-PullbackATR_B*atr):(entry+PullbackATR_B*atr);
   double cEntry=(dir==1)?(entry-PullbackATR_C*atr):(entry+PullbackATR_C*atr);
   double dEntry=(dir==1)?(entry+BreakoutATR_D*atr):(entry-BreakoutATR_D*atr);   // v2.14 : STOP en cassure, miroir du plan B
   double bSL=(dir==1)?(bEntry-slDist):(bEntry+slDist);
   double cSL=(dir==1)?(cEntry-slDist):(cEntry+slDist);
   double dSL=(dir==1)?(dEntry-slDist):(dEntry+slDist);
   double bTP=(dir==1)?(bEntry+RiskReward*slDist):(bEntry-RiskReward*slDist);
   double cTP=(dir==1)?(cEntry+RiskReward*slDist):(cEntry-RiskReward*slDist);
   double dTP=(dir==1)?(dEntry+RiskReward*slDist):(dEntry-RiskReward*slDist);
   return StringFormat("planB_entry=%s planB_sl=%s planB_tp=%s planC_entry=%s planC_sl=%s planC_tp=%s planD_entry=%s planD_sl=%s planD_tp=%s plan_exp=%d",
      DoubleToString(NormalizeDouble(bEntry,digits),digits),
      DoubleToString(NormalizeDouble(bSL,digits),digits),
      DoubleToString(NormalizeDouble(bTP,digits),digits),
      DoubleToString(NormalizeDouble(cEntry,digits),digits),
      DoubleToString(NormalizeDouble(cSL,digits),digits),
      DoubleToString(NormalizeDouble(cTP,digits),digits),
      DoubleToString(NormalizeDouble(dEntry,digits),digits),
      DoubleToString(NormalizeDouble(dSL,digits),digits),
      DoubleToString(NormalizeDouble(dTP,digits),digits),
      PlanExpiryBars);
}

//====================================================================
// MEMOIRE DES ZONES (MESURE seule, v2.12) : registre circulaire (10)
// des zones signalees par cette instance. Zone courante = zone FVG exposee
// par ComputeSMCContext si direction compatible avec dir, SINON [low,high]
// de la bougie signal (shift 1, cloturee). zone_retest=Y si intersection
// non vide avec une zone du registre. sig_gap_bars = bougies depuis le
// dernier OBS_SIGNAL de l'instance (0 si premier). Aucun blocage.
//====================================================================
string BuildZoneRegistryContext(int dir)
{
   double zHi=0.0, zLo=0.0;
   if(g_fvgDir!=0 && g_fvgDir==dir && g_fvgZHi>g_fvgZLo){ zHi=g_fvgZHi; zLo=g_fvgZLo; }   // zone FVG compatible avec la direction du signal
   else { zHi=iHigh(g_symbol,WorkTF,1); zLo=iLow(g_symbol,WorkTF,1); }              // fallback : range de la bougie signal cloturee
   datetime barTime=g_lastBarTime;
   if(barTime<=0) barTime=iTime(g_symbol,WorkTF,0);
   string retest="N";
   if(zHi>0.0 && zLo>0.0){
      for(int i=0;i<g_zoneRegCount;i++){
         if(g_zoneReg[i].zHi<=0.0) continue;
         if(zLo<=g_zoneReg[i].zHi && zHi>=g_zoneReg[i].zLo){ retest="Y"; break; }         // chevauchement = intersection non vide
      }
   }
   int gapBars=0;
   int ps=PeriodSeconds(WorkTF);
   if(g_zoneLastSigBarTime>0 && ps>0 && barTime>g_zoneLastSigBarTime) gapBars=(int)(((long)barTime-(long)g_zoneLastSigBarTime)/ps);
   g_zoneLastSigBarTime=barTime;
   if(zHi>0.0 && zLo>0.0){                                                                // pousser la zone courante APRES le test de retest
      g_zoneReg[g_zoneRegNext].sigTime=barTime;
      g_zoneReg[g_zoneRegNext].dir=dir;
      g_zoneReg[g_zoneRegNext].zHi=zHi;
      g_zoneReg[g_zoneRegNext].zLo=zLo;
      g_zoneRegNext=(g_zoneRegNext+1)%10;
      if(g_zoneRegCount<10) g_zoneRegCount++;
   }
   return StringFormat("zone_retest=%s sig_gap_bars=%d",retest,gapBars);
}

//====================================================================
// OBSERVATION (charte) : journalise le signal THEORIQUE, AUCUN ordre
//====================================================================
void LogSignalObservation(int dir, double atr)
{
   UpdateWhiplashContext(dir);   // MESURE whiplash (aucun effet sur la decision)
   MqlTick tick; if(!SymbolInfoTick(g_symbol,tick)){ LogRow("OBS_NO_TICK",dir,0,0,0,0,0,0,atr); return; }
   int digits=(int)SymbolInfoInteger(g_symbol,SYMBOL_DIGITS);
   double spread=(tick.ask-tick.bid)/_Point;
   double R=SL_ATR_Multiplier*atr;
   if(R<=0.0){ LogRow("OBS_INVALID_R",dir,0,0,0,0,0,spread,atr); return; }
   double entry=(dir==1)?tick.ask:tick.bid;
   double sl   =(dir==1)?(entry-R):(entry+R);
   double tp   =(dir==1)?(entry+RiskReward*R):(entry-RiskReward*R);
   entry=NormalizeDouble(entry,digits); sl=NormalizeDouble(sl,digits); tp=NormalizeDouble(tp,digits);

   ApplyTCShadowPlan(dir,atr,entry,sl,tp);

   double planR=MathAbs(entry-sl);
   if(planR<=0.0){ LogRow("OBS_INVALID_PLAN",dir,entry,sl,tp,0,0,spread,atr); return; }
   ENUM_ORDER_TYPE ot=(dir==1)?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   double lot=0.0,riskPct=0.0,margin=0.0;
   if(!CalculateLot(ot,entry,sl,planR,lot,riskPct,margin)){
      LogRow("OBS_LOT_OR_MARGIN",dir,entry,sl,tp,0,riskPct,spread,atr);
      return;
   }
   // MESURE v2.12 : plans theoriques B/C + memoire des zones, shadow uniquement (jamais dans OpenTrade)
   g_entryPlansCtx="";
   if(EntryPlansContextLog) g_entryPlansCtx=BuildEntryPlansContext(dir,entry,atr);
   if(ZoneRegistryLog){
      string zctx=BuildZoneRegistryContext(dir);
      g_entryPlansCtx=(g_entryPlansCtx==""?zctx:g_entryPlansCtx+" "+zctx);
   }
   LogRow("OBS_SIGNAL",dir,entry,sl,tp,lot,riskPct,spread,atr);
}

//====================================================================
// RISQUE / LOT (FIXE) + MARGE
//====================================================================
bool CalculateLot(ENUM_ORDER_TYPE ot,double entry,double sl,double R,double &lotOut,double &riskPctOut,double &marginOut)
{
   lotOut=0;riskPctOut=0;marginOut=0;
   double base=GetRiskBaseCapital();
   double rawRisk=RiskPercentBase;
   double guardM=EquityGuardMultiplier();
   double aiM=AIRiskMultiplier();
   double newsM=NewsMultiplierSafe();
   double streakM=StreakMult();
   double macroM=MacroMultiplier();
   int sdir=(ot==ORDER_TYPE_BUY)?1:-1;
   double mtfM=MultiTFConfMultiplier(sdir);
   double tcM=TCConfMultiplierSafe(sdir);
   double ofM=OFCryptoMultiplier(sdir);   // OF->OMNI : confluence Order Flow sur le sizing crypto (1.0 ailleurs)
   double riskBeforeConfirm=rawRisk*guardM*aiM*newsM*mtfM*streakM*macroM*tcM*ofM;
   double riskDefensive=DefensiveRisk(rawRisk,guardM,aiM,newsM,mtfM,streakM,macroM,tcM);
   double riskPct=riskBeforeConfirm;
   bool strictGreen=StrictAmplifyGreen(sdir,guardM,aiM,newsM,mtfM,streakM,macroM,tcM);
   bool confirmCapped=false;
   bool strictCapped=false;
   bool maxCapped=false;

   if(!strictGreen && riskPct>riskDefensive){
      riskPct=riskDefensive;
      strictCapped=true;
   }
   if(AmplifyNeedsConfirm && riskPct>riskDefensive && !DirectionConfirmed(sdir)){
      riskPct=riskDefensive;
      confirmCapped=true;
   }
   if(riskPct>RiskPercentMax){
      riskPct=RiskPercentMax;
      maxCapped=true;
   }

   double minLot=SymbolInfoDouble(g_symbol,SYMBOL_VOLUME_MIN),maxLot=SymbolInfoDouble(g_symbol,SYMBOL_VOLUME_MAX),step=SymbolInfoDouble(g_symbol,SYMBOL_VOLUME_STEP);
   double tickVal=SymbolInfoDouble(g_symbol,SYMBOL_TRADE_TICK_VALUE),tickSz=SymbolInfoDouble(g_symbol,SYMBOL_TRADE_TICK_SIZE);
   if(base<=0||riskPct<=0||R<=0||minLot<=0||step<=0) return false;

   double lossPerLot=0,pc=0;
   if(OrderCalcProfit(ot,g_symbol,1.0,entry,sl,pc)) lossPerLot=MathAbs(pc);
   if(lossPerLot<=0){ if(tickSz<=0||tickVal<=0) return false; lossPerLot=(R/tickSz)*tickVal; }
   if(lossPerLot<=0) return false;

   double reqRiskMinLot=lossPerLot*minLot;
   if(BoostRiskToMinLot && guardM>=1.0 && aiM>=1.0 && (!StrictAmplifyAllGreen || strictGreen)){
      double need=reqRiskMinLot/base*100.0;
      if(need>riskPct && need<=RiskPercentMax) riskPct=need;
   }
   if(riskPct>RiskPercentMax){
      riskPct=RiskPercentMax;
      maxCapped=true;
   }

   g_riskCtx=StringFormat("risk_raw=%.2f risk_pre=%.2f risk_def=%.2f risk_final=%.2f risk_cap=%.2f mult_guard=%.2f mult_ai=%.2f mult_news=%.2f mult_mtf=%.2f mult_streak=%.2f streak=%d mult_macro=%.2f mult_tc=%.2f strict_cap=%s confirm_cap=%s max_cap=%s ext=%s/%s/%s/%s events=%s",
      rawRisk,riskBeforeConfirm,riskDefensive,riskPct,RiskPercentMax,guardM,aiM,newsM,mtfM,streakM,g_closedStreak,macroM,tcM,
      (strictCapped?"Y":"N"),(confirmCapped?"Y":"N"),(maxCapped?"Y":"N"),g_aiStatus,g_newsStatus,g_macroStatus,g_tcStatus,(g_externalEvents==""?"-":g_externalEvents));
   if(strictCapped || confirmCapped || maxCapped){
      Print("OMNI|RISK_CAP|",g_riskCtx);
   }

   double lotCalc=base*(riskPct/100.0)/lossPerLot;
   if(lotCalc<minLot) return false;
   double finalLot=MathMin(lotCalc,maxLot); finalLot=FloorToStep(finalLot,step);
   if(finalLot<minLot) return false;

   double margin=0;
   if(OrderCalcMargin(ot,g_symbol,finalLot,entry,margin))
   {
      double freeM=AccountInfoDouble(ACCOUNT_MARGIN_FREE);
      if(margin>freeM) return false;
   }
   marginOut=margin; lotOut=finalLot; riskPctOut=riskPct;
   return true;
}

double DefensiveMult(double m)
{
   if(m<0.0) return 0.0;
   return MathMin(m,1.0);
}

double DefensiveRisk(double rawRisk,double guardM,double aiM,double newsM,double mtfM,double streakM,double macroM,double tcM)
{
   return rawRisk*DefensiveMult(guardM)*DefensiveMult(aiM)*DefensiveMult(newsM)*DefensiveMult(mtfM)*DefensiveMult(streakM)*DefensiveMult(macroM)*DefensiveMult(tcM);
}

bool StrictAmplifyGreen(int dir,double guardM,double aiM,double newsM,double mtfM,double streakM,double macroM,double tcM)
{
   if(!StrictAmplifyAllGreen) return true;
   if(dir==0) return false;
   if(EquityGuard && guardM<1.0) return false;
   if(UseAIRisk && !(g_aiStatus=="AI_OK" || g_aiStatus=="AI_EMBEDDED")) return false;
   if(UseAIRisk && aiM<1.0) return false;
   if(NewsSizing && g_newsStatus!="NEWS_OK") return false;
   if(NewsSizing && newsM<1.0) return false;
   if(UseMacro && g_macroStatus!="MACRO_OK") return false;
   if(UseMacro && macroM<1.0) return false;
   if(UseTCConfluence){
      if(g_tcStatus!="TC_OK") return false;
      if(g_tcBias*dir < AmplifyConfirmTCMin) return false;
      if(tcM<1.0) return false;
   }
   if(MultiTFMode>0 && mtfM<1.0) return false;
   if(UseStreakSizing && streakM<1.0) return false;
   return true;
}

bool CalculateLotLegacyUnused(ENUM_ORDER_TYPE ot,double entry,double sl,double R,double &lotOut,double &riskPctOut,double &marginOut){ return CalculateLot(ot,entry,sl,R,lotOut,riskPctOut,marginOut); }
bool CalculateLotLegacyCodeUnused(ENUM_ORDER_TYPE ot,double entry,double sl,double R,double &lotOut,double &riskPctOut,double &marginOut)
{
   return CalculateLot(ot,entry,sl,R,lotOut,riskPctOut,marginOut);
   lotOut=0;riskPctOut=0;marginOut=0;
   double base=GetRiskBaseCapital();
   double rawRisk=RiskPercentBase;
   double guardM=EquityGuardMultiplier();          // LE GARDIEN : x1 / x0.5 / x0.25 selon le drawdown d'equite
   double aiM=AIRiskMultiplier();                   // L'IA MACRO : x1.0 / 0.7 / 0.4 selon le regime du jour
   int sdir=(ot==ORDER_TYPE_BUY)?1:-1;
   double riskPct=RiskPercentBase*guardM*aiM*NewsMultiplier()*MultiTFConfMultiplier(sdir)*StreakMult()*MacroMultiplier()*TCConfMultiplier(sdir); // base x Gardien x IA x News x MultiTF x Serie x MACRO x TC (TC=1.0 tant que UseTCConfluence=false)
   if(AmplifyNeedsConfirm && riskPct > RiskPercentBase && !DirectionConfirmed(sdir)) riskPct=RiskPercentBase;  // #2 : pas de GROSSISSEMENT de lot sans confirmation de direction (TC d'accord OU 3 TF alignés)
   double minLot=SymbolInfoDouble(g_symbol,SYMBOL_VOLUME_MIN),maxLot=SymbolInfoDouble(g_symbol,SYMBOL_VOLUME_MAX),step=SymbolInfoDouble(g_symbol,SYMBOL_VOLUME_STEP);
   double tickVal=SymbolInfoDouble(g_symbol,SYMBOL_TRADE_TICK_VALUE),tickSz=SymbolInfoDouble(g_symbol,SYMBOL_TRADE_TICK_SIZE);
   if(base<=0||riskPct<=0||R<=0||minLot<=0||step<=0) return false;

   double lossPerLot=0,pc=0;
   if(OrderCalcProfit(ot,g_symbol,1.0,entry,sl,pc)) lossPerLot=MathAbs(pc);
   if(lossPerLot<=0){ if(tickSz<=0||tickVal<=0) return false; lossPerLot=(R/tickSz)*tickVal; }
   if(lossPerLot<=0) return false;

   double reqRiskMinLot=lossPerLot*minLot;
   if(BoostRiskToMinLot && guardM>=1.0 && aiM>=1.0){ double need=reqRiskMinLot/base*100.0; if(need>riskPct && need<=RiskPercentMax) riskPct=need; }  // GARDIEN + IA priment : pas de boost min-lot en danger (on saute plutot que forcer)
   double lotCalc=base*(riskPct/100.0)/lossPerLot;
   if(lotCalc<minLot) return false;
   double finalLot=MathMin(lotCalc,maxLot); finalLot=FloorToStep(finalLot,step);
   if(finalLot<minLot) return false;

   double margin=0;
   if(OrderCalcMargin(ot,g_symbol,finalLot,entry,margin))
   {
      double freeM=AccountInfoDouble(ACCOUNT_MARGIN_FREE);
      if(margin>freeM) return false;
   }
   marginOut=margin; lotOut=finalLot; riskPctOut=riskPct;
   return true;
}
double FloorToStep(double v,double step){ if(step<=0) return v; return NormalizeDouble(MathFloor(v/step)*step,VolumeDigits(step)); }
int VolumeDigits(double step){ if(step<=0) return 2; int d=0; double x=step; while(d<8&&MathAbs(x-MathRound(x))>1e-8){x*=10;d++;} return d; }
double GetRiskBaseCapital(){ double b=AccountInfoDouble(ACCOUNT_BALANCE); if(b<=0) b=AccountInfoDouble(ACCOUNT_EQUITY); return b; }
void ResetExternalStatus()
{
   g_riskCtx="";
   g_whiplashCtx="";
   g_entryPlansCtx="";
   g_fvgZHi=0.0; g_fvgZLo=0.0; g_fvgDir=0;   // zone FVG exposee : fraiche a chaque bougie (0 si NONE ou SMCContextLog off)
   g_tcDetail="";
   g_tcPlanCtx="";
   g_aiStatus=(UseAIRisk?"AI_PENDING":"AI_OFF");
   g_newsStatus=(NewsSizing?"NEWS_PENDING":"NEWS_OFF");
   g_macroStatus=(UseMacro?"MACRO_PENDING":"MACRO_OFF");
   g_tcStatus=(UseTCConfluence?"TC_PENDING":"TC_LOG_ONLY");
   g_externalEvents="";
}
void MarkExternalEvent(string code)
{
   string hay=","+g_externalEvents+",";
   string needle=","+code+",";
   if(StringFind(hay,needle)>=0) return;
   if(g_externalEvents!="") g_externalEvents+=",";
   g_externalEvents+=code;
   Print("OMNI|EXTERNAL|",code,"|sym=",g_symbol);
}

void RefreshExternalStatusForLog()
{
   if(UseAIRisk){
      if(UseEmbeddedAI) g_aiStatus="AI_EMBEDDED";
      else { double aiLog=AIRiskMultiplier(); }
   } else g_aiStatus="AI_OFF";
   if(NewsSizing){ double newsLog=NewsMultiplierSafe(); }
   else g_newsStatus="NEWS_OFF";
   if(UseMacro){ double macroLog=MacroMultiplier(); }
   else g_macroStatus="MACRO_OFF";
}
double EquityGuardMultiplier(){   // LE GARDIEN : suit le pic d'equite du COMPTE et reduit le risque en drawdown
   if(!EquityGuard) return 1.0;
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   string key=EquityPeakPrefix+"ACCOUNT";        // partage par toutes les instances du compte
   double peak=GlobalVariableCheck(key)?GlobalVariableGet(key):eq;
   if(eq>peak){ peak=eq; GlobalVariableSet(key,peak); }
   if(peak<=0) return 1.0;
   double dd=100.0*(peak-eq)/peak;
   if(dd>=EquityGuardDD2) return EquityGuardMult2;
   if(dd>=EquityGuardDD1) return EquityGuardMult1;
   return 1.0;
}
bool AIFileStaleH(int handle){   // OPTIM IA : un fichier-pont écrit par un daemon MORT reste figé sur une vieille valeur non-neutre.
   if(!AIStaleGuard) return false;                              //  -> on lit l'âge du fichier (FILE_MODIFY_DATE) et on neutralise si périmé.
   if(MQLInfoInteger(MQL_TESTER)) return false;                 // en backtest : pas de daemon, fichiers absents -> aucun check (PF verrouillé inchangé)
   long mod=FileGetInteger(handle,FILE_MODIFY_DATE);
   if(mod<=0) return false;
   return ((long)TimeLocal()-mod > (long)AIStaleMaxHours*3600);
}
string SymbolBridgeKey()
{
   if(StringLen(ExternalSymbolKey)>0) return ExternalSymbolKey;
   string s=g_symbol;
   int n=StringLen(s), end=0;
   for(int i=0;i<n;i++){
      ushort c=StringGetCharacter(s,i);
      bool ok=((c>='A' && c<='Z') || (c>='0' && c<='9'));
      if(!ok) break;
      end=i+1;
   }
   if(end>=3) return StringSubstr(s,0,end);
   int fallback=(n<6?n:6);
   return StringSubstr(s,0,fallback);
}
double ParseLastMult(string s){   // OPTIM IA : extrait le DERNIER flottant plausible (0.2..1.5) d'une réponse DeepSeek (robuste au verbiage du reasoner)
   double best=-1.0; int n=StringLen(s); int i=0;
   while(i<n){
      ushort c=StringGetCharacter(s,i);
      if(c>='0' && c<='9'){
         int j=i+1; while(j<n){ ushort d=StringGetCharacter(s,j); if((d>='0'&&d<='9')||d=='.') j++; else break; }
         double v=StringToDouble(StringSubstr(s,i,j-i));
         if(v>=0.2 && v<=1.5) best=v;                           // garde le dernier nombre plausible (la conclusion du modèle)
         i=j;
      } else i++;
   }
   return best;
}
double FetchRegimeMult(){   // FUSION : l'EA appelle DeepSeek (WebRequest) -> multiplicateur de regime DEFENSIF (1x/refresh)
   if(StringLen(DeepSeekKey)<10) return g_aiMultCache;
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   double riskUSD=AccountInfoDouble(ACCOUNT_BALANCE)*RiskPercentBase/100.0;   // FLASH->PRO : grosse position -> modèle qui raisonne
   bool usePro=(DeepSeekProRiskUSD>0.0 && riskUSD>=DeepSeekProRiskUSD);
   string model=usePro?DeepSeekModelPro:DeepSeekModel;
   int maxTok=usePro?512:8;                                                   // reasoner a besoin de place ; flash répond court
   string ctx="Analyste risque macro (pas de prediction). Jour "+IntegerToString(dt.day_of_week)+", "+IntegerToString(dt.hour)+"h UTC, spread "+DoubleToString((double)SymbolInfoInteger(g_symbol,SYMBOL_SPREAD),0)+"pts sur "+g_symbol+". Donne le multiplicateur de risque du jour ; DERNIERE ligne = un seul nombre : 1.0 (calme) / 0.7 (incertain) / 0.4 (crise).";
   string body="{\"model\":\""+model+"\",\"temperature\":0,\"max_tokens\":"+IntegerToString(maxTok)+",\"messages\":[{\"role\":\"user\",\"content\":\""+ctx+"\"}]}";
   char post[]; int len=StringToCharArray(body,post,0,WHOLE_ARRAY,CP_UTF8); if(len>0) ArrayResize(post,len-1);
   char result[]; string rh; string hdr="Content-Type: application/json\r\nAuthorization: Bearer "+DeepSeekKey+"\r\n";
   ResetLastError();
   int code=WebRequest("POST","https://api.deepseek.com/chat/completions",hdr,usePro?20000:8000,post,result,rh);
   if(code!=200){ Print("OMNI|AI_WEBREQ|code=",code," err=",GetLastError()," model=",model," (autoriser api.deepseek.com dans Outils>Options>EA ?)"); return g_aiMultCache; }
   string resp=CharArrayToString(result,0,WHOLE_ARRAY,CP_UTF8);
   double m=ParseLastMult(resp);
   if(m<=0.0){ Print("OMNI|AI_PARSE_FAIL|model=",model); return g_aiMultCache; }   // parse raté -> garde le cache (jamais une valeur inventée)
   return m;
}
double MacroMultiplier()
{
   if(!UseMacro){ g_macroStatus="MACRO_OFF"; return 1.0; }
   int h=FileOpen(MacroFile,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE){ g_macroStatus="MACRO_MISSING"; MarkExternalEvent("MACRO_MISSING"); return 1.0; }
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale){ g_macroStatus="MACRO_STALE"; MarkExternalEvent("MACRO_STALE"); return 1.0; }
   double m=StringToDouble(s);
   if(m<0.2||m>1.5){ g_macroStatus="MACRO_INVALID"; MarkExternalEvent("MACRO_INVALID"); return 1.0; }
   g_macroStatus="MACRO_OK";
   return (AIDefensiveOnly && m>1.0)?1.0:m;
}
double MacroMultiplierLegacyUnused(){   // DETECTEUR MACRO : facteur global risk-off (DXY/synchro + FRED VIX/credit) ecrit par macro_live.py
   if(!UseMacro) return 1.0;
   int h=FileOpen(MacroFile,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return 1.0;
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale) return 1.0;                       // OPTIM : daemon macro mort -> neutre (jamais figé sur un vieux risk-off)
   double m=StringToDouble(s);
   if(m<0.2||m>1.5) return 1.0;
   return (AIDefensiveOnly && m>1.0)?1.0:m;     // DEFENSIF si AIDefensiveOnly ; sinon le macro peut amplifier (jusqu'à 1.5)
}
double AIRiskMultiplier()
{
   if(!UseAIRisk){ g_aiStatus="AI_OFF"; return 1.0; }
   if(UseEmbeddedAI){
      if(g_lastAIRefresh==0 || TimeCurrent()-g_lastAIRefresh > (long)AIRefreshHours*3600){
         double mm=FetchRegimeMult(); if(mm>=0.2 && mm<=1.5) g_aiMultCache=mm; g_lastAIRefresh=TimeCurrent();
      }
      g_aiStatus="AI_EMBEDDED";
      return (AICanIncrease?MathMin(g_aiMultCache,1.5):MathMin(g_aiMultCache,1.0));
   }
   double cap=AICanIncrease?1.5:1.0;
   string pf="AI_RISK_"+SymbolBridgeKey()+".txt";
   int h=FileOpen(pf,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) h=FileOpen(AIRiskFile,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE){ g_aiStatus="AI_MISSING"; MarkExternalEvent("AI_MISSING"); return MathMax(0.46,MathMin(AISafeMultOnFail,cap)); }
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale){ g_aiStatus="AI_STALE"; MarkExternalEvent("AI_STALE"); return MathMax(0.46,MathMin(AISafeMultOnFail,cap)); }
   double m=StringToDouble(s);
   if(m<0.2||m>2.0){ g_aiStatus="AI_INVALID"; MarkExternalEvent("AI_INVALID"); return MathMax(0.46,MathMin(AISafeMultOnFail,cap)); }
   g_aiStatus="AI_OK";
   return (m>cap)?cap:m;
}
double AIRiskMultiplierLegacyUnused(){   // L'IA MACRO : embarquee (WebRequest) OU mode demon (fichier AI_RISK.txt)
   if(!UseAIRisk) return 1.0;
   if(UseEmbeddedAI){
      if(g_lastAIRefresh==0 || TimeCurrent()-g_lastAIRefresh > (long)AIRefreshHours*3600){
         double mm=FetchRegimeMult(); if(mm>=0.2 && mm<=1.5) g_aiMultCache=mm; g_lastAIRefresh=TimeCurrent();
      }
      return g_aiMultCache;
   }
   double cap=AICanIncrease?1.5:1.0;                                  // l'IA peut augmenter jusqu'a +50% si setup favorable
   string pf="AI_RISK_"+SymbolBridgeKey()+".txt";           // IA MUSCLEE : facteur PAR PAIRE (ex AI_RISK_EURUSD.txt)
   int h=FileOpen(pf,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) h=FileOpen(AIRiskFile,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);  // fallback global
   if(h==INVALID_HANDLE) return 1.0;
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale) return 1.0;                        // OPTIM : daemon IA (ai_regime) mort -> neutre
   double m=StringToDouble(s);
   if(m<0.2||m>2.0) return 1.0;
   return (m>cap)?cap:m;                         // cap=1.0 si AICanIncrease=false (défensif) ; 1.5 sinon (Zone1 test)
}
double DealNetProfit(ulong deal)
{
   return HistoryDealGetDouble(deal,DEAL_PROFIT)+HistoryDealGetDouble(deal,DEAL_SWAP)+HistoryDealGetDouble(deal,DEAL_COMMISSION);
}

int CurrentClosedStreak(int maxDeals, datetime &lastCloseTime)
{
   lastCloseTime=0;
   if(maxDeals<1) maxDeals=1;
   if(!HistorySelect(TimeCurrent()-90*86400,TimeCurrent())) return 0;
   int streak=0, seen=0;
   for(int i=HistoryDealsTotal()-1;i>=0 && seen<maxDeals;i--){
      ulong d=HistoryDealGetTicket(i); if(d==0) continue;
      if(HistoryDealGetString(d,DEAL_SYMBOL)!=g_symbol || (ulong)HistoryDealGetInteger(d,DEAL_MAGIC)!=MagicNumber) continue;
      long entry=HistoryDealGetInteger(d,DEAL_ENTRY);
      if(entry!=DEAL_ENTRY_OUT && entry!=DEAL_ENTRY_INOUT) continue;
      double p=DealNetProfit(d);
      if(MathAbs(p)<0.01) continue;
      if(lastCloseTime==0) lastCloseTime=(datetime)HistoryDealGetInteger(d,DEAL_TIME);
      int s=(p>0.0)?1:-1;
      seen++;
      if(streak==0 || (streak>0)==(s>0)) streak+=s;
      else break;
   }
   return streak;
}

double StreakMult(){   // SIZING ADAPTATIF : compte la serie de gains/pertes recente (historique symbole+magic)
   if(!UseStreakSizing){ g_closedStreak=0; return 1.0; }
   datetime last=0;
   int lookback=MathMax(StreakMax,MaxConsecutiveLosses);
   int streak=CurrentClosedStreak(lookback,last);
   g_closedStreak=streak;
   int capped=streak;
   if(capped>StreakMax) capped=StreakMax;
   if(capped<-StreakMax) capped=-StreakMax;
   double m=1.0+StreakStep*capped;                                 // +15%/gain consecutif, -15%/perte
   return (m<0.3)?0.3:m;
}

bool ConsecutiveLossPauseActive()
{
   if(!UseConsecutiveLossStop || MaxConsecutiveLosses<=0) return false;
   datetime last=0;
   int streak=CurrentClosedStreak(MathMax(MaxConsecutiveLosses,1),last);
   g_closedStreak=streak;
   int lossStreak=(streak<0 ? -streak : 0);
   if(lossStreak<MaxConsecutiveLosses) return false;

   string base="LOSSPAUSE."+IntegerToString((int)MagicNumber)+"."+g_symbol;
   string untilKey=base+".UNTIL";
   string lastKey=base+".LASTCLOSE";
   datetime now=TimeCurrent();
   double until=(GlobalVariableCheck(untilKey)?GlobalVariableGet(untilKey):0.0);
   double lastSeen=(GlobalVariableCheck(lastKey)?GlobalVariableGet(lastKey):0.0);

   if(until>(double)now){
      g_riskCtx=StringFormat("loss_streak=%d loss_streak_limit=%d pause_active=Y pause_until=%s",
         lossStreak,MaxConsecutiveLosses,TimeToString((datetime)until,TIME_DATE|TIME_MINUTES));
      return true;
   }

   if(last>0 && lastSeen!=(double)last){
      datetime pauseUntil=(LossStreakPauseHours>0 ? now+LossStreakPauseHours*3600 : StartOfDay(now)+86400);
      GlobalVariableSet(untilKey,(double)pauseUntil);
      GlobalVariableSet(lastKey,(double)last);
      g_riskCtx=StringFormat("loss_streak=%d loss_streak_limit=%d pause_new=Y pause_until=%s",
         lossStreak,MaxConsecutiveLosses,TimeToString(pauseUntil,TIME_DATE|TIME_MINUTES));
      Print("OMNI|LOSS_STREAK_PAUSE|sym=",g_symbol," streak=",lossStreak," limit=",MaxConsecutiveLosses,
            " until=",TimeToString(pauseUntil,TIME_DATE|TIME_MINUTES));
      return true;
   }

   g_riskCtx=StringFormat("loss_streak=%d loss_streak_limit=%d pause_expired=Y",lossStreak,MaxConsecutiveLosses);
   return false;
}
bool GlobalHalted(){ return GlobalVariableCheck("HALT.DAY"); }
void CheckGlobalSL(){   // PROTECTION GLOBALE : ferme TOUT + pause si l'equite chute trop depuis le pic
   if(!UseGlobalSL) return;
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   string pk="EQPEAK.ACCOUNT"; double peak=GlobalVariableCheck(pk)?GlobalVariableGet(pk):eq; if(eq>peak){peak=eq;GlobalVariableSet(pk,peak);}
   if(peak>0 && 100.0*(peak-eq)/peak>=(ExecuteEverything?MeasureGlobalSLPct:GlobalSL_Pct)){   // MODE MESURE : plancher elargi
      if(UseZoneFeed) ZX_EmergencyCloseAllZone("GLOBAL_SL");
      for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(tk==0)continue;
         if((ulong)PositionGetInteger(POSITION_MAGIC)==MagicNumber) trade.PositionClose(tk); }
      MqlDateTime t; TimeToStruct(TimeCurrent(),t);
      GlobalVariableSet("HALT.DAY",t.day_of_year);   // pause jusqu'au lendemain
      LogRow("GLOBAL_SL_HALT",0,0,0,0,0,0,0,0);
   }
}
double NewsMultiplierSafe()
{
   if(!NewsSizing){ g_newsStatus="NEWS_OFF"; return 1.0; }
   int h=FileOpen(NewsFile,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE){ g_newsStatus="NEWS_MISSING"; MarkExternalEvent("NEWS_MISSING"); return 1.0; }
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale){ g_newsStatus="NEWS_STALE"; MarkExternalEvent("NEWS_STALE"); return 1.0; }
   double m=StringToDouble(s);
   if(m<0.2||m>2.0){ g_newsStatus="NEWS_INVALID"; MarkExternalEvent("NEWS_INVALID"); return 1.0; }
   g_newsStatus="NEWS_OK";
   return (AIDefensiveOnly && m>1.0)?1.0:m;
}
double TCBiasSafe()
{
   string pf="AI_TC_"+SymbolBridgeKey()+".txt";
   g_tcLastBias=0.0; g_tcLastAgeH=-1.0;
   int h=FileOpen(pf,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE){
      g_tcStatus="TC_MISSING";
      if(UseTCConfluence) MarkExternalEvent("TC_MISSING");
      return 0.0;
   }
   long modTs=FileGetInteger(h,FILE_MODIFY_DATE);   // v2.15 : age reel du fichier, journalise MEME si stale
   if(modTs>0) g_tcLastAgeH=((double)((long)TimeLocal()-modTs))/3600.0;
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   double praw=StringToDouble(s);
   if(praw>=-1.0 && praw<=1.0) g_tcLastBias=praw;   // dernier biais connu conserve pour la MESURE (le gate, lui, exige TC_OK)
   if(stale){
      g_tcStatus="TC_STALE";
      if(UseTCConfluence) MarkExternalEvent("TC_STALE");
      return 0.0;
   }
   double b=praw;
   if(b<-1.0||b>1.0){
      g_tcStatus="TC_INVALID";
      if(UseTCConfluence) MarkExternalEvent("TC_INVALID");
      return 0.0;
   }
   g_tcStatus="TC_OK";
   return b;
}

// v2.16 : note TradingView H1 (fichier AI_TV_<SYM>.txt ecrit par le VPS a :58 chaque heure,
// source DISTINCTE des fichiers TC — jamais melangee). Meme garde de peremption que TC.
double TVBiasSafe()
{
   string pf="AI_TV_"+SymbolBridgeKey()+".txt";
   int h=FileOpen(pf,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE){ g_tvStatus="TV_MISSING"; return 0.0; }
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale){ g_tvStatus="TV_STALE"; return 0.0; }
   double b=StringToDouble(s);
   if(b<-1.0||b>1.0){ g_tvStatus="TV_INVALID"; return 0.0; }
   g_tvStatus="TV_OK";
   return b;
}

bool LoadTCDetailSafe()
{
   g_tcDetail="";
   string pf="AI_TC_DETAIL_"+SymbolBridgeKey()+".txt";
   int h=FileOpen(pf,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE){
      if(g_tcStatus=="TC_OK") MarkExternalEvent("TC_DETAIL_MISSING");
      g_tcStatus="TC_DETAIL_MISSING";
      g_tcBias=0.0;
      return false;
   }
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale){
      g_tcStatus="TC_STALE";
      g_tcBias=0.0;
      MarkExternalEvent("TC_STALE");
      return false;
   }
   if(StringLen(s)<10){
      if(g_tcStatus=="TC_OK") MarkExternalEvent("TC_DETAIL_EMPTY");
      g_tcStatus="TC_DETAIL_EMPTY";
      g_tcBias=0.0;
      return false;
   }
   if(StringFind(s,"freshness=old")>=0 || StringFind(s,"freshness=stale")>=0){
      g_tcDetail=s;
      g_tcStatus="TC_STALE";
      g_tcBias=0.0;
      MarkExternalEvent("TC_STALE");
      return false;
   }
   g_tcDetail=s;
   return true;
}

string TCField(string key)
{
   if(g_tcDetail=="") return "";
   string parts[];
   int n=StringSplit(g_tcDetail,'|',parts);
   string needle=key+"=";
   for(int i=0;i<n;i++){
      if(StringFind(parts[i],needle)==0) return StringSubstr(parts[i],StringLen(needle));
   }
   return "";
}

double CSVNumberAt(string csv,int idx)
{
   string parts[];
   int n=StringSplit(csv,',',parts);
   if(idx<0 || idx>=n) return 0.0;
   return StringToDouble(parts[idx]);
}

double TCMidEntry()
{
   string csv=TCField("entry");
   double a=CSVNumberAt(csv,0);
   double b=CSVNumberAt(csv,1);
   if(a>0.0 && b>0.0) return (a+b)/2.0;
   return a;
}

double BestProfitLevelFromCSV(string csv,int dir,double entry)
{
   string parts[];
   int n=StringSplit(csv,',',parts);
   double best=0.0,bestDist=1.0e100;
   for(int i=0;i<n;i++){
      double v=StringToDouble(parts[i]);
      if(v<=0.0) continue;
      double d=(dir==1)?(v-entry):(entry-v);
      if(d>0.0 && d<bestDist){ best=v; bestDist=d; }
   }
   return best;
}

double BestStopLevelFromCSV(string csv,int dir,double entry)
{
   string parts[];
   int n=StringSplit(csv,',',parts);
   double best=0.0,bestDist=1.0e100;
   for(int i=0;i<n;i++){
      double v=StringToDouble(parts[i]);
      if(v<=0.0) continue;
      double d=(dir==1)?(entry-v):(v-entry);
      if(d>0.0 && d<bestDist){ best=v; bestDist=d; }
   }
   return best;
}

double TCStopCandidate(int dir,double entry)
{
   double pivot=StringToDouble(TCField("pivot"));
   if(pivot>0.0){
      if((dir==1 && pivot<entry) || (dir==-1 && pivot>entry)) return pivot;
   }
   return (dir==1)?BestStopLevelFromCSV(TCField("support"),dir,entry):BestStopLevelFromCSV(TCField("resistance"),dir,entry);
}

double TCTargetCandidate(int dir,double entry)
{
   double target=BestProfitLevelFromCSV(TCField("targets"),dir,entry);
   if(target>0.0) return target;
   return (dir==1)?BestProfitLevelFromCSV(TCField("resistance"),dir,entry):BestProfitLevelFromCSV(TCField("support"),dir,entry);
}

bool ApplyTCShadowPlan(int dir,double atr,double &entry,double &sl,double &tp)
{
   int digits=(int)SymbolInfoInteger(g_symbol,SYMBOL_DIGITS);
   g_tcPlanCtx="tc_plan=ATR";
   if(!TCUseLevelsInShadow) return false;
   if(g_tcStatus!="TC_OK"){
      g_tcPlanCtx=StringFormat("tc_plan=ATR tc_reason=%s",g_tcStatus);
      return false;
   }
   if(g_tcDetail==""){
      g_tcPlanCtx="tc_plan=ATR tc_reason=TC_DETAIL_MISSING";
      return false;
   }
   if(g_tcBias*dir<TCStrongBiasMin){
      g_tcPlanCtx=StringFormat("tc_plan=ATR tc_reason=TC_WEAK_OR_CONTRA tc_bias=%.2f",g_tcBias);
      return false;
   }

   double tcEntry=TCMidEntry();
   double distATR=0.0;
   if(tcEntry>0.0 && atr>0.0) distATR=MathAbs(entry-tcEntry)/atr;
   if(tcEntry>0.0 && atr>0.0 && distATR>TCEntryMaxATRDistance){
      g_tcPlanCtx=StringFormat("tc_plan=ATR tc_reason=TC_ENTRY_FAR tc_entry=%s tc_dist_atr=%.2f tc_bias=%.2f",
         DoubleToString(tcEntry,digits),distATR,g_tcBias);
      return false;
   }

   double tcSL=TCStopCandidate(dir,entry);
   double tcTP=TCTargetCandidate(dir,entry);
   double minStop=(double)SymbolInfoInteger(g_symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
   if(minStop<=0.0) minStop=_Point;
   bool slOK=(tcSL>0.0 && ((dir==1 && tcSL<entry-minStop) || (dir==-1 && tcSL>entry+minStop)));
   bool tpOK=(tcTP>0.0 && ((dir==1 && tcTP>entry+minStop) || (dir==-1 && tcTP<entry-minStop)));
   if(!slOK || !tpOK){
      g_tcPlanCtx=StringFormat("tc_plan=ATR tc_reason=TC_LEVELS_INVALID tc_entry=%s tc_sl=%s tc_tp=%s tc_bias=%.2f",
         (tcEntry>0.0?DoubleToString(tcEntry,digits):"-"),
         (tcSL>0.0?DoubleToString(tcSL,digits):"-"),
         (tcTP>0.0?DoubleToString(tcTP,digits):"-"),
         g_tcBias);
      return false;
   }

   double risk=MathAbs(entry-tcSL);
   double reward=MathAbs(tcTP-entry);
   double rr=(risk>0.0)?reward/risk:0.0;
   if(rr<0.50){
      g_tcPlanCtx=StringFormat("tc_plan=ATR tc_reason=TC_RR_TOO_LOW tc_rr=%.2f tc_bias=%.2f",rr,g_tcBias);
      return false;
   }

   sl=NormalizeDouble(tcSL,digits);
   tp=NormalizeDouble(tcTP,digits);
   g_tcPlanCtx=StringFormat("tc_plan=TC_LEVELS tc_entry=%s tc_sl=%s tc_tp=%s tc_rr=%.2f tc_dist_atr=%.2f tc_bias=%.2f tc_assess=%s",
      (tcEntry>0.0?DoubleToString(tcEntry,digits):"-"),DoubleToString(sl,digits),DoubleToString(tp,digits),rr,distATR,g_tcBias,TCField("assessment"));
   return true;
}

double TCConfMultiplierSafe(int dir)
{
   if(!UseTCConfluence) return 1.0;
   if(g_tcStatus!="TC_OK") return 1.0;
   double b=g_tcBias;
   if(MathAbs(b)<TCNeutralBand) return 1.0;
   bool agree=(b*dir>0);
   if(agree) return AIDefensiveOnly?1.0:TCAgreeMult;
   return TCContraMult;
}
double NewsMultiplier(){   // NEWS-SIZING : lit AI_NEWS.txt (ecrit par ai_news_window.sh). DEFENSIF only : amplifier sur news = mirage slippage rejeté.
   if(!NewsSizing) return 1.0;
   int h=FileOpen(NewsFile,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return 1.0;
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale) return 1.0;                        // OPTIM : daemon news mort -> neutre
   double m=StringToDouble(s);
   if(m<0.2||m>2.0) return 1.0;
   return (AIDefensiveOnly && m>1.0)?1.0:m;      // DEFENSIF si AIDefensiveOnly ; sinon news peut amplifier (jusqu'à 2.0)
}
double TCBias(){   // SIGNAL TRADING CENTRAL : lit le biais signé [-1,+1] écrit par tools/tc_signals.py (AI_TC_<SYM6>.txt).
   //  >0 haussier / <0 baissier ; |valeur| = conviction (R/R). Manquant/périmé/hors-borne -> 0 (neutre).
   string pf="AI_TC_"+SymbolBridgeKey()+".txt";
   int h=FileOpen(pf,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return 0.0;
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale) return 0.0;                          // daemon TC mort -> neutre (jamais figé sur une vieille vue)
   double b=StringToDouble(s);
   if(b<-1.0||b>1.0) return 0.0;
   return b;
}
double TCConfMultiplier(int dir){   // CONFLUENCE TC : recadre le lot selon l'accord TC <-> direction Omni.
   //  LOG-ONLY tant que UseTCConfluence=false (renvoie 1.0 ; le biais reste journalisé via ComputeContext -> mesurable).
   if(!UseTCConfluence) return 1.0;
   double b=g_tcBias;
   if(MathAbs(b)<TCNeutralBand) return 1.0;       // TC neutre/faible -> aucun effet
   bool agree=(b*dir>0);                          // TC va dans le sens du trade Omni ?
   if(agree) return AIDefensiveOnly?1.0:TCAgreeMult;   // accord -> renfort (sauf mode défensif)
   return TCContraMult;                           // contradiction -> on réduit (défensif)
}
bool DirectionConfirmed(int dir){   // #2 : la DIRECTION du prix est-elle confirmée par une brique indépendante ?
   //  Confirmée si Trading Central va dans le même sens (|biais| suffisant) OU si les 3 timeframes (M15/H1/H4) sont alignés.
   //  (FRED/DeepSeek-pro = niveau de RISQUE, pas une direction par paire -> on confirme la direction via TC + multi-TF.)
   if(g_tcStatus=="TC_OK" && g_tcBias*dir >= AmplifyConfirmTCMin) return true;   // TC frais et d'accord avec le trade
   if(MultiTFScore(dir) >= 10) return true;               // 3 TF parfaitement alignés
   return false;
}
int TFvote(int handle,int dir){   // vote d'un TF : +1 d'accord avec dir / -1 contre / 0 neutre (proche EMA)
   if(handle==INVALID_HANDLE) return 0;
   double e[1]; if(CopyBuffer(handle,0,0,1,e)!=1) return 0;
   double a[1]; double atr=0; if(CopyBuffer(g_atrHandle,0,1,1,a)==1) atr=a[0];
   double px=SymbolInfoDouble(g_symbol,SYMBOL_BID), band=0.15*atr;
   int tf=0; if(px>e[0]+band) tf=1; else if(px<e[0]-band) tf=-1;   // tendance du TF (zone neutre +/-0.15 ATR)
   if(tf==0) return 0;
   return (tf==dir)?1:-1;
}
int MultiTFScore(int dir){   // NOTE 0-10 du signal selon l'alignement M15/H1/H4 ; -1 = contradiction (un TF contre)
   if(MultiTFMode==0) return 7;
   int al=0, ag=0, v;
   v=TFvote(g_emaM15,dir); if(v>0)al++; else if(v<0)ag++;
   v=TFvote(g_emaH1,dir);  if(v>0)al++; else if(v<0)ag++;
   v=TFvote(g_emaH4,dir);  if(v>0)al++; else if(v<0)ag++;
   if(ag>0) return -1;         // au moins un TF en desaccord -> piege, on ne prend pas
   if(al==3) return 10;        // tous alignes
   if(al==2) return 7;         // 2 alignes + 1 neutre
   if(al==1) return 4;         // 1 aligne + 2 neutres
   return 2;                   // tous neutres
}
double MultiTFConfMultiplier(int dir){   // taille selon la note : 10->x1.2, 7->x1.0, 4->x0.5, sinon x0.4
   if(MultiTFMode==0 || Strategy==2 || (Strategy==5 && g_autoMode==1)) return 1.0;  // pas de scoring pour le mean-reversion (fade contre-tendance)
   int s=MultiTFScore(dir);
   if(s<0)   return 0.0;       // contradiction (le gate bloque deja l'entree)
   if(s>=10) return 1.2;
   if(s>=7)  return 1.0;
   if(s>=4)  return 0.5;
   return 0.4;
}

//====================================================================
// SECURITE / LIMITES
//====================================================================
bool IsRealAccountBlocked(){ if(!AllowDemoOnly) return false; if(MQLInfoInteger(MQL_TESTER)) return false; return (AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL); }
// Somme du risque OUVERT agrege (tous EA du terminal) via le registre GlobalVariables.
// Reconcilie le registre de risque : supprime les reservations RISKLEDGER.<ticket> orphelines
// (position fermee / ancien format par symbole). Rend l'agregat auto-correctif (evite le sur-blocage durable).
void ReconcileLedger()
{
   for(int gi=GlobalVariablesTotal()-1;gi>=0;gi--){ string gn=GlobalVariableName(gi); if(StringFind(gn,RiskLedgerPrefix)!=0) continue;
      long tk=(long)StringToInteger(StringSubstr(gn,StringLen(RiskLedgerPrefix)));
      if(tk<=0 || !PositionSelectByTicket((ulong)tk)) GlobalVariableDel(gn); }
}
double AggregateOpenRiskPct()
{
   double sum=0.0; int n=GlobalVariablesTotal();
   for(int i=0;i<n;i++){ string nm=GlobalVariableName(i); if(StringFind(nm,RiskLedgerPrefix)==0) sum+=GlobalVariableGet(nm); }
   return sum;
}
bool HasOpenPositionOnSymbol()
{
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)==g_symbol && (ulong)PositionGetInteger(POSITION_MAGIC)==MagicNumber) return true; }
   return false;
}
int CountPosOnSymbol(){   // compte les positions ouvertes de cet EA sur ce symbole (fix C2 : plafond reel)
   int c=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)==g_symbol && (ulong)PositionGetInteger(POSITION_MAGIC)==MagicNumber) c++; }
   return c;
}
// GARDE Phase 3 : positions ouvertes (TOUTES strategies) partageant une devise avec ce symbole
int CountCorrelatedPositions(){
   string base=StringSubstr(g_symbol,0,3), quote=StringSubstr(g_symbol,3,3); int c=0;
   for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(tk==0) continue;
      string s=PositionGetString(POSITION_SYMBOL); if(s==g_symbol) continue;
      if(StringFind(s,base)>=0 || (StringLen(quote)==3 && StringFind(s,quote)>=0)) c++; }
   return c;
}
// GARDE Phase 3 : le filtre Order Block s'applique-t-il a ce symbole ? (liste CSV OBApplySymbols)
bool OBAppliesHere(){
   string list=OBApplySymbols; int p=0;
   while(true){ int cm=StringFind(list,",",p); string tok=(cm<0?StringSubstr(list,p):StringSubstr(list,p,cm-p));
      StringTrimLeft(tok); StringTrimRight(tok);
      if(tok!="" && StringFind(g_symbol,tok)>=0) return true;
      if(cm<0) break; p=cm+1; }
   return false;
}
int CountTradesToday()
{
   datetime st=StartOfDay(TimeCurrent()); if(!HistorySelect(st,TimeCurrent())) return 0;
   int c=0,total=HistoryDealsTotal();
   for(int i=0;i<total;i++){ ulong d=HistoryDealGetTicket(i); if(d==0) continue;
      if(HistoryDealGetString(d,DEAL_SYMBOL)==g_symbol && (ulong)HistoryDealGetInteger(d,DEAL_MAGIC)==MagicNumber && HistoryDealGetInteger(d,DEAL_ENTRY)==DEAL_ENTRY_IN) c++; }
   return c;
}
double OpenFloatingPL(){ double p=0.0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong tk=PositionGetTicket(i); if(tk==0) continue; if(PositionGetString(POSITION_SYMBOL)==g_symbol && (ulong)PositionGetInteger(POSITION_MAGIC)==MagicNumber) p+=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP); } return p; }
double GetDailyLossPercent(){ double p=GetClosedProfit(StartOfDay(TimeCurrent()),TimeCurrent()); if(DailyLossIncludesFloating) p+=OpenFloatingPL(); if(p>=0) return 0; double b=GetRiskBaseCapital(); if(b<=0) return 0; return MathAbs(p)/b*100.0; }
double GetDailyProfitPercent(){ double p=GetClosedProfit(StartOfDay(TimeCurrent()),TimeCurrent()); if(p<=0) return 0; double b=GetRiskBaseCapital(); if(b<=0) return 0; return p/b*100.0; }   // GARDE Phase 3 : gain realise du jour (par symbole)
double GetDrawdownPercent()
{
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0) return 0.0;
   string key=EquityPeakPrefix+"ACCOUNT";
   double peak=GlobalVariableCheck(key)?GlobalVariableGet(key):eq;
   if(peak<=0) peak=eq;
   if(eq>peak){
      peak=eq;
      GlobalVariableSet(key,peak);
   }
   double dd=100.0*(peak-eq)/peak;
   if(dd<0) dd=0.0;
   g_riskCtx=StringFormat("dd_equity=%.2f dd_peak=%.2f dd_pct=%.2f dd_limit=%.2f",eq,peak,dd,MaxDrawdownPercent);
   Print("OMNI|DD|equity=",DoubleToString(eq,2)," peak=",DoubleToString(peak,2)," dd=",DoubleToString(dd,2)," limit=",DoubleToString(MaxDrawdownPercent,2));
   return dd;
}
double GetDrawdownPercentLegacyUnused(){ return GetDrawdownPercent(); }
double GetDrawdownPercentLegacyCodeUnused()
{  // FIX 2026-06-26 : drawdown ACTUEL (du pic de la courbe -> equite courante), PAS le pire historique.
   // L'ancienne version renvoyait le maxDD de TOUTE l'histoire -> dès 1 DD>seuil (trivial sur 10$), Omni bloquait
   // A VIE (BLOCK_DRAWDOWN permanent). Maintenant le circuit-breaker se RELACHE quand le compte récupère.
   if(!HistorySelect(D'2000.01.01 00:00',TimeCurrent())) return 0;
   double base=GetRiskBaseCapital(),eq=base,peak=base; int total=HistoryDealsTotal();
   for(int i=0;i<total;i++){ ulong d=HistoryDealGetTicket(i); if(d==0) continue;
      if(HistoryDealGetString(d,DEAL_SYMBOL)!=g_symbol||(ulong)HistoryDealGetInteger(d,DEAL_MAGIC)!=MagicNumber) continue;
      long e=HistoryDealGetInteger(d,DEAL_ENTRY); if(e==DEAL_ENTRY_OUT||e==DEAL_ENTRY_INOUT){ eq+=HistoryDealGetDouble(d,DEAL_PROFIT)+HistoryDealGetDouble(d,DEAL_SWAP)+HistoryDealGetDouble(d,DEAL_COMMISSION); if(eq>peak)peak=eq; } }
   if(peak<=0) return 0;
   double cur=(peak-eq)/peak*100.0;       // distance ACTUELLE sous le pic (0 si nouveau plus-haut)
   return (cur>0)?cur:0;
}
double GetClosedProfit(datetime from,datetime to)
{
   if(!HistorySelect(from,to)) return 0; double p=0; int total=HistoryDealsTotal();
   for(int i=0;i<total;i++){ ulong d=HistoryDealGetTicket(i); if(d==0) continue;
      if(HistoryDealGetString(d,DEAL_SYMBOL)!=g_symbol||(ulong)HistoryDealGetInteger(d,DEAL_MAGIC)!=MagicNumber) continue;
      long e=HistoryDealGetInteger(d,DEAL_ENTRY); if(e==DEAL_ENTRY_OUT||e==DEAL_ENTRY_INOUT) p+=HistoryDealGetDouble(d,DEAL_PROFIT)+HistoryDealGetDouble(d,DEAL_SWAP)+HistoryDealGetDouble(d,DEAL_COMMISSION); }
   return p;
}
datetime StartOfDay(datetime t){ MqlDateTime dt; TimeToStruct(t,dt); dt.hour=0;dt.min=0;dt.sec=0; return StructToTime(dt); }

//====================================================================
// SWINGS / SESSION
//====================================================================
bool HourInRange(int h,int start,int end)
{
   start=(start%24+24)%24; end=(end%24+24)%24; h=(h%24+24)%24;
   if(start==end) return true;
   if(start<end) return (h>=start && h<end);
   return (h>=start || h<end);
}

int SessionHour()
{
   datetime t=0;
   if(SessionUseGMTClock)
      t=TimeGMT()+(SessionGMTOffsetHours*3600);
   else
      t=iTime(g_symbol,WorkTF,1);
   MqlDateTime dt; TimeToStruct(t,dt);
   return dt.hour;
}

string CurrentSession()
{
   int h=SessionHour();
   if(!UseSessionContext){
      if(h>=OverlapStartHour&&h<NewYorkStartHour) return "Overlap_LDN_NY";
      if(h>=LondonStartHour&&h<OverlapStartHour) return "London";
      if(h>=NewYorkStartHour&&h<NewYorkEndHour) return "NewYork";
      if(h>=AsiaStartHour&&h<LondonStartHour) return "Asia";
      return "OffSession";
   }
   bool syd=HourInRange(h,SydneyStartHour,SydneyEndHour);
   bool tok=HourInRange(h,TokyoStartHour,TokyoEndHour);
   bool lon=HourInRange(h,LondonStartHour,LondonEndHour);
   bool ny =HourInRange(h,NewYorkActiveStartHour,NewYorkEndHour);
   if(lon && ny) return "Overlap_London_NewYork";
   if(syd && tok) return "Asia_Sydney_Tokyo";
   if(lon) return "London";
   if(ny)  return "NewYork";
   if(tok) return "Tokyo";
   if(syd) return "Sydney";
   return "OffSession";
}

string SessionStyle()
{
   string s=CurrentSession();
   if(s=="Overlap_London_NewYork") return "mouvement_rapide_spread_bas";
   if(s=="London") return "mouvement_directionnel_eur_gbp";
   if(s=="NewYork") return "usd_actif_volatilite";
   if(s=="Asia_Sydney_Tokyo") return "calme_range_jpy_aud";
   if(s=="Tokyo") return "calme_jpy_aud";
   if(s=="Sydney") return "ouverture_calme_spread_possible";
   return "hors_session_prudence";
}

string SessionPairFit()
{
   string s=CurrentSession();
   string sym=SymbolBridgeKey();
   bool hasJPY=(StringFind(sym,"JPY")>=0), hasAUD=(StringFind(sym,"AUD")>=0), hasNZD=(StringFind(sym,"NZD")>=0);
   bool hasEUR=(StringFind(sym,"EUR")>=0), hasGBP=(StringFind(sym,"GBP")>=0), hasUSD=(StringFind(sym,"USD")>=0);
   if(s=="Overlap_London_NewYork") return (hasEUR||hasGBP||hasUSD||StringFind(sym,"XAU")>=0)?"pair_fit=fort":"pair_fit=moyen";
   if(s=="London") return (hasEUR||hasGBP)?"pair_fit=fort":"pair_fit=moyen";
   if(s=="NewYork") return (hasUSD||StringFind(sym,"XAU")>=0)?"pair_fit=fort":"pair_fit=moyen";
   if(s=="Asia_Sydney_Tokyo"||s=="Tokyo"||s=="Sydney") return (hasJPY||hasAUD||hasNZD)?"pair_fit=fort":"pair_fit=faible";
   return "pair_fit=faible";
}
bool FindLastTwoSwingHighs(double &last,double &prev){ last=0;prev=0;int f=0; int mx=MathMin(300,Bars(g_symbol,WorkTF)-Swing_Left_Bars-Swing_Right_Bars-5);
   for(int s=Swing_Right_Bars+1;s<=mx;s++) if(IsSwingHigh(s)){ if(f==0)last=iHigh(g_symbol,WorkTF,s); else if(f==1){prev=iHigh(g_symbol,WorkTF,s);return true;} f++; } return (f>=1); }
bool FindLastTwoSwingLows(double &last,double &prev){ last=0;prev=0;int f=0; int mx=MathMin(300,Bars(g_symbol,WorkTF)-Swing_Left_Bars-Swing_Right_Bars-5);
   for(int s=Swing_Right_Bars+1;s<=mx;s++) if(IsSwingLow(s)){ if(f==0)last=iLow(g_symbol,WorkTF,s); else if(f==1){prev=iLow(g_symbol,WorkTF,s);return true;} f++; } return (f>=1); }
bool IsSwingHigh(int s){ double c=iHigh(g_symbol,WorkTF,s); if(c<=0) return false;
   for(int i=1;i<=Swing_Left_Bars;i++) if(c<=iHigh(g_symbol,WorkTF,s+i)) return false;
   for(int i=1;i<=Swing_Right_Bars;i++) if(c<=iHigh(g_symbol,WorkTF,s-i)) return false; return true; }
bool IsSwingLow(int s){ double c=iLow(g_symbol,WorkTF,s); if(c<=0) return false;
   for(int i=1;i<=Swing_Left_Bars;i++) if(c>=iLow(g_symbol,WorkTF,s+i)) return false;
   for(int i=1;i<=Swing_Right_Bars;i++) if(c>=iLow(g_symbol,WorkTF,s-i)) return false; return true; }

//====================================================================
// JOURNAL (signal + cloture)
//====================================================================
void OnTradeTransaction(const MqlTradeTransaction &trans,const MqlTradeRequest &request,const MqlTradeResult &result)
{
   if(trans.type!=TRADE_TRANSACTION_DEAL_ADD||trans.deal==0) return;
   if(!HistoryDealSelect(trans.deal)) return;
   if(HistoryDealGetString(trans.deal,DEAL_SYMBOL)!=g_symbol||(ulong)HistoryDealGetInteger(trans.deal,DEAL_MAGIC)!=MagicNumber) return;
   long e=HistoryDealGetInteger(trans.deal,DEAL_ENTRY); if(e!=DEAL_ENTRY_OUT&&e!=DEAL_ENTRY_INOUT) return;
   double exitP=HistoryDealGetDouble(trans.deal,DEAL_PRICE);
   double vol=HistoryDealGetDouble(trans.deal,DEAL_VOLUME);
   double synthCom=CommissionPerLotPerSide*2.0*vol;   // commission aller-retour modelisee (le testeur "m" applique souvent 0)
   double profit=HistoryDealGetDouble(trans.deal,DEAL_PROFIT)+HistoryDealGetDouble(trans.deal,DEAL_SWAP)+HistoryDealGetDouble(trans.deal,DEAL_COMMISSION)-synthCom;
   long rc=HistoryDealGetInteger(trans.deal,DEAL_REASON);
   string r=(rc==DEAL_REASON_SL?"EXIT_SL":(rc==DEAL_REASON_TP?"EXIT_TP":(rc==DEAL_REASON_SO?"EXIT_SO":"EXIT_OTHER")));
   long _pid=HistoryDealGetInteger(trans.deal,DEAL_POSITION_ID);
   bool _fullClose=(_pid<=0) || !PositionSelectByTicket((ulong)_pid);   // cloture TOTALE (position disparue) ; PARTIELLE = position encore ouverte -> on garde la reservation (conservateur, jamais de sous-comptage)
   if(_fullClose){
      if(EnablePortfolioCap && _pid>0) GlobalVariableDel(RiskLedgerPrefix+IntegerToString((long)_pid));   // liberer la reservation (cloture totale seulement)
      string cf=ComputeExitCounterfactual(_pid); if(cf!="") g_ctx+=" "+cf;   // MESURE Phase 2b : contrefactuel sur toute la vie du trade (une fois, cloture totale)
   }
   LogRow("CLOSE",0,0,0,0,0,0,0,0,r,profit,exitP);
}

// Snapshot technique au signal (pour l'IA en observation) : tendance EMA50 / force ADX / momentum RSI.
bool IsVolatile(){   // AUTO : pic de volatilite ? (ATR courant > VolATRMult x sa moyenne sur 20 barres)
   double ab[]; if(CopyBuffer(g_atrHandle,0,1,20,ab)!=20) return false;
   double sum=0; for(int i=0;i<20;i++) sum+=ab[i]; double avg=sum/20.0;
   return (avg>0 && ab[19]>VolATRMult*avg);
}
string RegimeName(){   // nature du marche pour ce trade (affichee dans la notif)
   if(Strategy==5){ if(g_autoMode==1) return "MEAN-REVERSION"; if(g_autoMode==2) return "RANGE"; if(g_autoMode==3) return "VOLATILITE"; return "TENDANCE"; }
   if(Strategy==1) return "TENDANCE"; if(Strategy==2) return "MEAN-REVERSION"; if(Strategy==3) return "SCALP"; if(Strategy==4) return "RANGE";
   return "TENDANCE";   // CHoCH
}
//====================================================================
// BLOC SMC (MESURE seule) : liquidite / FVG / Order Block / OTE / AMD
// Calcule sur bougies CLOTUREES uniquement (shift >= 1). Appele 1x par
// nouvelle bougie via ComputeContext (lui-meme appele dans ProcessClosedBar).
// Aucun blocage, aucun effet sur la decision : journalisation uniquement.
//====================================================================
string ComputeSMCContext()
{
   double atrb[1]; double atr=0.0;
   if(CopyBuffer(g_atrHandle,0,1,1,atrb)==1) atr=atrb[0];
   double px=SymbolInfoDouble(g_symbol,SYMBOL_BID);
   int barsAvail=Bars(g_symbol,WorkTF);

   // 1) LIQUIDITE : plus proche swing high confirme AU-DESSUS / swing low confirme EN-DESSOUS (60 bougies cloturees)
   double liqUp=99.0, liqDn=99.0;
   if(atr>0.0 && px>0.0){
      int maxShift=60;
      int avail=barsAvail-Swing_Left_Bars-1;
      if(maxShift>avail) maxShift=avail;
      for(int s=Swing_Right_Bars+1;s<=maxShift;s++){
         if(IsSwingHigh(s)){ double h=iHigh(g_symbol,WorkTF,s); if(h>px && (h-px)/atr<liqUp) liqUp=(h-px)/atr; }
         if(IsSwingLow(s)) { double l=iLow(g_symbol,WorkTF,s);  if(l>0.0 && l<px && (px-l)/atr<liqDn) liqDn=(px-l)/atr; }
      }
   }

   // 2) FVG le plus recent (30 bougies cloturees) : gap 3 bougies, mitigation graduee, taille, penetration, proximite 0.25 ATR
   string fvg="NONE"; int fvgAge=0, fvgMit=0; string fvgNear="N";
   string fvgSize="-", fvgPen="-";
   for(int i=1;i<=30 && i+2<barsAvail;i++){
      double hi0=iHigh(g_symbol,WorkTF,i),   lo0=iLow(g_symbol,WorkTF,i);
      double hi2=iHigh(g_symbol,WorkTF,i+2), lo2=iLow(g_symbol,WorkTF,i+2);
      if(hi0<=0.0 || hi2<=0.0) break;
      double zLo=0.0, zHi=0.0; string kind="";
      if(lo0>hi2){ kind="BULL"; zLo=hi2; zHi=lo0; }        // gap haussier : low[i] > high[i+2], zone [high[i+2], low[i]]
      else if(hi0<lo2){ kind="BEAR"; zLo=hi0; zHi=lo2; }   // gap baissier : high[i] < low[i+2], zone [high[i], low[i+2]]
      if(kind=="") continue;
      fvg=kind; fvgAge=i;
      g_fvgZHi=zHi; g_fvgZLo=zLo; g_fvgDir=(kind=="BULL"?1:-1);   // expose la zone FVG (memoire des zones v2.12, pas de re-parse de string)
      for(int j=i-1;j>=1;j--){                             // mitigation graduee : 1=meche dans la zone, 2=CLOTURE au-dela du bord oppose
         double hj=iHigh(g_symbol,WorkTF,j), lj=iLow(g_symbol,WorkTF,j), cj=iClose(g_symbol,WorkTF,j);
         bool closedThrough=(kind=="BULL" ? (cj<zLo) : (cj>zHi));   // bord oppose = bord le plus loin du prix d'arrivee
         if(closedThrough){ fvgMit=2; break; }
         if(lj<=zHi && hj>=zLo) fvgMit=1;                  // retouche par meche, on continue de chercher une cassure en cloture
      }
      double zRange=zHi-zLo;
      if(atr>0.0 && zRange>0.0) fvgSize=StringFormat("%.2f",zRange/atr);   // taille de la zone en ATR
      if(zRange>0.0 && px>=zLo && px<=zHi){                // penetration du prix dans la zone : 0=bord d'entree, 1=traversee
         double pen=(kind=="BULL" ? (zHi-px)/zRange : (px-zLo)/zRange);
         if(pen<0.0) pen=0.0;
         if(pen>1.0) pen=1.0;
         fvgPen=StringFormat("%.2f",pen);
      }
      double pad=(atr>0.0?0.25*atr:0.0);
      if(px>=zLo-pad && px<=zHi+pad) fvgNear="Y";
      break;                                               // le plus recent seulement
   }

   // 3) ORDER BLOCK (mesure v2.15, etape 1 plan de niveau) : derniere bougie de couleur opposee
   // suivie d'un DEPLACEMENT >= 1 ATR (cloture au-dela du bord oppose dans les 3 bougies suivantes).
   // L'ancienne mesure (bougie opposee immediate, ob_age fige a 2, ob_ctx=Y a 99.1%) etait sans
   // variance = illisible (etude 16j). ComputeOBContext (gate trading EURUSD) reste INCHANGE.
   // Mitigation graduee comme la FVG (apres l'impulsion), proximite 0.25 ATR.
   string obCtx="N", obAge="-", obDir="NONE", obNear="N"; int obMit=0;
   for(int s=2;s<=30 && s+1<barsAvail;s++){
      double os=iOpen(g_symbol,WorkTF,s), cs=iClose(g_symbol,WorkTF,s);
      if(os<=0.0 || cs<=0.0) break;
      int cdir=(cs>os?1:(cs<os?-1:0));                      // couleur de la bougie candidate
      if(cdir==0) continue;
      double zLo=iLow(g_symbol,WorkTF,s), zHi=iHigh(g_symbol,WorkTF,s);
      double ext=0.0; int kBest=-1;                         // meilleur progres au-dela du bord OPPOSE a la couleur + bougie qui le realise
      for(int k=s-1;k>=s-3 && k>=1;k--){
         double ck=iClose(g_symbol,WorkTF,k);
         double dxt=(cdir==-1)?(ck-zHi):(zLo-ck);           // OB BULL = bougie baissiere avant impulsion haussiere, et inversement
         if(dxt>ext){ ext=dxt; kBest=k; }
      }
      if(atr<=0.0 || ext<1.0*atr) continue;                 // pas d'impulsion -> pas un OB
      obCtx="Y"; obAge=IntegerToString(s); obDir=(cdir==-1?"BULL":"BEAR");
      for(int j=kBest-1;j>=1;j--){                          // mitigation APRES la bougie de deplacement (revue adverse 14/07 :
         double hj=iHigh(g_symbol,WorkTF,j), lj=iLow(g_symbol,WorkTF,j), cj=iClose(g_symbol,WorkTF,j);   // j=s-4 ratait les retests a s-2/s-3 quand le deplacement etait a s-1)
         bool closedThrough=(cdir==-1 ? (cj<zLo) : (cj>zHi));
         if(closedThrough){ obMit=2; break; }
         if(lj<=zHi && hj>=zLo) obMit=1;
      }
      double obPad=(atr>0.0?0.25*atr:0.0);
      if(px>=zLo-obPad && px<=zHi+obPad) obNear="Y";
      break;                                                // le plus recent seulement
   }

   // 3b) SWEEP de liquidite (v2.15, cle inexistante jusqu'ici — etude 16j) : une bougie recente
   // prend en MECHE le dernier swing high/low confirme ANTERIEUR, puis CLOTURE de retour du bon
   // cote (grab de liquidite). sweep=UP (buy-side prise) / DOWN (sell-side prise) / NONE.
   string sweep="NONE"; int sweepAge=0; string sweepDist="-";
   for(int s=1;s<=10 && s<barsAvail;s++){
      double swpH=iHigh(g_symbol,WorkTF,s), swpL=iLow(g_symbol,WorkTF,s), swpC=iClose(g_symbol,WorkTF,s);
      if(swpH<=0.0) break;
      double refH=0.0, refL=0.0; int qH=-1, qL=-1;          // swings confirmes STRICTEMENT anterieurs a la bougie s
      int mxq=MathMin(300,barsAvail-Swing_Left_Bars-Swing_Right_Bars-5);
      for(int q=s+Swing_Right_Bars+1;q<=mxq;q++){
         if(refH<=0.0 && IsSwingHigh(q)){ refH=iHigh(g_symbol,WorkTF,q); qH=q; }
         if(refL<=0.0 && IsSwingLow(q)) { refL=iLow(g_symbol,WorkTF,q);  qL=q; }
         if(refH>0.0 && refL>0.0) break;
      }
      // Revue adverse 14/07 : le niveau doit etre encore VIVANT — aucune bougie entre s (exclue)
      // et le swing (exclu) ne doit deja l'avoir depasse, sinon on etiquette un sweep sur un
      // niveau mort (deja balaye ou casse en BOS par une bougie intermediaire).
      bool refHAlive=(refH>0.0), refLAlive=(refL>0.0);
      for(int b=s+1;refHAlive && b<qH;b++) if(iHigh(g_symbol,WorkTF,b)>=refH) refHAlive=false;
      for(int b=s+1;refLAlive && b<qL;b++) if(iLow(g_symbol,WorkTF,b)<=refL)  refLAlive=false;
      if(refHAlive && swpH>refH && swpC<refH){ sweep="UP";   sweepAge=s; if(atr>0.0) sweepDist=StringFormat("%.2f",(swpH-refH)/atr); break; }
      if(refLAlive && swpL<refL && swpC>refL){ sweep="DOWN"; sweepAge=s; if(atr>0.0) sweepDist=StringFormat("%.2f",(refL-swpL)/atr); break; }
   }

   // 4) OTE : retracement 61.8-78.6 de la derniere impulsion swing-a-swing confirmee
   string ote="N", oteDir="NONE";
   int hs=-1, ls=-1;
   int mxs=MathMin(300,barsAvail-Swing_Left_Bars-Swing_Right_Bars-5);
   for(int s=Swing_Right_Bars+1;s<=mxs;s++){
      if(hs<0 && IsSwingHigh(s)) hs=s;
      if(ls<0 && IsSwingLow(s))  ls=s;
      if(hs>=0 && ls>=0) break;
   }
   if(hs>0 && ls>0 && hs!=ls){
      double swH=iHigh(g_symbol,WorkTF,hs), swL=iLow(g_symbol,WorkTF,ls);
      double rng=swH-swL;
      if(rng>0.0){
         if(hs<ls){                                        // swing high plus recent -> impulsion haussiere (low vers high)
            oteDir="BUY";
            double zTop=swH-0.618*rng, zBot=swH-0.786*rng;
            if(px>=zBot && px<=zTop) ote="Y";
         } else {                                          // swing low plus recent -> impulsion baissiere (high vers low)
            oteDir="SELL";
            double zBot=swL+0.618*rng, zTop=swL+0.786*rng;
            if(px>=zBot && px<=zTop) ote="Y";
         }
      }
   }

   // 5) AMD + cassure du range asiatique (00h-08h heure locale EA, jour courant)
   string asiaBreak="NONE";
   long adj=(SessionUseGMTClock ? (long)TimeGMT()-(long)TimeCurrent()+(long)SessionGMTOffsetHours*3600 : 0);
   datetime refLocal=(SessionUseGMTClock ? (datetime)((long)TimeCurrent()+adj) : iTime(g_symbol,WorkTF,1));
   MqlDateTime rdt; TimeToStruct(refLocal,rdt);
   double asiaHi=0.0, asiaLo=0.0; bool haveAsia=false;
   int scanMax=MathMin(300,barsAvail-1);
   for(int s=1;s<=scanMax;s++){
      datetime bt=iTime(g_symbol,WorkTF,s); if(bt<=0) break;
      MqlDateTime bdt; TimeToStruct((datetime)((long)bt+adj),bdt);
      if(bdt.day_of_year!=rdt.day_of_year || bdt.year!=rdt.year) break;   // on sort du jour courant
      if(bdt.hour>=0 && bdt.hour<8){
         double h=iHigh(g_symbol,WorkTF,s), l=iLow(g_symbol,WorkTF,s);
         if(!haveAsia){ asiaHi=h; asiaLo=l; haveAsia=true; }
         else { if(h>asiaHi) asiaHi=h; if(l<asiaLo) asiaLo=l; }
      }
   }
   if(haveAsia){
      for(int s=1;s<=scanMax;s++){                         // cassure la plus recente d'abord (shift croissant)
         datetime bt=iTime(g_symbol,WorkTF,s); if(bt<=0) break;
         MqlDateTime bdt; TimeToStruct((datetime)((long)bt+adj),bdt);
         if(bdt.day_of_year!=rdt.day_of_year || bdt.year!=rdt.year) break;
         if(bdt.hour<8) continue;
         double c=iClose(g_symbol,WorkTF,s);
         if(c>asiaHi){ asiaBreak="UP"; break; }
         if(c<asiaLo){ asiaBreak="DOWN"; break; }
      }
   }
   string amd="NEUTRAL";
   string sess=CurrentSession();
   int hLoc=SessionHour();
   if(sess=="Sydney" || sess=="Tokyo" || sess=="Asia_Sydney_Tokyo") amd="ACCUM";
   else if(sess=="London" && asiaBreak!="NONE" && hLoc<11) amd="MANIP";
   else if(sess=="Overlap_London_NewYork" || sess=="NewYork") amd="DIST";

   // smc_ver=2 : rupture de definition ob_ctx/ob_age au 14/07 (revue adverse) — les vues aval
   // qui agregent ob_* doivent splitter pre/post via cette cle (l'ancien ob_ctx etait sans variance).
   return StringFormat("smc_ver=2 liq_up_atr=%.2f liq_dn_atr=%.2f fvg=%s fvg_age=%d fvg_mit=%d fvg_size_atr=%s fvg_pen=%s fvg_near=%s ob_ctx=%s ob_age=%s ob_dir=%s ob_mit=%d ob_near=%s sweep=%s sweep_age=%d sweep_dist_atr=%s ote=%s ote_dir=%s amd=%s asia_break=%s",
      liqUp,liqDn,fvg,fvgAge,fvgMit,fvgSize,fvgPen,fvgNear,obCtx,obAge,obDir,obMit,obNear,sweep,sweepAge,sweepDist,ote,oteDir,amd,asiaBreak);
}

//====================================================================
// BIAIS HTF (MESURE seule) : position du close H4 cloture vs EMA200 H4
// avec bande neutre 0.2 pct. Handle cree UNE fois (paresseux), jamais par tick.
// Si les donnees H4 ne sont pas pretes -> NA, sans bloquer.
//====================================================================
string ComputeHTFBias()
{
   if(g_ema200H4==INVALID_HANDLE) g_ema200H4=iMA(g_symbol,PERIOD_H4,200,0,MODE_EMA,PRICE_CLOSE);
   if(g_ema200H4==INVALID_HANDLE) return "NA";
   double eb[1];
   if(CopyBuffer(g_ema200H4,0,1,1,eb)!=1) return "NA";    // bougie H4 cloturee (shift 1)
   double cH4=iClose(g_symbol,PERIOD_H4,1);
   if(eb[0]==EMPTY_VALUE) return "NA";                    // moins de 200 bougies H4 -> pas de biais
   if(cH4<=0.0 || eb[0]<=0.0) return "NA";
   if(cH4>eb[0]*1.002) return "UP";
   if(cH4<eb[0]*0.998) return "DOWN";
   return "FLAT";
}

// SHADOW AlphaGo (Phase 1) : lit les buffers Sig(2)/Dir(3) de l'indicateur AlphaGo_v11T sur la bougie
// cloturee (shift 1) et en formation (shift 0), et estime le repaint. LOG-ONLY : ne declenche jamais d'ordre.
string AlphaGoContext()
{
   g_agSigActive=false; g_agSigDir=0;
   if(!UseAlphaGoShadow) return "ag=off";
   if(g_alphaGoHandle==INVALID_HANDLE){ g_agFormingSet=false; return "ag=na"; }
   double sc[1], dc[1], s0[1], d0[1];
   bool okC = (CopyBuffer(g_alphaGoHandle,2,1,1,sc)==1 && CopyBuffer(g_alphaGoHandle,3,1,1,dc)==1);
   bool ok0 = (CopyBuffer(g_alphaGoHandle,2,0,1,s0)==1 && CopyBuffer(g_alphaGoHandle,3,0,1,d0)==1);
   if(!okC){ g_agFormingSet=false; return "ag=na"; }
   int cdir=(int)dc[0];
   string sdir=(cdir>0?"BUY":(cdir<0?"SELL":"-"));
   double sv=sc[0];
   string hassig=((sv!=EMPTY_VALUE && MathAbs(sv)>0.0)?"Y":"N");
   g_agSigActive=(hassig=="Y"); g_agSigDir=cdir;   // SHADOW->LIVE : expose le signal AlphaGo au routeur d'execution
   // repaint : la bougie qui vient de cloturer avait-elle une AUTRE direction quand elle etait en formation ?
   string repaint=(g_agFormingSet?((g_agFormingDir!=cdir)?"Y":"N"):"na");
   // memorise la direction EN FORMATION (shift 0) pour la comparer a sa cloture au prochain cycle
   if(ok0){ g_agFormingDir=(int)d0[0]; g_agFormingSet=true; } else { g_agFormingSet=false; }
   return StringFormat("ag_sig=%s ag_dir=%s ag_val=%s ag_repaint=%s ag_exec=%s",
                       hassig, sdir, DoubleToString(sv,2), repaint, (AlphaGoCanExecute?"Y":"N"));
}

// SIGNAL_DECISION_TRACE (Phase 1) : motif lisible du NON-signal selon le regime au moment de l'analyse.
string NoSignalReason()
{
   if(Strategy==5){
      if(g_autoMode==3) return "pas_de_breakout";
      if(g_autoMode==1) return "pas_extreme_bollinger";
      return "pas_de_cassure_structure";
   }
   if(Strategy==1) return "pas_de_breakout";
   if(Strategy==2) return "pas_extreme_bollinger";
   if(Strategy==3) return "pas_de_bougie_momentum";
   return "pas_de_cassure_structure";
}

// MESURE Ichimoku (Phase 2) : bougie cloturee (shift 1). Tenkan/Kijun sans ambiguite ;
// position vs Kumo lue au shift 1 (a valider contre le graphe si on veut la trader). LOG-ONLY.
string IchimokuContext()
{
   if(!IchimokuContextLog) return "ichi=off";
   if(g_ichiHandle==INVALID_HANDLE) return "ichi=na";
   double tk[1],kj[1],sa[1],sb[1];
   if(CopyBuffer(g_ichiHandle,0,1,1,tk)!=1 || CopyBuffer(g_ichiHandle,1,1,1,kj)!=1
      || CopyBuffer(g_ichiHandle,2,1,1,sa)!=1 || CopyBuffer(g_ichiHandle,3,1,1,sb)!=1) return "ichi=na";
   double c1=iClose(g_symbol,WorkTF,1);
   double khi=MathMax(sa[0],sb[0]), klo=MathMin(sa[0],sb[0]);
   string pos=(c1>khi?"above":(c1<klo?"below":"inside"));
   string kumo=(sa[0]>sb[0]?"bull":(sa[0]<sb[0]?"bear":"flat"));
   string tkkj=(tk[0]>kj[0]?"gt":(tk[0]<kj[0]?"lt":"eq"));
   string pkj=(c1>kj[0]?"gt":(c1<kj[0]?"lt":"eq"));
   return StringFormat("ichi_pos=%s ichi_kumo=%s ichi_tk_kj=%s ichi_price_kj=%s ichi_kijun_pts=%.0f",
      pos,kumo,tkkj,pkj,MathAbs(c1-kj[0])/_Point);
}

// MESURE Points Pivots journaliers (Phase 2) depuis l'OHLC de la veille (D1 shift 1). LOG-ONLY.
string PivotContext()
{
   if(!PivotContextLog) return "piv=off";
   double H=iHigh(g_symbol,PERIOD_D1,1), L=iLow(g_symbol,PERIOD_D1,1), C=iClose(g_symbol,PERIOD_D1,1);
   if(H<=0.0 || L<=0.0) return "piv=na";
   double pp=(H+L+C)/3.0, r1=2.0*pp-L, s1=2.0*pp-H, r2=pp+(H-L), s2=pp-(H-L);
   double px=iClose(g_symbol,WorkTF,1);
   double up=(px>=r1?r2:r1), dn=(px<=s1?s2:s1);
   string zone=(px>pp?"above_pp":(px<pp?"below_pp":"at_pp"));
   return StringFormat("piv_pp=%s piv_r1=%s piv_s1=%s piv_zone=%s piv_up_pts=%.0f piv_dn_pts=%.0f",
      DoubleToString(pp,_Digits),DoubleToString(r1,_Digits),DoubleToString(s1,_Digits),
      zone,MathAbs(up-px)/_Point,MathAbs(px-dn)/_Point);
}

// MESURE 3 unites de temps (Phase 2) : tendance EMA50 sur M15/H1/H4 + classe de convergence. LOG-ONLY.
string MTF3UTContext()
{
   if(!MTF3UTContextLog) return "mtf=off";
   double e[1]; int t15=0,t1=0,t4=0;
   if(g_emaM15!=INVALID_HANDLE && CopyBuffer(g_emaM15,0,1,1,e)==1){ double p=iClose(g_symbol,PERIOD_M15,1); t15=(p>e[0]?1:(p<e[0]?-1:0)); }
   if(g_emaH1!=INVALID_HANDLE  && CopyBuffer(g_emaH1,0,1,1,e)==1){ double p=iClose(g_symbol,PERIOD_H1,1);  t1=(p>e[0]?1:(p<e[0]?-1:0)); }
   if(g_emaH4!=INVALID_HANDLE  && CopyBuffer(g_emaH4,0,1,1,e)==1){ double p=iClose(g_symbol,PERIOD_H4,1);  t4=(p>e[0]?1:(p<e[0]?-1:0)); }
   int nz=(t15!=0)+(t1!=0)+(t4!=0);
   string cls;
   if(t15!=0 && t15==t1 && t1==t4)          cls="STRONG_ALIGNED";
   else if(t15!=0 && t15==t1 && t4==0)      cls="MEDIUM_01";
   else if(t15!=0 && t15==t4 && t1==0)      cls="MEDIUM_02";
   else if(nz==1)                           cls="WEAK";
   else if(t4!=0 && (t15==-t4 || t1==-t4))  cls="CONFLICT";
   else                                     cls="UNCLEAR";
   return StringFormat("mtf_m15=%d mtf_h1=%d mtf_h4=%d mtf_conv=%s",t15,t1,t4,cls);
}

// MESURE Phase 2b : plans de SL candidats au signal (distance en points), pour comparer les placements. LOG-ONLY.
string SLPlansContext(int dir,double atr)
{
   double c1=iClose(g_symbol,WorkTF,1);
   double slatr=SL_ATR_Multiplier*atr;
   double candle=(dir==1)?(c1-iLow(g_symbol,WorkTF,1)):(iHigh(g_symbol,WorkTF,1)-c1);
   double sw=0.0, lastLo=0,prevLo=0,lastHi=0,prevHi=0;
   if(dir==1){ if(FindLastTwoSwingLows(lastLo,prevLo) && lastLo>0) sw=c1-lastLo; }
   else      { if(FindLastTwoSwingHighs(lastHi,prevHi) && lastHi>0) sw=lastHi-c1; }
   double kij=0.0;
   if(g_ichiHandle!=INVALID_HANDLE){ double kj[1]; if(CopyBuffer(g_ichiHandle,1,1,1,kj)==1) kij=MathAbs(c1-kj[0]); }
   double p=(_Point>0?_Point:0.00001);
   return StringFormat("slplan_atr_pts=%.0f slplan_candle_pts=%.0f slplan_swing_pts=%.0f slplan_kijun_pts=%.0f",
      slatr/p, (candle>0?candle:0)/p, (sw>0?sw:0)/p, kij/p);
}

// MESURE Phase 2b : contrefactuel de sortie a la cloture. Balaye les bougies entree->cloture pour MFE/MAE en R
// et si le prix a atteint +1R (BE-1R aurait declenche). Cle par symbole (OnePositionOnly). LOG-ONLY.
string ComputeExitCounterfactual(long posid)
{
   string pk=(posid>0?IntegerToString((long)posid):g_symbol);
   string k="OF_IR."+pk;
   if(!ExitCFContextLog || !GlobalVariableCheck(k)) return "";
   double irisk=GlobalVariableGet(k);
   double iep=GlobalVariableGet("OF_IEP."+pk);
   datetime iet=(datetime)GlobalVariableGet("OF_IET."+pk);
   int idir=(int)GlobalVariableGet("OF_IDIR."+pk);
   GlobalVariableDel(k); GlobalVariableDel("OF_IEP."+pk); GlobalVariableDel("OF_IET."+pk); GlobalVariableDel("OF_IDIR."+pk);
   if(irisk<=0.0) return "";
   int startBar=iBarShift(g_symbol,WorkTF,iet,false);
   if(startBar<0) startBar=0;
   double hi=-DBL_MAX, lo=DBL_MAX; int cap=MathMin(startBar,500);
   for(int s=0;s<=cap;s++){ double H=iHigh(g_symbol,WorkTF,s), L=iLow(g_symbol,WorkTF,s); if(H>hi)hi=H; if(L<lo)lo=L; }
   if(hi<=-DBL_MAX || lo>=DBL_MAX) return "";
   double mfe_r,mae_r;
   if(idir==1){ mfe_r=(hi-iep)/irisk; mae_r=(iep-lo)/irisk; }
   else       { mfe_r=(iep-lo)/irisk; mae_r=(hi-iep)/irisk; }
   return StringFormat("cf_mfe_r=%.2f cf_mae_r=%.2f cf_be_would=%s",mfe_r,mae_r,(mfe_r>=1.0?"Y":"N"));
}

// OF->OMNI : lit le fichier-pont OF_<BASE>.txt (ecrit par le moteur Order Flow) pour BTC/ETH. Renseigne g_ofScore/g_ofDir/g_ofFresh.
bool ReadOFBridge()
{
   g_ofScore=0; g_ofDir=0; g_ofFresh=-1;
   string key=(StringFind(g_symbol,"BTC")>=0)?"BTC":((StringFind(g_symbol,"ETH")>=0)?"ETH":"");
   if(key=="") return false;
   int h=FileOpen("OF_"+key+".txt",FILE_READ|FILE_TXT|FILE_ANSI|FILE_COMMON|FILE_SHARE_READ|FILE_SHARE_WRITE);  // FILE_ANSI : le pont est en UTF-8 (sinon MQL5 lit en UTF-16 -> charabia)
   if(h==INVALID_HANDLE) return false;
   string line=""; if(!FileIsEnding(h)) line=FileReadString(h);
   FileClose(h);
   int ps=StringFind(line,"score="); if(ps>=0) g_ofScore=(int)StringToInteger(StringSubstr(line,ps+6));
   int pd=StringFind(line,"dir=");   if(pd>=0) g_ofDir=(int)StringToInteger(StringSubstr(line,pd+4));
   int pt=StringFind(line,"ts=");    if(pt>=0){ long ts=(long)StringToInteger(StringSubstr(line,pt+3)); g_ofFresh=(long)TimeCurrent()*1000-ts; }
   return true;
}
string OFCryptoContext()
{
   if(!UseOFCryptoLog || !ReadOFBridge()) return "";
   string fresh=(MathAbs((double)g_ofFresh)<300000)?"Y":"N";   // robuste a un petit decalage horloge serveur/pont
   return StringFormat("of_score=%d of_dir=%d of_fresh=%s",g_ofScore,g_ofDir,fresh);
}
// OF->OMNI : multiplicateur de sizing crypto leger selon le score OF (1.0 hors crypto / pont perime). Zone 1.
double OFCryptoMultiplier(int sdir)
{
   if(!UseOFCryptoSizing) return 1.0;
   if(StringFind(g_symbol,"BTC")<0 && StringFind(g_symbol,"ETH")<0) return 1.0;
   if(!ReadOFBridge()) return 1.0;                       // pont absent -> neutre
   if(MathAbs((double)g_ofFresh)>=300000) return 1.0;   // pont perime -> neutre (fail-safe)
   if(g_ofScore*sdir>=60)  return 1.15;               // OF fortement aligne
   if(g_ofScore*sdir<=-60) return 0.85;               // OF fortement contra
   return 1.0;
}

void ComputeContext()
{
   g_ctx="";
   ResetExternalStatus();
   double c1=iClose(g_symbol,WorkTF,1);
   string trend="PLAT"; double ema[1],adx[1],rsi[1];
   if(g_emaHandle!=INVALID_HANDLE && CopyBuffer(g_emaHandle,0,1,1,ema)==1){ if(c1>ema[0]) trend="HAUSSIER"; else if(c1<ema[0]) trend="BAISSIER"; }
   double a=0.0,r=0.0;
   if(g_adxHandle!=INVALID_HANDLE && CopyBuffer(g_adxHandle,0,1,1,adx)==1) a=adx[0];
   if(g_rsiHandle!=INVALID_HANDLE && CopyBuffer(g_rsiHandle,0,1,1,rsi)==1) r=rsi[0];
   g_tcBias=TCBiasSafe();   // SIGNAL TC lu a chaque signal -> journalise + neutralise si fichier absent/perime/invalide
   LoadTCDetailSafe();
   RefreshExternalStatusForLog(); // statut fiable meme sur NO_SIGNAL, sans appel DeepSeek embarque
   string sess=CurrentSession();
   g_ctx=StringFormat("regime=%s sym_key=%s session=%s session_style=%s %s tendance=%s ADX=%.0f RSI=%.0f TCbias=%.2f TCtrend=%s TCrr=%s TCassess=%s TCscore=%s TCconf=%s TChorizons=%s TCst=%s TCstAge=%s TCreason=%s TCage=%s TCpubLocal=%s TCpivot=%s TCtargets=%s ext=%s/%s/%s/%s events=%s",
      RegimeName(), SymbolBridgeKey(), sess, SessionStyle(), SessionPairFit(), trend, a, r, g_tcBias, TCField("trend"), TCField("rr"), TCField("assessment"), TCField("score_action"), TCField("score_confidence"), TCField("score_horizon_relation"), TCField("st_trend"), TCField("st_age_h"), TCField("score_reason"), TCField("published_age_h"), TCField("published_local_gmt1"), TCField("pivot"), TCField("targets"),
      g_aiStatus, g_newsStatus, g_macroStatus, g_tcStatus, (g_externalEvents==""?"-":g_externalEvents));
   // v2.15 (etape 1 plan de niveau) : dernier biais TC + age reel MEME en STALE/MISSING (l'etude 16j
   // ne pouvait pas mesurer la fraicheur : TCbias=0 force sur 278 lignes STALE) + exposition compte.
   // v2.16 : note TradingView (2e porte) mesuree sur TOUT le flux, executee ou pas.
   g_gateCtx="";
   g_tvBias=TVBiasSafe();
   g_ctx+=StringFormat(" TClastBias=%.2f TClastAgeH=%.1f acct_pos=%d TVbias=%.2f TVstatus=%s",
      g_tcLastBias,g_tcLastAgeH,(int)PositionsTotal(),g_tvBias,g_tvStatus);
   if(g_setupCtx!="") g_ctx+=" "+g_setupCtx;
   if(SMCContextLog) g_ctx+=" "+ComputeSMCContext();   // BLOC SMC (mesure seule) : 1x par bougie cloturee
   if(HTFBiasContextLog) g_ctx+=" htf_bias="+ComputeHTFBias();   // BIAIS HTF (mesure seule) : close H4 vs EMA200 H4
   g_ctx+=" "+AlphaGoContext();   // SHADOW AlphaGo (Phase 1) : sig/dir/repaint, log-only
   if(IchimokuContextLog) g_ctx+=" "+IchimokuContext();   // MESURE Ichimoku (Phase 2), log-only
   if(PivotContextLog)    g_ctx+=" "+PivotContext();       // MESURE Points Pivots (Phase 2), log-only
   if(MTF3UTContextLog)   g_ctx+=" "+MTF3UTContext();      // MESURE 3 unites de temps (Phase 2), log-only
   if(UseOFCryptoLog){ string ofc=OFCryptoContext(); if(ofc!="") g_ctx+=" "+ofc; }   // OF->OMNI : score Order Flow crypto (mesure)
}

int OpenCSV(){ int f=FILE_CSV|FILE_READ|FILE_WRITE|FILE_SHARE_READ|FILE_SHARE_WRITE; if(UseCommonCSVFolder) f|=FILE_COMMON; return FileOpen(CSVFileName,f,';'); }
void WriteHeaderIfEmpty(int h){ if(FileSize(h)!=0) return;
   FileWrite(h,"DateTime","Symbol","TF","Session","Dir","Entry","SL","TP","Lot","RiskPct","Spread","ATR","Reason","ExitReason","Profit","ExitPrice","Context"); }
void EnsureCSVHeader(){ if(!EnableCSVJournal) return; int h=OpenCSV(); if(h==INVALID_HANDLE){Print("CHOCH|CSV_FAIL ",GetLastError());return;} WriteHeaderIfEmpty(h); FileClose(h); }
void LogRow(string reason,int dir,double entry,double sl,double tp,double lot,double riskPct,double spread,double atr,string exitReason="-",double profit=0.0,double exitPrice=0.0)
{
   if(!EnableCSVJournal) return; int h=OpenCSV(); if(h==INVALID_HANDLE) return; WriteHeaderIfEmpty(h); FileSeek(h,0,SEEK_END);
   string ctx=g_ctx;
   if(g_gateCtx!="") ctx+=" "+g_gateCtx;   // v2.16 : etiquette d'attribution TC|TV|BOTH|-
   if(g_tcPlanCtx!="") ctx+=" "+g_tcPlanCtx;
   if(g_riskCtx!="") ctx+=" "+g_riskCtx;
   if(g_whiplashCtx!="") ctx+=" "+g_whiplashCtx;
   if(g_entryPlansCtx!="") ctx+=" "+g_entryPlansCtx;   // plans B/C + zones (mesure v2.12, OBS_SIGNAL seulement)
   FileWrite(h, TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES), g_symbol, EnumToString(WorkTF), CurrentSession(),
      (dir==1?"BUY":(dir==-1?"SELL":"-")),
      DoubleToString(entry,_Digits), DoubleToString(sl,_Digits), DoubleToString(tp,_Digits),
      DoubleToString(lot,2), DoubleToString(riskPct,2), DoubleToString(spread,1), DoubleToString(atr,_Digits),
      reason, (exitReason==""?"-":exitReason), DoubleToString(profit,2), DoubleToString(exitPrice,_Digits), ctx);
   FileClose(h);
}
//+------------------------------------------------------------------+
// Exécuteur zone-based (méthode des cours) piloté par le cerveau Python. Inclus EN FIN de fichier
// pour voir tous les globals/fonctions ci-dessus. Actif seulement si UseZoneFeed=true.
#include "OmniZoneExec.mqh"
//+------------------------------------------------------------------+
