//+------------------------------------------------------------------+
//|                                              AlphaGo_v2_EA.mq5    |
//|  EA pilote par l'indicateur AlphaGo_v2_Indicator.                 |
//|  Architecture en 3 couches :                                      |
//|    1) Signal  : indicateur (shift 1, barre close) + confirmation  |
//|    2) Contexte: spread, session, news, volatilite                 |
//|    3) Risque  : taille de position, SL/TP ATR, plafond de pertes  |
//+------------------------------------------------------------------+
#property copyright "AlphaGo v2"
#property version   "2.00"
#property description "EA non-bloquant, optimisable, resilient reseau, leger VPS."

#include <Trade\Trade.mqh>
#include <Trade\PositionInfo.mqh>

//================ ENTREES INDICATEUR (ordre = iCustom) =============//
// CES 19 ENTREES DOIVENT ETRE PASSEES A iCustom() DANS LE MEME ORDRE
// QUE LEUR DECLARATION DANS L'INDICATEUR.
input bool             Ind_AutoAdapt    = true;
input int              Ind_MaxBars      = 5000;
input int              Ind_ZlemaPeriod  = 34;
input int              Ind_AtrPeriod    = 14;
input double           Ind_StMult       = 3.0;
input int              Ind_AdxPeriod    = 14;
input int              Ind_AdxTrend     = 22;
input int              Ind_RsiPeriod    = 14;
input ENUM_TIMEFRAMES  Ind_HTF2         = PERIOD_CURRENT;
input ENUM_TIMEFRAMES  Ind_HTF3         = PERIOD_CURRENT;
input int              Ind_EmaFast      = 21;
input int              Ind_EmaSlow      = 55;
input double           Ind_WZlema       = 1.5;
input double           Ind_WSt          = 2.0;
input double           Ind_WRsi         = 1.0;
input double           Ind_WMacd        = 1.5;
input double           Ind_WMtf         = 1.75;
input double           Ind_Threshold    = 0.40;
input double           Ind_RangePenalty = 0.15;

//==================== COUCHE 1 : SIGNAL ===========================//
input group "=== Signal ==="
input int    InpMinForce       = 45;     // Force min de l'indicateur (0..100)
input bool   InpUseRsiConfirm  = false;  // Confirmation RSI supplementaire (EA)
input int    InpRsiConfPeriod  = 14;     // Periode RSI de confirmation
input double InpRsiBull        = 50.0;   // RSI mini pour achat
input double InpRsiBear        = 50.0;   // RSI maxi pour vente

//==================== COUCHE 2 : CONTEXTE =========================//
input group "=== Contexte ==="
input int    InpMaxSpreadPts   = 30;     // Spread max (points)
input bool   InpUseSession     = true;   // Filtre horaire
input int    InpStartHour      = 7;      // Heure debut (heure serveur)
input int    InpEndHour        = 21;     // Heure fin   (heure serveur)
input bool   InpUseNewsFilter  = false;  // Filtre news (live/demo uniquement)
input int    InpNewsMinsBefore = 30;     // Pause avant news (min)
input int    InpNewsMinsAfter  = 30;     // Pause apres news (min)

//==================== COUCHE 3 : RISQUE ===========================//
input group "=== Risque ==="
input double InpRiskPercent    = 1.0;    // % du capital risque / trade
input double InpSlAtrMult      = 2.0;    // SL = ATR x mult
input double InpTpAtrMult      = 3.0;    // TP = ATR x mult
input bool   InpUseFixedLot    = false;  // Lot fixe au lieu du % risque
input double InpFixedLot       = 0.10;   // Lot fixe
input int    InpMaxPositions   = 1;      // Positions max (ce symbole/magic)
input double InpMaxDailyLossPct= 5.0;    // Stop trading si perte jour > x% (0=off)

//==================== TRAILING / BREAK-EVEN =======================//
input group "=== Trailing ==="
input bool   InpUseTrailing    = true;   // Activer trailing
input bool   InpUseIndicTrail  = true;   // Utiliser buffer 2 (Supertrend) comme ref
input double InpTrailAtrMult    = 2.0;   // Trailing = ATR x mult (si pas indic)
input bool   InpUseBreakEven    = true;  // Activer break-even
input double InpBeTriggerAtr     = 1.0;  // Declenche le BE apres x ATR de profit
input double InpBeOffsetAtr       = 0.1; // Offset BE (x ATR)

//==================== INFRASTRUCTURE ==============================//
input group "=== Execution / VPS ==="
input long   InpMagic          = 990022; // Magic number
input int    InpSlippagePts    = 20;     // Deviation max (points)
input int    InpMaxRetries     = 3;      // Tentatives en cas de requote
input bool   InpVerbose        = false;  // Logs detailles (off = leger)

//==================== ETAT ========================================//
CTrade        trade;
CPositionInfo posinfo;
int           hInd = INVALID_HANDLE;
int           hAtr = INVALID_HANDLE;
int           hRsiC= INVALID_HANDLE;
datetime      g_lastBar  = 0;
datetime      g_dayStamp = 0;
double        g_dayStartBalance = 0.0;

//+------------------------------------------------------------------+
int OnInit()
{
   // --- indicateur (ordre IDENTIQUE a sa declaration) ---
   hInd = iCustom(_Symbol,_Period,"AlphaGo_v2_Indicator",
                  Ind_AutoAdapt,Ind_MaxBars,Ind_ZlemaPeriod,Ind_AtrPeriod,Ind_StMult,
                  Ind_AdxPeriod,Ind_AdxTrend,Ind_RsiPeriod,Ind_HTF2,Ind_HTF3,
                  Ind_EmaFast,Ind_EmaSlow,Ind_WZlema,Ind_WSt,Ind_WRsi,Ind_WMacd,
                  Ind_WMtf,Ind_Threshold,Ind_RangePenalty);
   if(hInd==INVALID_HANDLE)
   { Print("EA : iCustom(AlphaGo_v2_Indicator) a echoue. Indicateur present/compile ?"); return(INIT_FAILED); }

   hAtr = iATR(_Symbol,_Period,Ind_AtrPeriod);
   if(hAtr==INVALID_HANDLE) return(INIT_FAILED);

   if(InpUseRsiConfirm)
   {
      hRsiC=iRSI(_Symbol,_Period,InpRsiConfPeriod,PRICE_CLOSE);
      if(hRsiC==INVALID_HANDLE) return(INIT_FAILED);
   }

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePts);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetAsyncMode(false);
   trade.LogLevel(InpVerbose ? LOG_LEVEL_ALL : LOG_LEVEL_ERRORS);

   g_dayStamp        = DayStamp(TimeCurrent());
   g_dayStartBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   if(hInd!=INVALID_HANDLE)  IndicatorRelease(hInd);
   if(hAtr!=INVALID_HANDLE)  IndicatorRelease(hAtr);
   if(hRsiC!=INVALID_HANDLE) IndicatorRelease(hRsiC);
}

//+------------------------------------------------------------------+
//| Boucle principale : leger, non-bloquant, pas de Sleep            |
//+------------------------------------------------------------------+
void OnTick()
{
   if(!TerminalInfoInteger(TERMINAL_CONNECTED)) return; // resilience reseau

   // --- gestion des positions ouvertes a chaque tick (leger) ---
   if(InpUseTrailing || InpUseBreakEven) ManagePositions();

   // --- logique d'entree uniquement sur nouvelle barre close ---
   datetime cur=(datetime)iTime(_Symbol,_Period,0);
   if(cur==g_lastBar) return;
   g_lastBar=cur;

   ResetDailyIfNeeded();
   if(DailyLossHit())  return;
   if(!ContextOK())    return;

   // --- lecture du signal sur la barre close (shift 1 = non-repaint) ---
   double sigB[1],forB[1];
   ArraySetAsSeries(sigB,true); ArraySetAsSeries(forB,true);
   if(CopyBuffer(hInd,0,1,1,sigB)!=1) return;
   if(CopyBuffer(hInd,1,1,1,forB)!=1) return;

   int    sig  =(int)MathRound(sigB[0]);
   double force=forB[0];
   if(sig==0 || force<InpMinForce) return;

   if(InpUseRsiConfirm && !RsiConfirms(sig)) return;
   if(CountOwn()>=InpMaxPositions) return;

   double atr=GetAtr();
   if(atr<=0.0) return;

   OpenTrade(sig,atr);
}

//============================ COUCHE 1 ============================//
bool RsiConfirms(int sig)
{
   double r[1]; ArraySetAsSeries(r,true);
   if(CopyBuffer(hRsiC,0,1,1,r)!=1) return false;
   if(sig>0) return (r[0]>=InpRsiBull);
   if(sig<0) return (r[0]<=InpRsiBear);
   return false;
}

//============================ COUCHE 2 ============================//
bool ContextOK()
{
   long spr=SymbolInfoInteger(_Symbol,SYMBOL_SPREAD);
   if(spr>InpMaxSpreadPts){ if(InpVerbose) PrintFormat("Skip: spread %d > %d",spr,InpMaxSpreadPts); return false; }

   if(InpUseSession)
   {
      MqlDateTime t; TimeToStruct(TimeCurrent(),t);
      bool inWin = (InpStartHour<=InpEndHour)
                   ? (t.hour>=InpStartHour && t.hour<InpEndHour)
                   : (t.hour>=InpStartHour || t.hour<InpEndHour); // session a cheval sur minuit
      if(!inWin) return false;
   }

   if(InpUseNewsFilter && NewsBlackout()) return false;
   return true;
}

//+------------------------------------------------------------------+
//| Filtre news via calendrier MQL5 (indispo en Strategy Tester).    |
//| En cas d'echec : pas de blocage (renvoie false).                 |
//+------------------------------------------------------------------+
bool NewsBlackout()
{
   if(MQLInfoInteger(MQL_TESTER)) return false; // pas de calendrier en backtest

   datetime now=TimeCurrent();
   datetime from=now-(InpNewsMinsBefore+120)*60;
   datetime to  =now+(InpNewsMinsAfter +120)*60;

   string base=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_BASE);
   string prof=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT);

   if(IsBlackoutForCurrency(base,from,to,now)) return true;
   if(prof!=base && IsBlackoutForCurrency(prof,from,to,now)) return true;
   return false;
}

bool IsBlackoutForCurrency(string ccy,datetime from,datetime to,datetime now)
{
   if(ccy=="") return false;
   MqlCalendarValue values[];
   int n=CalendarValueHistory(values,from,to,NULL,ccy);
   for(int i=0;i<n;i++)
   {
      MqlCalendarEvent ev;
      if(!CalendarEventById(values[i].event_id,ev)) continue;
      if(ev.importance!=CALENDAR_IMPORTANCE_HIGH) continue;
      long diff=(long)(values[i].time-now)/60; // minutes (signe)
      if(diff>=0 && diff<=InpNewsMinsBefore) return true;
      if(diff<0  && -diff<=InpNewsMinsAfter) return true;
   }
   return false;
}

//============================ COUCHE 3 ============================//
double GetAtr()
{
   double a[1]; ArraySetAsSeries(a,true);
   if(CopyBuffer(hAtr,0,1,1,a)!=1) return 0.0;
   return a[0];
}

double NormalizeLots(double lots)
{
   double mn  =SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double mx  =SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(step<=0) step=0.01;
   lots=MathFloor(lots/step)*step;
   lots=MathMax(mn,MathMin(mx,lots));
   return NormalizeDouble(lots,2);
}

double ComputeLots(double slDistance)
{
   if(InpUseFixedLot) return NormalizeLots(InpFixedLot);
   if(slDistance<=0)  return 0.0;

   double bal     =AccountInfoDouble(ACCOUNT_BALANCE);
   double riskMon =bal*InpRiskPercent/100.0;
   double tickVal =SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   double tickSz  =SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tickVal<=0 || tickSz<=0) return 0.0;

   double lossPerLot=(slDistance/tickSz)*tickVal;
   if(lossPerLot<=0) return 0.0;
   return NormalizeLots(riskMon/lossPerLot);
}

//+------------------------------------------------------------------+
//| Respecte la distance minimale de stop (stops level + buffer)     |
//+------------------------------------------------------------------+
double MinStopDist()
{
   long lvl=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL);
   return (lvl+2)*_Point;
}

//+------------------------------------------------------------------+
//| Ouverture avec gestion requote/prix change, sans Sleep           |
//+------------------------------------------------------------------+
void OpenTrade(int sig,double atr)
{
   double slDist=atr*InpSlAtrMult;
   double tpDist=atr*InpTpAtrMult;
   double minD  =MinStopDist();
   if(slDist<minD) slDist=minD;
   double lots  =ComputeLots(slDist);
   if(lots<=0){ if(InpVerbose) Print("Lot=0, trade ignore"); return; }

   for(int a=0;a<InpMaxRetries;a++)
   {
      double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
      double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
      bool   ok;
      uint   rc;
      if(sig>0)
      {
         double sl=NormalizeDouble(ask-slDist,_Digits);
         double tp=NormalizeDouble(ask+tpDist,_Digits);
         ok=trade.Buy(lots,_Symbol,0.0,sl,tp,"AlphaGo v2");
      }
      else
      {
         double sl=NormalizeDouble(bid+slDist,_Digits);
         double tp=NormalizeDouble(bid-tpDist,_Digits);
         ok=trade.Sell(lots,_Symbol,0.0,sl,tp,"AlphaGo v2");
      }
      rc=trade.ResultRetcode();
      if(ok && (rc==TRADE_RETCODE_DONE||rc==TRADE_RETCODE_PLACED||rc==TRADE_RETCODE_DONE_PARTIAL))
      {
         if(InpVerbose) PrintFormat("Entree %s lots=%.2f rc=%u",(sig>0?"BUY":"SELL"),lots,rc);
         return;
      }
      // requote / prix change : on rafraichit et on retente
      if(rc==TRADE_RETCODE_REQUOTE||rc==TRADE_RETCODE_PRICE_CHANGED||rc==TRADE_RETCODE_PRICE_OFF)
         continue;
      if(InpVerbose) PrintFormat("Entree refusee rc=%u",rc);
      break; // erreur non-retentable
   }
}

//+------------------------------------------------------------------+
//| Trailing + break-even sur les positions du symbole/magic         |
//+------------------------------------------------------------------+
void ManagePositions()
{
   double atr=GetAtr();
   if(atr<=0) return;

   double indTrail[1]; bool haveTrail=false;
   if(InpUseIndicTrail)
   {
      ArraySetAsSeries(indTrail,true);
      haveTrail=(CopyBuffer(hInd,2,1,1,indTrail)==1 && indTrail[0]>0.0);
   }

   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i);
      if(tk==0 || !posinfo.SelectByTicket(tk)) continue;
      if(posinfo.Symbol()!=_Symbol) continue;
      if(posinfo.Magic()!=InpMagic) continue;

      long   type =posinfo.PositionType();
      double open =posinfo.PriceOpen();
      double curSL=posinfo.StopLoss();
      double curTP=posinfo.TakeProfit();
      double bid  =SymbolInfoDouble(_Symbol,SYMBOL_BID);
      double ask  =SymbolInfoDouble(_Symbol,SYMBOL_ASK);
      double minD =MinStopDist();
      double newSL=curSL;

      if(type==POSITION_TYPE_BUY)
      {
         if(InpUseBreakEven && (bid-open)>=InpBeTriggerAtr*atr)
         {
            double be=NormalizeDouble(open+InpBeOffsetAtr*atr,_Digits);
            if(be>newSL && be<bid-minD) newSL=be;
         }
         if(InpUseTrailing)
         {
            double ref = haveTrail ? indTrail[0] : (bid-InpTrailAtrMult*atr);
            ref=NormalizeDouble(ref,_Digits);
            if(ref>newSL && ref<bid-minD) newSL=ref;
         }
         if(newSL>curSL+_Point*0.5)
            trade.PositionModify(tk,newSL,curTP);
      }
      else if(type==POSITION_TYPE_SELL)
      {
         if(curSL==0.0) curSL=DBL_MAX; // pas encore de SL : autorise un resserrage
         if(InpUseBreakEven && (open-ask)>=InpBeTriggerAtr*atr)
         {
            double be=NormalizeDouble(open-InpBeOffsetAtr*atr,_Digits);
            if(be<curSL && be>ask+minD) newSL=be; else newSL=curSL;
         }
         if(InpUseTrailing)
         {
            double ref = haveTrail ? indTrail[0] : (ask+InpTrailAtrMult*atr);
            ref=NormalizeDouble(ref,_Digits);
            if(ref<newSL && ref>ask+minD) newSL=ref;
         }
         if(newSL!=DBL_MAX && (curSL==DBL_MAX || newSL<curSL-_Point*0.5))
            trade.PositionModify(tk,newSL,curTP);
      }
   }
}

//============================ UTILITAIRES =========================//
int CountOwn()
{
   int c=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i);
      if(tk==0 || !posinfo.SelectByTicket(tk)) continue;
      if(posinfo.Symbol()==_Symbol && posinfo.Magic()==InpMagic) c++;
   }
   return c;
}

datetime DayStamp(datetime t)
{
   MqlDateTime s; TimeToStruct(t,s);
   s.hour=0; s.min=0; s.sec=0;
   return StructToTime(s);
}

void ResetDailyIfNeeded()
{
   datetime d=DayStamp(TimeCurrent());
   if(d!=g_dayStamp)
   {
      g_dayStamp=d;
      g_dayStartBalance=AccountInfoDouble(ACCOUNT_BALANCE);
   }
}

bool DailyLossHit()
{
   if(InpMaxDailyLossPct<=0) return false;
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   double dd=(g_dayStartBalance-eq)/g_dayStartBalance*100.0;
   if(dd>=InpMaxDailyLossPct)
   {
      if(InpVerbose) PrintFormat("Plafond de perte jour atteint (%.2f%%) - pause",dd);
      return true;
   }
   return false;
}
//+------------------------------------------------------------------+
