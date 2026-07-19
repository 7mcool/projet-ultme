//+------------------------------------------------------------------+
//|                                            AlphaGo_Gainz.mq5      |
//|  Simple, façon GainzAlgo. AUCUN autre indicateur a l'interieur :  |
//|  juste la lecture des bougies (price action).                     |
//|                                                                   |
//|  BUY  = bougie haussiere FORTE qui casse le plus haut precedent.  |
//|  SELL = bougie baissiere FORTE qui casse le plus bas precedent.   |
//|  "Forte" = corps plus gros que la moyenne recente (anti-bruit).   |
//|  Non-repaint : calcule sur bougie cloturee.                       |
//|                                                                   |
//|  Buffer EA : 2 = Signal (1=BUY, -1=SELL, 0=rien)                  |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 4
#property indicator_plots   2
#property indicator_label1  "BUY"
#property indicator_type1   DRAW_ARROW
#property indicator_color1  clrForestGreen
#property indicator_width1  3
#property indicator_label2  "SELL"
#property indicator_type2   DRAW_ARROW
#property indicator_color2  clrRed
#property indicator_width2  3

input group "--- Detection ---"
input int    InpLookback   = 14;    // sur combien de bougies on mesure le corps "moyen"
input double InpBodyMult    = 0.8;   // corps mini vs moyenne (monte=moins de signaux, baisse=plus)
input bool   InpRequireBreak= true;  // exiger la cassure du plus haut/bas precedent
input bool   InpAlternate   = true;  // ne pas repeter 2 BUY (ou 2 SELL) d'affilee

input group "--- Affichage ---"
input double InpArrowGap    = 0.6;   // ecart fleche <-> bougie (baisse pour coller)
input bool   InpShowText    = true;  // afficher "BUY"/"SELL"
input int    InpFontSize     = 10;
input int    InpVisibleBars = 800;
input color  InpBuyColor    = clrForestGreen;
input color  InpSellColor   = clrRed;

double BuyBuf[],SellBuf[],SigBuf[],LastBuf[];
string PREFIX="AGgz_";
datetime g_lastBar=0;

int OnInit()
{
   SetIndexBuffer(0,BuyBuf ,INDICATOR_DATA);
   SetIndexBuffer(1,SellBuf,INDICATOR_DATA);
   SetIndexBuffer(2,SigBuf ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(3,LastBuf,INDICATOR_CALCULATIONS);
   PlotIndexSetDouble(0,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   PlotIndexSetDouble(1,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   PlotIndexSetInteger(0,PLOT_ARROW,233);   // fleche haut
   PlotIndexSetInteger(1,PLOT_ARROW,234);   // fleche bas
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_Gainz");
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason){ DeletePrefix(); }

int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
{
   if(rates_total<InpLookback+3) return(0);
   ArraySetAsSeries(time,true);ArraySetAsSeries(open,true);ArraySetAsSeries(high,true);ArraySetAsSeries(low,true);ArraySetAsSeries(close,true);
   ArraySetAsSeries(BuyBuf,true);ArraySetAsSeries(SellBuf,true);ArraySetAsSeries(SigBuf,true);ArraySetAsSeries(LastBuf,true);

   int limit;
   if(prev_calculated==0) limit=rates_total-InpLookback-2; else limit=rates_total-prev_calculated+1;
   if(limit>rates_total-InpLookback-2) limit=rates_total-InpLookback-2;
   if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      BuyBuf[i]=EMPTY_VALUE; SellBuf[i]=EMPTY_VALUE; SigBuf[i]=0.0;
      bool seed=(prev_calculated==0 && i==limit);
      double prevLast=seed?0.0:LastBuf[i+1];

      // corps moyen recent (les InpLookback bougies precedentes)
      double sum=0; for(int j=1;j<=InpLookback;j++) sum+=MathAbs(close[i+j]-open[i+j]);
      double avgBody=sum/InpLookback; if(avgBody<=0) avgBody=(high[i]-low[i]);

      double body=close[i]-open[i];
      bool bull=(body>0  && body>=InpBodyMult*avgBody && (!InpRequireBreak || close[i]>high[i+1]));
      bool bear=(body<0  && -body>=InpBodyMult*avgBody && (!InpRequireBreak || close[i]<low[i+1]));

      double sig=0;
      if(bull && (!InpAlternate || prevLast!=1.0))  sig=1;
      else if(bear && (!InpAlternate || prevLast!=-1.0)) sig=-1;

      SigBuf[i]=sig;
      LastBuf[i]=(sig!=0.0?sig:prevLast);

      double gap=InpArrowGap*avgBody;
      if(sig==1)  BuyBuf[i] =low[i]-gap;
      if(sig==-1) SellBuf[i]=high[i]+gap;
   }

   if(InpShowText && (time[0]!=g_lastBar || prev_calculated==0))
   { g_lastBar=time[0]; RedrawText(rates_total,time,high,low,open,close); }
   return(rates_total);
}

void DeletePrefix(){ for(int i=ObjectsTotal(0,-1,-1)-1;i>=0;i--){ string n=ObjectName(0,i,-1,-1); if(StringFind(n,PREFIX)==0) ObjectDelete(0,n);} }
void MkText(string nm,datetime t,double p,string txt,color c,ENUM_ANCHOR_POINT a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_TEXT,0,t,p); ObjectSetString(0,nm,OBJPROP_TEXT,txt); ObjectSetString(0,nm,OBJPROP_FONT,"Arial Black"); ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,InpFontSize); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }

void RedrawText(int rt,const datetime &time[],const double &high[],const double &low[],const double &open[],const double &close[])
{
   DeletePrefix();
   int W=(int)MathMin(InpVisibleBars,rt-2);
   for(int k=W;k>=1;k--)
   {
      double r=high[k]-low[k]; if(r<=0) r=_Point*10;
      if(SigBuf[k]==1.0 && BuyBuf[k]!=EMPTY_VALUE)
         MkText(PREFIX+"B"+(string)(long)time[k],time[k],BuyBuf[k]-0.3*r,"BUY",InpBuyColor,ANCHOR_UPPER);
      else if(SigBuf[k]==-1.0 && SellBuf[k]!=EMPTY_VALUE)
         MkText(PREFIX+"S"+(string)(long)time[k],time[k],SellBuf[k]+0.3*r,"SELL",InpSellColor,ANCHOR_LOWER);
   }
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
