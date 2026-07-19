//+------------------------------------------------------------------+
//|                                          GainzAlgo_v2_MT5.mq5    |
//|  Version avec signaux visuels (flèches) sur le graphique prix.   |
//+------------------------------------------------------------------+
#property copyright "AlphaGo v2 - Signaux visuels"
#property version   "3.01"
#property indicator_chart_window
#property indicator_buffers 3
#property indicator_plots   3

//--- Plot 0 : Acheter (flèche vers le haut)
#property indicator_label1  "Acheter"
#property indicator_type1   DRAW_ARROW
#property indicator_color1  clrLimeGreen
#property indicator_width1  3

//--- Plot 1 : Vendre (flèche vers le bas)
#property indicator_label2  "Vendre"
#property indicator_type2   DRAW_ARROW
#property indicator_color2  clrRed
#property indicator_width2  3

//--- Plot 2 : Force (histogramme dans sous-fenêtre)
#property indicator_label3  "Force"
#property indicator_type3   DRAW_HISTOGRAM
#property indicator_color3  clrDodgerBlue
#property indicator_separate_window
#property indicator_minimum 0
#property indicator_maximum 100

//============================ ENTREES ==============================//
input bool             Inp_AutoAdapt    = true;
input int              Inp_MaxBars      = 2000;
input int              Inp_ZlemaPeriod  = 34;
input int              Inp_AtrPeriod    = 14;
input double           Inp_StMult       = 3.0;
input int              Inp_AdxPeriod    = 14;
input int              Inp_AdxTrend     = 22;
input int              Inp_RsiPeriod    = 14;
input ENUM_TIMEFRAMES  Inp_HTF2         = PERIOD_CURRENT;
input ENUM_TIMEFRAMES  Inp_HTF3         = PERIOD_CURRENT;
input int              Inp_EmaFast      = 21;
input int              Inp_EmaSlow      = 55;
input double           Inp_WZlema       = 1.5;
input double           Inp_WSt          = 2.0;
input double           Inp_WRsi         = 1.0;
input double           Inp_WMacd        = 1.5;
input double           Inp_WMtf         = 1.75;
input double           Inp_Threshold    = 0.40;
input double           Inp_RangePenalty = 0.15;

//============================ BUFFERS =============================//
double BuyArrow[];      // 0
double SellArrow[];     // 1
double ForceBuf[];      // 2
double ZlemaBuf[];
double UpperBuf[];
double LowerBuf[];
double DirBuf[];

int hATR, hADX, hRSI, hMACD, hEmaF2, hEmaS2, hEmaF3, hEmaS3;
ENUM_TIMEFRAMES g_tf2, g_tf3;
int g_zlema, g_lag;
double g_stMult, g_thr;

ENUM_TIMEFRAMES g_tfList[] = {PERIOD_M1,PERIOD_M5,PERIOD_M15,PERIOD_M30,
                              PERIOD_H1,PERIOD_H4,PERIOD_D1,PERIOD_W1,PERIOD_MN1};

ENUM_TIMEFRAMES NextHigherTF(ENUM_TIMEFRAMES tf,int steps)
{
   int idx=-1;
   for(int i=0;i<ArraySize(g_tfList);i++) if(g_tfList[i]==tf){ idx=i; break; }
   if(idx<0) return tf;
   int n=(int)MathMin(idx+steps,ArraySize(g_tfList)-1);
   return g_tfList[n];
}

double HTFDir(datetime t,ENUM_TIMEFRAMES tf,int hf,int hs)
{
   int sh=iBarShift(_Symbol,tf,t,false);
   if(sh<0) return 0.0;
   double f[1],s[1];
   if(CopyBuffer(hf,0,sh,1,f)!=1) return 0.0;
   if(CopyBuffer(hs,0,sh,1,s)!=1) return 0.0;
   if(f[0]>s[0]) return  1.0;
   if(f[0]<s[0]) return -1.0;
   return 0.0;
}

int OnInit()
{
   SetIndexBuffer(0, BuyArrow, INDICATOR_DATA);
   SetIndexBuffer(1, SellArrow, INDICATOR_DATA);
   SetIndexBuffer(2, ForceBuf, INDICATOR_DATA);
   SetIndexBuffer(3, ZlemaBuf, INDICATOR_CALCULATIONS);
   SetIndexBuffer(4, UpperBuf, INDICATOR_CALCULATIONS);
   SetIndexBuffer(5, LowerBuf, INDICATOR_CALCULATIONS);
   SetIndexBuffer(6, DirBuf, INDICATOR_CALCULATIONS);
   
   PlotIndexSetInteger(0, PLOT_ARROW, 241); // flèche haut
   PlotIndexSetInteger(1, PLOT_ARROW, 242); // flèche bas
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, EMPTY_VALUE);
   PlotIndexSetDouble(1, PLOT_EMPTY_VALUE, EMPTY_VALUE);
   
   IndicatorSetInteger(INDICATOR_DIGITS,2);
   IndicatorSetString(INDICATOR_SHORTNAME,"GainzAlgo (flèches)");
   
   g_zlema = MathMax(5,Inp_ZlemaPeriod);
   g_stMult = Inp_StMult;
   g_thr = Inp_Threshold;
   if(Inp_AutoAdapt)
   {
      if(_Period<=PERIOD_M5)      { g_thr+=0.05; g_stMult+=0.5; }
      else if(_Period>=PERIOD_H4) { g_thr-=0.03; }
   }
   g_thr = MathMax(0.10,MathMin(0.90,g_thr));
   g_lag = (g_zlema-1)/2;
   
   g_tf2 = (Inp_HTF2==PERIOD_CURRENT) ? NextHigherTF(_Period,1) : Inp_HTF2;
   g_tf3 = (Inp_HTF3==PERIOD_CURRENT) ? NextHigherTF(_Period,2) : Inp_HTF3;
   
   hATR  = iATR(_Symbol,_Period,Inp_AtrPeriod);
   hADX  = iADX(_Symbol,_Period,Inp_AdxPeriod);
   hRSI  = iRSI(_Symbol,_Period,Inp_RsiPeriod,PRICE_CLOSE);
   hMACD = iMACD(_Symbol,_Period,12,26,9,PRICE_CLOSE);
   hEmaF2= iMA(_Symbol,g_tf2,Inp_EmaFast,0,MODE_EMA,PRICE_CLOSE);
   hEmaS2= iMA(_Symbol,g_tf2,Inp_EmaSlow,0,MODE_EMA,PRICE_CLOSE);
   hEmaF3= iMA(_Symbol,g_tf3,Inp_EmaFast,0,MODE_EMA,PRICE_CLOSE);
   hEmaS3= iMA(_Symbol,g_tf3,Inp_EmaSlow,0,MODE_EMA,PRICE_CLOSE);
   
   if(hATR==INVALID_HANDLE||hADX==INVALID_HANDLE||hRSI==INVALID_HANDLE||
      hMACD==INVALID_HANDLE||hEmaF2==INVALID_HANDLE||hEmaS2==INVALID_HANDLE||
      hEmaF3==INVALID_HANDLE||hEmaS3==INVALID_HANDLE) return(INIT_FAILED);
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   IndicatorRelease(hATR); IndicatorRelease(hADX); IndicatorRelease(hRSI); IndicatorRelease(hMACD);
   IndicatorRelease(hEmaF2); IndicatorRelease(hEmaS2); IndicatorRelease(hEmaF3); IndicatorRelease(hEmaS3);
}

bool CopySeries(int handle,int buf,int count,double &arr[])
{
   ArraySetAsSeries(arr,true);
   return(CopyBuffer(handle,buf,0,count,arr)==count);
}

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
   int warmup = g_lag + MathMax(g_zlema,MathMax(Inp_AtrPeriod,Inp_AdxPeriod)) + Inp_EmaSlow + 5;
   if(rates_total < warmup+2) return(0);
   if(BarsCalculated(hATR)<rates_total || BarsCalculated(hADX)<rates_total ||
      BarsCalculated(hRSI)<rates_total || BarsCalculated(hMACD)<rates_total)
      return(prev_calculated);
      
   ArraySetAsSeries(time,true); ArraySetAsSeries(open,true); ArraySetAsSeries(high,true);
   ArraySetAsSeries(low,true); ArraySetAsSeries(close,true);
   ArraySetAsSeries(BuyArrow,true); ArraySetAsSeries(SellArrow,true); ArraySetAsSeries(ForceBuf,true);
   ArraySetAsSeries(ZlemaBuf,true); ArraySetAsSeries(UpperBuf,true); ArraySetAsSeries(LowerBuf,true); ArraySetAsSeries(DirBuf,true);
   
   int toCopy = (prev_calculated==0) ? rates_total : (rates_total-prev_calculated+2);
   toCopy = (int)MathMin(toCopy,rates_total);
   double atr[],adx[],dip[],dim[],rsi[],macdM[],macdS[];
   if(!CopySeries(hATR,0,toCopy,atr)) return(prev_calculated);
   if(!CopySeries(hADX,0,toCopy,adx)) return(prev_calculated);
   if(!CopySeries(hADX,1,toCopy,dip)) return(prev_calculated);
   if(!CopySeries(hADX,2,toCopy,dim)) return(prev_calculated);
   if(!CopySeries(hRSI,0,toCopy,rsi)) return(prev_calculated);
   if(!CopySeries(hMACD,0,toCopy,macdM)) return(prev_calculated);
   if(!CopySeries(hMACD,1,toCopy,macdS)) return(prev_calculated);
   
   int limit;
   if(prev_calculated==0) limit = (int)MathMin(rates_total-warmup-1,Inp_MaxBars);
   else limit = rates_total-prev_calculated+1;
   limit = (int)MathMin(limit,toCopy-1);
   if(limit<0) limit=0;
   
   double k = 2.0/(g_zlema+1.0);
   double wsum = Inp_WZlema+Inp_WSt+Inp_WRsi+Inp_WMacd+2.0*Inp_WMtf;
   if(wsum<=0) wsum=1.0;
   
   for(int i=limit;i>=0;i--)
   {
      bool seed = (prev_calculated==0 && i==limit) || (ZlemaBuf[i+1]==EMPTY_VALUE) || (ZlemaBuf[i+1]==0.0 && DirBuf[i+1]==0.0);
      double zin = close[i] + (close[i]-close[i+g_lag]);
      if(seed) ZlemaBuf[i]=close[i];
      else ZlemaBuf[i]=ZlemaBuf[i+1]+k*(zin-ZlemaBuf[i+1]);
      double zdir = seed ? 0.0 : (ZlemaBuf[i]>ZlemaBuf[i+1] ? 1.0 : (ZlemaBuf[i]<ZlemaBuf[i+1] ? -1.0 : 0.0));
      
      double hl2 = (high[i]+low[i])/2.0;
      double up = hl2 + g_stMult*atr[i];
      double dn = hl2 - g_stMult*atr[i];
      if(seed)
      {
         UpperBuf[i]=up; LowerBuf[i]=dn; DirBuf[i]=1.0;
      }
      else
      {
         UpperBuf[i]=(up<UpperBuf[i+1] || close[i+1]>UpperBuf[i+1]) ? up : UpperBuf[i+1];
         LowerBuf[i]=(dn>LowerBuf[i+1] || close[i+1]<LowerBuf[i+1]) ? dn : LowerBuf[i+1];
         double dir = DirBuf[i+1];
         if(close[i]>UpperBuf[i+1]) dir=1.0;
         else if(close[i]<LowerBuf[i+1]) dir=-1.0;
         DirBuf[i]=dir;
      }
      double stdir = DirBuf[i];
      
      double rsiDir = (rsi[i]>52.0) ? 1.0 : (rsi[i]<48.0 ? -1.0 : 0.0);
      double macdDir = (macdM[i]>macdS[i]) ? 1.0 : (macdM[i]<macdS[i] ? -1.0 : 0.0);
      double mtf2 = HTFDir(time[i],g_tf2,hEmaF2,hEmaS2);
      double mtf3 = HTFDir(time[i],g_tf3,hEmaF3,hEmaS3);
      
      double s = Inp_WZlema*zdir + Inp_WSt*stdir + Inp_WRsi*rsiDir + Inp_WMacd*macdDir + Inp_WMtf*mtf2 + Inp_WMtf*mtf3;
      double norm = s/wsum;
      double force = MathMin(100.0,MathAbs(norm)*100.0);
      bool trending = (adx[i]>=Inp_AdxTrend);
      double effThr = trending ? g_thr : (g_thr+Inp_RangePenalty);
      
      int sig=0;
      if(MathAbs(norm)>=effThr) sig = (norm>0) ? 1 : -1;
      
      ForceBuf[i] = force;
      
      // Placement des flèches
      if(sig==1)
         BuyArrow[i] = low[i] - 10*_Point;
      else
         BuyArrow[i] = EMPTY_VALUE;
      
      if(sig==-1)
         SellArrow[i] = high[i] + 10*_Point;
      else
         SellArrow[i] = EMPTY_VALUE;
   }
   return(rates_total);
}
//+------------------------------------------------------------------+