//+------------------------------------------------------------------+
//|                                        AlphaGo_Signals_v2.mq5     |
//|  v2 : reduction des faux signaux par confluence de filtres.       |
//|  Nouveautes vs v1 :                                               |
//|   - Filtre force de tendance ADX (bloque les marches hachees)     |
//|   - Filtre Choppiness Index (detecte la consolidation)            |
//|   - Confirmation de cassure de structure (vrai plus-haut/bas)     |
//|   - Confirmation multi-timeframe (optionnelle)                    |
//|   - Marqueurs de CLOTURE (croisement d'EMA)                       |
//|  Chaque filtre est activable/desactivable pour A/B testing.       |
//|  Non-repaint : signaux figes a la cloture de la bougie.           |
//|                                                                   |
//|  Buffers exposes a un EA :                                        |
//|    0 Buy | 1 Sell | 2 Close | 3 TP | 4 SL                         |
//|    5 Signal (+1/-1/0) | 6 Regime (1=tendance / 0=range)           |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "2.00"
#property indicator_chart_window
#property indicator_buffers 7
#property indicator_plots   5

#property indicator_label1  "Buy"
#property indicator_type1   DRAW_ARROW
#property indicator_color1  clrLimeGreen
#property indicator_width1  3
#property indicator_label2  "Sell"
#property indicator_type2   DRAW_ARROW
#property indicator_color2  clrTomato
#property indicator_width2  3
#property indicator_label3  "Close"
#property indicator_type3   DRAW_ARROW
#property indicator_color3  clrGold
#property indicator_width3  1
#property indicator_label4  "TP"
#property indicator_type4   DRAW_NONE
#property indicator_label5  "SL"
#property indicator_type5   DRAW_NONE

//============================ ENTREES ==============================//
input group "--- Tendance & bougie ---"
input int    InpTrendEma       = 50;    // EMA de tendance
input bool   InpUseTrendFilter = true;  // n'autoriser que dans le sens de l'EMA
input double InpBodyRatio      = 0.55;  // corps / amplitude min (stabilite)

input group "--- Cassure de structure (anti faux signal #1) ---"
input bool   InpUseBreakout    = true;  // exiger la cassure d'un plus-haut/bas
input int    InpBreakoutLookback = 10;  // sur N barres precedentes

input group "--- Force de tendance ADX (anti faux signal #2) ---"
input bool   InpUseAdx         = true;
input int    InpAdxPeriod      = 14;
input double InpAdxMin         = 23.0;  // < seuil = tendance trop faible -> bloque

input group "--- Consolidation Choppiness Index (anti faux signal #3) ---"
input bool   InpUseChop        = true;
input int    InpChopPeriod     = 14;
input double InpChopMax        = 60.0;  // > seuil = marche hache -> bloque

input group "--- Confirmation multi-timeframe (anti faux signal #4) ---"
input bool            InpUseHTF = false;
input ENUM_TIMEFRAMES InpHTF    = PERIOD_CURRENT; // CURRENT = TF superieure auto
input int             InpHtfEma = 50;

input group "--- RSI (filtre exces) ---"
input int    InpRsiPeriod      = 14;
input bool   InpUseRsiFilter   = true;
input double InpRsiUpper        = 75.0;
input double InpRsiLower          = 25.0;

input group "--- ATR / TP-SL / sorties ---"
input int    InpAtrPeriod      = 14;
input double InpTpAtrMult        = 2.0;
input double InpSlAtrMult          = 1.5;
input bool   InpShowClose         = true; // marqueurs de cloture (croisement EMA)
input int    InpCooldownBars        = 4;  // barres min entre deux entrees

//============================ BUFFERS =============================//
double BuyBuf[],SellBuf[],CloseBuf[],TpBuf[],SlBuf[],SigBuf[],RegimeBuf[];

//============================ HANDLES =============================//
int hEMA=INVALID_HANDLE,hATR=INVALID_HANDLE,hADX=INVALID_HANDLE,hRSI=INVALID_HANDLE,hHTFEma=INVALID_HANDLE;
ENUM_TIMEFRAMES g_htf;

ENUM_TIMEFRAMES g_tfList[]={PERIOD_M1,PERIOD_M5,PERIOD_M15,PERIOD_M30,PERIOD_H1,PERIOD_H4,PERIOD_D1,PERIOD_W1,PERIOD_MN1};
ENUM_TIMEFRAMES NextHigherTF(ENUM_TIMEFRAMES tf)
{
   for(int i=0;i<ArraySize(g_tfList);i++)
      if(g_tfList[i]==tf) return g_tfList[(int)MathMin(i+1,ArraySize(g_tfList)-1)];
   return tf;
}

//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0,BuyBuf   ,INDICATOR_DATA);
   SetIndexBuffer(1,SellBuf  ,INDICATOR_DATA);
   SetIndexBuffer(2,CloseBuf ,INDICATOR_DATA);
   SetIndexBuffer(3,TpBuf    ,INDICATOR_DATA);
   SetIndexBuffer(4,SlBuf    ,INDICATOR_DATA);
   SetIndexBuffer(5,SigBuf   ,INDICATOR_DATA);
   SetIndexBuffer(6,RegimeBuf,INDICATOR_DATA);

   PlotIndexSetInteger(0,PLOT_ARROW,233);
   PlotIndexSetInteger(1,PLOT_ARROW,234);
   PlotIndexSetInteger(2,PLOT_ARROW,251);   // croix de cloture
   for(int p=0;p<5;p++) PlotIndexSetDouble(p,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_Signals_v2");

   g_htf = (InpHTF==PERIOD_CURRENT) ? NextHigherTF(_Period) : InpHTF;

   hEMA=iMA (_Symbol,_Period,InpTrendEma,0,MODE_EMA,PRICE_CLOSE);
   hATR=iATR(_Symbol,_Period,InpAtrPeriod);
   hADX=iADX(_Symbol,_Period,InpAdxPeriod);
   hRSI=iRSI(_Symbol,_Period,InpRsiPeriod,PRICE_CLOSE);
   hHTFEma=iMA(_Symbol,g_htf,InpHtfEma,0,MODE_EMA,PRICE_CLOSE);
   if(hEMA==INVALID_HANDLE||hATR==INVALID_HANDLE||hADX==INVALID_HANDLE||
      hRSI==INVALID_HANDLE||hHTFEma==INVALID_HANDLE)
   { Print("AlphaGo_Signals_v2 : echec handle"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   IndicatorRelease(hEMA); IndicatorRelease(hATR); IndicatorRelease(hADX);
   IndicatorRelease(hRSI); IndicatorRelease(hHTFEma);
}

bool CopySeries(int handle,int buf,int count,double &arr[])
{
   ArraySetAsSeries(arr,true);
   return(CopyBuffer(handle,buf,0,count,arr)==count);
}

//--- direction de tendance sur la TF superieure (prix vs EMA HTF)
double HTFDir(datetime t)
{
   if(!InpUseHTF) return 0.0;
   int sh=iBarShift(_Symbol,g_htf,t,false);
   if(sh<0) return 0.0;
   double e[1],c[1];
   if(CopyBuffer(hHTFEma,0,sh,1,e)!=1) return 0.0;
   if(CopyClose(_Symbol,g_htf,sh,1,c)!=1) return 0.0;
   if(c[0]>e[0]) return 1.0;
   if(c[0]<e[0]) return -1.0;
   return 0.0;
}

//--- Choppiness Index sur n barres a partir de l'indice i (series)
double Choppiness(const double &high[],const double &low[],const double &close[],int i,int n,int rates_total)
{
   if(i+n>=rates_total) return 50.0;
   double sumTR=0.0, hh=high[i], ll=low[i];
   for(int j=i;j<i+n;j++)
   {
      double tr=MathMax(high[j]-low[j],
                MathMax(MathAbs(high[j]-close[j+1]),MathAbs(low[j]-close[j+1])));
      sumTR+=tr;
      if(high[j]>hh) hh=high[j];
      if(low[j]<ll)  ll=low[j];
   }
   double rng=hh-ll;
   if(rng<=0.0 || sumTR<=0.0) return 50.0;
   return 100.0*MathLog10(sumTR/rng)/MathLog10((double)n);
}

//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
{
   int warmup = MathMax(InpTrendEma,MathMax(InpAtrPeriod,MathMax(InpAdxPeriod,
                MathMax(InpRsiPeriod,MathMax(InpChopPeriod,MathMax(InpBreakoutLookback,InpHtfEma)))))) + 5;
   if(rates_total < warmup+2) return(0);
   if(BarsCalculated(hEMA)<rates_total || BarsCalculated(hATR)<rates_total ||
      BarsCalculated(hADX)<rates_total || BarsCalculated(hRSI)<rates_total) return(prev_calculated);

   ArraySetAsSeries(time,true); ArraySetAsSeries(open,true); ArraySetAsSeries(high,true);
   ArraySetAsSeries(low,true);  ArraySetAsSeries(close,true);
   ArraySetAsSeries(BuyBuf,true); ArraySetAsSeries(SellBuf,true); ArraySetAsSeries(CloseBuf,true);
   ArraySetAsSeries(TpBuf,true);  ArraySetAsSeries(SlBuf,true);
   ArraySetAsSeries(SigBuf,true); ArraySetAsSeries(RegimeBuf,true);

   int toCopy=(prev_calculated==0)?rates_total:(rates_total-prev_calculated+InpCooldownBars+2);
   toCopy=(int)MathMin(toCopy,rates_total);

   double ema[],atr[],adx[],rsi[];
   if(!CopySeries(hEMA,0,toCopy,ema)) return(prev_calculated);
   if(!CopySeries(hATR,0,toCopy,atr)) return(prev_calculated);
   if(!CopySeries(hADX,0,toCopy,adx)) return(prev_calculated);
   if(!CopySeries(hRSI,0,toCopy,rsi)) return(prev_calculated);

   int limit;
   if(prev_calculated==0) limit=rates_total-warmup-1;
   else                   limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2);
   if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      BuyBuf[i]=EMPTY_VALUE; SellBuf[i]=EMPTY_VALUE; CloseBuf[i]=EMPTY_VALUE;
      TpBuf[i]=EMPTY_VALUE;  SlBuf[i]=EMPTY_VALUE;  SigBuf[i]=0.0; RegimeBuf[i]=0.0;
      if(i==0) continue; // bougie en cours : jamais de signal fige

      // ---- regime de marche ----
      double chop = Choppiness(high,low,close,i,InpChopPeriod,rates_total);
      bool adxOk  = !InpUseAdx  || (adx[i]>=InpAdxMin);
      bool chopOk = !InpUseChop || (chop<=InpChopMax);
      bool trending = adxOk && chopOk;
      RegimeBuf[i] = trending ? 1.0 : 0.0;

      // ---- marqueur de cloture (croisement d'EMA, sans etat) ----
      if(InpShowClose)
      {
         bool crossDn = close[i]<ema[i] && close[i+1]>=ema[i+1];
         bool crossUp = close[i]>ema[i] && close[i+1]<=ema[i+1];
         if(crossDn||crossUp) CloseBuf[i]=close[i];
      }

      // ---- conditions d'entree ----
      double rng=high[i]-low[i];
      if(rng<=0.0) continue;
      double bodyRatio=MathAbs(close[i]-open[i])/rng;

      bool bull=(close[i]>open[i]) && bodyRatio>=InpBodyRatio;
      bool bear=(close[i]<open[i]) && bodyRatio>=InpBodyRatio;

      bool trendUp=!InpUseTrendFilter || (close[i]>ema[i] && ema[i]>=ema[i+1]);
      bool trendDn=!InpUseTrendFilter || (close[i]<ema[i] && ema[i]<=ema[i+1]);

      // cassure de structure : plus-haut / plus-bas des N barres precedentes
      double hhPrev=high[i+1], llPrev=low[i+1];
      for(int b=2;b<=InpBreakoutLookback;b++)
      {
         if(high[i+b]>hhPrev) hhPrev=high[i+b];
         if(low[i+b] <llPrev) llPrev=low[i+b];
      }
      bool breakUp=!InpUseBreakout || (close[i]>hhPrev);
      bool breakDn=!InpUseBreakout || (close[i]<llPrev);

      double htf=HTFDir(time[i]);
      bool htfUp=!InpUseHTF || (htf>0);
      bool htfDn=!InpUseHTF || (htf<0);

      bool rsiBuyOk =!InpUseRsiFilter || (rsi[i]<InpRsiUpper);
      bool rsiSellOk=!InpUseRsiFilter || (rsi[i]>InpRsiLower);

      bool recent=false;
      for(int b=1;b<=InpCooldownBars;b++)
         if(i+b<rates_total && SigBuf[i+b]!=0.0){ recent=true; break; }

      bool buy  = trending && bull && trendUp && breakUp && htfUp && rsiBuyOk && !recent;
      bool sell = trending && bear && trendDn && breakDn && htfDn && rsiSellOk && !recent;

      if(buy)
      {
         SigBuf[i]=1.0;
         BuyBuf[i]=low[i]-0.6*atr[i];
         TpBuf[i]=close[i]+InpTpAtrMult*atr[i];
         SlBuf[i]=close[i]-InpSlAtrMult*atr[i];
      }
      else if(sell)
      {
         SigBuf[i]=-1.0;
         SellBuf[i]=high[i]+0.6*atr[i];
         TpBuf[i]=close[i]-InpTpAtrMult*atr[i];
         SlBuf[i]=close[i]+InpSlAtrMult*atr[i];
      }
   }
   return(rates_total);
}
//+------------------------------------------------------------------+
