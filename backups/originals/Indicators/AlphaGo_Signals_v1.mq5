//+------------------------------------------------------------------+
//|                                        AlphaGo_Signals_v1.mq5     |
//|  Signaux "type GainzAlgo" : fleches achat/vente, TP/SL integres.  |
//|  Non-repaint : un signal est fige a la cloture de sa bougie.      |
//|  Construit a partir de concepts PUBLICS (stabilite de bougie,     |
//|  filtre de tendance EMA, ATR, RSI). Ce n'est PAS le code          |
//|  proprietaire de GainzAlgo (non public).                          |
//|                                                                   |
//|  Buffers exposes a un EA :                                        |
//|    0 -> Buy   (prix de la fleche, EMPTY sinon)                    |
//|    1 -> Sell  (prix de la fleche, EMPTY sinon)                    |
//|    2 -> TP    (niveau take-profit suggere)                        |
//|    3 -> SL    (niveau stop-loss suggere)                          |
//|    4 -> Signal: +1 achat / -1 vente / 0 neutre                    |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 5
#property indicator_plots   4

#property indicator_label1  "Buy"
#property indicator_type1   DRAW_ARROW
#property indicator_color1  clrLimeGreen
#property indicator_width1  3
#property indicator_label2  "Sell"
#property indicator_type2   DRAW_ARROW
#property indicator_color2  clrTomato
#property indicator_width2  3
#property indicator_label3  "TP"
#property indicator_type3   DRAW_NONE
#property indicator_label4  "SL"
#property indicator_type4   DRAW_NONE

//============================ ENTREES ==============================//
input int    InpTrendEma      = 50;     // EMA de tendance
input bool   InpUseTrendFilter= true;   // n'autoriser que dans le sens de l'EMA
input double InpBodyRatio     = 0.55;   // corps / amplitude minimal (stabilite bougie)
input int    InpAtrPeriod     = 14;     // ATR (TP/SL + offset fleche)
input double InpTpAtrMult      = 2.0;   // TP = entree +/- ATR x mult
input double InpSlAtrMult        = 1.5; // SL = entree -/+ ATR x mult
input int    InpRsiPeriod      = 14;    // RSI (filtre exces)
input bool   InpUseRsiFilter   = true;  // bloquer achats en surachat / ventes en survente
input double InpRsiUpper       = 75.0;  // pas d'achat au-dessus
input double InpRsiLower         = 25.0;// pas de vente en-dessous
input int    InpCooldownBars     = 3;   // barres min entre deux signaux (anti-spam)

//============================ BUFFERS =============================//
double BuyBuf[];
double SellBuf[];
double TpBuf[];
double SlBuf[];
double SigBuf[];

//============================ HANDLES =============================//
int hEMA=INVALID_HANDLE, hATR=INVALID_HANDLE, hRSI=INVALID_HANDLE;

//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0,BuyBuf ,INDICATOR_DATA);
   SetIndexBuffer(1,SellBuf,INDICATOR_DATA);
   SetIndexBuffer(2,TpBuf  ,INDICATOR_DATA);
   SetIndexBuffer(3,SlBuf  ,INDICATOR_DATA);
   SetIndexBuffer(4,SigBuf ,INDICATOR_DATA);

   PlotIndexSetInteger(0,PLOT_ARROW,233);  // fleche haut
   PlotIndexSetInteger(1,PLOT_ARROW,234);  // fleche bas
   for(int p=0;p<4;p++) PlotIndexSetDouble(p,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_Signals");

   hEMA=iMA (_Symbol,_Period,InpTrendEma,0,MODE_EMA,PRICE_CLOSE);
   hATR=iATR(_Symbol,_Period,InpAtrPeriod);
   hRSI=iRSI(_Symbol,_Period,InpRsiPeriod,PRICE_CLOSE);
   if(hEMA==INVALID_HANDLE||hATR==INVALID_HANDLE||hRSI==INVALID_HANDLE)
   { Print("AlphaGo_Signals : echec handle"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   if(hEMA!=INVALID_HANDLE) IndicatorRelease(hEMA);
   if(hATR!=INVALID_HANDLE) IndicatorRelease(hATR);
   if(hRSI!=INVALID_HANDLE) IndicatorRelease(hRSI);
}

//+------------------------------------------------------------------+
bool CopySeries(int handle,int buf,int count,double &arr[])
{
   ArraySetAsSeries(arr,true);
   return(CopyBuffer(handle,buf,0,count,arr)==count);
}

//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,
                const int prev_calculated,
                const datetime &time[],
                const double &open[],
                const double &high[],
                const double &low[],
                const double &close[],
                const long &tick_volume[],
                const long &volume[],
                const int &spread[])
{
   int warmup = MathMax(InpTrendEma,MathMax(InpAtrPeriod,InpRsiPeriod)) + 3;
   if(rates_total < warmup+2) return(0);
   if(BarsCalculated(hEMA)<rates_total || BarsCalculated(hATR)<rates_total ||
      BarsCalculated(hRSI)<rates_total) return(prev_calculated);

   ArraySetAsSeries(open,true);  ArraySetAsSeries(high,true);
   ArraySetAsSeries(low,true);   ArraySetAsSeries(close,true);
   ArraySetAsSeries(BuyBuf,true);  ArraySetAsSeries(SellBuf,true);
   ArraySetAsSeries(TpBuf,true);   ArraySetAsSeries(SlBuf,true);
   ArraySetAsSeries(SigBuf,true);

   int toCopy = (prev_calculated==0) ? rates_total : (rates_total-prev_calculated+InpCooldownBars+2);
   toCopy = (int)MathMin(toCopy,rates_total);

   double ema[],atr[],rsi[];
   if(!CopySeries(hEMA,0,toCopy,ema)) return(prev_calculated);
   if(!CopySeries(hATR,0,toCopy,atr)) return(prev_calculated);
   if(!CopySeries(hRSI,0,toCopy,rsi)) return(prev_calculated);

   int limit;
   if(prev_calculated==0) limit = rates_total-warmup-1;
   else                   limit = rates_total-prev_calculated+1;
   limit = (int)MathMin(limit,toCopy-2);
   if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      // valeurs par defaut (pas de signal)
      BuyBuf[i]=EMPTY_VALUE; SellBuf[i]=EMPTY_VALUE;
      TpBuf[i]=EMPTY_VALUE;  SlBuf[i]=EMPTY_VALUE; SigBuf[i]=0.0;

      // la bougie en cours (i==0) n'est pas figee -> jamais de signal dessus
      if(i==0) continue;

      double rng = high[i]-low[i];
      if(rng<=0.0) continue;
      double bodyRatio = MathAbs(close[i]-open[i])/rng;

      bool bull = (close[i]>open[i]) && bodyRatio>=InpBodyRatio;
      bool bear = (close[i]<open[i]) && bodyRatio>=InpBodyRatio;

      bool trendUp = !InpUseTrendFilter || (close[i]>ema[i] && ema[i]>=ema[i+1]);
      bool trendDn = !InpUseTrendFilter || (close[i]<ema[i] && ema[i]<=ema[i+1]);

      bool rsiBuyOk = !InpUseRsiFilter || (rsi[i]<InpRsiUpper);
      bool rsiSellOk= !InpUseRsiFilter || (rsi[i]>InpRsiLower);

      // anti-spam : aucun signal dans les N dernieres barres
      bool recent=false;
      for(int b=1;b<=InpCooldownBars;b++)
         if(i+b<rates_total && SigBuf[i+b]!=0.0){ recent=true; break; }

      if(!recent && bull && trendUp && rsiBuyOk)
      {
         SigBuf[i]=1.0;
         BuyBuf[i]=low[i]-0.6*atr[i];
         TpBuf[i] =close[i]+InpTpAtrMult*atr[i];
         SlBuf[i] =close[i]-InpSlAtrMult*atr[i];
      }
      else if(!recent && bear && trendDn && rsiSellOk)
      {
         SigBuf[i]=-1.0;
         SellBuf[i]=high[i]+0.6*atr[i];
         TpBuf[i] =close[i]-InpTpAtrMult*atr[i];
         SlBuf[i] =close[i]+InpSlAtrMult*atr[i];
      }
   }
   return(rates_total);
}
//+------------------------------------------------------------------+
