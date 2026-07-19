//+------------------------------------------------------------------+
//|                                              AlphaGo_v7_EA.mq5    |
//|  L'EA NE CONTIENT AUCUNE logique de la v7. Il lit la v7 comme un  |
//|  indicateur EXTERNE via iCustom (parametre InpIndicatorName ->    |
//|  tu peux pointer v7, v8, ...). Il lit aussi 2 indicateurs MT5     |
//|  natifs en CONFIRMATION : MACD (momentum) + EMA sur TF superieure.|
//|                                                                   |
//|  REGLE ANTI-BLOCAGE : seule la v7 DECIDE de la direction.         |
//|  MACD et EMA-HTF ne font que confirmer (oui/non), jamais proposer.|
//|  InpMinConfirmations regle combien doivent etre d'accord (0/1/2). |
//|  -> il n'y a jamais de conflit "quel signal choisir".             |
//|                                                                   |
//|  Buffers lus dans la v7 : 2=Signal(+1/-1) 3=Dir 4=Trail 5=Exit    |
//|                                                                   |
//|  Hooks laisses pour plus tard : DeepSeek (IA news) + worldmonitor |
//|  (macro). Desactives par defaut, neutres tant que non branches.   |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

//============================ ENTREES ==============================//
input group "--- Indicateur principal (externe) ---"
input string InpIndicatorName = "AlphaGo_Signals_v7"; // nom du .ex5 dans Indicators
input int    InpSignalBuffer  = 2;   // buffer Signal de la v7
input int    InpDirBuffer     = 3;   // buffer Dir
input int    InpTrailBuffer   = 4;   // buffer Trail (stop suiveur)
input int    InpExitBuffer    = 5;   // buffer Exit

input group "--- Confirmations (indicateurs MT5 natifs) ---"
input int    InpMinConfirmations = 1;   // 0 = v7 seule | 1 = au moins une | 2 = les deux
input bool   InpUseMACD       = true;   // confirmation momentum
input int    InpMacdFast      = 12;
input int    InpMacdSlow      = 26;
input int    InpMacdSignal    = 9;
input bool   InpUseHTFTrend   = true;   // confirmation grande tendance
input ENUM_TIMEFRAMES InpHtfTF = PERIOD_H4;
input int    InpHtfMaPeriod   = 50;

input group "--- Risque & money management ---"
input double InpRiskPercent   = 1.0;    // % du solde risque par trade
input bool   InpSkipIfMinLotOverRisk = true; // sauter si le lot mini depasse le risque
input double InpMaxSpreadPts  = 60;     // spread max (points) ; 0 = ignore
input long   InpMagic         = 770077;
input int    InpSlippagePts   = 20;

input group "--- Sortie ---"
input bool   InpTrailWithV7   = true;   // caler le SL sur la ligne suiveuse de la v7
input bool   InpCloseOnV7Exit = true;   // fermer quand la v7 affiche CLOSE

input group "--- Filtre news GRATUIT (calendrier MT5 integre) ---"
input bool   InpUseNewsFilter = false;  // pause autour des news fortes (live seulement)
input int    InpNewsMinsBefore= 30;
input int    InpNewsMinsAfter = 30;

input group "--- Hook DeepSeek (IA) : a brancher plus tard ---"
input bool   InpUseDeepSeek   = false;
input string InpDeepSeekKey   = "";     // ta cle API DeepSeek
input string InpDeepSeekUrl   = "https://api.deepseek.com/v1/chat/completions";

input group "--- Hook worldmonitor (macro) : gratuit/limite, plus tard ---"
input bool   InpUseWorldMonitor = false;
input string InpWmKey         = "";     // cle PRO si tu en prends une (sinon laisse vide)
input string InpWmUrl         = "https://api.worldmonitor.app/api/macro/v1/get-macro-signals";

//============================ GLOBALS =============================//
CTrade   trade;
int      hV7=INVALID_HANDLE, hMACD=INVALID_HANDLE, hHTF=INVALID_HANDLE;
datetime g_lastBar=0;

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePts);
   trade.SetTypeFillingBySymbol(_Symbol);

   hV7=iCustom(_Symbol,_Period,InpIndicatorName);   // <-- v7 comme indicateur EXTERNE
   if(hV7==INVALID_HANDLE){ Print("EA: impossible de charger l'indicateur '",InpIndicatorName,"'. Verifie qu'il est compile dans Indicators."); return(INIT_FAILED); }

   if(InpUseMACD){ hMACD=iMACD(_Symbol,_Period,InpMacdFast,InpMacdSlow,InpMacdSignal,PRICE_CLOSE);
                   if(hMACD==INVALID_HANDLE){ Print("EA: echec MACD"); return(INIT_FAILED);} }
   if(InpUseHTFTrend){ hHTF=iMA(_Symbol,InpHtfTF,InpHtfMaPeriod,0,MODE_EMA,PRICE_CLOSE);
                       if(hHTF==INVALID_HANDLE){ Print("EA: echec EMA HTF"); return(INIT_FAILED);} }

   if(InpRiskPercent<=0) Print("EA: attention, RiskPercent <= 0, aucun trade ne sera dimensionne.");
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   if(hV7!=INVALID_HANDLE)   IndicatorRelease(hV7);
   if(hMACD!=INVALID_HANDLE) IndicatorRelease(hMACD);
   if(hHTF!=INVALID_HANDLE)  IndicatorRelease(hHTF);
}

//--- lecture d'une valeur de buffer au shift donne
bool ReadBuf(int handle,int buffer,int shift,double &out)
{
   double a[]; ArraySetAsSeries(a,true);
   if(CopyBuffer(handle,buffer,shift,1,a)!=1) return false;
   out=a[0]; return true;
}

//--- la position en cours appartient-elle a cet EA ?
bool HasPosition()
{
   if(!PositionSelect(_Symbol)) return false;
   return (PositionGetInteger(POSITION_MAGIC)==InpMagic);
}

//============================ CONFIRMATIONS =======================//
// renvoie le nombre de confirmations ACTIVES qui sont d'accord avec dir (+1/-1)
int CountConfirmations(int dir)
{
   int ok=0;
   if(InpUseMACD && hMACD!=INVALID_HANDLE)
   {
      double main,sig;
      if(ReadBuf(hMACD,0,1,main) && ReadBuf(hMACD,1,1,sig))
      {
         bool bull=(main>sig), bear=(main<sig);
         if((dir>0&&bull)||(dir<0&&bear)) ok++;
      }
   }
   if(InpUseHTFTrend && hHTF!=INVALID_HANDLE)
   {
      double ma; double c=iClose(_Symbol,InpHtfTF,1);
      if(ReadBuf(hHTF,0,1,ma) && c>0)
      {
         bool bull=(c>ma), bear=(c<ma);
         if((dir>0&&bull)||(dir<0&&bear)) ok++;
      }
   }
   return ok;
}

int EnabledConfirmations()
{
   int n=0; if(InpUseMACD)n++; if(InpUseHTFTrend)n++; return n;
}

//============================ GARDE-FOUS (gates) ==================//
bool SpreadOk()
{
   if(InpMaxSpreadPts<=0) return true;
   double sp=(double)SymbolInfoInteger(_Symbol,SYMBOL_SPREAD);
   return (sp<=InpMaxSpreadPts);
}

// Filtre news GRATUIT via le calendrier integre de MT5 (ne marche pas dans le tester)
bool NewsOk()
{
   if(!InpUseNewsFilter) return true;
   if(MQLInfoInteger(MQL_TESTER)) return true; // pas de calendrier dans le tester
   datetime now=TimeTradeServer();
   MqlCalendarValue values[];
   datetime from=now-InpNewsMinsBefore*60, to=now+InpNewsMinsAfter*60;
   string cc=""; // pays : laisser vide = tous ; tu peux mettre "US","EU"...
   if(CalendarValueHistory(values,from,to,cc)>0)
   {
      for(int i=0;i<ArraySize(values);i++)
      {
         MqlCalendarEvent ev;
         if(CalendarEventById(values[i].event_id,ev))
            if(ev.importance==CALENDAR_IMPORTANCE_HIGH) return false; // grosse news proche -> pause
      }
   }
   return true;
}

// HOOK DeepSeek : place reservee. Tant que desactive -> neutre (autorise).
// Quand tu voudras le brancher : WebRequest vers InpDeepSeekUrl avec InpDeepSeekKey,
// puis renvoyer false si l'IA juge le contexte trop risque. (WebRequest interdit en tester.)
bool DeepSeekAllowsTrade(int dir)
{
   if(!InpUseDeepSeek) return true;
   if(MQLInfoInteger(MQL_TESTER)) return true;
   // --- A COMPLETER PLUS TARD (ton API deja payee) ---
   return true;
}

// HOOK worldmonitor : gratuit/limite. Tant que desactive -> neutre (autorise).
// Note : en serveur-vers-serveur, l'endpoint demande souvent une cle PRO, et
// WebRequest ne fonctionne pas dans le tester. Laisse desactive pour le backtest.
bool WorldMonitorAllowsTrade(int dir)
{
   if(!InpUseWorldMonitor) return true;
   if(MQLInfoInteger(MQL_TESTER)) return true;
   // --- A COMPLETER PLUS TARD ---
   return true;
}

//============================ RISQUE / LOTS =======================//
double CalcLots(double entry,double stop)
{
   double dist=MathAbs(entry-stop);
   if(dist<=0) return 0;
   double tickVal=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   double tickSz =SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tickVal<=0||tickSz<=0) return 0;
   double lossPerLot=(dist/tickSz)*tickVal;
   if(lossPerLot<=0) return 0;
   double riskMoney=AccountInfoDouble(ACCOUNT_BALANCE)*InpRiskPercent/100.0;
   if(riskMoney<=0) return 0;

   double lots=riskMoney/lossPerLot;
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maxL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(step>0) lots=MathFloor(lots/step)*step;

   if(lots<minL)
   {
      double minRisk=lossPerLot*minL;
      if(InpSkipIfMinLotOverRisk && minRisk>riskMoney*1.0001)
      { Print("EA: lot mini risque ",DoubleToString(minRisk,2)," > risque autorise ",DoubleToString(riskMoney,2)," -> trade saute (compte trop petit pour ce risque)."); return 0; }
      lots=minL;
   }
   if(lots>maxL) lots=maxL;
   return lots;
}

bool AffordMargin(ENUM_ORDER_TYPE type,double lots,double price)
{
   double margin=0;
   if(!OrderCalcMargin(type,_Symbol,lots,price,margin)) return false;
   return (margin<=AccountInfoDouble(ACCOUNT_MARGIN_FREE));
}

//============================ ENTREE / SORTIE =====================//
void TryEnter(int dir,double trail)
{
   if(dir==0) return;
   if(!SpreadOk()){ return; }
   // confirmations
   int need=(int)MathMin(InpMinConfirmations,EnabledConfirmations());
   int got =CountConfirmations(dir);
   if(got<need){ Print("EA: signal ",(dir>0?"BUY":"SELL")," v7 ignore (",got,"/",need," confirmations)."); return; }
   // garde-fous IA / macro
   if(!DeepSeekAllowsTrade(dir) || !WorldMonitorAllowsTrade(dir) || !NewsOk()){ Print("EA: trade bloque par un garde-fou (news/IA/macro)."); return; }

   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double entry=(dir>0?ask:bid);
   double sl=trail; // le stop initial = la ligne suiveuse de la v7
   if((dir>0 && sl>=entry) || (dir<0 && sl<=entry)){ Print("EA: stop v7 du mauvais cote, trade saute."); return; }

   double lots=CalcLots(entry,sl);
   if(lots<=0) return;
   ENUM_ORDER_TYPE ot=(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL);
   if(!AffordMargin(ot,lots,entry)){ Print("EA: marge insuffisante pour ",DoubleToString(lots,2)," lot."); return; }

   bool r=(dir>0)? trade.Buy(lots,_Symbol,0.0,sl,0.0,"AlphaGo v7")
                 : trade.Sell(lots,_Symbol,0.0,sl,0.0,"AlphaGo v7");
   if(!r) Print("EA: echec ordre, retcode=",trade.ResultRetcode()," ",trade.ResultRetcodeDescription());
}

void ManageOpen(int dir,double trail,double exitSig)
{
   if(!HasPosition()) return;
   long ptype=PositionGetInteger(POSITION_TYPE);
   double curSL=PositionGetDouble(POSITION_SL);
   double curTP=PositionGetDouble(POSITION_TP);

   // sortie sur CLOSE de la v7
   if(InpCloseOnV7Exit && exitSig==1.0){ trade.PositionClose(_Symbol); return; }

   // caler le SL sur la ligne suiveuse de la v7 (ne recule jamais)
   if(InpTrailWithV7 && trail>0)
   {
      if(ptype==POSITION_TYPE_BUY  && trail>curSL) trade.PositionModify(_Symbol,trail,curTP);
      if(ptype==POSITION_TYPE_SELL && (curSL==0 || trail<curSL)) trade.PositionModify(_Symbol,trail,curTP);
   }
}

//============================ BOUCLE PRINCIPALE ===================//
void OnTick()
{
   datetime t=iTime(_Symbol,_Period,0);
   if(t==g_lastBar) return;   // on agit a la cloture de bougie (non-repaint)
   g_lastBar=t;

   if(BarsCalculated(hV7)<=0) return;

   double sig=0,dir=0,trail=0,exitSig=0;
   if(!ReadBuf(hV7,InpSignalBuffer,1,sig)) return;
   ReadBuf(hV7,InpDirBuffer ,1,dir);
   ReadBuf(hV7,InpTrailBuffer,1,trail);
   ReadBuf(hV7,InpExitBuffer ,1,exitSig);

   if(HasPosition()) ManageOpen((int)dir,trail,exitSig);
   else if(sig==1.0 || sig==-1.0) TryEnter((int)sig,trail);
}
//+------------------------------------------------------------------+
