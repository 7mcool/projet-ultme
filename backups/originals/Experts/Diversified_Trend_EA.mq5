//+------------------------------------------------------------------+
//|                                       Diversified_Trend_EA.mq5    |
//|  Approche DIFFERENTE : suivi de tendance diversifie (style        |
//|  "Turtle"). Volontairement simple et NON optimise.                |
//|                                                                   |
//|  - 1 seule regle : cassure d'un plus haut / plus bas de N jours   |
//|    (canal de Donchian) sur bougies JOURNALIERES.                  |
//|  - Stop suiveur ATR (laisse courir, coupe vite).                  |
//|  - Risque MINUSCULE par marche (0.3% par defaut).                 |
//|  - Plafond de marge anti-ruine.                                   |
//|                                                                   |
//|  L'AVANTAGE NE VIENT PAS D'UN MARCHE, MAIS DU GROUPE :             |
//|  pose ce meme EA sur 10-20 marches qui ne bougent pas ensemble    |
//|  (forex, metaux, indices, crypto). Chacun risque une miette.      |
//|  On perd souvent un peu, on gagne gros rarement : le paquet paye. |
//|                                                                   |
//|  A juger sur TOUT l'historique (hors-echantillon), jamais a l'oeil|
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input group "--- Marche & regle (NE PAS optimiser) ---"
input ENUM_TIMEFRAMES InpTF = PERIOD_D1;   // bougies lentes
input int    InpEntryLookback = 50;        // cassure d'un plus haut/bas de N jours
input int    InpAtrPeriod     = 20;
input double InpAtrMult       = 3.0;       // largeur du stop suiveur (x ATR)
input bool   InpAllowLong     = true;
input bool   InpAllowShort    = true;

input group "--- Risque (minuscule, c'est voulu) ---"
input double InpRiskPercent   = 0.3;       // % equity risque par marche
input double InpMaxMarginPct  = 15.0;      // marge max par trade (anti-ruine)
input bool   InpSkipIfMinLotOverRisk = true;
input double InpMaxSpreadPts  = 0;         // 0 = ignore (en D1 le spread compte peu)
input long   InpMagic         = 880088;
input int    InpSlippagePts   = 30;

CTrade trade;
int hATR=INVALID_HANDLE;
datetime g_lastBar=0;

int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePts);
   trade.SetTypeFillingBySymbol(_Symbol);
   hATR=iATR(_Symbol,InpTF,InpAtrPeriod);
   if(hATR==INVALID_HANDLE){ Print("EA: echec ATR"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason){ if(hATR!=INVALID_HANDLE) IndicatorRelease(hATR); }

bool HasPos(){ if(!PositionSelect(_Symbol)) return false; return (PositionGetInteger(POSITION_MAGIC)==InpMagic); }

double ClampByMargin(ENUM_ORDER_TYPE type,double lots,double price)
{
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double cap=AccountInfoDouble(ACCOUNT_EQUITY)*InpMaxMarginPct/100.0, m=0;
   while(lots>=minL){ if(OrderCalcMargin(type,_Symbol,lots,price,m) && m<=cap) return lots; if(step<=0) break; lots-=step; }
   return 0;
}
double CalcLots(double stopDist,ENUM_ORDER_TYPE type,double price)
{
   if(stopDist<=0) return 0;
   double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tv<=0||ts<=0) return 0;
   double lossPerLot=(stopDist/ts)*tv; if(lossPerLot<=0) return 0;
   double risk=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0; if(risk<=0) return 0;
   double lots=risk/lossPerLot;
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), maxL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(step>0) lots=MathFloor(lots/step)*step;
   if(lots<minL){ if(InpSkipIfMinLotOverRisk && lossPerLot*minL>risk*1.0001){ Print("EA: lot mini trop gros pour le risque -> saute (",_Symbol,")."); return 0; } lots=minL; }
   if(lots>maxL) lots=maxL;
   return ClampByMargin(type,lots,price);
}

void OnTick()
{
   datetime t=iTime(_Symbol,InpTF,0);
   if(t==g_lastBar) return; g_lastBar=t;          // on agit 1x par bougie journaliere
   if(BarsCalculated(hATR)<=0) return;

   double atrA[]; ArraySetAsSeries(atrA,true);
   if(CopyBuffer(hATR,0,1,1,atrA)!=1) return;
   double atr=atrA[0]; if(atr<=0) return;

   double highs[],lows[];
   if(CopyHigh(_Symbol,InpTF,2,InpEntryLookback,highs)!=InpEntryLookback) return;
   if(CopyLow (_Symbol,InpTF,2,InpEntryLookback,lows )!=InpEntryLookback) return;
   double donHigh=highs[ArrayMaximum(highs)];
   double donLow =lows [ArrayMinimum(lows )];
   double close1=iClose(_Symbol,InpTF,1);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);

   if(HasPos())
   {
      long ty=PositionGetInteger(POSITION_TYPE);
      double sl=PositionGetDouble(POSITION_SL), tp=PositionGetDouble(POSITION_TP);
      if(ty==POSITION_TYPE_BUY){  double ns=close1-InpAtrMult*atr; if(ns>sl) trade.PositionModify(_Symbol,ns,tp); }
      else{                       double ns=close1+InpAtrMult*atr; if(sl==0||ns<sl) trade.PositionModify(_Symbol,ns,tp); }
      return;
   }

   // pas de position : on cherche une cassure
   double stopDist=InpAtrMult*atr;
   if(InpAllowLong && close1>donHigh)
   {
      double lots=CalcLots(stopDist,ORDER_TYPE_BUY,ask); if(lots<=0) return;
      trade.Buy(lots,_Symbol,0.0,ask-stopDist,0.0,"DivTrend BO long");
   }
   else if(InpAllowShort && close1<donLow)
   {
      double lots=CalcLots(stopDist,ORDER_TYPE_SELL,bid); if(lots<=0) return;
      trade.Sell(lots,_Symbol,0.0,bid+stopDist,0.0,"DivTrend BO short");
   }
}
//+------------------------------------------------------------------+
