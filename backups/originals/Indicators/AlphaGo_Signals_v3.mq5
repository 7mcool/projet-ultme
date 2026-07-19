//+------------------------------------------------------------------+
//|                                        AlphaGo_Signals_v3.mq5     |
//|  v3 : logique d'engloutissement facon GainzAlgo + affichage soigne|
//|  Entree = engulfing + stabilite (corps/ATR) + RSI + momentum.     |
//|  Affichage par OBJETS : texte BUY/SELL, lignes TP/SL, texte CLOSE,|
//|  fond grise pendant les phases de consolidation.                  |
//|  Non-repaint : signal fige a la cloture (jamais sur la bougie 0). |
//|                                                                   |
//|  Buffers exposes a un EA :                                        |
//|    0 Signal (+1/-1/0) | 1 TP | 2 SL | 3 Regime (1=ok / 0=conso)   |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "3.00"
#property indicator_chart_window
#property indicator_buffers 4
#property indicator_plots   4
#property indicator_label1  "Signal"
#property indicator_type1   DRAW_NONE
#property indicator_label2  "TP"
#property indicator_type2   DRAW_NONE
#property indicator_label3  "SL"
#property indicator_type3   DRAW_NONE
#property indicator_label4  "Regime"
#property indicator_type4   DRAW_NONE

//============================ ENTREES ==============================//
input group "--- Logique d'entree (engulfing facon GainzAlgo) ---"
input double InpBodyAtrMin    = 0.70;   // taille du corps / ATR mini (stabilite)
input bool   InpRequireEngulf = true;   // exiger un vrai engloutissement
input bool   InpUseMomentum   = true;   // achat sur repli / vente sur rebond
input int    InpMomLookback   = 10;     // compare au close d'il y a N bougies
input int    InpRsiPeriod     = 14;
input bool   InpUseRsiFilter  = true;
input double InpRsiUpper       = 80.0;  // pas d'achat si RSI au-dessus
input double InpRsiLower         = 20.0;// pas de vente si RSI en-dessous
input bool   InpNoRepeat       = true;  // pas de signal identique consecutif
input int    InpCooldownBars     = 3;

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
input group "--- Filtres anti faux-signaux (optionnels) ---"
input bool   InpUseChop       = true;   // bloquer en consolidation (Choppiness)
input int    InpChopPeriod    = 14;
input double InpChopMax        = 61.8;  // > seuil = consolidation
input bool   InpUseAdx        = false;  // exiger une tendance (ADX)
input int    InpAdxPeriod     = 14;
input double InpAdxMin         = 23.0;
input int    InpTrendEma       = 50;    // EMA (sert au CLOSE et au filtre)
input bool   InpUseTrendFilter = false; // n'autoriser que dans le sens de l'EMA

input group "--- ATR / TP-SL ---"
input int    InpAtrPeriod      = 14;
input double InpTpAtrMult        = 2.0;
input double InpSlAtrMult          = 1.5;

input group "--- Affichage ---"
input bool   InpShowLabels       = true;        // texte BUY / SELL
input bool   InpShowTpSl          = true;       // lignes TP / SL
input bool   InpShowClose          = true;      // texte CLOSE (croisement EMA)
input bool   InpShowConsolidation   = true;     // fond grise en consolidation
input int    InpVisibleBars         = 400;      // nb de bougies recentes affichees
input int    InpTpSlBars             = 6;       // longueur des lignes TP/SL (bougies)
input color  InpBuyColor    = clrLimeGreen;
input color  InpSellColor   = clrTomato;
input color  InpCloseColor  = clrGold;
input color  InpTpColor     = clrMediumSeaGreen;
input color  InpSlColor      = clrIndianRed;
input color  InpChopColor    = clrGray;

//============================ BUFFERS =============================//
double SigBuf[],TpBuf[],SlBuf[],RegimeBuf[];

//============================ HANDLES =============================//
int hEMA=INVALID_HANDLE,hATR=INVALID_HANDLE,hADX=INVALID_HANDLE,hRSI=INVALID_HANDLE;
string  PREFIX="AGv3_";
datetime g_lastBar=0;

//+------------------------------------------------------------------+
int OnInit()
  {
   SetIndexBuffer(0,SigBuf,INDICATOR_DATA);
   SetIndexBuffer(1,TpBuf,INDICATOR_DATA);
   SetIndexBuffer(2,SlBuf,INDICATOR_DATA);
   SetIndexBuffer(3,RegimeBuf,INDICATOR_DATA);
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_Signals_v3");

   hEMA=iMA(_Symbol,_Period,InpTrendEma,0,MODE_EMA,PRICE_CLOSE);
   hATR=iATR(_Symbol,_Period,InpAtrPeriod);
   hADX=iADX(_Symbol,_Period,InpAdxPeriod);
   hRSI=iRSI(_Symbol,_Period,InpRsiPeriod,PRICE_CLOSE);
   if(hEMA==INVALID_HANDLE||hATR==INVALID_HANDLE||hADX==INVALID_HANDLE||hRSI==INVALID_HANDLE)
     { Print("AlphaGo_Signals_v3 : echec handle"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   DeletePrefix();
   if(hEMA!=INVALID_HANDLE)
      IndicatorRelease(hEMA);
   if(hATR!=INVALID_HANDLE)
      IndicatorRelease(hATR);
   if(hADX!=INVALID_HANDLE)
      IndicatorRelease(hADX);
   if(hRSI!=INVALID_HANDLE)
      IndicatorRelease(hRSI);
  }

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
bool CopySeries(int handle,int buf,int count,double &arr[])
  {
   ArraySetAsSeries(arr,true);
   return(CopyBuffer(handle,buf,0,count,arr)==count);
  }

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
double Choppiness(const double &high[],const double &low[],const double &close[],int i,int n,int rates_total)
  {
   if(i+n>=rates_total)
      return 50.0;
   double sumTR=0.0,hh=high[i],ll=low[i];
   for(int j=i;j<i+n;j++)
     {
      double tr=MathMax(high[j]-low[j],MathMax(MathAbs(high[j]-close[j+1]),MathAbs(low[j]-close[j+1])));
      sumTR+=tr;
      if(high[j]>hh)
         hh=high[j];
      if(low[j]<ll)
         ll=low[j];
     }
   double rng=hh-ll;
   if(rng<=0.0||sumTR<=0.0)
      return 50.0;
   return 100.0*MathLog10(sumTR/rng)/MathLog10((double)n);
  }

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
int LastSignalDir(int i,int lookback,int rates_total)
  {
   for(int b=1;b<=lookback;b++)
      if(i+b<rates_total && SigBuf[i+b]!=0.0)
         return (int)SigBuf[i+b];
   return 0;
  }

//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
  {
   int warmup=MathMax(InpTrendEma,MathMax(InpAtrPeriod,MathMax(InpAdxPeriod,
                                          MathMax(InpRsiPeriod,MathMax(InpChopPeriod,InpMomLookback)))))+5;
   if(rates_total<warmup+2)
      return(0);
   if(BarsCalculated(hEMA)<rates_total||BarsCalculated(hATR)<rates_total||
      BarsCalculated(hADX)<rates_total||BarsCalculated(hRSI)<rates_total)
      return(prev_calculated);

   ArraySetAsSeries(time,true);
   ArraySetAsSeries(open,true);
   ArraySetAsSeries(high,true);
   ArraySetAsSeries(low,true);
   ArraySetAsSeries(close,true);
   ArraySetAsSeries(SigBuf,true);
   ArraySetAsSeries(TpBuf,true);
   ArraySetAsSeries(SlBuf,true);
   ArraySetAsSeries(RegimeBuf,true);

   int toCopy=(prev_calculated==0)?rates_total:(rates_total-prev_calculated+InpCooldownBars+2);
   toCopy=(int)MathMin(toCopy,rates_total);

   double ema[],atr[],adx[],rsi[];
   if(!CopySeries(hEMA,0,toCopy,ema))
      return(prev_calculated);
   if(!CopySeries(hATR,0,toCopy,atr))
      return(prev_calculated);
   if(!CopySeries(hADX,0,toCopy,adx))
      return(prev_calculated);
   if(!CopySeries(hRSI,0,toCopy,rsi))
      return(prev_calculated);

   int limit;
   if(prev_calculated==0)
      limit=rates_total-warmup-1;
   else
      limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2);
   if(limit<0)
      limit=0;

   for(int i=limit;i>=0;i--)
     {
      SigBuf[i]=0.0;
      TpBuf[i]=EMPTY_VALUE;
      SlBuf[i]=EMPTY_VALUE;
      RegimeBuf[i]=1.0;
      if(i==0)
         continue;

      double chop=Choppiness(high,low,close,i,InpChopPeriod,rates_total);
      bool chopOk=!InpUseChop || (chop<=InpChopMax);
      bool adxOk =!InpUseAdx  || (adx[i]>=InpAdxMin);
      RegimeBuf[i]=(chop<=InpChopMax)?1.0:0.0;   // 0 = consolidation (pour le fond grise)

      if(atr[i]<=0.0)
         continue;
      double bodyNow=MathAbs(close[i]-open[i]);
      bool stable=(bodyNow/atr[i]>=InpBodyAtrMin);

      bool nowBull=close[i]>open[i], prevBear=close[i+1]<open[i+1];
      bool nowBear=close[i]<open[i], prevBull=close[i+1]>open[i+1];
      bool engBull=!InpRequireEngulf || (close[i]>=open[i+1] && open[i]<=close[i+1]);
      bool engBear=!InpRequireEngulf || (close[i]<=open[i+1] && open[i]>=close[i+1]);

      bool rsiBuy =!InpUseRsiFilter || (rsi[i]<InpRsiUpper);
      bool rsiSell=!InpUseRsiFilter || (rsi[i]>InpRsiLower);
      bool momBuy =!InpUseMomentum  || (close[i]<close[i+InpMomLookback]); // repli
      bool momSell=!InpUseMomentum  || (close[i]>close[i+InpMomLookback]); // rebond
      bool trBuy  =!InpUseTrendFilter|| (close[i]>ema[i]);
      bool trSell =!InpUseTrendFilter|| (close[i]<ema[i]);

      bool recent=false;
      for(int b=1;b<=InpCooldownBars;b++)
         if(i+b<rates_total && SigBuf[i+b]!=0.0)
           {
            recent=true;
            break;
           }
      int lastDir = InpNoRepeat ? LastSignalDir(i,200,rates_total) : 0;

      bool buy = nowBull&&prevBear&&engBull&&stable&&rsiBuy&&momBuy&&trBuy&&chopOk&&adxOk
                 && !recent && (lastDir!=1);
      bool sell= nowBear&&prevBull&&engBear&&stable&&rsiSell&&momSell&&trSell&&chopOk&&adxOk
                 && !recent && (lastDir!=-1);

      if(buy)
        {
         SigBuf[i]=1.0;
         TpBuf[i]=close[i]+InpTpAtrMult*atr[i];
         SlBuf[i]=close[i]-InpSlAtrMult*atr[i];
        }
      else
         if(sell)
           {
            SigBuf[i]=-1.0;
            TpBuf[i]=close[i]-InpTpAtrMult*atr[i];
            SlBuf[i]=close[i]+InpSlAtrMult*atr[i];
           }
     }

// --- affichage par objets : seulement sur nouvelle bougie (leger) ---
   if(time[0]!=g_lastBar || prev_calculated==0)
     {
      g_lastBar=time[0];
      RedrawObjects(rates_total,time,open,high,low,close,ema,atr);
     }
   return(rates_total);
  }

//+------------------------------------------------------------------+
//| OBJETS                                                           |
//+------------------------------------------------------------------+
void DeletePrefix()
  {
   int total=ObjectsTotal(0,-1,-1);
   for(int i=total-1;i>=0;i--)
     {
      string nm=ObjectName(0,i,-1,-1);
      if(StringFind(nm,PREFIX)==0)
         ObjectDelete(0,nm);
     }
  }

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
void MkText(string name,datetime t,double price,string txt,color clr,ENUM_ANCHOR_POINT anchor)
  {
   if(ObjectFind(0,name)<0)
      ObjectCreate(0,name,OBJ_TEXT,0,t,price);
   ObjectSetString(0,name,OBJPROP_TEXT,txt);
   ObjectSetInteger(0,name,OBJPROP_COLOR,clr);
   ObjectSetInteger(0,name,OBJPROP_ANCHOR,anchor);
   ObjectSetInteger(0,name,OBJPROP_FONTSIZE,9);
  }

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
void MkSeg(string name,datetime t1,datetime t2,double price,color clr)
  {
   if(ObjectFind(0,name)<0)
      ObjectCreate(0,name,OBJ_TREND,0,t1,price,t2,price);
   else
     {
      ObjectMove(0,name,0,t1,price);
      ObjectMove(0,name,1,t2,price);
     }
   ObjectSetInteger(0,name,OBJPROP_COLOR,clr);
   ObjectSetInteger(0,name,OBJPROP_STYLE,STYLE_DOT);
   ObjectSetInteger(0,name,OBJPROP_RAY_RIGHT,false);
   ObjectSetInteger(0,name,OBJPROP_WIDTH,1);
  }

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
void MkRect(string name,datetime t1,double p1,datetime t2,double p2,color clr)
  {
   if(ObjectFind(0,name)<0)
      ObjectCreate(0,name,OBJ_RECTANGLE,0,t1,p1,t2,p2);
   else
     {
      ObjectMove(0,name,0,t1,p1);
      ObjectMove(0,name,1,t2,p2);
     }
   ObjectSetInteger(0,name,OBJPROP_COLOR,clr);
   ObjectSetInteger(0,name,OBJPROP_BACK,true);
   ObjectSetInteger(0,name,OBJPROP_FILL,true);
  }

//+------------------------------------------------------------------+
//|                                                                  |
//+------------------------------------------------------------------+
void RedrawObjects(int rates_total,const datetime &time[],const double &open[],
                   const double &high[],const double &low[],const double &close[],
                   const double &ema[],const double &atr[])
  {
   DeletePrefix();
   int W=(int)MathMin(InpVisibleBars,rates_total-2);
   int emaN=ArraySize(ema), atrN=ArraySize(atr);
   long step=PeriodSeconds(_Period);

// --- fond grise des consolidations (segments contigus, plus ancien -> recent) ---
   if(InpShowConsolidation)
     {
      int segStart=-1;
      double segHi=0,segLo=0;
      for(int k=W;k>=1;k--)
        {
         bool conso=(RegimeBuf[k]==0.0);
         if(conso)
           {
            if(segStart<0)
              {
               segStart=k;
               segHi=high[k];
               segLo=low[k];
              }
            else
              {
               if(high[k]>segHi)
                  segHi=high[k];
               if(low[k]<segLo)
                  segLo=low[k];
              }
           }
         if((!conso || k==1) && segStart>=0)
           {
            int segEnd=(conso?k:k+1);
            string nm=PREFIX+"C_"+(string)(long)time[segStart];
            MkRect(nm,time[segStart],segHi,time[segEnd],segLo,InpChopColor);
            segStart=-1;
           }
        }
     }

// --- signaux + TP/SL + CLOSE ---
   for(int k=W;k>=1;k--)
     {
      double off=(k<atrN ? 0.8*atr[k] : (high[k]-low[k]));
      datetime t1=time[k];
      datetime t2=(datetime)((long)time[k]+InpTpSlBars*step);

      if(SigBuf[k]==1.0)
        {
         if(InpShowLabels)
            MkText(PREFIX+"B_"+(string)(long)time[k],time[k],low[k]-off,"BUY",InpBuyColor,ANCHOR_UPPER);
         if(InpShowTpSl)
           {
            MkSeg(PREFIX+"BT_"+(string)(long)time[k],t1,t2,TpBuf[k],InpTpColor);
            MkSeg(PREFIX+"BS_"+(string)(long)time[k],t1,t2,SlBuf[k],InpSlColor);
           }
        }
      else
         if(SigBuf[k]==-1.0)
           {
            if(InpShowLabels)
               MkText(PREFIX+"S_"+(string)(long)time[k],time[k],high[k]+off,"SELL",InpSellColor,ANCHOR_LOWER);
            if(InpShowTpSl)
              {
               MkSeg(PREFIX+"ST_"+(string)(long)time[k],t1,t2,TpBuf[k],InpTpColor);
               MkSeg(PREFIX+"SS_"+(string)(long)time[k],t1,t2,SlBuf[k],InpSlColor);
              }
           }

      // CLOSE : croisement de l'EMA (sortie)
      if(InpShowClose && k<emaN && (k+1)<emaN)
        {
         bool crossDn=close[k]<ema[k] && close[k+1]>=ema[k+1];
         bool crossUp=close[k]>ema[k] && close[k+1]<=ema[k+1];
         if(crossDn||crossUp)
            MkText(PREFIX+"X_"+(string)(long)time[k],time[k],
                   (crossUp?low[k]-off*0.5:high[k]+off*0.5),"CLOSE",InpCloseColor,
                   crossUp?ANCHOR_UPPER:ANCHOR_LOWER);
        }
     }
   ChartRedraw(0);
  }
//+------------------------------------------------------------------+
