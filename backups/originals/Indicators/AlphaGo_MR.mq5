//+------------------------------------------------------------------+
//|                                              AlphaGo_MR.mq5        |
//|  MEAN-REVERSION : RSI-2 de Larry Connors (outil eprouve).         |
//|  Profil "beaucoup de petits gagnants" : on achete la survente     |
//|  dans une tendance de fond haussiere, on revend le retour a la    |
//|  moyenne. Inverse pour la vente.                                  |
//|                                                                   |
//|  Regles (Connors) :                                               |
//|   - Tendance de fond : SMA 200. Achats au-dessus, ventes en dessous|
//|   - Entree ACHAT  : RSI(2) < 10  et close > SMA200                 |
//|   - Entree VENTE  : RSI(2) > 90  et close < SMA200                 |
//|   - Sortie (TP)   : retour a la moyenne (close repasse la SMA 5)   |
//|   - Stop optionnel large (ATR) pour limiter la rare grosse perte   |
//|                                                                   |
//|  Buffers EA : 2=Signal(1/-1) 3=Dir 4=Exit(1=TP) 5=Stop            |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.0"
#property indicator_chart_window
#property indicator_buffers 6
#property indicator_plots   2
#property indicator_label1  "Tendance (SMA 200)"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrGoldenrod
#property indicator_width1  1
#property indicator_label2  "Moyenne / cible (SMA 5)"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrDodgerBlue
#property indicator_width2  1

input group "--- Mean-reversion (Connors RSI-2) ---"
input int    InpRsiPeriod  = 2;     // RSI tres court
input double InpRsiBuy      = 10.0;  // achat si RSI sous ce niveau (5 = plus strict, plus gagnant)
input double InpRsiSell     = 90.0;  // vente si RSI au-dessus (95 = plus strict)
input int    InpTrendSma    = 200;   // moyenne de tendance de fond
input int    InpMeanSma     = 5;     // moyenne de retour = la cible de sortie

input group "--- Stop optionnel (limiter la rare grosse perte) ---"
input bool   InpUseStop    = true;
input int    InpAtrPeriod  = 14;
input double InpStopAtrMult  = 3.0;  // large : Connors dit que les stops serres sautent au pire moment

input group "--- Affichage ---"
input bool   InpShowTrendLine = true;  // afficher la SMA 200
input double InpSigOffsetAtr   = 0.25;
input int    InpFontSize       = 10;
input int    InpVisibleBars   = 600;
input color  InpBuyColor      = clrForestGreen;
input color  InpSellColor     = clrRed;
input color  InpCloseColor    = clrDarkOrange;

double TrendBuf[],MeanBuf[],SigBuf[],DirBuf[],ExitBuf[],StopBuf[];
int hRSI=INVALID_HANDLE,hSma200=INVALID_HANDLE,hSma5=INVALID_HANDLE,hATR=INVALID_HANDLE;
string PREFIX="AGMR_";
datetime g_lastBar=0;

int OnInit()
{
   SetIndexBuffer(0,TrendBuf,INDICATOR_DATA);
   SetIndexBuffer(1,MeanBuf ,INDICATOR_DATA);
   SetIndexBuffer(2,SigBuf  ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(3,DirBuf  ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(4,ExitBuf ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(5,StopBuf ,INDICATOR_CALCULATIONS);
   PlotIndexSetDouble(0,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   PlotIndexSetDouble(1,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   if(!InpShowTrendLine) PlotIndexSetInteger(0,PLOT_DRAW_TYPE,DRAW_NONE);
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_MR");

   hRSI   =iRSI(_Symbol,_Period,InpRsiPeriod,PRICE_CLOSE);
   hSma200=iMA(_Symbol,_Period,InpTrendSma,0,MODE_SMA,PRICE_CLOSE);
   hSma5  =iMA(_Symbol,_Period,InpMeanSma,0,MODE_SMA,PRICE_CLOSE);
   hATR   =iATR(_Symbol,_Period,InpAtrPeriod);
   if(hRSI==INVALID_HANDLE||hSma200==INVALID_HANDLE||hSma5==INVALID_HANDLE||hATR==INVALID_HANDLE){ Print("MR: echec handle"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason){ DeletePrefix(); IndicatorRelease(hRSI);IndicatorRelease(hSma200);IndicatorRelease(hSma5);IndicatorRelease(hATR); }

bool CopySer(int h,int b,int n,double &a[]){ if(h==INVALID_HANDLE) return false; ArraySetAsSeries(a,true); return(CopyBuffer(h,b,0,n,a)==n); }

int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
{
   int warmup=InpTrendSma+5;
   if(rates_total<warmup+2) return(0);
   if(BarsCalculated(hRSI)<rates_total||BarsCalculated(hSma200)<rates_total||BarsCalculated(hSma5)<rates_total) return(prev_calculated);

   ArraySetAsSeries(time,true);ArraySetAsSeries(high,true);ArraySetAsSeries(low,true);ArraySetAsSeries(close,true);
   ArraySetAsSeries(TrendBuf,true);ArraySetAsSeries(MeanBuf,true);ArraySetAsSeries(SigBuf,true);ArraySetAsSeries(DirBuf,true);ArraySetAsSeries(ExitBuf,true);ArraySetAsSeries(StopBuf,true);

   int toCopy=(prev_calculated==0)?rates_total:(rates_total-prev_calculated+3);
   toCopy=(int)MathMin(toCopy,rates_total);
   double rsi[],s200[],s5[],atr[];
   if(!CopySer(hRSI,0,toCopy,rsi)||!CopySer(hSma200,0,toCopy,s200)||!CopySer(hSma5,0,toCopy,s5)||!CopySer(hATR,0,toCopy,atr)) return(prev_calculated);

   int limit;
   if(prev_calculated==0) limit=rates_total-warmup-1; else limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2); if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      TrendBuf[i]=s200[i]; MeanBuf[i]=s5[i]; SigBuf[i]=0.0; ExitBuf[i]=0.0;
      bool seed=(prev_calculated==0 && i==limit);
      double prevDir=seed?0.0:DirBuf[i+1];
      double stop  =seed?0.0:StopBuf[i+1];
      double a=atr[i]; if(a<=0) a=high[i]-low[i];
      double dir=prevDir; int sig=0, ex=0;

      if(prevDir==0)
      {
         if(close[i]>s200[i] && rsi[i]<InpRsiBuy){ dir=1; sig=1; stop=close[i]-InpStopAtrMult*a; }
         else if(close[i]<s200[i] && rsi[i]>InpRsiSell){ dir=-1; sig=-1; stop=close[i]+InpStopAtrMult*a; }
      }
      else if(prevDir==1)
      {
         bool tp=(close[i]>s5[i]);
         bool st=(InpUseStop && low[i]<stop);
         if(tp||st){ dir=0; ex=1; }
      }
      else if(prevDir==-1)
      {
         bool tp=(close[i]<s5[i]);
         bool st=(InpUseStop && high[i]>stop);
         if(tp||st){ dir=0; ex=1; }
      }

      DirBuf[i]=dir; StopBuf[i]=stop; SigBuf[i]=sig; ExitBuf[i]=ex;
   }

   if(time[0]!=g_lastBar || prev_calculated==0)
   { g_lastBar=time[0]; Redraw(rates_total,time,high,low,atr); }
   return(rates_total);
}

//============================ AFFICHAGE ===========================//
void DeletePrefix(){ for(int i=ObjectsTotal(0,-1,-1)-1;i>=0;i--){ string n=ObjectName(0,i,-1,-1); if(StringFind(n,PREFIX)==0) ObjectDelete(0,n);} }
void MkText(string nm,datetime t,double p,string txt,color c,ENUM_ANCHOR_POINT a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_TEXT,0,t,p); ObjectSetString(0,nm,OBJPROP_TEXT,txt); ObjectSetString(0,nm,OBJPROP_FONT,"Arial Black"); ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,InpFontSize); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }
void MkArrow(string nm,datetime t,double p,int code,color c,ENUM_ARROW_ANCHOR a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_ARROW,0,t,p); ObjectSetInteger(0,nm,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_WIDTH,3); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }

void Redraw(int rt,const datetime &time[],const double &high[],const double &low[],const double &atr[])
{
   DeletePrefix();
   int W=(int)MathMin(InpVisibleBars,rt-2);
   int aN=ArraySize(atr); double off=InpSigOffsetAtr;
   for(int k=W;k>=1;k--)
   {
      double a=(k<aN?atr[k]:(high[k]-low[k])); string id=(string)(long)time[k];
      if(SigBuf[k]==1.0){ MkArrow(PREFIX+"A"+id,time[k],low[k]-off*a,233,InpBuyColor,ANCHOR_TOP); MkText(PREFIX+"L"+id,time[k],low[k]-(off+0.35)*a,"BUY",InpBuyColor,ANCHOR_UPPER); }
      else if(SigBuf[k]==-1.0){ MkArrow(PREFIX+"A"+id,time[k],high[k]+off*a,234,InpSellColor,ANCHOR_BOTTOM); MkText(PREFIX+"L"+id,time[k],high[k]+(off+0.35)*a,"SELL",InpSellColor,ANCHOR_LOWER); }
      if(ExitBuf[k]==1.0) MkText(PREFIX+"X"+id,time[k],high[k]+(off+0.2)*a,"TP",InpCloseColor,ANCHOR_LOWER);
   }
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
