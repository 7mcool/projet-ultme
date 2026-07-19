//+------------------------------------------------------------------+
//|                                           AlphaGo_v7_EA_v2.mq5    |
//|  EA v2 = v1 + methode Livermore / Buffett tiree du rapport.       |
//|  La v7 reste un INDICATEUR EXTERNE (iCustom), rien n'est recopie. |
//|                                                                   |
//|  AJOUTS :                                                         |
//|  1) Cercle de competence (Buffett) : liste blanche de symboles.   |
//|     -> ne trade que la ou il y a un edge prouve (defaut : argent  |
//|        + forex majeur). Ignore le reste (actions = compte explose)|
//|  2) Plafond d'exposition (Livermore : preserver le capital) :     |
//|     un seul trade ne peut jamais depasser X% de marge -> plus de  |
//|     drawdown a 100%.                                              |
//|  3) Pyramidage (signature de Livermore) : ajoute aux GAGNANTS,    |
//|     chaque ajout plus petit, jamais sur un perdant.               |
//|                                                                   |
//|  Buffers v7 lus : 2=Signal 3=Dir 4=Trail 5=Exit                   |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "2.00"
#property strict
#include <Trade/Trade.mqh>

input group "--- Indicateur principal (externe) ---"
input string InpIndicatorName = "AlphaGo_Signals_v7";
input int    InpSignalBuffer  = 2;
input int    InpDirBuffer     = 3;
input int    InpTrailBuffer   = 4;
input int    InpExitBuffer    = 5;

input group "--- Cercle de competence (Buffett) ---"
// liste blanche : l'EA ne trade QUE si le symbole courant contient un de ces noms.
// laisser vide = tous autorises. Defaut = ou l'edge est prouve par le rapport.
input string InpAllowedSymbols = "XAGUSD,USDCAD,EURUSD,XAGEUR";

input group "--- Confirmations (indicateurs MT5 natifs) ---"
input int    InpMinConfirmations = 1;   // 0=v7 seule | 1=au moins une | 2=les deux
input bool   InpUseMACD       = true;
input int    InpMacdFast      = 12;
input int    InpMacdSlow      = 26;
input int    InpMacdSignal    = 9;
input bool   InpUseHTFTrend   = true;
input ENUM_TIMEFRAMES InpHtfTF = PERIOD_H4;
input int    InpHtfMaPeriod   = 50;

input group "--- Risque & plafond anti-ruine (Livermore) ---"
input double InpRiskPercent   = 1.0;    // % du solde risque par trade
input double InpMaxMarginPct  = 20.0;   // marge max qu'UN trade peut utiliser (% equity)
input bool   InpSkipIfMinLotOverRisk = true;
input double InpMaxSpreadPts  = 60;
input long   InpMagic         = 770077;
input int    InpSlippagePts   = 20;

input group "--- Pyramidage (Livermore : ajouter aux gagnants) ---"
input bool   InpUsePyramiding = false;  // off par defaut
input int    InpMaxAdds       = 2;      // nombre max d'ajouts
input double InpAddStepAtr    = 1.5;    // distance (x ATR) entre deux ajouts
input double InpAddFactor     = 0.6;    // taille de l'ajout vs lot initial (chaque ajout + petit)
input int    InpAtrPeriod     = 14;

input group "--- Sortie ---"
input bool   InpTrailWithV7   = true;
input bool   InpCloseOnV7Exit = true;

input group "--- Filtre news GRATUIT (calendrier MT5) ---"
input bool   InpUseNewsFilter = false;
input int    InpNewsMinsBefore= 30;
input int    InpNewsMinsAfter = 30;

input group "--- Hook DeepSeek (IA) : a brancher plus tard ---"
input bool   InpUseDeepSeek   = false;
input string InpDeepSeekKey   = "";
input string InpDeepSeekUrl   = "https://api.deepseek.com/v1/chat/completions";

input group "--- Hook worldmonitor (macro) : gratuit/limite ---"
input bool   InpUseWorldMonitor = false;
input string InpWmKey         = "";
input string InpWmUrl         = "https://api.worldmonitor.app/api/macro/v1/get-macro-signals";

//============================ GLOBALS =============================//
CTrade   trade;
int      hV7=INVALID_HANDLE,hMACD=INVALID_HANDLE,hHTF=INVALID_HANDLE,hATR=INVALID_HANDLE;
datetime g_lastBar=0;
int      g_adds=0;
double   g_firstLot=0, g_lastAddPrice=0;

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePts);
   trade.SetTypeFillingBySymbol(_Symbol);

   hV7=iCustom(_Symbol,_Period,InpIndicatorName);
   if(hV7==INVALID_HANDLE){ Print("EA: indicateur '",InpIndicatorName,"' introuvable. Compile-le d'abord."); return(INIT_FAILED); }
   if(InpUseMACD){ hMACD=iMACD(_Symbol,_Period,InpMacdFast,InpMacdSlow,InpMacdSignal,PRICE_CLOSE); if(hMACD==INVALID_HANDLE) return(INIT_FAILED); }
   if(InpUseHTFTrend){ hHTF=iMA(_Symbol,InpHtfTF,InpHtfMaPeriod,0,MODE_EMA,PRICE_CLOSE); if(hHTF==INVALID_HANDLE) return(INIT_FAILED); }
   hATR=iATR(_Symbol,_Period,InpAtrPeriod);
   if(hATR==INVALID_HANDLE) return(INIT_FAILED);

   if(!SymbolAllowed()) Print("EA: ",_Symbol," hors liste blanche -> aucun trade sur ce symbole (cercle de competence).");
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason)
{
   if(hV7!=INVALID_HANDLE)IndicatorRelease(hV7);
   if(hMACD!=INVALID_HANDLE)IndicatorRelease(hMACD);
   if(hHTF!=INVALID_HANDLE)IndicatorRelease(hHTF);
   if(hATR!=INVALID_HANDLE)IndicatorRelease(hATR);
}

//============================ OUTILS ==============================//
bool ReadBuf(int h,int b,int sh,double &out){ double a[]; ArraySetAsSeries(a,true); if(CopyBuffer(h,b,sh,1,a)!=1) return false; out=a[0]; return true; }

bool SymbolAllowed()
{
   string list=InpAllowedSymbols; StringTrimLeft(list); StringTrimRight(list);
   if(list=="") return true;
   string sym=_Symbol; StringToUpper(sym); StringToUpper(list);
   string parts[]; int n=StringSplit(list,',',parts);
   for(int i=0;i<n;i++){ string p=parts[i]; StringTrimLeft(p); StringTrimRight(p); if(p!="" && StringFind(sym,p)>=0) return true; }
   return false;
}

double ATRv(){ double a; return (ReadBuf(hATR,0,1,a)?a:0); }

//--- positions de CET ea sur CE symbole
int CountMyPos(){ int c=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t) && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) c++; } return c; }
bool HasPos(){ return CountMyPos()>0; }
int  PosDir(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t) && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) return (PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY?1:-1); } return 0; }
double PosProfit(){ double p=0; for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t) && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) p+=PositionGetDouble(POSITION_PROFIT); } return p; }
void CloseAllMy(){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t) && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic) trade.PositionClose(t); } }
void ModifyAllSL(double sl){ for(int i=PositionsTotal()-1;i>=0;i--){ ulong t=PositionGetTicket(i); if(PositionSelectByTicket(t) && PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic){ double cur=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP); long ty=PositionGetInteger(POSITION_TYPE); if((ty==POSITION_TYPE_BUY && sl>cur)||(ty==POSITION_TYPE_SELL && (cur==0||sl<cur))) trade.PositionModify(t,sl,tp); } } }

//============================ CONFIRMATIONS =======================//
int CountConfirmations(int dir)
{
   int ok=0;
   if(InpUseMACD && hMACD!=INVALID_HANDLE){ double m,s; if(ReadBuf(hMACD,0,1,m)&&ReadBuf(hMACD,1,1,s)){ if((dir>0&&m>s)||(dir<0&&m<s)) ok++; } }
   if(InpUseHTFTrend && hHTF!=INVALID_HANDLE){ double ma; double c=iClose(_Symbol,InpHtfTF,1); if(ReadBuf(hHTF,0,1,ma)&&c>0){ if((dir>0&&c>ma)||(dir<0&&c<ma)) ok++; } }
   return ok;
}
int EnabledConfirmations(){ int n=0; if(InpUseMACD)n++; if(InpUseHTFTrend)n++; return n; }

//============================ GARDE-FOUS ==========================//
bool SpreadOk(){ if(InpMaxSpreadPts<=0) return true; return ((double)SymbolInfoInteger(_Symbol,SYMBOL_SPREAD)<=InpMaxSpreadPts); }
bool NewsOk()
{
   if(!InpUseNewsFilter || MQLInfoInteger(MQL_TESTER)) return true;
   datetime now=TimeTradeServer(); MqlCalendarValue v[];
   if(CalendarValueHistory(v,now-InpNewsMinsBefore*60,now+InpNewsMinsAfter*60,"")>0)
      for(int i=0;i<ArraySize(v);i++){ MqlCalendarEvent ev; if(CalendarEventById(v[i].event_id,ev) && ev.importance==CALENDAR_IMPORTANCE_HIGH) return false; }
   return true;
}
bool DeepSeekAllowsTrade(int dir){ if(!InpUseDeepSeek||MQLInfoInteger(MQL_TESTER)) return true; /* a brancher plus tard */ return true; }
bool WorldMonitorAllowsTrade(int dir){ if(!InpUseWorldMonitor||MQLInfoInteger(MQL_TESTER)) return true; /* a brancher plus tard */ return true; }

//============================ LOTS + PLAFOND ======================//
double ClampByMargin(ENUM_ORDER_TYPE type,double lots,double price)
{
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double cap = AccountInfoDouble(ACCOUNT_EQUITY)*InpMaxMarginPct/100.0;
   double m=0;
   while(lots>=minL)
   {
      if(OrderCalcMargin(type,_Symbol,lots,price,m) && m<=cap) return lots;
      lots-=step; if(step<=0) break;
   }
   return 0; // meme le lot mini depasse le plafond -> on ne trade pas
}

double CalcLots(double entry,double stop,ENUM_ORDER_TYPE type)
{
   double dist=MathAbs(entry-stop); if(dist<=0) return 0;
   double tv=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE), ts=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tv<=0||ts<=0) return 0;
   double lossPerLot=(dist/ts)*tv; if(lossPerLot<=0) return 0;
   double risk=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0; if(risk<=0) return 0;
   double lots=risk/lossPerLot;
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), maxL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(step>0) lots=MathFloor(lots/step)*step;
   if(lots<minL){ double minRisk=lossPerLot*minL; if(InpSkipIfMinLotOverRisk && minRisk>risk*1.0001){ Print("EA: lot mini risque ",DoubleToString(minRisk,2)," > risque autorise ",DoubleToString(risk,2)," -> saute."); return 0; } lots=minL; }
   if(lots>maxL) lots=maxL;
   return ClampByMargin(type,lots,entry); // <-- plafond anti-ruine
}

double NormLot(double l){ double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN); if(step>0) l=MathFloor(l/step)*step; if(l<minL) l=0; return l; }

//============================ ENTREE / GESTION ====================//
void TryEnter(int dir,double trail)
{
   if(dir==0 || !SymbolAllowed() || !SpreadOk()) return;
   int need=(int)MathMin(InpMinConfirmations,EnabledConfirmations());
   if(CountConfirmations(dir)<need){ Print("EA: signal ",(dir>0?"BUY":"SELL")," ignore (confirmations insuffisantes)."); return; }
   if(!DeepSeekAllowsTrade(dir)||!WorldMonitorAllowsTrade(dir)||!NewsOk()){ Print("EA: trade bloque par un garde-fou."); return; }

   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double entry=(dir>0?ask:bid), sl=trail;
   if((dir>0&&sl>=entry)||(dir<0&&sl<=entry)){ Print("EA: stop v7 du mauvais cote, saute."); return; }
   ENUM_ORDER_TYPE ot=(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL);
   double lots=CalcLots(entry,sl,ot); if(lots<=0) return;

   bool r=(dir>0)? trade.Buy(lots,_Symbol,0.0,sl,0.0,"AlphaGo v7 BO")
                 : trade.Sell(lots,_Symbol,0.0,sl,0.0,"AlphaGo v7 BO");
   if(r){ g_adds=0; g_firstLot=lots; g_lastAddPrice=entry; }
   else  Print("EA: echec ordre ",trade.ResultRetcode()," ",trade.ResultRetcodeDescription());
}

void TryPyramid(int dir,double trail)
{
   if(!InpUsePyramiding || g_adds>=InpMaxAdds || dir==0) return;
   if(PosDir()!=dir) return;          // meme sens que la position
   if(PosProfit()<=0) return;         // jamais sur un perdant
   double atr=ATRv(); if(atr<=0) return;
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK), bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double price=(dir>0?ask:bid);
   double moved=(dir>0?(price-g_lastAddPrice):(g_lastAddPrice-price));
   if(moved < InpAddStepAtr*atr) return;     // pas encore assez avance

   double addLot=NormLot(g_firstLot*MathPow(InpAddFactor,g_adds+1)); // chaque ajout plus petit
   if(addLot<=0) return;
   ENUM_ORDER_TYPE ot=(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL);
   addLot=ClampByMargin(ot,addLot,price); if(addLot<=0) return;
   bool r=(dir>0)? trade.Buy(addLot,_Symbol,0.0,trail,0.0,"AlphaGo v7 PO")
                 : trade.Sell(addLot,_Symbol,0.0,trail,0.0,"AlphaGo v7 PO");
   if(r){ g_adds++; g_lastAddPrice=price; }
}

void ManageOpen(int dir,double trail,double exitSig)
{
   if(InpCloseOnV7Exit && exitSig==1.0){ CloseAllMy(); g_adds=0; return; }
   if(InpTrailWithV7 && trail>0) ModifyAllSL(trail);
   TryPyramid(dir,trail);
}

//============================ BOUCLE ==============================//
void OnTick()
{
   datetime t=iTime(_Symbol,_Period,0);
   if(t==g_lastBar) return; g_lastBar=t;
   if(!SymbolAllowed()) return;
   if(BarsCalculated(hV7)<=0) return;

   double sig=0,dir=0,trail=0,exitSig=0;
   if(!ReadBuf(hV7,InpSignalBuffer,1,sig)) return;
   ReadBuf(hV7,InpDirBuffer,1,dir); ReadBuf(hV7,InpTrailBuffer,1,trail); ReadBuf(hV7,InpExitBuffer,1,exitSig);

   if(HasPos()) ManageOpen((int)dir,trail,exitSig);
   else { g_adds=0; if(sig==1.0||sig==-1.0) TryEnter((int)sig,trail); }
}
//+------------------------------------------------------------------+
