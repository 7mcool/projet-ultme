//+------------------------------------------------------------------+
//| EA_GOLD_BASKET.mq5                                               |
//| Reproduit la methode MANUELLE de l'utilisateur, mesuree sur ses   |
//| propres trades du 2026-08-11 (compte demo 436506275, XAUUSDm).    |
//|                                                                  |
//| CE QU'IL FAIT, tel qu'observe dans le journal du courtier :       |
//|   1. Achete un lot FIXE (0.50) et en RAJOUTE a chaque fois que le |
//|      prix baisse d'un pas -> le panier grossit dans la baisse.    |
//|   2. Aucun stop-loss individuel.                                  |
//|   3. Ferme TOUT le panier d'un coup des qu'il est en profit.      |
//|   Cycles observes : x46 achats sur -3.30 $, sortie sur le rebond ;|
//|   4 cycles complets en 18 minutes.                                |
//|                                                                  |
//| CE QU'IL FAUT SAVOIR (mesure, pas opinion) : sans plancher, la    |
//| perte du panier est NON BORNEE. Le 11/08 a 12h25 le compte etait  |
//| a 3.45 $ d'or du zero ; le prix est revenu et le cycle a rapporte |
//| +26 447 $. Les deux faits sont vrais en meme temps.               |
//| BasketSLMoney permet de mesurer la MEME methode avec un plancher, |
//| en parallele, pour voir laquelle tient. 0 = desactive (methode    |
//| d'origine, a l'identique).                                        |
//+------------------------------------------------------------------+
#property strict

#include <Trade/Trade.mqh>

input double  LotPerEntry     = 0.50;    // lot par entree (mesure : 0.50 fixe)
input double  GridStepUSD     = 0.10;    // baisse en $ avant de rajouter une position
input int     MaxPositions    = 60;      // nb max de positions dans le panier (mesure : 46 max)
input double  MaxLotsTotal    = 40.0;    // garde-fou dur sur l'exposition cumulee
input double  BasketTPMoney   = 5000.0;  // ferme TOUT des que le panier gagne ce montant ($).
                                         // mesure : les 4 cycles du 11/08 ont rapporte ~6 600 $ chacun
input double  BasketSLMoney   = 0.0;     // ferme TOUT si le panier perd ce montant ($). 0 = AUCUN plancher
input bool    BuyOnly         = true;    // mesure : l'utilisateur n'achete que (long or)
input bool    AllowDemoOnly   = true;    // securite : refuse de tourner sur un compte reel
input ulong   MagicBasket     = 5100000001; // magic dedie : n'interfere avec AUCUN autre EA du compte
input int     SlippagePoints  = 30;

CTrade trade;
string  g_sym;
double  g_tick;          // taille du tick en $ de prix

//+------------------------------------------------------------------+
int OnInit()
{
   g_sym = _Symbol;
   g_tick = SymbolInfoDouble(g_sym, SYMBOL_POINT);
   trade.SetExpertMagicNumber(MagicBasket);
   trade.SetDeviationInPoints(SlippagePoints);
   trade.SetTypeFillingBySymbol(g_sym);

   // SECURITE : ce module a une perte non bornee par construction. Il ne demarre
   // pas sur un compte reel tant que l'utilisateur ne l'a pas decide explicitement.
   if(AllowDemoOnly && (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO)
   {
      Print("BASKET|REFUS|compte NON demo et AllowDemoOnly=true -> EA arrete");
      return(INIT_FAILED);
   }

   PrintFormat("BASKET|INIT|sym=%s lot=%.2f pas=%.2f$ maxPos=%d TP=%.0f$ SL=%s",
               g_sym, LotPerEntry, GridStepUSD, MaxPositions, BasketTPMoney,
               (BasketSLMoney > 0 ? DoubleToString(BasketSLMoney, 0) + "$" : "AUCUN"));
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Photo du panier : nb positions, lots, P/L flottant, pire entree.  |
//+------------------------------------------------------------------+
void BasketSnapshot(int &n, double &lots, double &pnl, double &lowestEntry)
{
   n = 0; lots = 0.0; pnl = 0.0; lowestEntry = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != MagicBasket) continue;
      if(PositionGetString(POSITION_SYMBOL) != g_sym) continue;

      double op = PositionGetDouble(POSITION_PRICE_OPEN);
      n++;
      lots += PositionGetDouble(POSITION_VOLUME);
      pnl  += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
      if(lowestEntry == 0.0 || op < lowestEntry) lowestEntry = op;
   }
}

//+------------------------------------------------------------------+
void CloseBasket(const string why)
{
   int closed = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != MagicBasket) continue;
      if(PositionGetString(POSITION_SYMBOL) != g_sym) continue;
      if(trade.PositionClose(tk)) closed++;
   }
   PrintFormat("BASKET|CLOTURE|%s|positions=%d", why, closed);
}

//+------------------------------------------------------------------+
//| ARRET D URGENCE DU PANIER : fichier Common BASKET_OFF.txt = 1     |
//| -> ferme TOUT le panier et n ouvre plus rien. Reversible (0).     |
//| Ajoute le 2026-08-19 : le kill-switch CLOSE_ALL.txt d EA_OMNI ne  |
//| ferme QUE ses propres magies -> ce panier lui etait INVISIBLE.    |
//+------------------------------------------------------------------+
bool BasketOff()
{
   int h = FileOpen("BASKET_OFF.txt", FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h == INVALID_HANDLE) return(false);
   string s = FileReadString(h);
   FileClose(h);
   return(StringToInteger(s) == 1);
}

//+------------------------------------------------------------------+
void OnTick()
{
   // ARRET D URGENCE : ferme le panier et ne rouvre JAMAIS tant que le fichier vaut 1.
   if(BasketOff())
   {
      int kn; double klots, kpnl, klow;
      BasketSnapshot(kn, klots, kpnl, klow);
      if(kn > 0) CloseBasket("ARRET_URGENCE");
      return;
   }
   int    n; double lots, pnl, lowest;
   BasketSnapshot(n, lots, pnl, lowest);

   // --- SORTIE : le panier entier, d'un coup (methode d'origine) ---
   if(n > 0)
   {
      if(pnl >= BasketTPMoney) { CloseBasket("TP_PANIER"); return; }
      if(BasketSLMoney > 0 && pnl <= -BasketSLMoney) { CloseBasket("SL_PANIER"); return; }
   }

   // --- ENTREE / RENFORT ---
   if(n >= MaxPositions) return;
   if(lots + LotPerEntry > MaxLotsTotal) return;

   double ask = SymbolInfoDouble(g_sym, SYMBOL_ASK);
   if(ask <= 0.0) return;

   bool go = false;
   if(n == 0)
      go = true;                                   // premiere entree du cycle
   else if(ask <= lowest - GridStepUSD)
      go = true;                                   // le prix a baisse d'un pas -> on rajoute

   if(!go) return;
   if(!BuyOnly) return;                            // mesure : achat seul

   if(!trade.Buy(LotPerEntry, g_sym, 0.0, 0.0, 0.0, "basket"))
      PrintFormat("BASKET|ECHEC_ACHAT|ret=%d %s", trade.ResultRetcode(), trade.ResultRetcodeDescription());
   else
      PrintFormat("BASKET|ACHAT|n=%d lots=%.2f prix=%.3f flottant=%.2f$", n + 1, lots + LotPerEntry, ask, pnl);
}
//+------------------------------------------------------------------+
