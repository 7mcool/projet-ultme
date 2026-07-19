//+------------------------------------------------------------------+
//| EA_MT5_V1_Tendance_Structure_ATR.mq5                             |
//| V1 : Tendance + Structure + ATR                                  |
//| Usage strict : backtest et compte demo uniquement                |
//+------------------------------------------------------------------+
#property strict
#property version   "1.00"
#property description "EA MT5 V1 - EMA200 + Structure swings + ATR. Demo/backtest only."

#include <Trade/Trade.mqh>

CTrade trade;

//+------------------------------------------------------------------+
//| Parametres generaux                                               |
//+------------------------------------------------------------------+
input string          SymbolToTrade      = "";          // Symbole a trader. Vide = symbole du graphique
input ENUM_TIMEFRAMES Timeframe          = PERIOD_H1;    // Timeframe par defaut H1
input ulong           MagicNumber        = 2026061201;   // Identifiant unique de l'EA
input bool            AllowDemoOnly      = true;         // V1 : compte reel bloque dans tous les cas
input int             MaxTradesPerDay    = 3;            // Maximum de trades par jour
input bool            OnePositionOnly    = true;         // Une seule position a la fois

//+------------------------------------------------------------------+
//| Parametres strategie                                              |
//+------------------------------------------------------------------+
input int             EMA_Period         = 200;          // EMA de tendance
input int             ATR_Period         = 14;           // ATR de volatilite
input double          ATR_Min_Points     = 1.0;          // ATR minimum en points
input double          ATR_Max_Points     = 0.0;          // ATR maximum en points. 0 = desactive
input int             Swing_Left_Bars    = 2;            // Bougies a gauche pour swing
input int             Swing_Right_Bars   = 2;            // Bougies a droite pour swing
input int             EntryScoreMin      = 70;           // Score minimum d'entree

//+------------------------------------------------------------------+
//| Parametres scoring                                                |
//+------------------------------------------------------------------+
input int             EMA_Points         = 40;           // Points tendance EMA
input int             Structure_Points   = 35;           // Points structure
input int             ATR_Points         = 25;           // Points ATR

//+------------------------------------------------------------------+
//| Parametres risque simule                                          |
//+------------------------------------------------------------------+
input double          ReferenceCapital   = 10.0;         // Capital de reference simule
input double          RiskPercent        = 0.5;          // Risque simule par trade en %
input double          MaxDailyLossPercent= 2.0;          // Perte journaliere max en %
input double          MaxDrawdownPercent = 10.0;         // Drawdown max en %
input double          SL_ATR_Multiplier  = 1.5;          // SL = multiplicateur ATR
input double          RiskReward         = 1.5;          // TP = RiskReward x distance SL
input bool            DoNotForceMinLot   = true;         // Ne pas forcer si lot < lot minimum

//+------------------------------------------------------------------+
//| Parametres journal                                                |
//+------------------------------------------------------------------+
input bool            EnableCSVJournal   = true;         // Activer journal CSV
input string          CSVFileName        = "EA_V1_Journal.csv"; // Nom du fichier CSV

//+------------------------------------------------------------------+
//| Variables globales                                                |
//+------------------------------------------------------------------+
string   g_symbol             = "";
int      g_emaHandle          = INVALID_HANDLE;
int      g_atrHandle          = INVALID_HANDLE;
datetime g_lastBarTime        = 0;
bool     g_realAccountAlerted = false;

//+------------------------------------------------------------------+
//| Structures internes                                               |
//+------------------------------------------------------------------+
struct MarketState
{
   bool   ok;
   double ema;
   double atr;
   double atrPoints;
   double closePrice;
   string structure;
   bool   atrOk;
   string atrReason;
   int    scoreBuy;
   int    scoreSell;
   double lastSwingHigh;
   double prevSwingHigh;
   double lastSwingLow;
   double prevSwingLow;
};

struct SimStats
{
   double currentEquity;
   double peakEquity;
   double dailyLossPercent;
   double drawdownPercent;
   int    tradesToday;
};

//+------------------------------------------------------------------+
//| Initialisation                                                    |
//+------------------------------------------------------------------+
int OnInit()
{
   g_symbol = SymbolToTrade;
   if(g_symbol == "")
      g_symbol = _Symbol;

   if(!SymbolSelect(g_symbol, true))
   {
      Print("Erreur : impossible de selectionner le symbole ", g_symbol);
      return INIT_FAILED;
   }

   trade.SetExpertMagicNumber((long)MagicNumber);
   trade.SetDeviationInPoints(20);

   g_emaHandle = iMA(g_symbol, Timeframe, EMA_Period, 0, MODE_EMA, PRICE_CLOSE);
   if(g_emaHandle == INVALID_HANDLE)
   {
      Print("Erreur : creation handle EMA impossible.");
      return INIT_FAILED;
   }

   g_atrHandle = iATR(g_symbol, Timeframe, ATR_Period);
   if(g_atrHandle == INVALID_HANDLE)
   {
      Print("Erreur : creation handle ATR impossible.");
      return INIT_FAILED;
   }

   InitCSVJournal();

   if(IsRealAccount())
   {
      Alert("EA_MT5_V1 bloque : compte reel detecte. Aucun ordre ne sera envoye.");
      Print("EA_MT5_V1 bloque : compte reel detecte. Mode journalisation seulement.");
      g_realAccountAlerted = true;
   }

   Print("EA_MT5_V1 initialise sur ", g_symbol, " / ", EnumToString(Timeframe));
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Desinitialisation                                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   if(g_emaHandle != INVALID_HANDLE)
      IndicatorRelease(g_emaHandle);

   if(g_atrHandle != INVALID_HANDLE)
      IndicatorRelease(g_atrHandle);
}

//+------------------------------------------------------------------+
//| Boucle principale                                                 |
//+------------------------------------------------------------------+
void OnTick()
{
   if(!IsNewBar())
      return;

   MarketState state;
   ResetMarketState(state);
   bool stateOk = BuildMarketState(state);

   SimStats stats;
   UpdateSimStats(stats);

   // Securite obligatoire : aucun trade sur compte reel.
   if(IsRealAccount())
   {
      if(!g_realAccountAlerted)
      {
         Alert("EA_MT5_V1 bloque : compte reel detecte. Aucun ordre ne sera envoye.");
         g_realAccountAlerted = true;
      }

      WriteCSV("NONE", state, 0.0, 0.0, 0.0, 0.0, RiskPercent,
               "REAL_ACCOUNT_BLOCKED", stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   if(!stateOk)
   {
      WriteCSV("NONE", state, 0.0, 0.0, 0.0, 0.0, RiskPercent,
               "NOT_ENOUGH_DATA", stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   // Limite de perte journaliere simulee.
   if(stats.dailyLossPercent >= MaxDailyLossPercent)
   {
      WriteCSV("NONE", state, 0.0, 0.0, 0.0, 0.0, RiskPercent,
               "DAILY_LOSS_LIMIT", stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   // Limite de drawdown simule.
   if(stats.drawdownPercent >= MaxDrawdownPercent)
   {
      WriteCSV("NONE", state, 0.0, 0.0, 0.0, 0.0, RiskPercent,
               "DRAWDOWN_LIMIT", stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   // Maximum trades par jour.
   if(stats.tradesToday >= MaxTradesPerDay)
   {
      WriteCSV("NONE", state, 0.0, 0.0, 0.0, 0.0, RiskPercent,
               "MAX_TRADES_REACHED", stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   // Une seule position a la fois.
   if(OnePositionOnly && PositionExistsOnSymbol(g_symbol))
   {
      WriteCSV("NONE", state, 0.0, 0.0, 0.0, 0.0, RiskPercent,
               "POSITION_ALREADY_OPEN", stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   // ATR obligatoire dans la zone acceptable.
   if(!state.atrOk)
   {
      WriteCSV("NONE", state, 0.0, 0.0, 0.0, 0.0, RiskPercent,
               state.atrReason, stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   // Decision finale selon score.
   string signal = "NONE";
   string reason = "SCORE_TOO_LOW";

   if(state.scoreBuy >= EntryScoreMin && state.scoreBuy > state.scoreSell)
   {
      signal = "BUY";
      reason = "BUY_SCORE_OK";
   }
   else if(state.scoreSell >= EntryScoreMin && state.scoreSell > state.scoreBuy)
   {
      signal = "SELL";
      reason = "SELL_SCORE_OK";
   }

   if(signal == "NONE")
   {
      WriteCSV("NONE", state, 0.0, 0.0, 0.0, 0.0, RiskPercent,
               reason, stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   ExecuteTrade(signal, reason, state, stats);
}

//+------------------------------------------------------------------+
//| Detection nouvelle bougie                                         |
//+------------------------------------------------------------------+
bool IsNewBar()
{
   datetime currentBarTime = iTime(g_symbol, Timeframe, 0);
   if(currentBarTime <= 0)
      return false;

   if(currentBarTime == g_lastBarTime)
      return false;

   g_lastBarTime = currentBarTime;
   return true;
}

//+------------------------------------------------------------------+
//| Compte reel bloque                                                |
//+------------------------------------------------------------------+
bool IsRealAccount()
{
   ENUM_ACCOUNT_TRADE_MODE mode = (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
   return (mode == ACCOUNT_TRADE_MODE_REAL);
}

//+------------------------------------------------------------------+
//| Initialisation et reset MarketState                               |
//+------------------------------------------------------------------+
void ResetMarketState(MarketState &state)
{
   state.ok            = false;
   state.ema           = 0.0;
   state.atr           = 0.0;
   state.atrPoints     = 0.0;
   state.closePrice    = 0.0;
   state.structure     = "Neutral";
   state.atrOk         = false;
   state.atrReason     = "ATR_TOO_LOW";
   state.scoreBuy      = 0;
   state.scoreSell     = 0;
   state.lastSwingHigh = 0.0;
   state.prevSwingHigh = 0.0;
   state.lastSwingLow  = 0.0;
   state.prevSwingLow  = 0.0;
}

//+------------------------------------------------------------------+
//| Construction de l'etat marche                                     |
//+------------------------------------------------------------------+
bool BuildMarketState(MarketState &state)
{
   int minBars = MathMax(EMA_Period, ATR_Period) + Swing_Left_Bars + Swing_Right_Bars + 10;
   int bars = Bars(g_symbol, Timeframe);
   if(bars < minBars)
      return false;

   double emaBuffer[];
   double atrBuffer[];
   ArraySetAsSeries(emaBuffer, true);
   ArraySetAsSeries(atrBuffer, true);

   // Valeurs sur la derniere bougie cloturee : shift 1.
   if(CopyBuffer(g_emaHandle, 0, 1, 1, emaBuffer) != 1)
      return false;

   if(CopyBuffer(g_atrHandle, 0, 1, 1, atrBuffer) != 1)
      return false;

   state.ema        = emaBuffer[0];
   state.atr        = atrBuffer[0];
   state.closePrice = iClose(g_symbol, Timeframe, 1);

   double point = SymbolInfoDouble(g_symbol, SYMBOL_POINT);
   if(point <= 0.0)
      return false;

   state.atrPoints = state.atr / point;

   DetectStructure(state);
   CheckATR(state);
   CalculateScores(state);

   state.ok = true;
   return true;
}

//+------------------------------------------------------------------+
//| Verification ATR acceptable                                       |
//+------------------------------------------------------------------+
void CheckATR(MarketState &state)
{
   state.atrOk = true;
   state.atrReason = "ATR_OK";

   if(state.atrPoints < ATR_Min_Points)
   {
      state.atrOk = false;
      state.atrReason = "ATR_TOO_LOW";
      return;
   }

   if(ATR_Max_Points > 0.0 && state.atrPoints > ATR_Max_Points)
   {
      state.atrOk = false;
      state.atrReason = "ATR_TOO_HIGH";
      return;
   }
}

//+------------------------------------------------------------------+
//| Calcul des scores achat / vente                                   |
//+------------------------------------------------------------------+
void CalculateScores(MarketState &state)
{
   state.scoreBuy = 0;
   state.scoreSell = 0;

   if(state.closePrice > state.ema)
      state.scoreBuy += EMA_Points;

   if(state.closePrice < state.ema)
      state.scoreSell += EMA_Points;

   if(state.structure == "Bullish")
      state.scoreBuy += Structure_Points;

   if(state.structure == "Bearish")
      state.scoreSell += Structure_Points;

   if(state.atrOk)
   {
      state.scoreBuy += ATR_Points;
      state.scoreSell += ATR_Points;
   }
}

//+------------------------------------------------------------------+
//| Detection structure avec swings simples                           |
//+------------------------------------------------------------------+
void DetectStructure(MarketState &state)
{
   state.structure = "Neutral";

   int bars = Bars(g_symbol, Timeframe);
   int maxShift = MathMin(300, bars - Swing_Left_Bars - 1);
   int startShift = Swing_Right_Bars + 1; // Evite la bougie en formation.

   int foundHigh = 0;
   int foundLow  = 0;

   for(int shift = startShift; shift <= maxShift; shift++)
   {
      if(foundHigh < 2 && IsSwingHigh(shift))
      {
         double highValue = iHigh(g_symbol, Timeframe, shift);

         if(foundHigh == 0)
            state.lastSwingHigh = highValue;
         else
            state.prevSwingHigh = highValue;

         foundHigh++;
      }

      if(foundLow < 2 && IsSwingLow(shift))
      {
         double lowValue = iLow(g_symbol, Timeframe, shift);

         if(foundLow == 0)
            state.lastSwingLow = lowValue;
         else
            state.prevSwingLow = lowValue;

         foundLow++;
      }

      if(foundHigh >= 2 && foundLow >= 2)
         break;
   }

   if(foundHigh < 2 || foundLow < 2)
   {
      state.structure = "Neutral";
      return;
   }

   bool bullish = (state.lastSwingHigh > state.prevSwingHigh &&
                   state.lastSwingLow  > state.prevSwingLow);

   bool bearish = (state.lastSwingLow  < state.prevSwingLow &&
                   state.lastSwingHigh < state.prevSwingHigh);

   if(bullish)
      state.structure = "Bullish";
   else if(bearish)
      state.structure = "Bearish";
   else
      state.structure = "Neutral";
}

//+------------------------------------------------------------------+
//| Swing high : haut > hauts voisins                                 |
//+------------------------------------------------------------------+
bool IsSwingHigh(const int shift)
{
   if(shift - Swing_Right_Bars < 1)
      return false;

   double centerHigh = iHigh(g_symbol, Timeframe, shift);

   for(int i = 1; i <= Swing_Left_Bars; i++)
   {
      if(centerHigh <= iHigh(g_symbol, Timeframe, shift + i))
         return false;
   }

   for(int i = 1; i <= Swing_Right_Bars; i++)
   {
      if(centerHigh <= iHigh(g_symbol, Timeframe, shift - i))
         return false;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Swing low : bas < bas voisins                                     |
//+------------------------------------------------------------------+
bool IsSwingLow(const int shift)
{
   if(shift - Swing_Right_Bars < 1)
      return false;

   double centerLow = iLow(g_symbol, Timeframe, shift);

   for(int i = 1; i <= Swing_Left_Bars; i++)
   {
      if(centerLow >= iLow(g_symbol, Timeframe, shift + i))
         return false;
   }

   for(int i = 1; i <= Swing_Right_Bars; i++)
   {
      if(centerLow >= iLow(g_symbol, Timeframe, shift - i))
         return false;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Execution de trade                                                |
//+------------------------------------------------------------------+
void ExecuteTrade(const string signal,
                  const string reason,
                  MarketState &state,
                  SimStats &stats)
{
   int digits = (int)SymbolInfoInteger(g_symbol, SYMBOL_DIGITS);
   double price = 0.0;

   if(signal == "BUY")
      price = SymbolInfoDouble(g_symbol, SYMBOL_ASK);
   else if(signal == "SELL")
      price = SymbolInfoDouble(g_symbol, SYMBOL_BID);

   if(price <= 0.0 || state.atr <= 0.0 || SL_ATR_Multiplier <= 0.0 || RiskReward <= 0.0)
   {
      WriteCSV(signal, state, price, 0.0, 0.0, 0.0, RiskPercent,
               "INVALID_PARAMETERS", stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   double slDistance = SL_ATR_Multiplier * state.atr;

   // Respect du stop level broker : on refuse au lieu de modifier la strategie.
   int stopsLevel = (int)SymbolInfoInteger(g_symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double minStopDistance = stopsLevel * SymbolInfoDouble(g_symbol, SYMBOL_POINT);

   if(stopsLevel > 0 && slDistance < minStopDistance)
   {
      WriteCSV(signal, state, price, 0.0, 0.0, 0.0, RiskPercent,
               "INVALID_STOPS", stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   double stopLoss = 0.0;
   double takeProfit = 0.0;

   if(signal == "BUY")
   {
      stopLoss   = price - slDistance;
      takeProfit = price + (slDistance * RiskReward);
   }
   else
   {
      stopLoss   = price + slDistance;
      takeProfit = price - (slDistance * RiskReward);
   }

   stopLoss   = NormalizeDouble(stopLoss, digits);
   takeProfit = NormalizeDouble(takeProfit, digits);
   price      = NormalizeDouble(price, digits);

   double rawLot = 0.0;
   double lot    = 0.0;
   string lotReason = "";

   if(!CalculateLot(slDistance, rawLot, lot, lotReason))
   {
      WriteCSV(signal, state, price, stopLoss, takeProfit, rawLot, RiskPercent,
               lotReason, stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, 0);
      return;
   }

   bool sent = false;

   if(signal == "BUY")
      sent = trade.Buy(lot, g_symbol, price, stopLoss, takeProfit, "EA_MT5_V1 BUY");
   else if(signal == "SELL")
      sent = trade.Sell(lot, g_symbol, price, stopLoss, takeProfit, "EA_MT5_V1 SELL");

   ulong ticket = trade.ResultOrder();

   if(sent)
   {
      WriteCSV(signal, state, price, stopLoss, takeProfit, lot, RiskPercent,
               reason, stats.tradesToday + 1,
               stats.dailyLossPercent, stats.drawdownPercent, ticket);
   }
   else
   {
      string failReason = "ORDER_SEND_FAILED_" + IntegerToString((int)trade.ResultRetcode());
      WriteCSV(signal, state, price, stopLoss, takeProfit, lot, RiskPercent,
               failReason, stats.tradesToday,
               stats.dailyLossPercent, stats.drawdownPercent, ticket);
   }
}

//+------------------------------------------------------------------+
//| Calcul lot selon risque simule                                    |
//+------------------------------------------------------------------+
bool CalculateLot(const double slDistance,
                  double &rawLot,
                  double &lot,
                  string &reason)
{
   rawLot = 0.0;
   lot = 0.0;
   reason = "";

   if(ReferenceCapital <= 0.0 || RiskPercent <= 0.0 || slDistance <= 0.0)
   {
      reason = "INVALID_RISK";
      return false;
   }

   double tickSize = SymbolInfoDouble(g_symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickValue = SymbolInfoDouble(g_symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);

   if(tickValue <= 0.0)
      tickValue = SymbolInfoDouble(g_symbol, SYMBOL_TRADE_TICK_VALUE);

   if(tickSize <= 0.0 || tickValue <= 0.0)
   {
      reason = "INVALID_SYMBOL_VALUE";
      return false;
   }

   double riskMoney = ReferenceCapital * (RiskPercent / 100.0);
   double lossPerLot = (slDistance / tickSize) * tickValue;

   if(lossPerLot <= 0.0)
   {
      reason = "INVALID_RISK";
      return false;
   }

   rawLot = riskMoney / lossPerLot;

   double minLot = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_MAX);
   double step   = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_STEP);

   if(minLot <= 0.0 || maxLot <= 0.0 || step <= 0.0)
   {
      reason = "INVALID_VOLUME_RULES";
      return false;
   }

   if(rawLot < minLot && DoNotForceMinLot)
   {
      reason = "LOT_TOO_SMALL";
      lot = rawLot;
      return false;
   }

   double volumeToNormalize = rawLot;

   if(volumeToNormalize < minLot)
      volumeToNormalize = minLot;

   if(volumeToNormalize > maxLot)
      volumeToNormalize = maxLot;

   lot = NormalizeVolume(volumeToNormalize, step);

   if(lot < minLot)
   {
      if(DoNotForceMinLot)
      {
         reason = "LOT_TOO_SMALL";
         return false;
      }
      lot = minLot;
   }

   if(lot > maxLot)
      lot = maxLot;

   reason = "LOT_OK";
   return true;
}

//+------------------------------------------------------------------+
//| Normalisation volume selon step broker                            |
//+------------------------------------------------------------------+
double NormalizeVolume(const double volume, const double step)
{
   if(step <= 0.0)
      return volume;

   double normalized = MathFloor(volume / step) * step;
   int digits = VolumeDigits(step);
   return NormalizeDouble(normalized, digits);
}

//+------------------------------------------------------------------+
//| Nombre de decimales volume                                        |
//+------------------------------------------------------------------+
int VolumeDigits(const double step)
{
   int digits = 0;
   double value = step;

   while(digits < 8 && MathAbs(value - MathRound(value)) > 0.00000001)
   {
      value *= 10.0;
      digits++;
   }

   return digits;
}

//+------------------------------------------------------------------+
//| Verification position ouverte sur symbole                         |
//+------------------------------------------------------------------+
bool PositionExistsOnSymbol(const string symbol)
{
   for(int i = 0; i < PositionsTotal(); i++)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;

      if(!PositionSelectByTicket(ticket))
         continue;

      if(PositionGetString(POSITION_SYMBOL) == symbol)
         return true;
   }

   return false;
}

//+------------------------------------------------------------------+
//| Statistiques simulees : trades jour, perte jour, drawdown         |
//+------------------------------------------------------------------+
void UpdateSimStats(SimStats &stats)
{
   stats.currentEquity     = ReferenceCapital;
   stats.peakEquity        = ReferenceCapital;
   stats.dailyLossPercent  = 0.0;
   stats.drawdownPercent   = 0.0;
   stats.tradesToday       = 0;

   double safeCapital = ReferenceCapital;
   if(safeCapital <= 0.0)
      safeCapital = 1.0;

   datetime now = TimeCurrent();
   datetime dayStart = StartOfDay(now);

   double equity = safeCapital;
   double peak   = safeCapital;
   double pnlBeforeDay = 0.0;

   if(!HistorySelect(0, now))
   {
      stats.currentEquity = safeCapital;
      stats.peakEquity = safeCapital;
      return;
   }

   int totalDeals = HistoryDealsTotal();

   for(int i = 0; i < totalDeals; i++)
   {
      ulong dealTicket = HistoryDealGetTicket(i);
      if(dealTicket == 0)
         continue;

      string dealSymbol = HistoryDealGetString(dealTicket, DEAL_SYMBOL);
      long dealMagic = HistoryDealGetInteger(dealTicket, DEAL_MAGIC);

      if(dealSymbol != g_symbol || dealMagic != (long)MagicNumber)
         continue;

      datetime dealTime = (datetime)HistoryDealGetInteger(dealTicket, DEAL_TIME);
      long entryType = HistoryDealGetInteger(dealTicket, DEAL_ENTRY);

      double dealPnl = HistoryDealGetDouble(dealTicket, DEAL_PROFIT)
                     + HistoryDealGetDouble(dealTicket, DEAL_SWAP)
                     + HistoryDealGetDouble(dealTicket, DEAL_COMMISSION);

      if(dealTime < dayStart)
         pnlBeforeDay += dealPnl;

      equity += dealPnl;
      if(equity > peak)
         peak = equity;

      if(dealTime >= dayStart && (entryType == DEAL_ENTRY_IN || entryType == DEAL_ENTRY_INOUT))
         stats.tradesToday++;
   }

   double dayStartEquity = safeCapital + pnlBeforeDay;
   if(dayStartEquity <= 0.0)
      dayStartEquity = safeCapital;

   stats.currentEquity = equity;
   stats.peakEquity = peak;

   if(dayStartEquity > 0.0 && equity < dayStartEquity)
      stats.dailyLossPercent = ((dayStartEquity - equity) / dayStartEquity) * 100.0;

   if(peak > 0.0 && equity < peak)
      stats.drawdownPercent = ((peak - equity) / peak) * 100.0;
}

//+------------------------------------------------------------------+
//| Debut du jour                                                     |
//+------------------------------------------------------------------+
datetime StartOfDay(const datetime value)
{
   MqlDateTime dt;
   TimeToStruct(value, dt);
   dt.hour = 0;
   dt.min  = 0;
   dt.sec  = 0;
   return StructToTime(dt);
}

//+------------------------------------------------------------------+
//| Initialisation du journal CSV                                     |
//+------------------------------------------------------------------+
void InitCSVJournal()
{
   if(!EnableCSVJournal)
      return;

   int handle = FileOpen(CSVFileName, FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI, ',');
   if(handle == INVALID_HANDLE)
   {
      Print("Erreur ouverture CSV : ", CSVFileName, " / code ", GetLastError());
      return;
   }

   if(FileSize(handle) == 0)
   {
      FileWrite(handle,
                "DateTime",
                "Symbol",
                "Timeframe",
                "Signal",
                "ScoreBuy",
                "ScoreSell",
                "EMAValue",
                "ClosePrice",
                "Structure",
                "ATRValue",
                "EntryPrice",
                "StopLoss",
                "TakeProfit",
                "Lot",
                "RiskPercent",
                "Reason",
                "TradesToday",
                "DailyLossPercent",
                "DrawdownPercent",
                "Ticket");
   }

   FileClose(handle);
}

//+------------------------------------------------------------------+
//| Ecriture du journal CSV                                           |
//+------------------------------------------------------------------+
void WriteCSV(const string signal,
              MarketState &state,
              const double entryPrice,
              const double stopLoss,
              const double takeProfit,
              const double lot,
              const double riskPercent,
              const string reason,
              const int tradesToday,
              const double dailyLossPercent,
              const double drawdownPercent,
              const ulong ticket)
{
   if(!EnableCSVJournal)
      return;

   int handle = FileOpen(CSVFileName, FILE_READ | FILE_WRITE | FILE_CSV | FILE_ANSI, ',');
   if(handle == INVALID_HANDLE)
   {
      Print("Erreur ecriture CSV : ", CSVFileName, " / code ", GetLastError());
      return;
   }

   FileSeek(handle, 0, SEEK_END);

   FileWrite(handle,
             TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS),
             g_symbol,
             EnumToString(Timeframe),
             signal,
             state.scoreBuy,
             state.scoreSell,
             DoubleToString(state.ema, _DigitsForSymbol()),
             DoubleToString(state.closePrice, _DigitsForSymbol()),
             state.structure,
             DoubleToString(state.atr, _DigitsForSymbol()),
             DoubleToString(entryPrice, _DigitsForSymbol()),
             DoubleToString(stopLoss, _DigitsForSymbol()),
             DoubleToString(takeProfit, _DigitsForSymbol()),
             DoubleToString(lot, 8),
             DoubleToString(riskPercent, 2),
             reason,
             tradesToday,
             DoubleToString(dailyLossPercent, 2),
             DoubleToString(drawdownPercent, 2),
             (string)ticket);

   FileClose(handle);
}

//+------------------------------------------------------------------+
//| Digits du symbole                                                 |
//+------------------------------------------------------------------+
int _DigitsForSymbol()
{
   int digits = (int)SymbolInfoInteger(g_symbol, SYMBOL_DIGITS);
   if(digits < 0)
      digits = _Digits;
   return digits;
}
//+------------------------------------------------------------------+
