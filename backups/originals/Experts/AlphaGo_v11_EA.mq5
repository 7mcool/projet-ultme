//+------------------------------------------------------------------+
//|                                          AlphaGo_v11_EA.mq5        |
//|  EA qui LIT l'indicateur AlphaGo_v11 en externe (iCustom).        |
//|  Il ne recode rien : il se branche sur les buffers de v11.        |
//|                                                                   |
//|  Synergie multi-unite :                                           |
//|    - ENTREE : signal de v11 sur M15                               |
//|    - TENDANCE : direction de v11 sur H1 (on ne va pas contre)     |
//|                                                                   |
//|  SORTIE : trail sur la ligne de v11 + cloture PARTIELLE aux R     |
//|           (prend une partie au 1er R, met le stop au point mort,  |
//|            laisse courir le reste sur la ligne).                  |
//|                                                                   |
//|  + filtre de bruit (spread, session, espacement)                 |
//|  + risque % anti-ruine + plafond de marge                        |
//|  + champ DeepSeek VIDE (optionnel, desactive par defaut)          |
//|                                                                   |
//|  IMPORTANT : compиله d'abord AlphaGo_v11 (il doit exister).       |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.3"
#property strict
#include <Trade/Trade.mqh>

//--- buffers de v11
#define BUF_SIG   2
#define BUF_DIR   3
#define BUF_TRAIL 4
#define BUF_EXIT  5

input group "--- Indicateur (lu en externe, non recode) ---"
input string           InpIndiName = "AlphaGo_v11"; // nom exact de l'indicateur compile
input ENUM_TIMEFRAMES  InpSignalTF = PERIOD_H1;     // unite d'ENTREE (H1 = comme les anciens EA)
input ENUM_TIMEFRAMES  InpTrendTF  = PERIOD_H4;     // unite de TENDANCE de fond

input group "--- Cercle de competence (marches autorises) ---"
input bool   InpUseWhitelist = false; // false = toutes les paires ; true = seulement la liste ci-dessous
input string InpAllowedSymbols = "EURUSD,USDCAD,USDJPY,XAGUSD,XAGEUR"; // separes par des virgules

input group "--- Risque & taille (anti-ruine) ---"
input double InpRiskPct        = 0.5;   // % du solde risque par trade (conservateur)
input double InpMaxMarginPct   = 10.0;  // marge totale max utilisee (%)
input bool   InpTakeMinIfSmall = false; // si lot calcule < min : ignorer (pas forcer le min)
input double InpMaxLot         = 5.0;   // garde-fou taille max
input double InpFallbackAtrMult= 3.0;   // stop de secours si la ligne v11 est absente

input group "--- Sortie : trail + cloture partielle aux R ---"
input bool   InpUsePartial     = true;  // activer la cloture partielle
input double InpPartialR       = 1.0;   // niveau (en R) ou on prend une partie
input double InpPartialPct     = 50.0;  // % de la position cloture a ce niveau
input bool   InpBreakevenAfter = true;  // stop au point mort apres la partielle
input bool   InpTrailOnLine    = true;  // suivre le stop sur la ligne de v11
input bool   InpExitOnSignal   = true;  // sortir aussi sur le CLOSE / retournement de v11

input group "--- Filtre de bruit ---"
input double InpMaxSpreadPts   = 30;    // spread max (points) pour entrer
input int    InpStartHour      = 0;     // debut session (heure serveur)
input int    InpEndHour        = 24;    // fin session (24 = pas de limite)
input int    InpMinBarsBetween = 1;     // bougies min entre deux entrees

input group "--- Filtre IA optionnel (DeepSeek) ---"
input bool   InpUseAI          = false; // OFF par defaut
input string InpDeepSeekKey    = "";    // >>> COLLE TA CLE DEEPSEEK ICI <<<
input string InpAIModel        = "deepseek-chat";

input group "--- MODE AGRESSIF (demo) : viser un gros run ---"
input bool   InpAggressive    = false; // OFF : risque sur le solde (conservateur). ON = compose sur l'equity
input bool   InpUsePyramiding = false; // OFF par defaut (le pyramidage degradait les resultats)
input int    InpMaxAdds       = 5;     // nb max d'ajouts sur un meme trade (si pyramidage ON)
input double InpAddEveryR     = 1.0;   // ajouter tous les +1R de gain
input double InpAddFactor     = 1.0;   // taille de chaque ajout vs taille initiale

input group "--- Divers ---"
input long   InpMagic          = 110011;
input int    InpSlippagePts    = 20;

CTrade  trade;
int     hSig=INVALID_HANDLE, hTrend=INVALID_HANDLE, hATR=INVALID_HANDLE;
datetime g_lastSignalBar=0, g_lastEntryBar=0;

// suivi d'UNE position (pas de pyramidage) :
ulong   g_ticket=0;
double  g_entry=0, g_initRisk=0, g_initVol=0;
int     g_dir=0;
bool    g_partialDone=false;
int     g_adds=0;
double  g_lastAddPrice=0;

//+------------------------------------------------------------------+
int OnInit()
{
   hSig  = iCustom(_Symbol, InpSignalTF, InpIndiName);
   hTrend= iCustom(_Symbol, InpTrendTF , InpIndiName);
   hATR  = iATR(_Symbol, InpSignalTF, 14);
   if(hSig==INVALID_HANDLE || hTrend==INVALID_HANDLE)
   {
      Print("Echec iCustom sur '",InpIndiName,"'. Compile d'abord l'indicateur et verifie le nom.");
      return(INIT_FAILED);
   }
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippagePts);
   trade.SetTypeFillingBySymbol(_Symbol);
   SyncPosition();
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason)
{
   if(hSig!=INVALID_HANDLE)  IndicatorRelease(hSig);
   if(hTrend!=INVALID_HANDLE)IndicatorRelease(hTrend);
   if(hATR!=INVALID_HANDLE)  IndicatorRelease(hATR);
}

//+------------------------------------------------------------------+
double Buf(int handle,int idx,int shift)
{
   double a[]; ArraySetAsSeries(a,true);
   if(CopyBuffer(handle,idx,shift,1,a)!=1) return(EMPTY_VALUE);
   return(a[0]);
}
double Atr(int shift){ double a[]; ArraySetAsSeries(a,true); if(CopyBuffer(hATR,0,shift,1,a)!=1) return(0); return(a[0]); }

bool NewSignalBar()
{
   datetime t=iTime(_Symbol,InpSignalTF,0);
   if(t==0) return(false);
   if(t!=g_lastSignalBar){ g_lastSignalBar=t; return(true); }
   return(false);
}

// retrouve notre position (magic+symbole) ; renvoie le ticket ou 0
ulong FindPosition()
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i);
      if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==InpMagic)
         return(tk);
   }
   return(0);
}
void SyncPosition()
{
   ulong tk=FindPosition();
   if(tk==0){ g_ticket=0; g_dir=0; g_partialDone=false; g_initRisk=0; g_initVol=0; return; }
   if(tk!=g_ticket)
   {
      // position non suivie (ex: ouverte avant) -> on l'adopte
      g_ticket=tk;
      if(PositionSelectByTicket(tk))
      {
         g_dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)?1:-1;
         g_entry=PositionGetDouble(POSITION_PRICE_OPEN);
         double sl=PositionGetDouble(POSITION_SL);
         g_initRisk=(sl>0)?MathAbs(g_entry-sl):Atr(1)*InpFallbackAtrMult;
         g_initVol=PositionGetDouble(POSITION_VOLUME);
         g_partialDone=false;
      }
   }
}

//+------------------------------------------------------------------+
void OnTick()
{
   ManageOpen();                 // a chaque tick : trail + partielle + sortie
   if(!NewSignalBar()) return;   // entrees seulement a la nouvelle bougie M15
   ManageOnBar();
   if(FindPosition()==0) TryEnter();
}

//--- trail de TOUTES nos positions sur la ligne v11
void TrailAll(double line,double price,int dir)
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol || PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
      double tp=PositionGetDouble(POSITION_TP);
      double cur=PositionGetDouble(POSITION_SL);
      if(dir>0 && line<price && (cur==0||line>cur)) trade.PositionModify(tk,line,tp);
      if(dir<0 && line>price && (cur==0||line<cur)) trade.PositionModify(tk,line,tp);
   }
}
void CloseAllOurs()
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol || PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
      trade.PositionClose(tk);
   }
   SyncPosition();
}

//--- gestion intrabar : partielle (si pas de pyramidage) + trail + pyramidage
void ManageOpen()
{
   ulong tk=FindPosition();
   if(tk==0){ if(g_ticket!=0) SyncPosition(); return; }
   if(tk!=g_ticket) SyncPosition();

   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double price=(g_dir>0)?bid:ask;

   // 1) cloture partielle au 1er R (desactivee si pyramidage)
   if(InpUsePartial && !InpUsePyramiding && !g_partialDone && g_initRisk>0 && PositionSelectByTicket(tk))
   {
      double open=PositionGetDouble(POSITION_PRICE_OPEN);
      double vol =PositionGetDouble(POSITION_VOLUME);
      double tp  =PositionGetDouble(POSITION_TP);
      double sl  =PositionGetDouble(POSITION_SL);
      double profit=(price-open)*g_dir;
      if(profit>=InpPartialR*g_initRisk)
      {
         double cv=NormVol(vol*InpPartialPct/100.0);
         if(cv>0 && cv<vol){ if(trade.PositionClosePartial(tk,cv)) g_partialDone=true; }
         else g_partialDone=true;
         if(InpBreakevenAfter){ double be=open; if((g_dir>0&&sl<be)||(g_dir<0&&sl>be)||sl==0) trade.PositionModify(tk,be,tp); }
      }
   }

   // 2) trail de toutes nos positions sur la ligne v11
   if(InpTrailOnLine)
   {
      double line=Buf(hSig,BUF_TRAIL,1);
      if(line!=EMPTY_VALUE && line>0) TrailAll(line,price,g_dir);
   }

   // 3) pyramidage : on rajoute sur le trade gagnant (rider la tendance a fond)
   if(InpUsePyramiding && g_initRisk>0 && g_adds<InpMaxAdds)
   {
      double adv=(price-g_lastAddPrice)*g_dir;
      if(adv>=InpAddEveryR*g_initRisk)
      {
         double lots=NormVol(LotsForRisk(g_initRisk)*InpAddFactor);
         if(lots>0)
         {
            double sl=Buf(hSig,BUF_TRAIL,1);
            bool ok=(g_dir>0)?trade.Buy(lots,_Symbol,0.0,sl,0.0,"AlphaGo add")
                             :trade.Sell(lots,_Symbol,0.0,sl,0.0,"AlphaGo add");
            if(ok){ g_adds++; g_lastAddPrice=price; }
         }
      }
   }
}

//--- gestion a la nouvelle bougie : sortie sur signal v11 (ferme TOUT)
void ManageOnBar()
{
   if(FindPosition()==0) return;
   if(InpExitOnSignal)
   {
      double ex  = Buf(hSig,BUF_EXIT,1);
      double sigd= Buf(hSig,BUF_DIR ,1);
      bool flip  = (g_dir>0 && sigd<0) || (g_dir<0 && sigd>0);
      if(ex==1.0 || flip) CloseAllOurs();
   }
}

//--- tentative d'entree
void TryEnter()
{
   // cercle de competence : ne trader que les marches autorises
   if(InpUseWhitelist && StringLen(InpAllowedSymbols)>0)
   {
      string base=_Symbol; // tolere les suffixes courtiers (EURUSD.m, etc.)
      if(StringFind(InpAllowedSymbols,_Symbol)<0)
      {
         bool ok=false;
         string parts[]; int n=StringSplit(InpAllowedSymbols,',',parts);
         for(int p=0;p<n;p++){ string s=parts[p]; StringTrimLeft(s); StringTrimRight(s); if(StringLen(s)>0 && StringFind(_Symbol,s)==0){ ok=true; break; } }
         if(!ok) return;
      }
   }
   // filtre de bruit : spread
   double spreadPts=(SymbolInfoDouble(_Symbol,SYMBOL_ASK)-SymbolInfoDouble(_Symbol,SYMBOL_BID))/_Point;
   if(spreadPts>InpMaxSpreadPts) return;
   // session
   MqlDateTime dt; TimeToStruct(TimeCurrent(),dt);
   if(InpEndHour<24 || InpStartHour>0)
      if(dt.hour<InpStartHour || dt.hour>=InpEndHour) return;
   // espacement
   datetime curBar=iTime(_Symbol,InpSignalTF,0);
   if(g_lastEntryBar!=0 && (curBar-g_lastEntryBar) < InpMinBarsBetween*PeriodSeconds(InpSignalTF)) return;

   double sig      = Buf(hSig,BUF_SIG,1);
   double trendDir = Buf(hTrend,BUF_DIR,1);
   if(sig==EMPTY_VALUE) return;

   int dir=0;
   if(sig==1.0  && trendDir>=0) dir=1;
   if(sig==-1.0 && trendDir<=0) dir=-1;
   if(dir==0) return;

   if(!AIConfirms(dir)) return;

   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   double price=(dir>0)?ask:bid;

   // stop = ligne v11, sinon secours ATR
   double line=Buf(hSig,BUF_TRAIL,1);
   double sl;
   if(line!=EMPTY_VALUE && line>0 && ((dir>0 && line<price)||(dir<0 && line>price))) sl=line;
   else { double atr=Atr(1); sl=(dir>0)?price-InpFallbackAtrMult*atr:price+InpFallbackAtrMult*atr; }

   double risk=MathAbs(price-sl);
   if(risk<=0) return;
   double lots=LotsForRisk(risk);
   if(lots<=0) return;

   bool ok=(dir>0)?trade.Buy(lots,_Symbol,0.0,sl,0.0,"AlphaGo v11")
                  :trade.Sell(lots,_Symbol,0.0,sl,0.0,"AlphaGo v11");
   if(ok)
   {
      g_lastEntryBar=curBar;
      g_ticket=FindPosition();
      g_dir=dir; g_entry=price; g_initRisk=risk; g_partialDone=false;
      g_adds=0; g_lastAddPrice=price;
      if(PositionSelectByTicket(g_ticket)) g_initVol=PositionGetDouble(POSITION_VOLUME);
   }
}

//--- taille selon le risque, bornee + plafond de marge
double LotsForRisk(double riskPrice)
{
   double bal=InpAggressive?AccountInfoDouble(ACCOUNT_EQUITY):AccountInfoDouble(ACCOUNT_BALANCE);
   double riskMoney=bal*InpRiskPct/100.0;
   double ticksize=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   double tickval =SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   if(ticksize<=0||tickval<=0) return(0);
   double lossPerLot=(riskPrice/ticksize)*tickval;
   if(lossPerLot<=0) return(0);

   double lots=riskMoney/lossPerLot;
   double minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maxL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(step<=0) step=0.01;

   if(lots<minL){ if(InpTakeMinIfSmall) lots=minL; else return(0); }
   lots=MathFloor(lots/step)*step;
   if(lots<minL) lots=minL;
   if(lots>maxL) lots=maxL;
   if(lots>InpMaxLot) lots=InpMaxLot;

   // plafond de marge
   double margin=0; double price=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   if(OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,lots,price,margin))
   {
      double freeM=AccountInfoDouble(ACCOUNT_MARGIN_FREE);
      double cap=AccountInfoDouble(ACCOUNT_EQUITY)*InpMaxMarginPct/100.0;
      if(margin>cap || margin>freeM)
      {
         // reduire jusqu'a rentrer dans le plafond
         while(lots>minL && margin>MathMin(cap,freeM))
         {
            lots=NormVol(lots-step);
            if(!OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,lots,price,margin)) break;
         }
         if(lots<minL) return(0);
      }
   }
   return(NormVol(lots));
}
double NormVol(double v)
{
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP); if(step<=0) step=0.01;
   double minL=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   v=MathRound(v/step)*step;
   if(v<minL) v=0; // trop petit pour cloturer/ouvrir
   return(v);
}

//+------------------------------------------------------------------+
//| Filtre IA optionnel (DeepSeek). Desactive => laisse toujours passer|
//| Si actif : si l'IA repond clairement NON, on saute le trade.       |
//| En cas d'echec (URL non autorisee, reseau), on laisse passer.      |
//+------------------------------------------------------------------+
bool AIConfirms(int dir)
{
   if(!InpUseAI || StringLen(InpDeepSeekKey)==0) return(true);
   string side=(dir>0)?"ACHAT":"VENTE";
   string url ="https://api.deepseek.com/chat/completions";
   string hdr ="Content-Type: application/json\r\nAuthorization: Bearer "+InpDeepSeekKey+"\r\n";
   string prompt="Signal "+side+" sur "+_Symbol+" en suivi de tendance. Reponds uniquement par YES ou NO : faut-il prendre ce trade maintenant ?";
   string body="{\"model\":\""+InpAIModel+"\",\"messages\":[{\"role\":\"user\",\"content\":\""+prompt+"\"}],\"max_tokens\":4,\"temperature\":0}";
   int len=StringLen(body);
   char post[]; StringToCharArray(body,post,0,len);
   char result[]; string rhdr;
   ResetLastError();
   int res=WebRequest("POST",url,hdr,5000,post,result,rhdr);
   if(res==-1)
   {
      Print("IA: WebRequest impossible (ajoute ",url," dans Outils > Options > Expert Advisors > URL autorisees). Trade laisse passer.");
      return(true);
   }
   string resp=CharArrayToString(result);
   string up=resp; StringToUpper(up);
   if(StringFind(up,"\"NO\"")>=0 || (StringFind(up,"NO")>=0 && StringFind(up,"YES")<0)) return(false);
   return(true);
}
//+------------------------------------------------------------------+
