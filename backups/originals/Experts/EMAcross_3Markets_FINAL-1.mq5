//+------------------------------------------------------------------+
//|                   EMAcross_3Markets_FINAL.mq5                    |
//|          Strategie EMA Cross — 3 Marches Simultanees M1         |
//|  EURUSD EMA8/21 | GBPJPY EMA5/15 | XAUUSD EMA10/30             |
//|  Capital $30 | Risque $1.5/trade | Stop jour -$7                |
//|  Panel complet sur graphe MT5 — Mise a jour temps reel          |
//+------------------------------------------------------------------+
#property copyright "EMAx FINAL v5.0"
#property link      ""
#property version   "5.00"
#property strict

//+------------------------------------------------------------------+
//|  INPUTS                                                          |
//+------------------------------------------------------------------+

// Marches
input bool   Inp_EU_On      = true;   // Activer EURUSD
input bool   Inp_GJ_On      = true;   // Activer GBPJPY
input bool   Inp_XA_On      = true;   // Activer XAUUSD

// EURUSD
input int    Inp_EU_Fast    = 8;      // EURUSD EMA rapide
input int    Inp_EU_Slow    = 21;     // EURUSD EMA lente
input int    Inp_EU_Rsi     = 14;     // EURUSD RSI periode
input double Inp_EU_OB      = 70.0;   // EURUSD RSI surachat
input double Inp_EU_OS      = 30.0;   // EURUSD RSI survente
input int    Inp_EU_SL      = 20;     // EURUSD Stop Loss pips

// GBPJPY
input int    Inp_GJ_Fast    = 5;      // GBPJPY EMA rapide
input int    Inp_GJ_Slow    = 15;     // GBPJPY EMA lente
input int    Inp_GJ_Rsi     = 14;     // GBPJPY RSI periode
input double Inp_GJ_OB      = 75.0;   // GBPJPY RSI surachat
input double Inp_GJ_OS      = 25.0;   // GBPJPY RSI survente
input int    Inp_GJ_SL      = 35;     // GBPJPY Stop Loss pips

// XAUUSD
input int    Inp_XA_Fast    = 10;     // XAUUSD EMA rapide
input int    Inp_XA_Slow    = 30;     // XAUUSD EMA lente
input int    Inp_XA_Rsi     = 14;     // XAUUSD RSI periode
input double Inp_XA_OB      = 72.0;   // XAUUSD RSI surachat
input double Inp_XA_OS      = 28.0;   // XAUUSD RSI survente
input int    Inp_XA_SL      = 50;     // XAUUSD Stop Loss pips

// Capital
input double Inp_Capital    = 30.0;   // Capital total ($)
input double Inp_Risk       = 1.5;    // Risque par trade ($)
input double Inp_DayStop    = 7.0;    // Perte journaliere max ($)

// Trailing
input bool   Inp_Trail      = false;  // Trailing stop actif
input double Inp_TrailPips  = 12.0;   // Distance trailing (pips)

// Filtre horaire
input bool   Inp_TimeFilter = true;   // Filtre horaire actif
input int    Inp_HStart     = 7;      // Heure debut
input int    Inp_HEnd       = 21;     // Heure fin

// Options
input int    Inp_Magic      = 50001;  // Magic base (EU=50001 GJ=50002 XA=50003)
input bool   Inp_Alerts     = true;   // Alertes actives

//+------------------------------------------------------------------+
//|  STRUCTURE MARCHE                                                |
//+------------------------------------------------------------------+
struct MktData
{
   string   sym;
   bool     on;
   int      magic;
   int      fast;
   int      slow;
   int      rsiP;
   double   ob;
   double   os;
   int      slPips;
   int      hFast;
   int      hSlow;
   int      hRsi;
   double   bFast[];
   double   bSlow[];
   double   bRsi[];
   datetime lastBar;
   string   sig;
   string   sigDetail;
   int      nTrades;
   int      nWins;
   int      nLoss;
   int      nCuts;
   double   totalPnl;
   double   bestTrade;
   double   worstTrade;
   double   openPnl;
};

//+------------------------------------------------------------------+
//|  STRUCTURE LOG TRADE                                             |
//+------------------------------------------------------------------+
struct LogEntry
{
   string time;
   string sym;
   string dir;
   double pnl;
   string reason;
};

//+------------------------------------------------------------------+
//|  VARIABLES GLOBALES                                              |
//+------------------------------------------------------------------+
MktData  G[3];
LogEntry Lg[8];
int      LgCount   = 0;

double   g_DayPnl  = 0.0;
double   g_SessPnl = 0.0;
double   g_DayDD   = 0.0;
double   g_BestT   = 0.0;
double   g_WorstT  = 0.0;
bool     g_Blocked = false;
datetime g_DayTs   = 0;
int      g_NTrades = 0;
int      g_NWins   = 0;
int      g_NLoss   = 0;
int      g_NCuts   = 0;

//+------------------------------------------------------------------+
//|  OnInit                                                          |
//+------------------------------------------------------------------+
int OnInit()
{
   // --- Initialiser les 3 marches ---
   G[0].sym=("EURUSD"); G[0].on=Inp_EU_On; G[0].magic=Inp_Magic;
   G[0].fast=Inp_EU_Fast; G[0].slow=Inp_EU_Slow; G[0].rsiP=Inp_EU_Rsi;
   G[0].ob=Inp_EU_OB; G[0].os=Inp_EU_OS; G[0].slPips=Inp_EU_SL;

   G[1].sym=("GBPJPY"); G[1].on=Inp_GJ_On; G[1].magic=Inp_Magic+1;
   G[1].fast=Inp_GJ_Fast; G[1].slow=Inp_GJ_Slow; G[1].rsiP=Inp_GJ_Rsi;
   G[1].ob=Inp_GJ_OB; G[1].os=Inp_GJ_OS; G[1].slPips=Inp_GJ_SL;

   G[2].sym=("XAUUSD"); G[2].on=Inp_XA_On; G[2].magic=Inp_Magic+2;
   G[2].fast=Inp_XA_Fast; G[2].slow=Inp_XA_Slow; G[2].rsiP=Inp_XA_Rsi;
   G[2].ob=Inp_XA_OB; G[2].os=Inp_XA_OS; G[2].slPips=Inp_XA_SL;

   // --- Creer handles et initialiser champs ---
   for(int i = 0; i < 3; i++)
   {
      G[i].hFast     = INVALID_HANDLE;
      G[i].hSlow     = INVALID_HANDLE;
      G[i].hRsi      = INVALID_HANDLE;
      G[i].lastBar   = 0;
      G[i].sig       = "WAIT";
      G[i].sigDetail = "En attente...";
      G[i].nTrades   = 0;
      G[i].nWins     = 0;
      G[i].nLoss     = 0;
      G[i].nCuts     = 0;
      G[i].totalPnl  = 0.0;
      G[i].bestTrade = 0.0;
      G[i].worstTrade= 0.0;
      G[i].openPnl   = 0.0;

      if(!G[i].on) continue;

      SymbolSelect(G[i].sym, true);
      Sleep(60);

      G[i].hFast = iMA(G[i].sym, PERIOD_M1, G[i].fast, 0, MODE_EMA, PRICE_CLOSE);
      G[i].hSlow = iMA(G[i].sym, PERIOD_M1, G[i].slow, 0, MODE_EMA, PRICE_CLOSE);
      G[i].hRsi  = iRSI(G[i].sym, PERIOD_M1, G[i].rsiP, PRICE_CLOSE);

      if(G[i].hFast == INVALID_HANDLE ||
         G[i].hSlow == INVALID_HANDLE ||
         G[i].hRsi  == INVALID_HANDLE)
      {
         Print("ERREUR handle indicateur : ", G[i].sym,
               " code=", GetLastError());
         return(INIT_FAILED);
      }

      ArraySetAsSeries(G[i].bFast, true);
      ArraySetAsSeries(G[i].bSlow, true);
      ArraySetAsSeries(G[i].bRsi,  true);

      Print("OK ", G[i].sym,
            " EMA", G[i].fast, "/", G[i].slow,
            " RSI", G[i].rsiP,
            " [", G[i].os, "/", G[i].ob, "]",
            " SL:", G[i].slPips, "p",
            " Magic:", G[i].magic);
   }

   // --- Log vide ---
   for(int r = 0; r < 8; r++)
   {
      Lg[r].time   = "--:--";
      Lg[r].sym    = "------";
      Lg[r].dir    = "----";
      Lg[r].pnl    = 0.0;
      Lg[r].reason = "---";
   }

   BuildPanel();

   Print("==============================================");
   Print(" EMAx 3Markets FINAL v5.0 DEMARRE");
   Print(" Capital=$", Inp_Capital,
         " Risque=$", Inp_Risk, "/trade",
         " StopJour=-$", Inp_DayStop);
   Print("==============================================");

   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//|  OnDeinit                                                        |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   for(int i = 0; i < 3; i++)
   {
      if(G[i].hFast != INVALID_HANDLE) IndicatorRelease(G[i].hFast);
      if(G[i].hSlow != INVALID_HANDLE) IndicatorRelease(G[i].hSlow);
      if(G[i].hRsi  != INVALID_HANDLE) IndicatorRelease(G[i].hRsi);
   }
   ObjectsDeleteAll(0, "PNL_");
   Print("EA arrete | SessionPnl=$", DoubleToString(g_SessPnl, 2));
}

//+------------------------------------------------------------------+
//|  OnTick                                                          |
//+------------------------------------------------------------------+
void OnTick()
{
   CheckDayReset();

   if(Inp_TimeFilter && !IsTimeOk())
   {
      RefreshPanel();
      return;
   }

   // Verifier limite perte journaliere (realise + flottant)
   double fl      = GetFloating();
   double dayTotal= g_DayPnl + fl;

   if(!g_Blocked && dayTotal <= -Inp_DayStop)
   {
      CloseAllPositions("STOP JOUR -$" + DoubleToString(Inp_DayStop, 2));
      g_Blocked = true;
      if(Inp_Alerts)
         Alert("STOP JOUR : Limite -$", Inp_DayStop, " atteinte !");
      RefreshPanel();
      return;
   }

   if(g_Blocked)
   {
      RefreshPanel();
      return;
   }

   // Mettre a jour PnL flottant par marche
   for(int i = 0; i < 3; i++)
      G[i].openPnl = GetOpenPnl(G[i].sym, G[i].magic);

   // Traiter chaque marche
   for(int i = 0; i < 3; i++)
   {
      if(G[i].on)
         ProcessMarket(i);
   }

   // Trailing stop
   if(Inp_Trail)
      ManageTrailing();

   // Mettre a jour drawdown
   double cur = g_DayPnl + GetFloating();
   if(cur < g_DayDD) g_DayDD = cur;

   RefreshPanel();
}

//+------------------------------------------------------------------+
//|  ProcessMarket : logique principale par marche                   |
//+------------------------------------------------------------------+
void ProcessMarket(int i)
{
   // Nouvelle bougie M1 ?
   datetime curBar = iTime(G[i].sym, PERIOD_M1, 0);
   bool newBar = (curBar != G[i].lastBar);
   if(newBar) G[i].lastBar = curBar;

   // Lire indicateurs (4 valeurs, index 0=en cours, 1=fermee, 2=precedente)
   if(CopyBuffer(G[i].hFast, 0, 0, 4, G[i].bFast) < 4) return;
   if(CopyBuffer(G[i].hSlow, 0, 0, 4, G[i].bSlow) < 4) return;
   if(CopyBuffer(G[i].hRsi,  0, 0, 4, G[i].bRsi)  < 4) return;

   double efNow  = G[i].bFast[1];  // EMA rapide bougie fermee
   double esNow  = G[i].bSlow[1];  // EMA lente  bougie fermee
   double efPrev = G[i].bFast[2];  // EMA rapide bougie precedente
   double esPrev = G[i].bSlow[2];  // EMA lente  bougie precedente
   double rsi    = G[i].bRsi[1];   // RSI bougie fermee

   // Croisements detectes sur bougie fermee (anti faux signaux)
   bool bullCross = (efPrev <= esPrev) && (efNow > esNow);
   bool bearCross = (efPrev >= esPrev) && (efNow < esNow);
   bool rsiOB     = (rsi >= G[i].ob);
   bool rsiOS     = (rsi <= G[i].os);
   bool rsiOK     = (!rsiOB && !rsiOS);

   bool hasPOS = HasPos(G[i].sym, G[i].magic);
   int  posT   = hasPOS ? GetPosType(G[i].sym, G[i].magic) : -1;

   //--- POSITION OUVERTE ---
   if(hasPOS)
   {
      // Coupure RSI surachat/survente — sur chaque tick
      if(posT == ORDER_TYPE_BUY && rsiOB)
      {
         double pnl = CloseSymbol(G[i].sym, G[i].magic,
                      "COUPURE RSI Surachat " + DoubleToString(rsi, 1));
         AddLog(i, pnl, true, "Coupure RSI Surachat", ORDER_TYPE_BUY);
         G[i].sig       = "CUT";
         G[i].sigDetail = "RSI Surachat " + DoubleToString(rsi, 1);
         return;
      }

      if(posT == ORDER_TYPE_SELL && rsiOS)
      {
         double pnl = CloseSymbol(G[i].sym, G[i].magic,
                      "COUPURE RSI Survente " + DoubleToString(rsi, 1));
         AddLog(i, pnl, true, "Coupure RSI Survente", ORDER_TYPE_SELL);
         G[i].sig       = "CUT";
         G[i].sigDetail = "RSI Survente " + DoubleToString(rsi, 1);
         return;
      }

      // Sortie sur re-croisement — bougie fermee uniquement
      if(newBar)
      {
         if(posT == ORDER_TYPE_BUY && bearCross)
         {
            double pnl = CloseSymbol(G[i].sym, G[i].magic,
                         "Re-croisement baissier");
            AddLog(i, pnl, false, "Re-croisement baissier", ORDER_TYPE_BUY);
            // Pas de return : cascade possible vers SELL
         }
         else if(posT == ORDER_TYPE_SELL && bullCross)
         {
            double pnl = CloseSymbol(G[i].sym, G[i].magic,
                         "Re-croisement haussier");
            AddLog(i, pnl, false, "Re-croisement haussier", ORDER_TYPE_SELL);
            // Pas de return : cascade possible vers BUY
         }
         else
         {
            G[i].sig       = "HOLD";
            G[i].sigDetail = (efNow > esNow ? "Tendance UP" : "Tendance DOWN")
                             + " RSI:" + DoubleToString(rsi, 1);
            return;
         }
      }
      else
      {
         return; // Pas nouvelle bougie et pas coupure RSI -> rien
      }
   }

   //--- PAS DE POSITION : chercher entree (bougie fermee uniquement) ---
   if(!newBar) return;

   if(bullCross && rsiOK)
   {
      double lot = CalcLot(G[i].sym, G[i].slPips);
      if(OpenOrder(G[i].sym, ORDER_TYPE_BUY, lot, G[i].magic, G[i].slPips))
      {
         G[i].sig = "BUY";
         G[i].sigDetail = "EMA" + IntegerToString(G[i].fast)
                        + ">" + "EMA" + IntegerToString(G[i].slow)
                        + " RSI:" + DoubleToString(rsi, 1);
         if(Inp_Alerts)
            Alert("BUY ", G[i].sym,
                  " EMA", G[i].fast, ">", G[i].slow,
                  " RSI:", DoubleToString(rsi, 1));
      }
   }
   else if(bearCross && rsiOK)
   {
      double lot = CalcLot(G[i].sym, G[i].slPips);
      if(OpenOrder(G[i].sym, ORDER_TYPE_SELL, lot, G[i].magic, G[i].slPips))
      {
         G[i].sig = "SELL";
         G[i].sigDetail = "EMA" + IntegerToString(G[i].fast)
                        + "<" + "EMA" + IntegerToString(G[i].slow)
                        + " RSI:" + DoubleToString(rsi, 1);
         if(Inp_Alerts)
            Alert("SELL ", G[i].sym,
                  " EMA", G[i].fast, "<", G[i].slow,
                  " RSI:", DoubleToString(rsi, 1));
      }
   }
   else if(bullCross && rsiOB)
   {
      G[i].sig       = "SKIP";
      G[i].sigDetail = "BUY ignore RSI Surachat " + DoubleToString(rsi, 1);
      Print(G[i].sym, " BUY ignore RSI Surachat=", rsi);
   }
   else if(bearCross && rsiOS)
   {
      G[i].sig       = "SKIP";
      G[i].sigDetail = "SELL ignore RSI Survente " + DoubleToString(rsi, 1);
      Print(G[i].sym, " SELL ignore RSI Survente=", rsi);
   }
   else
   {
      G[i].sig       = "WAIT";
      G[i].sigDetail = (efNow > esNow ? "Tendance UP" : "Tendance DOWN")
                      + " RSI:" + DoubleToString(rsi, 1);
   }
}

//+------------------------------------------------------------------+
//|  OpenOrder                                                        |
//+------------------------------------------------------------------+
bool OpenOrder(string sym,
               ENUM_ORDER_TYPE type,
               double lot,
               int magic,
               int slPips)
{
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED))
   {
      Print("Trade non autorise");
      return(false);
   }
   if(lot <= 0.0)
   {
      Print("Lot invalide pour ", sym);
      return(false);
   }

   MqlTradeRequest req;
   MqlTradeResult  res;
   ZeroMemory(req);
   ZeroMemory(res);

   int    dg = (int)SymbolInfoInteger(sym, SYMBOL_DIGITS);
   double pt = SymbolInfoDouble(sym, SYMBOL_POINT);

   req.action    = TRADE_ACTION_DEAL;
   req.symbol    = sym;
   req.volume    = lot;
   req.magic     = magic;
   req.deviation = 30;

   if(type == ORDER_TYPE_BUY)
   {
      req.type    = ORDER_TYPE_BUY;
      req.price   = SymbolInfoDouble(sym, SYMBOL_ASK);
      req.comment = "EMAx_BUY";
      if(slPips > 0)
         req.sl = NormalizeDouble(req.price - slPips * pt * 10.0, dg);
   }
   else
   {
      req.type    = ORDER_TYPE_SELL;
      req.price   = SymbolInfoDouble(sym, SYMBOL_BID);
      req.comment = "EMAx_SELL";
      if(slPips > 0)
         req.sl = NormalizeDouble(req.price + slPips * pt * 10.0, dg);
   }

   // Essai FOK puis RETURN
   req.type_filling = ORDER_FILLING_FOK;
   bool ok = OrderSend(req, res);
   if(!ok || res.retcode != TRADE_RETCODE_DONE)
   {
      req.type_filling = ORDER_FILLING_RETURN;
      ok = OrderSend(req, res);
   }

   if(ok && res.retcode == TRADE_RETCODE_DONE)
   {
      Print("OPEN ", EnumToString(type), " ", sym,
            " @", DoubleToString(req.price, dg),
            " lot=", DoubleToString(lot, 2),
            " ticket=", res.order);
      return(true);
   }

   Print("ERREUR ouverture ", sym,
         " code=", res.retcode,
         " msg=", res.comment);
   return(false);
}

//+------------------------------------------------------------------+
//|  CloseSymbol : ferme toutes les positions d'un symbole/magic     |
//+------------------------------------------------------------------+
double CloseSymbol(string sym, int magic, string reason)
{
   double total = 0.0;

   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != sym) continue;
      if((int)PositionGetInteger(POSITION_MAGIC) != magic) continue;

      ENUM_POSITION_TYPE pt  =
         (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
      double vol = PositionGetDouble(POSITION_VOLUME);
      double pnl = PositionGetDouble(POSITION_PROFIT);

      MqlTradeRequest req;
      MqlTradeResult  res;
      ZeroMemory(req);
      ZeroMemory(res);

      req.action   = TRADE_ACTION_DEAL;
      req.symbol   = sym;
      req.volume   = vol;
      req.magic    = magic;
      req.position = ticket;
      req.deviation= 30;
      req.comment  = "Close:" + reason;

      if(pt == POSITION_TYPE_BUY)
      {
         req.type  = ORDER_TYPE_SELL;
         req.price = SymbolInfoDouble(sym, SYMBOL_BID);
      }
      else
      {
         req.type  = ORDER_TYPE_BUY;
         req.price = SymbolInfoDouble(sym, SYMBOL_ASK);
      }

      req.type_filling = ORDER_FILLING_FOK;
      bool ok = OrderSend(req, res);
      if(!ok || res.retcode != TRADE_RETCODE_DONE)
      {
         req.type_filling = ORDER_FILLING_RETURN;
         ok = OrderSend(req, res);
      }

      if(res.retcode == TRADE_RETCODE_DONE)
      {
         total += pnl;
         Print("CLOSE ", sym,
               " pnl=$", DoubleToString(pnl, 2),
               " raison=", reason);
      }
      else
      {
         Print("ERREUR fermeture ", sym,
               " code=", res.retcode);
      }
   }
   return(total);
}

//+------------------------------------------------------------------+
//|  CloseAllPositions                                                |
//+------------------------------------------------------------------+
void CloseAllPositions(string reason)
{
   for(int i = 0; i < 3; i++)
   {
      if(!G[i].on) continue;
      double pnl = CloseSymbol(G[i].sym, G[i].magic, reason);
      g_DayPnl  += pnl;
      g_SessPnl += pnl;
      G[i].sig       = "STOP";
      G[i].sigDetail = reason;
   }
}

//+------------------------------------------------------------------+
//|  AddLog : enregistre un trade ferme                              |
//+------------------------------------------------------------------+
void AddLog(int i,
            double pnl,
            bool rsiCut,
            string reason,
            ENUM_ORDER_TYPE dir)
{
   g_DayPnl   += pnl;
   g_SessPnl  += pnl;
   G[i].totalPnl += pnl;
   G[i].nTrades++;
   g_NTrades++;

   if(rsiCut)
   {
      G[i].nCuts++;
      g_NCuts++;
   }

   if(pnl >= 0.0)
   {
      G[i].nWins++;
      g_NWins++;
   }
   else
   {
      G[i].nLoss++;
      g_NLoss++;
   }

   if(pnl > G[i].bestTrade)  G[i].bestTrade  = pnl;
   if(pnl < G[i].worstTrade) G[i].worstTrade = pnl;
   if(pnl > g_BestT)  g_BestT  = pnl;
   if(pnl < g_WorstT) g_WorstT = pnl;

   // Ecrire dans le ring buffer 8 entrees
   int slot    = LgCount % 8;
   Lg[slot].time   = TimeToString(TimeCurrent(), TIME_MINUTES);
   Lg[slot].sym    = G[i].sym;
   Lg[slot].dir    = (dir == ORDER_TYPE_BUY) ? "BUY" : "SELL";
   Lg[slot].pnl    = pnl;
   Lg[slot].reason = reason;
   LgCount++;
}

//+------------------------------------------------------------------+
//|  CalcLot                                                         |
//+------------------------------------------------------------------+
double CalcLot(string sym, int slPips)
{
   if(slPips <= 0) return NormLot(sym, 0.01);

   double pt = SymbolInfoDouble(sym, SYMBOL_POINT);
   double tv = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_VALUE);
   double ts = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_SIZE);

   if(pt <= 0.0 || tv <= 0.0 || ts <= 0.0)
      return NormLot(sym, 0.01);

   double pipVal = (pt * 10.0 / ts) * tv;
   if(pipVal <= 0.0) return NormLot(sym, 0.01);

   double raw = Inp_Risk / ((double)slPips * pipVal);
   return NormLot(sym, raw);
}

double NormLot(string sym, double lot)
{
   double mn = SymbolInfoDouble(sym, SYMBOL_VOLUME_MIN);
   double mx = SymbolInfoDouble(sym, SYMBOL_VOLUME_MAX);
   double st = SymbolInfoDouble(sym, SYMBOL_VOLUME_STEP);
   if(st <= 0.0) st = 0.01;
   lot = MathFloor(lot / st) * st;
   lot = MathMax(lot, mn);
   lot = MathMin(lot, mx);
   return NormalizeDouble(lot, 2);
}

//+------------------------------------------------------------------+
//|  ManageTrailing                                                   |
//+------------------------------------------------------------------+
void ManageTrailing()
{
   for(int m = 0; m < 3; m++)
   {
      if(!G[m].on) continue;

      double pt   = SymbolInfoDouble(G[m].sym, SYMBOL_POINT);
      int    dg   = (int)SymbolInfoInteger(G[m].sym, SYMBOL_DIGITS);
      double dist = Inp_TrailPips * pt * 10.0;

      for(int j = PositionsTotal() - 1; j >= 0; j--)
      {
         ulong ticket = PositionGetTicket(j);
         if(ticket == 0) continue;
         if(PositionGetString(POSITION_SYMBOL) != G[m].sym) continue;
         if((int)PositionGetInteger(POSITION_MAGIC) != G[m].magic) continue;

         ENUM_POSITION_TYPE pt2 =
            (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
         double sl = PositionGetDouble(POSITION_SL);
         double tp = PositionGetDouble(POSITION_TP);

         MqlTradeRequest req;
         MqlTradeResult  res;
         ZeroMemory(req);
         ZeroMemory(res);

         req.action   = TRADE_ACTION_SLTP;
         req.symbol   = G[m].sym;
         req.position = ticket;
         req.tp       = tp;

         if(pt2 == POSITION_TYPE_BUY)
         {
            double bid  = SymbolInfoDouble(G[m].sym, SYMBOL_BID);
            double nsl  = NormalizeDouble(bid - dist, dg);
            if(nsl > sl + pt)
            {
               req.sl = nsl;
               if(!OrderSend(req, res))
                  Print("OrderSend SLTP BUY echoue : retcode=", res.retcode,
                        " err=", GetLastError());
            }
         }
         else
         {
            double ask  = SymbolInfoDouble(G[m].sym, SYMBOL_ASK);
            double nsl  = NormalizeDouble(ask + dist, dg);
            if(sl == 0.0 || nsl < sl - pt)
            {
               req.sl = nsl;
               if(!OrderSend(req, res))
                  Print("OrderSend SLTP SELL echoue : retcode=", res.retcode,
                        " err=", GetLastError());
            }
         }
      }
   }
}

//+------------------------------------------------------------------+
//|  Utilitaires                                                      |
//+------------------------------------------------------------------+
bool HasPos(string sym, int magic)
{
   for(int i = 0; i < PositionsTotal(); i++)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == sym &&
         (int)PositionGetInteger(POSITION_MAGIC) == magic)
         return(true);
   }
   return(false);
}

int GetPosType(string sym, int magic)
{
   for(int i = 0; i < PositionsTotal(); i++)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == sym &&
         (int)PositionGetInteger(POSITION_MAGIC) == magic)
         return((int)PositionGetInteger(POSITION_TYPE));
   }
   return(-1);
}

double GetFloating()
{
   double s = 0.0;
   for(int i = 0; i < PositionsTotal(); i++)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      int mg = (int)PositionGetInteger(POSITION_MAGIC);
      if(mg >= Inp_Magic && mg <= Inp_Magic + 2)
         s += PositionGetDouble(POSITION_PROFIT);
   }
   return(s);
}

double GetOpenPnl(string sym, int magic)
{
   double s = 0.0;
   for(int i = 0; i < PositionsTotal(); i++)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == sym &&
         (int)PositionGetInteger(POSITION_MAGIC) == magic)
         s += PositionGetDouble(POSITION_PROFIT);
   }
   return(s);
}

bool IsTimeOk()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   return(dt.hour >= Inp_HStart && dt.hour < Inp_HEnd);
}

void CheckDayReset()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   datetime today = StringToTime(
      StringFormat("%04d.%02d.%02d 00:00:00",
                   dt.year, dt.mon, dt.day));
   if(g_DayTs == today) return;

   double old = g_DayPnl;
   g_DayPnl   = 0.0;
   g_DayDD    = 0.0;
   g_Blocked  = false;
   g_DayTs    = today;

   for(int i = 0; i < 3; i++)
   {
      G[i].sig       = "WAIT";
      G[i].sigDetail = "Nouveau jour";
   }

   Print("RESET JOUR | PnL hier=$", DoubleToString(old, 2),
         " | Trading reprend");

   if(Inp_Alerts)
      Alert("Nouveau jour. PnL hier=$", DoubleToString(old, 2),
            ". Trading reprend.");
}

string FmtPnl(double v)
{
   return((v >= 0.0 ? "+" : "") + DoubleToString(v, 2) + "$");
}

string FmtPct(int w, int t)
{
   if(t <= 0) return("---%");
   return(IntegerToString((int)MathRound((double)w / (double)t * 100.0)) + "%");
}

//+------------------------------------------------------------------+
//|  BuildPanel : construction initiale du panel sur le graphe       |
//+------------------------------------------------------------------+

// Position et dimensions
#define PX   10
#define PY   28
#define PW   395

void BuildPanel()
{
   ObjectsDeleteAll(0, "PNL_");

   int y = PY;

   // Hauteur totale estimee
   int totalH = 42 + 28 + 62 + 4 + 144 + 4 + 98 + 4 + 176 + 24;

   // Fond principal
   MkBox("PNL_BG", PX, y, PW, totalH, C'3,8,18', C'0,85,135');

   //=== HEADER ===
   MkBox("PNL_HDR", PX, y, PW, 42, C'0,22,48', C'0,85,135');
   MkLbl("PNL_T0", "EMAx FINAL  3MARKETS  v5.0",
         PX+10, y+8, clrAqua, 10);
   MkLbl("PNL_T1",
         "EURUSD EMA8/21 | GBPJPY EMA5/15 | XAUUSD EMA10/30",
         PX+10, y+26, C'35,90,125', 7);
   y += 42;

   //=== STATUT ===
   MkLbl("PNL_STATUS", "TRADING ACTIF",
         PX+10, y+8, clrLimeGreen, 8);
   MkLbl("PNL_CLOCK",  "--:--",
         PX+300, y+8, C'35,75,105', 7);
   y += 28;

   MkSep("PNL_S0", PX+8, y); y += 4;

   //=== CAPITAL & P&L ===
   MkBox("PNL_CAP_BG", PX, y, PW, 62, C'2,7,16', C'5,28,52');

   MkLbl("PNL_CAP_L",  "CAPITAL",       PX+10,  y+5,  C'35,75,108', 7);
   MkLbl("PNL_CAP_V",  "$30.00",        PX+10,  y+17, clrSilver,    9);

   MkLbl("PNL_DAY_L",  "P&L JOUR",      PX+110, y+5,  C'35,75,108', 7);
   MkLbl("PNL_DAY_V",  "$0.00",         PX+110, y+17, clrLimeGreen, 9);

   MkLbl("PNL_SES_L",  "P&L SESSION",   PX+230, y+5,  C'35,75,108', 7);
   MkLbl("PNL_SES_V",  "$0.00",         PX+230, y+17, clrLimeGreen, 9);

   MkLbl("PNL_RSK_L",  "RISQUE/TRADE",  PX+10,  y+38, C'35,75,108', 7);
   MkLbl("PNL_RSK_V",  "$1.50",         PX+10,  y+49, clrSilver,    8);

   MkLbl("PNL_STP_L",  "STOP JOUR",     PX+110, y+38, C'35,75,108', 7);
   MkLbl("PNL_STP_V",  "-$7.00",        PX+110, y+49, clrOrange,    8);

   MkLbl("PNL_DD_L",   "DD JOUR MAX",   PX+230, y+38, C'35,75,108', 7);
   MkLbl("PNL_DD_V",   "$0.00",         PX+230, y+49, clrSilver,    8);

   y += 62;
   MkSep("PNL_S1", PX+8, y); y += 4;

   //=== TABLEAU MARCHES ===
   MkBox("PNL_MKT_BG", PX, y, PW, 144, C'2,6,14', C'5,28,52');

   // En-tetes
   MkLbl("PNL_MH0", "MARCHE",    PX+10,  y+5, C'28,65,98', 7);
   MkLbl("PNL_MH1", "SIGNAL",    PX+80,  y+5, C'28,65,98', 7);
   MkLbl("PNL_MH2", "TRADES",    PX+175, y+5, C'28,65,98', 7);
   MkLbl("PNL_MH3", "WIN%",      PX+225, y+5, C'28,65,98', 7);
   MkLbl("PNL_MH4", "P&L",       PX+268, y+5, C'28,65,98', 7);
   MkLbl("PNL_MH5", "OPEN P&L",  PX+318, y+5, C'28,65,98', 7);
   MkSep("PNL_SMH", PX+8, y+16);

   string syms[3] = {"EURUSD", "GBPJPY", "XAUUSD"};
   string cfgs[3] = {"EMA8/21 RSI14", "EMA5/15 RSI14", "EMA10/30 RSI14"};

   for(int i = 0; i < 3; i++)
   {
      int ry = y + 22 + i * 38;
      string si = IntegerToString(i);

      MkLbl("PNL_MS"  + si, syms[i], PX+10,  ry,    C'0,195,225', 8);
      MkLbl("PNL_MC"  + si, cfgs[i], PX+10,  ry+13, C'28,65,88',  7);
      MkLbl("PNL_SG"  + si, "WAIT",  PX+80,  ry,    clrYellow,    8);
      MkLbl("PNL_SD"  + si, "---",   PX+80,  ry+13, C'30,68,95',  7);
      MkLbl("PNL_TC"  + si, "0",     PX+175, ry+5,  clrSilver,    8);
      MkLbl("PNL_WR"  + si, "---%",  PX+225, ry+5,  clrSilver,    8);
      MkLbl("PNL_PL"  + si, "$0.00", PX+268, ry+5,  clrSilver,    8);
      MkLbl("PNL_OP"  + si, "---",   PX+318, ry+5,  clrSilver,    8);

      if(i < 2)
         MkSep("PNL_SM" + si, PX+8, ry + 28);
   }
   y += 144;
   MkSep("PNL_S2", PX+8, y); y += 4;

   //=== STATS GLOBALES ===
   MkBox("PNL_ST_BG", PX, y, PW, 98, C'2,6,14', C'5,28,52');

   MkLbl("PNL_STH", "STATISTIQUES GLOBALES",
         PX+10, y+5, C'28,65,98', 7);

   // Ligne 1
   MkLbl("PNL_GTL", "TOTAL TRADES", PX+10,  y+20, C'35,75,108', 7);
   MkLbl("PNL_GTV", "0",            PX+10,  y+32, clrSilver,    9);

   MkLbl("PNL_GWL", "WINS",         PX+95,  y+20, C'35,75,108', 7);
   MkLbl("PNL_GWV", "0",            PX+95,  y+32, clrLimeGreen, 9);

   MkLbl("PNL_GLL", "LOSSES",       PX+155, y+20, C'35,75,108', 7);
   MkLbl("PNL_GLV", "0",            PX+155, y+32, clrTomato,    9);

   MkLbl("PNL_GRL", "WIN RATE",     PX+225, y+20, C'35,75,108', 7);
   MkLbl("PNL_GRV", "---%",         PX+225, y+32, clrSilver,    9);

   MkLbl("PNL_GCL", "RSI CUTS",     PX+310, y+20, C'35,75,108', 7);
   MkLbl("PNL_GCV", "0",            PX+310, y+32, clrOrange,    9);

   // Ligne 2
   MkLbl("PNL_GBL", "MEILLEUR",     PX+10,  y+55, C'35,75,108', 7);
   MkLbl("PNL_GBV", "$0.00",        PX+10,  y+67, clrLimeGreen, 8);

   MkLbl("PNL_GXL", "PIRE TRADE",   PX+130, y+55, C'35,75,108', 7);
   MkLbl("PNL_GXV", "$0.00",        PX+130, y+67, clrTomato,    8);

   MkLbl("PNL_GEL", "EQUITY",       PX+260, y+55, C'35,75,108', 7);
   MkLbl("PNL_GEV", "$0.00",        PX+260, y+67, clrSilver,    8);

   y += 98;
   MkSep("PNL_S3", PX+8, y); y += 4;

   //=== JOURNAL 8 TRADES ===
   MkBox("PNL_LG_BG", PX, y, PW, 176, C'2,6,14', C'5,28,52');

   MkLbl("PNL_LGH", "JOURNAL DES TRADES (8 derniers)",
         PX+10, y+5, C'28,65,98', 7);

   MkLbl("PNL_LH0", "HEURE",  PX+10,  y+18, C'22,55,85', 7);
   MkLbl("PNL_LH1", "MARCHE", PX+65,  y+18, C'22,55,85', 7);
   MkLbl("PNL_LH2", "DIR",    PX+125, y+18, C'22,55,85', 7);
   MkLbl("PNL_LH3", "P&L $",  PX+175, y+18, C'22,55,85', 7);
   MkLbl("PNL_LH4", "RAISON", PX+232, y+18, C'22,55,85', 7);
   MkSep("PNL_SLH", PX+8, y+28);

   for(int r = 0; r < 8; r++)
   {
      int   ry = y + 32 + r * 17;
      string sr = IntegerToString(r);
      MkLbl("PNL_LT" + sr, "--:--",  PX+10,  ry, C'25,55,82', 7);
      MkLbl("PNL_LS" + sr, "------", PX+65,  ry, C'25,55,82', 7);
      MkLbl("PNL_LY" + sr, "----",   PX+125, ry, C'25,55,82', 7);
      MkLbl("PNL_LP" + sr, "$-.--",  PX+175, ry, C'25,55,82', 7);
      MkLbl("PNL_LR" + sr, "---",    PX+232, ry, C'25,55,82', 7);
   }
   y += 176;
   MkSep("PNL_S4", PX+8, y); y += 4;

   //=== FOOTER ===
   MkLbl("PNL_FT",
         "Magic 50001|50002|50003  Capital $30  Risque $1.5  Stop -$7",
         PX+10, y+6, C'18,45,68', 7);

   ChartRedraw();
}

//+------------------------------------------------------------------+
//|  RefreshPanel : mise a jour de toutes les valeurs                |
//+------------------------------------------------------------------+
void RefreshPanel()
{
   // Heure
   OT("PNL_CLOCK", TimeToString(TimeCurrent(), TIME_DATE | TIME_MINUTES));

   // Statut
   if(g_Blocked)
   {
      OT("PNL_STATUS",
         "STOP JOUR : Limite -$" + DoubleToString(Inp_DayStop, 2) + " atteinte !");
      OC("PNL_STATUS", clrTomato);
   }
   else if(Inp_TimeFilter && !IsTimeOk())
   {
      OT("PNL_STATUS",
         "HORS PLAGE HORAIRE (" +
         IntegerToString(Inp_HStart) + "h-" +
         IntegerToString(Inp_HEnd) + "h)");
      OC("PNL_STATUS", clrOrange);
   }
   else
   {
      OT("PNL_STATUS",
         "TRADING ACTIF  Positions illimitees  Stop si -$" +
         DoubleToString(Inp_DayStop, 2) + "/jour");
      OC("PNL_STATUS", clrLimeGreen);
   }

   // P&L jour (realise + flottant)
   double dayTot = g_DayPnl + GetFloating();
   OT("PNL_DAY_V", FmtPnl(dayTot));
   OC("PNL_DAY_V", dayTot >= 0.0 ? clrLimeGreen : clrTomato);

   // P&L session
   double sesTot = g_SessPnl + GetFloating();
   OT("PNL_SES_V", FmtPnl(sesTot));
   OC("PNL_SES_V", sesTot >= 0.0 ? clrLimeGreen : clrTomato);

   // Drawdown jour
   OT("PNL_DD_V", FmtPnl(g_DayDD));
   OC("PNL_DD_V",
      g_DayDD < -(Inp_DayStop * 0.5) ? clrOrange : clrSilver);

   // Equity
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   OT("PNL_GEV", DoubleToString(eq, 2) + "$");
   OC("PNL_GEV", eq >= Inp_Capital ? clrLimeGreen : clrTomato);

   //--- Tableau marches ---
   for(int i = 0; i < 3; i++)
   {
      string si = IntegerToString(i);

      // Signal
      string sigTxt;
      color  sigClr;
      if(G[i].sig == "BUY")
      { sigTxt = "BUY";       sigClr = clrLimeGreen; }
      else if(G[i].sig == "SELL")
      { sigTxt = "SELL";      sigClr = clrTomato;    }
      else if(G[i].sig == "CUT")
      { sigTxt = "COUPE";     sigClr = clrOrange;    }
      else if(G[i].sig == "SKIP")
      { sigTxt = "IGNORE";    sigClr = clrOrange;    }
      else if(G[i].sig == "HOLD")
      { sigTxt = "EN COURS";  sigClr = C'0,185,210'; }
      else if(G[i].sig == "STOP")
      { sigTxt = "STOP JOUR"; sigClr = clrTomato;    }
      else
      { sigTxt = "ATTENTE";   sigClr = C'38,88,120'; }

      OT("PNL_SG" + si, sigTxt);      OC("PNL_SG" + si, sigClr);
      OT("PNL_SD" + si, G[i].sigDetail);
      OC("PNL_SD" + si, C'30,68,95');

      // Stats
      OT("PNL_TC" + si, IntegerToString(G[i].nTrades));

      OT("PNL_WR" + si, FmtPct(G[i].nWins, G[i].nTrades));
      color wrc = (G[i].nTrades > 0 &&
                   G[i].nWins * 100 / G[i].nTrades >= 50)
                  ? clrLimeGreen : clrTomato;
      OC("PNL_WR" + si, G[i].nTrades > 0 ? wrc : clrSilver);

      OT("PNL_PL" + si, FmtPnl(G[i].totalPnl));
      OC("PNL_PL" + si, G[i].totalPnl >= 0.0 ? clrLimeGreen : clrTomato);

      bool hp = HasPos(G[i].sym, G[i].magic);
      if(hp)
      {
         OT("PNL_OP" + si, FmtPnl(G[i].openPnl));
         OC("PNL_OP" + si, G[i].openPnl >= 0.0 ? clrLimeGreen : clrTomato);
      }
      else
      {
         OT("PNL_OP" + si, "---");
         OC("PNL_OP" + si, C'28,62,92');
      }
   }

   //--- Stats globales ---
   OT("PNL_GTV", IntegerToString(g_NTrades));
   OT("PNL_GWV", IntegerToString(g_NWins));
   OT("PNL_GLV", IntegerToString(g_NLoss));
   OT("PNL_GCV", IntegerToString(g_NCuts));

   OT("PNL_GRV", FmtPct(g_NWins, g_NTrades));
   int wrGlobal = g_NTrades > 0
                  ? (int)MathRound((double)g_NWins /
                                   (double)g_NTrades * 100.0)
                  : 0;
   OC("PNL_GRV", wrGlobal >= 50 ? clrLimeGreen : clrTomato);

   OT("PNL_GBV", FmtPnl(g_BestT));
   OC("PNL_GBV", g_BestT > 0.0 ? clrLimeGreen : clrSilver);

   OT("PNL_GXV", FmtPnl(g_WorstT));
   OC("PNL_GXV", g_WorstT < 0.0 ? clrTomato : clrSilver);

   //--- Journal ---
   int total = MathMin(LgCount, 8);
   for(int r = 0; r < 8; r++)
   {
      string sr = IntegerToString(r);
      if(r < total)
      {
         // Affichage du plus recent au plus ancien
         int slot = (LgCount - 1 - r) % 8;
         if(slot < 0) slot += 8;

         OT("PNL_LT" + sr, Lg[slot].time);
         OC("PNL_LT" + sr, C'60,110,145');

         OT("PNL_LS" + sr, Lg[slot].sym);
         OC("PNL_LS" + sr, C'0,195,225');

         OT("PNL_LY" + sr, Lg[slot].dir);
         OC("PNL_LY" + sr,
            Lg[slot].dir == "BUY" ? clrLimeGreen : clrTomato);

         OT("PNL_LP" + sr, FmtPnl(Lg[slot].pnl));
         OC("PNL_LP" + sr,
            Lg[slot].pnl >= 0.0 ? clrLimeGreen : clrTomato);

         // Raison tronquee si trop longue
         string rs = Lg[slot].reason;
         if(StringLen(rs) > 24)
            rs = StringSubstr(rs, 0, 24) + "..";
         OT("PNL_LR" + sr, rs);
         OC("PNL_LR" + sr, C'48,98,130');
      }
      else
      {
         OT("PNL_LT" + sr, "--:--");  OC("PNL_LT" + sr, C'22,52,78');
         OT("PNL_LS" + sr, "------"); OC("PNL_LS" + sr, C'22,52,78');
         OT("PNL_LY" + sr, "----");   OC("PNL_LY" + sr, C'22,52,78');
         OT("PNL_LP" + sr, "$-.--");  OC("PNL_LP" + sr, C'22,52,78');
         OT("PNL_LR" + sr, "---");    OC("PNL_LR" + sr, C'22,52,78');
      }
   }

   ChartRedraw();
}

//+------------------------------------------------------------------+
//|  Helpers objets graphiques                                        |
//+------------------------------------------------------------------+
void OT(string n, string t) { ObjectSetString(0,  n, OBJPROP_TEXT,  t); }
void OC(string n, color  c) { ObjectSetInteger(0, n, OBJPROP_COLOR, c); }

void MkBox(string n, int x, int y, int w, int h, color bg, color bd)
{
   ObjectCreate(0, n, OBJ_RECTANGLE_LABEL, 0, 0, 0);
   ObjectSetInteger(0, n, OBJPROP_XDISTANCE,   x);
   ObjectSetInteger(0, n, OBJPROP_YDISTANCE,   y);
   ObjectSetInteger(0, n, OBJPROP_XSIZE,       w);
   ObjectSetInteger(0, n, OBJPROP_YSIZE,       h);
   ObjectSetInteger(0, n, OBJPROP_BGCOLOR,     bg);
   ObjectSetInteger(0, n, OBJPROP_BORDER_COLOR,bd);
   ObjectSetInteger(0, n, OBJPROP_BORDER_TYPE, BORDER_FLAT);
   ObjectSetInteger(0, n, OBJPROP_SELECTABLE,  false);
   ObjectSetInteger(0, n, OBJPROP_BACK,        false);
}

void MkLbl(string n, string t, int x, int y, color c, int sz)
{
   ObjectCreate(0, n, OBJ_LABEL, 0, 0, 0);
   ObjectSetInteger(0, n, OBJPROP_XDISTANCE,  x);
   ObjectSetInteger(0, n, OBJPROP_YDISTANCE,  y);
   ObjectSetString(0,  n, OBJPROP_TEXT,       t);
   ObjectSetInteger(0, n, OBJPROP_COLOR,      c);
   ObjectSetInteger(0, n, OBJPROP_FONTSIZE,   sz);
   ObjectSetString(0,  n, OBJPROP_FONT,       "Courier New");
   ObjectSetInteger(0, n, OBJPROP_CORNER,     CORNER_LEFT_UPPER);
   ObjectSetInteger(0, n, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, n, OBJPROP_BACK,       false);
}

void MkSep(string n, int x, int y)
{
   MkLbl(n,
         "---------------------------------------------",
         x, y, C'10,32,55', 7);
}

//+------------------------------------------------------------------+
//|  FIN DU FICHIER                                                  |
//+------------------------------------------------------------------+