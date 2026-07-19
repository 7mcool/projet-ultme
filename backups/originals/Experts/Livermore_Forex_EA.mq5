//+------------------------------------------------------------------+
//|                                          Livermore_Forex_EA.mq5   |
//|  Esprit Jesse Livermore, forex, gros timeframes (W1 / MN1).       |
//|                                                                   |
//|  Idee : les grosses fortunes ne viennent pas d'un meilleur signal,|
//|  mais du PYRAMIDAGE - rajouter sur les GAGNANTS pour transformer  |
//|  une grande tendance en position enorme, tout en coupant vite     |
//|  les perdants.                                                    |
//|                                                                   |
//|  - Entree : cassure d'un plus haut / plus bas de N periodes       |
//|             (point pivot facon Livermore), sur W1 par defaut.     |
//|  - Pyramidage : on ajoute aux gagnants, chaque ajout + petit,     |
//|                 jamais sur un perdant.                            |
//|  - Stop suiveur ATR : on laisse courir, on coupe net.             |
//|  - Plafond de marge anti-ruine (Livermore s'est ruine au levier). |
//|                                                                   |
//|  Forex uniquement : pose-le sur tes paires en W1 (ou MN1).        |
//|  Teste sur TOUT l'historique, depot de test 100000.              |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input group "--- Marche & regle ---"
input ENUM_TIMEFRAMES InpTF = PERIOD_W1;   // W1 par defaut, tu peux mettre MN1
input int    InpEntryLookback = 26;        // cassure d'un plus haut/bas de N periodes
input int    InpAtrPeriod     = 14;
input double InpAtrMult       = 3.0;       // largeur du stop suiveur (x ATR)
input bool   InpAllowLong     = true;
input bool   InpAllowShort    = true;

input group "--- Pyramidage (le coeur Livermore) ---"
input bool   InpUsePyramiding = true;
input int    InpMaxAdds       = 4;         // nb max d'ajouts sur un gagnant
input double InpAddStepAtr    = 1.0;       // espacement (x ATR) entre deux ajouts
input double InpAddFactor     = 0.7;       // taille de l'ajout vs base (chaque ajout + petit)

input group "--- Risque ---"
input double InpRiskPercent   = 1.0;       // % equity sur l'entree de base
input double InpMaxMarginPct  = 30.0;      // marge max totale (anti-ruine)
input bool   InpSkipIfMinLotOverRisk = false; // false = on voit les trades meme sur petit depot
input long   InpMagic         = 990099;
input int    InpSlippagePts   = 30;

CTrade trade;
int hATR=INVALID_HANDLE;
datetime g_lastBar=0;
int g_adds=0; double g_firstLot=0, g_lastAddPrice=0;

int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePts);
   trade.SetTypeFillingBySymbol(_Symbol);
   hATR=iATR(_Symbol,InpTF,InpAtrPeriod);
   if(hATR==INVALID_HANDLE) return(INIT_FAILED);
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason){ if(hATR!=INVALID_HANDLE) IndicatorRelease(hATR); }

//--- helpers positions (symbole + magic) : marche en netting comme en hedging
int CountMyPos(){ int c=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t)&&PositionGetString(POSITION_SYMBOL)==_Symbol&&PositionGetInteger(POSITION_MAGIC)==InpMagic) c++; } return c; }
int PosDir(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t)&&PositionGetString(POSITION_SYMBOL)==_Symbol&&PositionGetInteger(POSITION_MAGIC)==InpMagic) return (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1); } return 0; }
double PosProfit(){ double p=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t)&&PositionGetString(POSITION_SYMBOL)==_Symbol&&PositionGetInteger(POSITION_MAGIC)==InpMagic) p+=PositionGetDouble(POSITION_PROFIT); } return p; }
void ModifyAllSL(double sl){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t)&&PositionGetString(POSITION_SYMBOL)==_Symbol&&PositionGetInteger(POSITION_MAGIC)==InpMagic){ double cur=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP); long ty=PositionGetInteger(POSITION_TYPE); if((ty==POSITION_TYPE_BUY&&sl>cur)||(ty==POSITION_TYPE_SELL&&(cur==0||sl<cur))) trade.PositionModify(t,sl,tp); } } }

double ClampByMargin(ENUM_ORDER_TYPE type,double lots,double price)
{
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double cap=AccountInfoDouble(ACCOUNT_EQUITY)*InpMaxMarginPct/100.0, m=0;
   while(lots>=minL){ if(OrderCalcMargin(type,_Symbol,lots,price,m)&&m<=cap) return lots; if(step<=0) break; lots-=step; }
   return 0;
}
double NormLot(double l){ double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN); if(step>0) l=MathFloor(l/step)*step; if(l<minL) l=0; return l; }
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
   if(lots<minL){ if(InpSkipIfMinLotOverRisk && lossPerLot*minL>risk*1.0001){ Print("EA: lot mini trop gros -> saute."); return 0; } lots=minL; }
   if(lots>maxL) lots=maxL;
   return ClampByMargin(type,lots,price);
}

void TryPyramid(int dir,double atr)
{
   if(!InpUsePyramiding || g_adds>=InpMaxAdds || dir==0) return;
   if(PosDir()!=dir || PosProfit()<=0) return;             // que sur un gagnant, jamais un perdant
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double price=(dir>0?ask:bid);
   double moved=(dir>0?(price-g_lastAddPrice):(g_lastAddPrice-price));
   if(moved < InpAddStepAtr*atr) return;
   double addLot=NormLot(g_firstLot*MathPow(InpAddFactor,g_adds+1)); if(addLot<=0) return;
   ENUM_ORDER_TYPE ot=(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL);
   addLot=ClampByMargin(ot,addLot,price); if(addLot<=0) return;
   double sl=(dir>0?price-InpAtrMult*atr:price+InpAtrMult*atr);
   bool r=(dir>0)? trade.Buy(addLot,_Symbol,0.0,sl,0.0,"Livermore PO")
                 : trade.Sell(addLot,_Symbol,0.0,sl,0.0,"Livermore PO");
   if(r){ g_adds++; g_lastAddPrice=price; }
}

void OnTick()
{
   datetime t=iTime(_Symbol,InpTF,0);
   if(t==g_lastBar) return; g_lastBar=t;
   if(BarsCalculated(hATR)<=0) return;

   double aA[]; ArraySetAsSeries(aA,true);
   if(CopyBuffer(hATR,0,1,1,aA)!=1) return; double atr=aA[0]; if(atr<=0) return;

   double highs[],lows[];
   if(CopyHigh(_Symbol,InpTF,2,InpEntryLookback,highs)!=InpEntryLookback) return;
   if(CopyLow (_Symbol,InpTF,2,InpEntryLookback,lows )!=InpEntryLookback) return;
   double donHigh=highs[ArrayMaximum(highs)], donLow=lows[ArrayMinimum(lows)];
   double close1=iClose(_Symbol,InpTF,1);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);

   if(CountMyPos()>0)
   {
      int dir=PosDir();
      double ns=(dir>0?close1-InpAtrMult*atr:close1+InpAtrMult*atr);
      ModifyAllSL(ns);          // stop suiveur sur toute la pile
      TryPyramid(dir,atr);      // ajoute sur le gagnant
      return;
   }

   g_adds=0;
   double stopDist=InpAtrMult*atr;
   if(InpAllowLong && close1>donHigh)
   {
      double lots=CalcLots(stopDist,ORDER_TYPE_BUY,ask); if(lots<=0) return;
      if(trade.Buy(lots,_Symbol,0.0,ask-stopDist,0.0,"Livermore BO")){ g_firstLot=lots; g_lastAddPrice=ask; }
   }
   else if(InpAllowShort && close1<donLow)
   {
      double lots=CalcLots(stopDist,ORDER_TYPE_SELL,bid); if(lots<=0) return;
      if(trade.Sell(lots,_Symbol,0.0,bid+stopDist,0.0,"Livermore BO")){ g_firstLot=lots; g_lastAddPrice=bid; }
   }
}
//+------------------------------------------------------------------+
