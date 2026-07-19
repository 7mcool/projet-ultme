//+------------------------------------------------------------------+
//|                                        AlphaGo_Signals_v5.mq5     |
//|  CHANGEMENT DE PHILOSOPHIE : trend-following (au lieu de contrer  |
//|  la tendance). On entre DANS le sens de la tendance, sur un       |
//|  pullback ou une cassure, et on laisse courir le profit avec un   |
//|  STOP SUIVEUR (chandelier ATR). On ne sort que si la tendance se  |
//|  retourne -> on capte les grosses tendances, on ne se fait plus   |
//|  sortir au moindre bruit.                                         |
//|                                                                   |
//|  Affichage epure : une LIGNE de stop suiveur (verte=long /        |
//|  rouge=short) qui chevauche la tendance, + labels BUY/SELL/CLOSE. |
//|  Plus de cases geantes ni de zones grises (source de surcharge).  |
//|                                                                   |
//|  Buffers EA : 1 TrailLong | 2 TrailShort | 2(calc)Signal |        |
//|               3 Dir | 4 Trail | 5 Exit                            |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "5.00"
#property indicator_chart_window
#property indicator_buffers 6
#property indicator_plots   2
#property indicator_label1  "Trail Long"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrLime
#property indicator_width1  2
#property indicator_label2  "Trail Short"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_width2  2

//============================ ENTREES ==============================//
input group "--- Tendance ---"
input int    InpEmaFast   = 21;     // EMA rapide (declencheur pullback)
input int    InpEmaSlow   = 50;     // EMA lente  (direction de tendance)
input bool   InpUseHTF    = false;  // exiger l'accord d'une TF superieure
input ENUM_TIMEFRAMES InpHTF = PERIOD_CURRENT;
input int    InpHtfEma    = 50;

input group "--- Filtre de regime (entrer seulement en vraie tendance) ---"
input bool   InpUseAdx    = true;
input int    InpAdxPeriod = 14;
input double InpAdxMin     = 20.0;
input bool   InpUseChop   = true;
input int    InpChopPeriod= 14;
input double InpChopMax     = 61.8;

input group "--- Declencheurs d'entree ---"
input bool   InpUsePullback = true;   // entree sur repli vers l'EMA rapide
input bool   InpUseBreakout = true;   // entree sur cassure (sortie de range)
input int    InpBreakoutLookback = 20;

input group "--- Stop suiveur (laisse courir le profit) ---"
input int    InpAtrPeriod   = 14;
input double InpTrailAtrMult = 3.0;   // largeur du stop suiveur (x ATR) - plus grand = laisse + courir

input group "--- Affichage ---"
input int    InpVisibleBars = 500;
input int    InpFontSize     = 11;
input color  InpBuyColor    = clrLime;
input color  InpSellColor   = clrRed;
input color  InpCloseColor  = clrGold;

//============================ BUFFERS =============================//
double TrailLong[],TrailShort[],SigBuf[],DirBuf[],TrailBuf[],ExitBuf[];
int hEmaF=INVALID_HANDLE,hEmaS=INVALID_HANDLE,hATR=INVALID_HANDLE,hADX=INVALID_HANDLE,hHTF=INVALID_HANDLE;
ENUM_TIMEFRAMES g_htf;
string PREFIX="AGv5_";
datetime g_lastBar=0;

ENUM_TIMEFRAMES g_tfl[]={PERIOD_M1,PERIOD_M5,PERIOD_M15,PERIOD_M30,PERIOD_H1,PERIOD_H4,PERIOD_D1,PERIOD_W1,PERIOD_MN1};
ENUM_TIMEFRAMES NextHigher(ENUM_TIMEFRAMES tf){ for(int i=0;i<ArraySize(g_tfl);i++) if(g_tfl[i]==tf) return g_tfl[(int)MathMin(i+1,ArraySize(g_tfl)-1)]; return tf; }

//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0,TrailLong ,INDICATOR_DATA);
   SetIndexBuffer(1,TrailShort,INDICATOR_DATA);
   SetIndexBuffer(2,SigBuf    ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(3,DirBuf    ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(4,TrailBuf  ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(5,ExitBuf   ,INDICATOR_CALCULATIONS);
   PlotIndexSetDouble(0,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   PlotIndexSetDouble(1,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_Signals_v5");

   g_htf=(InpHTF==PERIOD_CURRENT)?NextHigher(_Period):InpHTF;
   hEmaF=iMA(_Symbol,_Period,InpEmaFast,0,MODE_EMA,PRICE_CLOSE);
   hEmaS=iMA(_Symbol,_Period,InpEmaSlow,0,MODE_EMA,PRICE_CLOSE);
   hATR =iATR(_Symbol,_Period,InpAtrPeriod);
   hADX =iADX(_Symbol,_Period,InpAdxPeriod);
   hHTF =iMA(_Symbol,g_htf,InpHtfEma,0,MODE_EMA,PRICE_CLOSE);
   if(hEmaF==INVALID_HANDLE||hEmaS==INVALID_HANDLE||hATR==INVALID_HANDLE||hADX==INVALID_HANDLE||hHTF==INVALID_HANDLE)
   { Print("v5: echec handle"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   DeletePrefix();
   IndicatorRelease(hEmaF); IndicatorRelease(hEmaS); IndicatorRelease(hATR);
   IndicatorRelease(hADX);  IndicatorRelease(hHTF);
}

bool CopySeries(int h,int b,int n,double &a[]){ ArraySetAsSeries(a,true); return(CopyBuffer(h,b,0,n,a)==n); }

double Choppiness(const double &high[],const double &low[],const double &close[],int i,int n,int rt)
{
   if(i+n>=rt) return 50.0;
   double s=0,hh=high[i],ll=low[i];
   for(int j=i;j<i+n;j++){ double tr=MathMax(high[j]-low[j],MathMax(MathAbs(high[j]-close[j+1]),MathAbs(low[j]-close[j+1]))); s+=tr; if(high[j]>hh)hh=high[j]; if(low[j]<ll)ll=low[j]; }
   double r=hh-ll; if(r<=0||s<=0) return 50.0;
   return 100.0*MathLog10(s/r)/MathLog10((double)n);
}

double HTFDir(datetime t)
{
   if(!InpUseHTF) return 0.0;
   int sh=iBarShift(_Symbol,g_htf,t,false); if(sh<0) return 0.0;
   double e[1],c[1];
   if(CopyBuffer(hHTF,0,sh,1,e)!=1) return 0.0;
   if(CopyClose(_Symbol,g_htf,sh,1,c)!=1) return 0.0;
   return (c[0]>e[0])?1.0:((c[0]<e[0])?-1.0:0.0);
}

//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
{
   int warmup=MathMax(InpEmaSlow,MathMax(InpAtrPeriod,MathMax(InpAdxPeriod,MathMax(InpChopPeriod,InpBreakoutLookback))))+5;
   if(rates_total<warmup+2) return(0);
   if(BarsCalculated(hEmaF)<rates_total||BarsCalculated(hEmaS)<rates_total||
      BarsCalculated(hATR)<rates_total||BarsCalculated(hADX)<rates_total) return(prev_calculated);

   ArraySetAsSeries(time,true);ArraySetAsSeries(high,true);ArraySetAsSeries(low,true);ArraySetAsSeries(close,true);ArraySetAsSeries(open,true);
   ArraySetAsSeries(TrailLong,true);ArraySetAsSeries(TrailShort,true);ArraySetAsSeries(SigBuf,true);
   ArraySetAsSeries(DirBuf,true);ArraySetAsSeries(TrailBuf,true);ArraySetAsSeries(ExitBuf,true);

   int toCopy=(prev_calculated==0)?rates_total:(rates_total-prev_calculated+InpBreakoutLookback+3);
   toCopy=(int)MathMin(toCopy,rates_total);
   double ef[],es[],atr[],adx[];
   if(!CopySeries(hEmaF,0,toCopy,ef)) return(prev_calculated);
   if(!CopySeries(hEmaS,0,toCopy,es)) return(prev_calculated);
   if(!CopySeries(hATR ,0,toCopy,atr))return(prev_calculated);
   if(!CopySeries(hADX ,0,toCopy,adx))return(prev_calculated);

   int limit;
   if(prev_calculated==0) limit=rates_total-warmup-1; else limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2); if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      TrailLong[i]=EMPTY_VALUE; TrailShort[i]=EMPTY_VALUE; SigBuf[i]=0.0; ExitBuf[i]=0.0;

      bool seed=(prev_calculated==0 && i==limit);
      double prevDir = seed?0.0:DirBuf[i+1];
      double prevTr  = seed?0.0:TrailBuf[i+1];
      double a=atr[i];

      // tendance
      bool slopeUp=es[i]>es[i+1], slopeDn=es[i]<es[i+1];
      double htf=HTFDir(time[i]);
      bool adxOk=!InpUseAdx||(adx[i]>=InpAdxMin);
      double chop=Choppiness(high,low,close,i,InpChopPeriod,rates_total);
      bool chopOk=!InpUseChop||(chop<=InpChopMax);
      bool trendUp = close[i]>es[i] && slopeUp && adxOk && chopOk && (!InpUseHTF||htf>0);
      bool trendDn = close[i]<es[i] && slopeDn && adxOk && chopOk && (!InpUseHTF||htf<0);

      // cassure de structure
      double hhPrev=high[i+1],llPrev=low[i+1];
      for(int b=2;b<=InpBreakoutLookback;b++){ if(high[i+b]>hhPrev)hhPrev=high[i+b]; if(low[i+b]<llPrev)llPrev=low[i+b]; }
      bool brkUp=InpUseBreakout && close[i]>hhPrev;
      bool brkDn=InpUseBreakout && close[i]<llPrev;
      // pullback : le prix repasse au-dessus/dessous de l'EMA rapide
      bool pbUp=InpUsePullback && close[i]>ef[i] && close[i+1]<=ef[i+1];
      bool pbDn=InpUsePullback && close[i]<ef[i] && close[i+1]>=ef[i+1];

      bool enterLong = trendUp && (brkUp||pbUp);
      bool enterShort= trendDn && (brkDn||pbDn);

      double dir=prevDir, tr=prevTr; int sig=0, exit=0;

      if(prevDir<=0 && enterLong)      { dir=1;  tr=close[i]-InpTrailAtrMult*a; sig=1; }
      else if(prevDir>=0 && enterShort){ dir=-1; tr=close[i]+InpTrailAtrMult*a; sig=-1; }
      else if(prevDir==1)
      {
         double nt=close[i]-InpTrailAtrMult*a; if(nt>tr) tr=nt;   // remonte le stop
         if(close[i]<tr){ dir=0; exit=1; }                        // sortie long
      }
      else if(prevDir==-1)
      {
         double nt=close[i]+InpTrailAtrMult*a; if(nt<tr) tr=nt;   // descend le stop
         if(close[i]>tr){ dir=0; exit=1; }                        // sortie short
      }

      DirBuf[i]=dir; TrailBuf[i]=tr; SigBuf[i]=sig; ExitBuf[i]=exit;
      if(dir==1)  TrailLong[i]=tr;
      if(dir==-1) TrailShort[i]=tr;
   }

   if(time[0]!=g_lastBar || prev_calculated==0)
   { g_lastBar=time[0]; RedrawLabels(rates_total,time,high,low,atr); }
   return(rates_total);
}

//============================ LABELS ==============================//
void DeletePrefix(){ for(int i=ObjectsTotal(0,-1,-1)-1;i>=0;i--){ string n=ObjectName(0,i,-1,-1); if(StringFind(n,PREFIX)==0) ObjectDelete(0,n);} }

void MkText(string nm,datetime t,double p,string txt,color c,ENUM_ANCHOR_POINT a)
{
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_TEXT,0,t,p);
   ObjectSetString(0,nm,OBJPROP_TEXT,txt); ObjectSetString(0,nm,OBJPROP_FONT,"Arial Black");
   ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,InpFontSize); ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a);
}
void MkArrow(string nm,datetime t,double p,int code,color c,ENUM_ARROW_ANCHOR a)
{
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_ARROW,0,t,p);
   ObjectSetInteger(0,nm,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_WIDTH,2); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a);
}

void RedrawLabels(int rt,const datetime &time[],const double &high[],const double &low[],const double &atr[])
{
   DeletePrefix();
   int W=(int)MathMin(InpVisibleBars,rt-2);
   int aN=ArraySize(atr);
   for(int k=W;k>=1;k--)
   {
      double a=(k<aN?atr[k]:(high[k]-low[k]));
      string id=(string)(long)time[k];
      if(SigBuf[k]==1.0)
      {
         MkArrow(PREFIX+"A"+id,time[k],low[k]-0.4*a,233,InpBuyColor,ANCHOR_TOP);
         MkText (PREFIX+"L"+id,time[k],low[k]-1.4*a,"BUY",InpBuyColor,ANCHOR_UPPER);
      }
      else if(SigBuf[k]==-1.0)
      {
         MkArrow(PREFIX+"A"+id,time[k],high[k]+0.4*a,234,InpSellColor,ANCHOR_BOTTOM);
         MkText (PREFIX+"L"+id,time[k],high[k]+1.4*a,"SELL",InpSellColor,ANCHOR_LOWER);
      }
      if(ExitBuf[k]==1.0)
         MkText(PREFIX+"X"+id,time[k],high[k]+0.8*a,"CLOSE",InpCloseColor,ANCHOR_LOWER);
   }
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
