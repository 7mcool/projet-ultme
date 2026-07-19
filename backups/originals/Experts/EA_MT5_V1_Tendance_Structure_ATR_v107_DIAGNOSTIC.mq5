//+------------------------------------------------------------------+
//| EA_MT5_V1_Tendance_Structure_ATR_v107_DIAGNOSTIC.mq5                        |
//| V1 stricte : EMA 200 + Structure simple + ATR                    |
//| Backtest et compte demo uniquement. Compte reel bloque.          |
//+------------------------------------------------------------------+
#property strict
#property version   "1.07"
#property description "EA MT5 V1.07 DIAGNOSTIC - Tendance + Structure + ATR - Backtest/Demo uniquement"

#include <Trade/Trade.mqh>

CTrade trade;

//====================================================================
// PARAMETRES GENERAUX
//====================================================================
input string          SymbolToTrade       = "";          // Vide = symbole du graphique
input ENUM_TIMEFRAMES Timeframe           = PERIOD_H1;    // H1 par defaut
input ulong           MagicNumber         = 2026061201;   // Identifiant unique EA
input bool            AllowDemoOnly       = true;         // Bloque les comptes reels hors backtest
input int             MaxTradesPerDay     = 3;            // Maximum 3 trades/jour
input bool            OnePositionOnly     = true;         // Une seule position a la fois
input bool            DiagnosticOnly      = true;         // true = aucun ordre, journalise les signaux
input double          MaxSpreadPoints     = 0.0;          // 0 = pas de filtre spread

//====================================================================
// PARAMETRES STRATEGIE
//====================================================================
input int             EMA_Period          = 200;          // EMA 200
input int             ATR_Period          = 14;           // ATR 14
input double          ATR_Min_Points      = 1.0;          // ATR minimum en points
input double          ATR_Max_Points      = 0.0;          // 0 = pas de maximum ATR
input int             Swing_Left_Bars     = 2;            // Swing : 2 bougies a gauche
input int             Swing_Right_Bars    = 2;            // Swing : 2 bougies a droite
input int             EntryScoreMin       = 70;           // Score minimum d'entree

//====================================================================
// PARAMETRES SCORING
//====================================================================
input int             EMA_Points          = 40;           // Points EMA
input int             Structure_Points    = 35;           // Points structure
input int             ATR_Points          = 25;           // Points ATR

//====================================================================
// PARAMETRES RISQUE
//====================================================================
input double          RiskPercent         = 0.5;          // Risque simule par trade en %
input double          MaxDailyLossPercent = 2.0;          // Perte journaliere max simulee
input double          MaxDrawdownPercent  = 10.0;         // Drawdown max simule
input double          SL_ATR_Multiplier   = 1.5;          // SL = 1.5 x ATR
input double          RiskReward          = 1.5;          // TP = 1.5R

//====================================================================
// PARAMETRES JOURNAL
//====================================================================
input bool            EnableCSVJournal    = true;         // Journal CSV actif
input string          CSVFileName         = "EA_V107_Diagnostic_Journal.csv";
input bool            UseCommonCSVFolder  = true;         // True = Common\Files

//====================================================================
// VARIABLES GLOBALES
//====================================================================
string   g_symbol = "";
int      g_emaHandle = INVALID_HANDLE;
int      g_atrHandle = INVALID_HANDLE;
datetime g_lastBarTime = 0;
datetime g_lastLoggedRealBlockBar = 0;
int      g_totalTradesOpened = 0;

struct MarketState
{
   datetime barTime;
   double   closePrice;
   double   emaValue;
   double   atrValue;
   double   atrPoints;
   string   structure;
   int      scoreBuy;
   int      scoreSell;
   double   entryPrice;
   double   stopLoss;
   double   takeProfit;
   double   lot;
   string   signal;
   string   reason;
   int      tradesToday;
   double   dailyLossPercent;
   double   drawdownPercent;
   double   riskBaseCapital;
   double   riskMoney;
   double   minLotBroker;
   double   maxLotBroker;
   double   lotStep;
   double   lotCalculated;
   double   requiredRiskForMinLot;
   double   requiredBalanceForMinLot;
   double   slDistancePoints;
   double   tickValue;
   double   tickSize;
   double   lossPerLot;
   double   spreadPoints;
   string   entryBlockedReason;
   ulong    ticket;
};

//====================================================================
// INIT / DEINIT
//====================================================================
int OnInit()
{
   g_symbol = SymbolToTrade;
   if(g_symbol == "")
      g_symbol = _Symbol;

   if(!SymbolSelect(g_symbol, true))
   {
      Print("EA_V1_LOG | INIT_FAILED | SYMBOL_SELECT_FAILED | symbol=", g_symbol);
      return INIT_FAILED;
   }

   trade.SetExpertMagicNumber(MagicNumber);
   trade.SetDeviationInPoints(20);

   g_emaHandle = iMA(g_symbol, Timeframe, EMA_Period, 0, MODE_EMA, PRICE_CLOSE);
   if(g_emaHandle == INVALID_HANDLE)
   {
      Print("EA_V1_LOG | INIT_FAILED | EMA_HANDLE_FAILED");
      return INIT_FAILED;
   }

   g_atrHandle = iATR(g_symbol, Timeframe, ATR_Period);
   if(g_atrHandle == INVALID_HANDLE)
   {
      Print("EA_V1_LOG | INIT_FAILED | ATR_HANDLE_FAILED");
      return INIT_FAILED;
   }

   EnsureCSVHeader();

   MarketState s;
   ResetState(s);
   s.signal = "NONE";
   s.reason = "INIT_OK";
   s.tradesToday = CountTradesToday();
   s.dailyLossPercent = GetDailyLossPercent();
   s.drawdownPercent = GetDrawdownPercent();
   WriteCSV(s);

   Print("EA_V1_LOG | INIT_OK | version=1.07_DIAGNOSTIC | symbol=", g_symbol,
         " | timeframe=", EnumToString(Timeframe),
         " | csv=", CSVFileName,
         " | commonFolder=", (UseCommonCSVFolder ? "true" : "false"),
         " | riskBase=", DoubleToString(GetRiskBaseCapital(), 2));

   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(g_emaHandle != INVALID_HANDLE)
      IndicatorRelease(g_emaHandle);

   if(g_atrHandle != INVALID_HANDLE)
      IndicatorRelease(g_atrHandle);

   Comment("");
   Print("EA_V1_LOG | DEINIT | reason=", reason);
}

//====================================================================
// EXECUTION PRINCIPALE
//====================================================================
void OnTick()
{
   datetime currentBarTime = iTime(g_symbol, Timeframe, 0);
   if(currentBarTime <= 0)
      return;

   // L'EA analyse uniquement a l'ouverture d'une nouvelle bougie.
   // Donc la decision porte sur la derniere bougie cloturee.
   if(currentBarTime == g_lastBarTime)
      return;

   g_lastBarTime = currentBarTime;
   ProcessClosedBar(currentBarTime);
}

// Retour personnalise pour l'optimiseur : nombre de trades ouverts.
double OnTester()
{
   return (double)g_totalTradesOpened;
}

void ProcessClosedBar(datetime currentBarTime)
{
   MarketState s;
   ResetState(s);
   s.barTime = currentBarTime;
   s.tradesToday = CountTradesToday();
   s.dailyLossPercent = GetDailyLossPercent();
   s.drawdownPercent = GetDrawdownPercent();

   if(!BuildMarketState(s))
   {
      s.signal = "NONE";
      if(s.reason == "")
         s.reason = "DATA_NOT_READY";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      PrintState(s);
      ShowChartState(s);
      return;
   }

   // Securite : blocage compte reel. Le backtest reste autorise.
   if(IsRealAccountBlocked())
   {
      s.signal = "NONE";
      s.reason = "REAL_ACCOUNT_BLOCKED";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      Alert("EA_MT5_V1 bloque : compte reel interdit en V1.");
      PrintState(s);
      ShowChartState(s);
      return;
   }

   // Limite de perte journaliere simulee.
   if(s.dailyLossPercent >= MaxDailyLossPercent)
   {
      s.signal = "NONE";
      s.reason = "DAILY_LOSS_LIMIT";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      PrintState(s);
      ShowChartState(s);
      return;
   }

   // Limite de drawdown simule.
   if(s.drawdownPercent >= MaxDrawdownPercent)
   {
      s.signal = "NONE";
      s.reason = "DRAWDOWN_LIMIT";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      PrintState(s);
      ShowChartState(s);
      return;
   }

   // Maximum trades par jour.
   if(s.tradesToday >= MaxTradesPerDay)
   {
      s.signal = "NONE";
      s.reason = "MAX_TRADES_REACHED";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      PrintState(s);
      ShowChartState(s);
      return;
   }

   // Une seule position a la fois.
   if(OnePositionOnly && HasOpenPositionOnSymbol())
   {
      s.signal = "NONE";
      s.reason = "POSITION_ALREADY_OPEN";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      PrintState(s);
      ShowChartState(s);
      return;
   }

   // Choix du signal selon score. La strategie reste identique a la V1.
   if(s.scoreBuy >= EntryScoreMin && s.scoreBuy > s.scoreSell)
   {
      s.signal = "BUY";
      s.reason = "BUY_SCORE_OK";
      TryOpenPosition(s, ORDER_TYPE_BUY);
   }
   else if(s.scoreSell >= EntryScoreMin && s.scoreSell > s.scoreBuy)
   {
      s.signal = "SELL";
      s.reason = "SELL_SCORE_OK";
      TryOpenPosition(s, ORDER_TYPE_SELL);
   }
   else
   {
      s.signal = "NONE";
      if(s.atrPoints < ATR_Min_Points)
         s.reason = "ATR_TOO_LOW";
      else if(ATR_Max_Points > 0.0 && s.atrPoints > ATR_Max_Points)
         s.reason = "ATR_TOO_HIGH";
      else
         s.reason = "SCORE_TOO_LOW";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
   }

   PrintState(s);
   ShowChartState(s);
}

//====================================================================
// CONSTRUCTION DE L'ETAT MARCHE
//====================================================================
void ResetState(MarketState &s)
{
   s.barTime = TimeCurrent();
   s.closePrice = 0.0;
   s.emaValue = 0.0;
   s.atrValue = 0.0;
   s.atrPoints = 0.0;
   s.structure = "Neutral";
   s.scoreBuy = 0;
   s.scoreSell = 0;
   s.entryPrice = 0.0;
   s.stopLoss = 0.0;
   s.takeProfit = 0.0;
   s.lot = 0.0;
   s.signal = "NONE";
   s.reason = "";
   s.tradesToday = 0;
   s.dailyLossPercent = 0.0;
   s.drawdownPercent = 0.0;
   s.riskBaseCapital = 0.0;
   s.riskMoney = 0.0;
   s.minLotBroker = 0.0;
   s.maxLotBroker = 0.0;
   s.lotStep = 0.0;
   s.lotCalculated = 0.0;
   s.requiredRiskForMinLot = 0.0;
   s.requiredBalanceForMinLot = 0.0;
   s.slDistancePoints = 0.0;
   s.tickValue = 0.0;
   s.tickSize = 0.0;
   s.lossPerLot = 0.0;
   s.spreadPoints = 0.0;
   s.entryBlockedReason = "NONE";
   s.ticket = 0;
}

bool BuildMarketState(MarketState &s)
{
   int barsRequired = EMA_Period + ATR_Period + Swing_Left_Bars + Swing_Right_Bars + 20;
   if(Bars(g_symbol, Timeframe) < barsRequired)
   {
      s.reason = "DATA_NOT_READY";
      return false;
   }

   double closeArr[1];
   if(CopyClose(g_symbol, Timeframe, 1, 1, closeArr) != 1)
   {
      s.reason = "DATA_NOT_READY";
      return false;
   }
   s.closePrice = closeArr[0];

   double emaArr[1];
   if(CopyBuffer(g_emaHandle, 0, 1, 1, emaArr) != 1)
   {
      s.reason = "DATA_NOT_READY";
      return false;
   }
   s.emaValue = emaArr[0];

   double atrArr[1];
   if(CopyBuffer(g_atrHandle, 0, 1, 1, atrArr) != 1)
   {
      s.reason = "DATA_NOT_READY";
      return false;
   }
   s.atrValue = atrArr[0];
   s.atrPoints = s.atrValue / _Point;

   s.structure = DetectStructure();

   bool atrOK = IsATRAcceptable(s.atrPoints);

   s.scoreBuy = 0;
   s.scoreSell = 0;

   if(s.closePrice > s.emaValue)
      s.scoreBuy += EMA_Points;
   if(s.closePrice < s.emaValue)
      s.scoreSell += EMA_Points;

   if(s.structure == "Bullish")
      s.scoreBuy += Structure_Points;
   if(s.structure == "Bearish")
      s.scoreSell += Structure_Points;

   if(atrOK)
   {
      s.scoreBuy += ATR_Points;
      s.scoreSell += ATR_Points;
   }

   UpdateStaticDiagnostics(s);

   return true;
}

bool IsATRAcceptable(double atrPoints)
{
   if(atrPoints < ATR_Min_Points)
      return false;

   if(ATR_Max_Points > 0.0 && atrPoints > ATR_Max_Points)
      return false;

   return true;
}

//====================================================================
// STRUCTURE DE MARCHE SIMPLE : SWINGS 2/2 PAR DEFAUT
//====================================================================
string DetectStructure()
{
   double lastHigh = 0.0, prevHigh = 0.0;
   double lastLow = 0.0, prevLow = 0.0;

   bool okHigh = FindLastTwoSwingHighs(lastHigh, prevHigh);
   bool okLow = FindLastTwoSwingLows(lastLow, prevLow);

   if(!okHigh || !okLow)
      return "Neutral";

   if(lastHigh > prevHigh && lastLow > prevLow)
      return "Bullish";

   if(lastLow < prevLow && lastHigh < prevHigh)
      return "Bearish";

   return "Neutral";
}

bool FindLastTwoSwingHighs(double &lastSwing, double &prevSwing)
{
   lastSwing = 0.0;
   prevSwing = 0.0;
   int found = 0;
   int maxLookback = MathMin(300, Bars(g_symbol, Timeframe) - Swing_Left_Bars - Swing_Right_Bars - 5);

   for(int shift = Swing_Right_Bars + 1; shift <= maxLookback; shift++)
   {
      if(IsSwingHigh(shift))
      {
         if(found == 0)
            lastSwing = iHigh(g_symbol, Timeframe, shift);
         else if(found == 1)
         {
            prevSwing = iHigh(g_symbol, Timeframe, shift);
            return true;
         }
         found++;
      }
   }
   return false;
}

bool FindLastTwoSwingLows(double &lastSwing, double &prevSwing)
{
   lastSwing = 0.0;
   prevSwing = 0.0;
   int found = 0;
   int maxLookback = MathMin(300, Bars(g_symbol, Timeframe) - Swing_Left_Bars - Swing_Right_Bars - 5);

   for(int shift = Swing_Right_Bars + 1; shift <= maxLookback; shift++)
   {
      if(IsSwingLow(shift))
      {
         if(found == 0)
            lastSwing = iLow(g_symbol, Timeframe, shift);
         else if(found == 1)
         {
            prevSwing = iLow(g_symbol, Timeframe, shift);
            return true;
         }
         found++;
      }
   }
   return false;
}

bool IsSwingHigh(int shift)
{
   double center = iHigh(g_symbol, Timeframe, shift);
   if(center <= 0.0)
      return false;

   // Bougies plus anciennes = shift + i
   for(int i = 1; i <= Swing_Left_Bars; i++)
   {
      if(center <= iHigh(g_symbol, Timeframe, shift + i))
         return false;
   }

   // Bougies plus recentes deja cloturees = shift - i
   for(int i = 1; i <= Swing_Right_Bars; i++)
   {
      if(center <= iHigh(g_symbol, Timeframe, shift - i))
         return false;
   }

   return true;
}

bool IsSwingLow(int shift)
{
   double center = iLow(g_symbol, Timeframe, shift);
   if(center <= 0.0)
      return false;

   for(int i = 1; i <= Swing_Left_Bars; i++)
   {
      if(center >= iLow(g_symbol, Timeframe, shift + i))
         return false;
   }

   for(int i = 1; i <= Swing_Right_Bars; i++)
   {
      if(center >= iLow(g_symbol, Timeframe, shift - i))
         return false;
   }

   return true;
}

//====================================================================
// OUVERTURE POSITION + SL/TP OBLIGATOIRES
//====================================================================
void TryOpenPosition(MarketState &s, ENUM_ORDER_TYPE orderType)
{
   MqlTick tick;
   if(!SymbolInfoTick(g_symbol, tick))
   {
      s.reason = "DATA_NOT_READY";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      return;
   }

   int digits = (int)SymbolInfoInteger(g_symbol, SYMBOL_DIGITS);
   double slDistance = SL_ATR_Multiplier * s.atrValue;
   s.slDistancePoints = slDistance / _Point;
   s.spreadPoints = (tick.ask - tick.bid) / _Point;

   if(slDistance <= 0.0)
   {
      s.reason = "DATA_NOT_READY";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      return;
   }

   if(orderType == ORDER_TYPE_BUY)
   {
      s.entryPrice = tick.ask;
      s.stopLoss = s.entryPrice - slDistance;
      s.takeProfit = s.entryPrice + (slDistance * RiskReward);
   }
   else
   {
      s.entryPrice = tick.bid;
      s.stopLoss = s.entryPrice + slDistance;
      s.takeProfit = s.entryPrice - (slDistance * RiskReward);
   }

   s.entryPrice = NormalizeDouble(s.entryPrice, digits);
   s.stopLoss = NormalizeDouble(s.stopLoss, digits);
   s.takeProfit = NormalizeDouble(s.takeProfit, digits);

   if(s.stopLoss <= 0.0 || s.takeProfit <= 0.0)
   {
      s.reason = "INVALID_SL_TP";
      s.entryBlockedReason = s.reason;
      WriteCSV(s);
      return;
   }

   bool lotOK = CalculateLotDiagnostics(s, orderType, s.entryPrice, s.stopLoss, slDistance);

   // Filtre spread. 0 = filtre desactive.
   if(MaxSpreadPoints > 0.0 && s.spreadPoints > MaxSpreadPoints)
   {
      s.reason = "SPREAD_TOO_HIGH";
      s.entryBlockedReason = "SPREAD_TOO_HIGH";
      WriteCSV(s);
      return;
   }

   if(!lotOK || s.lot <= 0.0)
   {
      s.reason = "LOT_TOO_SMALL";
      s.entryBlockedReason = "LOT_TOO_SMALL";
      WriteCSV(s);
      return;
   }

   if(DiagnosticOnly)
   {
      s.reason = "DIAGNOSTIC_ONLY";
      s.entryBlockedReason = "TRADE_WOULD_BE_ACCEPTED_NO_ORDER";
      s.ticket = 0;
      WriteCSV(s);
      return;
   }

   bool sent = false;
   if(orderType == ORDER_TYPE_BUY)
      sent = trade.Buy(s.lot, g_symbol, 0.0, s.stopLoss, s.takeProfit, "EA_MT5_V107 BUY");
   else
      sent = trade.Sell(s.lot, g_symbol, 0.0, s.stopLoss, s.takeProfit, "EA_MT5_V107 SELL");

   if(sent)
   {
      s.ticket = trade.ResultOrder();
      g_totalTradesOpened++;
      s.reason = (orderType == ORDER_TYPE_BUY ? "BUY_SCORE_OK" : "SELL_SCORE_OK");
      s.entryBlockedReason = "NONE";
   }
   else
   {
      s.ticket = 0;
      s.reason = "ORDER_SEND_FAILED_" + IntegerToString((int)trade.ResultRetcode());
      s.entryBlockedReason = s.reason;
      Print("EA_V1_LOG | ORDER_FAILED | retcode=", trade.ResultRetcode(),
            " | description=", trade.ResultRetcodeDescription());
   }

   WriteCSV(s);
}

//====================================================================
// CALCUL LOT SELON RISQUE SIMULE
//====================================================================
bool CalculateLotDiagnostics(MarketState &s,
                             ENUM_ORDER_TYPE orderType,
                             double entryPrice,
                             double stopLoss,
                             double slDistance)
{
   UpdateStaticDiagnostics(s);

   s.riskBaseCapital = GetRiskBaseCapital();
   if(s.riskBaseCapital <= 0.0 || RiskPercent <= 0.0 || slDistance <= 0.0)
      return false;

   if(s.minLotBroker <= 0.0 || s.maxLotBroker <= 0.0 || s.lotStep <= 0.0)
      return false;

   double profitCheck = 0.0;
   if(OrderCalcProfit(orderType, g_symbol, 1.0, entryPrice, stopLoss, profitCheck))
      s.lossPerLot = MathAbs(profitCheck);

   // Fallback si le broker ne retourne pas correctement OrderCalcProfit.
   if(s.lossPerLot <= 0.0)
   {
      if(s.tickSize <= 0.0 || s.tickValue <= 0.0)
         return false;
      s.lossPerLot = (slDistance / s.tickSize) * s.tickValue;
   }

   if(s.lossPerLot <= 0.0)
      return false;

   s.riskMoney = s.riskBaseCapital * (RiskPercent / 100.0);
   s.lotCalculated = s.riskMoney / s.lossPerLot;
   s.requiredRiskForMinLot = s.lossPerLot * s.minLotBroker;

   if(RiskPercent > 0.0)
      s.requiredBalanceForMinLot = s.requiredRiskForMinLot / (RiskPercent / 100.0);
   else
      s.requiredBalanceForMinLot = 0.0;

   // Regle V107 : on ne force jamais le lot minimum.
   if(s.lotCalculated < s.minLotBroker)
   {
      s.lot = 0.0;
      Print("EA_V1_LOG | LOT_DIAGNOSTIC | riskBase=", DoubleToString(s.riskBaseCapital, 2),
            " | riskMoney=", DoubleToString(s.riskMoney, 2),
            " | lossPerLot=", DoubleToString(s.lossPerLot, 2),
            " | lotCalculated=", DoubleToString(s.lotCalculated, 8),
            " | minLot=", DoubleToString(s.minLotBroker, 4),
            " | requiredRiskMinLot=", DoubleToString(s.requiredRiskForMinLot, 2),
            " | requiredBalanceMinLot=", DoubleToString(s.requiredBalanceForMinLot, 2));
      return false;
   }

   double finalLot = s.lotCalculated;
   if(finalLot > s.maxLotBroker)
      finalLot = s.maxLotBroker;

   finalLot = MathFloor(finalLot / s.lotStep) * s.lotStep;
   finalLot = NormalizeDouble(finalLot, VolumeDigits(s.lotStep));

   if(finalLot < s.minLotBroker)
   {
      s.lot = 0.0;
      return false;
   }

   s.lot = finalLot;
   return true;
}

void UpdateStaticDiagnostics(MarketState &s)
{
   MqlTick tick;
   if(SymbolInfoTick(g_symbol, tick))
      s.spreadPoints = (tick.ask - tick.bid) / _Point;

   s.minLotBroker = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_MIN);
   s.maxLotBroker = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_MAX);
   s.lotStep = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_STEP);
   s.tickValue = SymbolInfoDouble(g_symbol, SYMBOL_TRADE_TICK_VALUE);
   s.tickSize = SymbolInfoDouble(g_symbol, SYMBOL_TRADE_TICK_SIZE);
}

int VolumeDigits(double step)
{
   if(step <= 0.0)
      return 2;

   int digits = 0;
   double x = step;
   while(digits < 8 && MathAbs(x - MathRound(x)) > 0.00000001)
   {
      x *= 10.0;
      digits++;
   }
   return digits;
}


//====================================================================
// CAPITAL DE RISQUE : DEPOT DU TESTEUR / COMPTE DEMO
//====================================================================
double GetRiskBaseCapital()
{
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   if(balance <= 0.0)
      balance = AccountInfoDouble(ACCOUNT_EQUITY);

   return balance;
}

//====================================================================
// SECURITE COMPTE REEL
//====================================================================
bool IsRealAccountBlocked()
{
   if(!AllowDemoOnly)
      return false;

   // Le backtest est autorise par le cahier technique.
   if(MQLInfoInteger(MQL_TESTER))
      return false;

   long mode = AccountInfoInteger(ACCOUNT_TRADE_MODE);
   if(mode == ACCOUNT_TRADE_MODE_REAL)
      return true;

   return false;
}

//====================================================================
// LIMITES DE TRADING
//====================================================================
bool HasOpenPositionOnSymbol()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;

      string sym = PositionGetString(POSITION_SYMBOL);
      if(sym == g_symbol)
         return true;
   }
   return false;
}

int CountTradesToday()
{
   datetime start = StartOfDay(TimeCurrent());
   datetime end = TimeCurrent();

   if(!HistorySelect(start, end))
      return 0;

   int count = 0;
   int total = HistoryDealsTotal();

   for(int i = 0; i < total; i++)
   {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;

      string sym = HistoryDealGetString(deal, DEAL_SYMBOL);
      long magic = HistoryDealGetInteger(deal, DEAL_MAGIC);
      long entry = HistoryDealGetInteger(deal, DEAL_ENTRY);

      if(sym == g_symbol && (ulong)magic == MagicNumber && entry == DEAL_ENTRY_IN)
         count++;
   }

   return count;
}

double GetDailyLossPercent()
{
   double profit = GetClosedProfit(StartOfDay(TimeCurrent()), TimeCurrent());
   if(profit >= 0.0)
      return 0.0;

   double base = GetRiskBaseCapital();

   if(base <= 0.0)
      return 0.0;

   return MathAbs(profit) / base * 100.0;
}

double GetDrawdownPercent()
{
   // Drawdown simule base sur le profit ferme depuis le debut de l'historique disponible.
   datetime from = D'2000.01.01 00:00';
   datetime to = TimeCurrent();

   if(!HistorySelect(from, to))
      return 0.0;

   double base = GetRiskBaseCapital();
   double equity = base;
   double peak = base;
   double maxDD = 0.0;

   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
   {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;

      string sym = HistoryDealGetString(deal, DEAL_SYMBOL);
      long magic = HistoryDealGetInteger(deal, DEAL_MAGIC);
      long entry = HistoryDealGetInteger(deal, DEAL_ENTRY);

      if(sym != g_symbol || (ulong)magic != MagicNumber)
         continue;

      if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_INOUT)
      {
         double p = HistoryDealGetDouble(deal, DEAL_PROFIT)
                  + HistoryDealGetDouble(deal, DEAL_SWAP)
                  + HistoryDealGetDouble(deal, DEAL_COMMISSION);
         equity += p;

         if(equity > peak)
            peak = equity;

         if(peak > 0.0)
         {
            double dd = (peak - equity) / peak * 100.0;
            if(dd > maxDD)
               maxDD = dd;
         }
      }
   }

   return maxDD;
}

double GetClosedProfit(datetime from, datetime to)
{
   if(!HistorySelect(from, to))
      return 0.0;

   double profit = 0.0;
   int total = HistoryDealsTotal();

   for(int i = 0; i < total; i++)
   {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;

      string sym = HistoryDealGetString(deal, DEAL_SYMBOL);
      long magic = HistoryDealGetInteger(deal, DEAL_MAGIC);
      long entry = HistoryDealGetInteger(deal, DEAL_ENTRY);

      if(sym != g_symbol || (ulong)magic != MagicNumber)
         continue;

      if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_INOUT)
      {
         profit += HistoryDealGetDouble(deal, DEAL_PROFIT)
                 + HistoryDealGetDouble(deal, DEAL_SWAP)
                 + HistoryDealGetDouble(deal, DEAL_COMMISSION);
      }
   }

   return profit;
}

datetime StartOfDay(datetime t)
{
   MqlDateTime dt;
   TimeToStruct(t, dt);
   dt.hour = 0;
   dt.min = 0;
   dt.sec = 0;
   return StructToTime(dt);
}

//====================================================================
// JOURNAL CSV
//====================================================================
void EnsureCSVHeader()
{
   if(!EnableCSVJournal)
      return;

   int flags = FILE_CSV | FILE_READ | FILE_WRITE | FILE_SHARE_READ | FILE_SHARE_WRITE;
   if(UseCommonCSVFolder)
      flags |= FILE_COMMON;

   int handle = FileOpen(CSVFileName, flags, ';');
   if(handle == INVALID_HANDLE)
   {
      Print("EA_V1_LOG | CSV_OPEN_FAILED | error=", GetLastError());
      return;
   }

   if(FileSize(handle) == 0)
   {
      FileWrite(handle,
                "DateTime", "Symbol", "Timeframe", "Signal", "ScoreBuy", "ScoreSell",
                "EMAValue", "ClosePrice", "Structure", "ATRValue", "EntryPrice",
                "StopLoss", "TakeProfit", "Lot", "RiskPercent", "Reason",
                "TradesToday", "DailyLossPercent", "DrawdownPercent", "Ticket",
                "MinLotBroker", "LotStep", "LotCalculated", "RequiredRiskForMinLot",
                "RequiredBalanceForMinLot", "SLDistancePoints", "TickValue", "TickSize",
                "SpreadPoints", "EntryBlockedReason");
   }

   FileClose(handle);
}

void WriteCSV(const MarketState &s)
{
   if(!EnableCSVJournal)
      return;

   int flags = FILE_CSV | FILE_READ | FILE_WRITE | FILE_SHARE_READ | FILE_SHARE_WRITE;
   if(UseCommonCSVFolder)
      flags |= FILE_COMMON;

   int handle = FileOpen(CSVFileName, flags, ';');
   if(handle == INVALID_HANDLE)
   {
      Print("EA_V1_LOG | CSV_WRITE_FAILED | error=", GetLastError());
      return;
   }

   if(FileSize(handle) == 0)
   {
      FileWrite(handle,
                "DateTime", "Symbol", "Timeframe", "Signal", "ScoreBuy", "ScoreSell",
                "EMAValue", "ClosePrice", "Structure", "ATRValue", "EntryPrice",
                "StopLoss", "TakeProfit", "Lot", "RiskPercent", "Reason",
                "TradesToday", "DailyLossPercent", "DrawdownPercent", "Ticket",
                "MinLotBroker", "LotStep", "LotCalculated", "RequiredRiskForMinLot",
                "RequiredBalanceForMinLot", "SLDistancePoints", "TickValue", "TickSize",
                "SpreadPoints", "EntryBlockedReason");
   }

   FileSeek(handle, 0, SEEK_END);

   FileWrite(handle,
             TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS),
             g_symbol,
             EnumToString(Timeframe),
             s.signal,
             s.scoreBuy,
             s.scoreSell,
             DoubleToString(s.emaValue, _Digits),
             DoubleToString(s.closePrice, _Digits),
             s.structure,
             DoubleToString(s.atrValue, _Digits),
             DoubleToString(s.entryPrice, _Digits),
             DoubleToString(s.stopLoss, _Digits),
             DoubleToString(s.takeProfit, _Digits),
             DoubleToString(s.lot, 8),
             DoubleToString(RiskPercent, 2),
             s.reason,
             s.tradesToday,
             DoubleToString(s.dailyLossPercent, 2),
             DoubleToString(s.drawdownPercent, 2),
             (long)s.ticket,
             DoubleToString(s.minLotBroker, 8),
             DoubleToString(s.lotStep, 8),
             DoubleToString(s.lotCalculated, 8),
             DoubleToString(s.requiredRiskForMinLot, 2),
             DoubleToString(s.requiredBalanceForMinLot, 2),
             DoubleToString(s.slDistancePoints, 1),
             DoubleToString(s.tickValue, 8),
             DoubleToString(s.tickSize, _Digits),
             DoubleToString(s.spreadPoints, 1),
             s.entryBlockedReason);

   FileClose(handle);
}

//====================================================================
// AFFICHAGE ET LOG
//====================================================================
void PrintState(const MarketState &s)
{
   Print("EA_V1_LOG | ", s.reason,
         " | blocked=", s.entryBlockedReason,
         " | symbol=", g_symbol,
         " | signal=", s.signal,
         " | buyScore=", s.scoreBuy,
         " | sellScore=", s.scoreSell,
         " | structure=", s.structure,
         " | atrPoints=", DoubleToString(s.atrPoints, 1),
         " | spread=", DoubleToString(s.spreadPoints, 1),
         " | lotCalc=", DoubleToString(s.lotCalculated, 8),
         " | lotFinal=", DoubleToString(s.lot, 8),
         " | minLot=", DoubleToString(s.minLotBroker, 4),
         " | reqBalanceMinLot=", DoubleToString(s.requiredBalanceForMinLot, 2),
         " | tradesToday=", s.tradesToday,
         " | dailyLoss=", DoubleToString(s.dailyLossPercent, 2), "%",
         " | dd=", DoubleToString(s.drawdownPercent, 2), "%");
}

void ShowChartState(const MarketState &s)
{
   Comment("EA_MT5_V1_Tendance_Structure_ATR v1.07 DIAGNOSTIC\n",
           "Symbol: ", g_symbol, " | TF: ", EnumToString(Timeframe), "\n",
           "DiagnosticOnly: ", (DiagnosticOnly ? "YES" : "NO"), " | Signal: ", s.signal, "\n",
           "Reason: ", s.reason, " | Blocked: ", s.entryBlockedReason, "\n",
           "Score BUY: ", s.scoreBuy, " | Score SELL: ", s.scoreSell, "\n",
           "Structure: ", s.structure, " | ATR points: ", DoubleToString(s.atrPoints, 1), "\n",
           "Spread points: ", DoubleToString(s.spreadPoints, 1), " / Max: ", DoubleToString(MaxSpreadPoints, 1), "\n",
           "Lot calc: ", DoubleToString(s.lotCalculated, 8), " | Min lot: ", DoubleToString(s.minLotBroker, 4), "\n",
           "Required balance min lot: ", DoubleToString(s.requiredBalanceForMinLot, 2), "\n",
           "Trades today: ", s.tradesToday, "/", MaxTradesPerDay, "\n",
           "CSV: ", CSVFileName, " | Common folder: ", (UseCommonCSVFolder ? "YES" : "NO"));
}
//+------------------------------------------------------------------+
