//+------------------------------------------------------------------+
//|                                              AlphaGo_DTP.mq5      |
//|  Respecte la methode DAYTRADER PRO (Ichimoku multi-UT).           |
//|                                                                   |
//|  ENTREE (les 4 conditions du livre) :                             |
//|   1) sens de la tendance de fond (UT longue : prix vs nuage)      |
//|   2) nuage Kumo de l'UT principale dans le meme sens              |
//|   3) le prix casse FRANCHEMENT la Kijun a la cloture              |
//|   4) la cloture se fait HORS du nuage                             |
//|   + Piege n1 : la Tenkan doit etre DEJA cassee et sa pente OK     |
//|                                                                   |
//|  SORTIE = cassure INVERSE de la Kijun -> automatique, aucun "R"   |
//|  a fixer. La Kijun (ligne bleue) gere la sortie toute seule.      |
//|  (Stop sous la Kijun + breakeven : cote EA.)                      |
//|                                                                   |
//|  Buffers EA : 1=Signal 2=Dir 3=Exit   (0=Kijun = ligne de sortie) |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 4
#property indicator_plots   1
#property indicator_label1  "Kijun (ligne de sortie)"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_width1  2
#property indicator_style1  STYLE_SOLID

input group "--- Ichimoku (standard 9-26-52) ---"
input int    InpTenkan = 9;
input int    InpKijun  = 26;
input int    InpSenkou = 52;

input group "--- Multi-unite de temps ---"
input ENUM_TIMEFRAMES InpTrendTF = PERIOD_H4;  // UT longue = tendance de fond
// (chart = UT principale ou tu entres ; ex. principale M15 -> tendance H4)

input group "--- Qualite de la cassure ---"
input int    InpAtrPeriod  = 14;
input double InpFrancheAtr  = 0.05;  // cassure "franche" mini (x ATR) - anti faux signal

input group "--- Affichage ---"
input bool   InpShowCloud   = true;  // ombrer le nuage Kumo (leger)
input int    InpVisibleBars = 500;
input int    InpFontSize     = 10;
input double InpSigOffsetAtr  = 0.25;
input color  InpBuyColor    = clrForestGreen;
input color  InpSellColor   = clrRed;
input color  InpCloseColor  = clrDarkOrange;
input color  InpCloudUpColor= clrMediumSeaGreen;
input color  InpCloudDnColor= clrIndianRed;

double KijunLine[],SigBuf[],DirBuf[],ExitBuf[];
int hIchi=INVALID_HANDLE,hIchiTF=INVALID_HANDLE,hATR=INVALID_HANDLE;
string PREFIX="AGdtp_";
datetime g_lastBar=0;

int OnInit()
{
   SetIndexBuffer(0,KijunLine,INDICATOR_DATA);
   SetIndexBuffer(1,SigBuf   ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(2,DirBuf   ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(3,ExitBuf  ,INDICATOR_CALCULATIONS);
   PlotIndexSetDouble(0,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_DTP");

   hIchi  =iIchimoku(_Symbol,_Period ,InpTenkan,InpKijun,InpSenkou);
   hIchiTF=iIchimoku(_Symbol,InpTrendTF,InpTenkan,InpKijun,InpSenkou);
   hATR   =iATR(_Symbol,_Period,InpAtrPeriod);
   if(hIchi==INVALID_HANDLE||hIchiTF==INVALID_HANDLE||hATR==INVALID_HANDLE){ Print("DTP: echec handle"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason)
{
   DeletePrefix();
   if(hIchi!=INVALID_HANDLE)IndicatorRelease(hIchi);
   if(hIchiTF!=INVALID_HANDLE)IndicatorRelease(hIchiTF);
   if(hATR!=INVALID_HANDLE)IndicatorRelease(hATR);
}

bool CopySer(int h,int b,int n,double &a[]){ if(h==INVALID_HANDLE) return false; ArraySetAsSeries(a,true); return(CopyBuffer(h,b,0,n,a)==n); }

// tendance de fond sur l'UT longue : prix au-dessus/au-dessous du nuage
int HTFTrend(datetime t)
{
   int sh=iBarShift(_Symbol,InpTrendTF,t,false); if(sh<0) return 0;
   double ssa[1],ssb[1],c[1]; ArraySetAsSeries(ssa,true);ArraySetAsSeries(ssb,true);ArraySetAsSeries(c,true);
   if(CopyBuffer(hIchiTF,2,sh,1,ssa)!=1) return 0;
   if(CopyBuffer(hIchiTF,3,sh,1,ssb)!=1) return 0;
   if(CopyClose(_Symbol,InpTrendTF,sh,1,c)!=1) return 0;
   double top=MathMax(ssa[0],ssb[0]), bot=MathMin(ssa[0],ssb[0]);
   if(c[0]>top) return 1; if(c[0]<bot) return -1; return 0;
}

int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
{
   int warmup=InpSenkou+InpKijun+5;
   if(rates_total<warmup+2) return(0);
   if(BarsCalculated(hIchi)<rates_total||BarsCalculated(hATR)<rates_total) return(prev_calculated);

   ArraySetAsSeries(time,true);ArraySetAsSeries(high,true);ArraySetAsSeries(low,true);ArraySetAsSeries(close,true);ArraySetAsSeries(open,true);
   ArraySetAsSeries(KijunLine,true);ArraySetAsSeries(SigBuf,true);ArraySetAsSeries(DirBuf,true);ArraySetAsSeries(ExitBuf,true);

   int toCopy=(prev_calculated==0)?rates_total:(rates_total-prev_calculated+3);
   toCopy=(int)MathMin(toCopy,rates_total);
   double tk[],kj[],ssa[],ssb[],atr[];
   if(!CopySer(hIchi,0,toCopy,tk )) return(prev_calculated);
   if(!CopySer(hIchi,1,toCopy,kj )) return(prev_calculated);
   if(!CopySer(hIchi,2,toCopy,ssa)) return(prev_calculated);
   if(!CopySer(hIchi,3,toCopy,ssb)) return(prev_calculated);
   if(!CopySer(hATR ,0,toCopy,atr)) return(prev_calculated);

   int limit;
   if(prev_calculated==0) limit=rates_total-warmup-1; else limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2); if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      KijunLine[i]=kj[i]; SigBuf[i]=0.0; ExitBuf[i]=0.0;
      bool seed=(prev_calculated==0 && i==limit);
      double prevDir=seed?0.0:DirBuf[i+1];
      double a=atr[i]; if(a<=0) a=high[i]-low[i];
      double top=MathMax(ssa[i],ssb[i]), bot=MathMin(ssa[i],ssb[i]);

      // les 4 conditions + piege Tenkan, sur bougie cloturee
      bool crossUp = close[i]>kj[i] && close[i+1]<=kj[i+1];
      bool crossDn = close[i]<kj[i] && close[i+1]>=kj[i+1];
      bool franche = MathAbs(close[i]-kj[i])>=InpFrancheAtr*a;     // cassure nette
      bool cloudUp = ssa[i]>ssb[i] && close[i]>top;                // Kumo haussier + hors nuage
      bool cloudDn = ssa[i]<ssb[i] && close[i]<bot;                // Kumo baissier + hors nuage
      bool tenkUp  = close[i]>tk[i] && tk[i]>=tk[i+1];             // Tenkan deja cassee, pente OK
      bool tenkDn  = close[i]<tk[i] && tk[i]<=tk[i+1];

      double dir=prevDir; int sig=0, ex=0;
      if(prevDir==0)
      {
         if(crossUp&&franche&&cloudUp&&tenkUp&&HTFTrend(time[i])>0){ dir=1;  sig=1;  }
         else if(crossDn&&franche&&cloudDn&&tenkDn&&HTFTrend(time[i])<0){ dir=-1; sig=-1; }
      }
      else if(prevDir==1){ if(close[i]<kj[i]){ dir=0; ex=1; } }      // cassure inverse Kijun
      else if(prevDir==-1){ if(close[i]>kj[i]){ dir=0; ex=1; } }

      DirBuf[i]=dir; SigBuf[i]=sig; ExitBuf[i]=ex;
   }

   if(time[0]!=g_lastBar || prev_calculated==0)
   { g_lastBar=time[0]; Redraw(rates_total,time,high,low,close,atr,ssa,ssb); }
   return(rates_total);
}

//============================ AFFICHAGE ===========================//
void DeletePrefix(){ for(int i=ObjectsTotal(0,-1,-1)-1;i>=0;i--){ string n=ObjectName(0,i,-1,-1); if(StringFind(n,PREFIX)==0) ObjectDelete(0,n);} }
void MkText(string nm,datetime t,double p,string txt,color c,int sz,ENUM_ANCHOR_POINT a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_TEXT,0,t,p); ObjectSetString(0,nm,OBJPROP_TEXT,txt); ObjectSetString(0,nm,OBJPROP_FONT,"Arial Black"); ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,sz); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }
void MkArrow(string nm,datetime t,double p,int code,color c,int w,ENUM_ARROW_ANCHOR a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_ARROW,0,t,p); ObjectSetInteger(0,nm,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_WIDTH,w); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }

void Redraw(int rt,const datetime &time[],const double &high[],const double &low[],const double &close[],const double &atr[],const double &ssa[],const double &ssb[])
{
   DeletePrefix();
   int W=(int)MathMin(InpVisibleBars,rt-2);
   int aN=ArraySize(atr);
   double off=InpSigOffsetAtr;
   for(int k=W;k>=1;k--)
   {
      double a=(k<aN?atr[k]:(high[k]-low[k])); string id=(string)(long)time[k];
      if(SigBuf[k]==1.0){ MkArrow(PREFIX+"A"+id,time[k],low[k]-off*a,233,InpBuyColor,4,ANCHOR_TOP); MkText(PREFIX+"L"+id,time[k],low[k]-(off+0.35)*a,"BUY",InpBuyColor,InpFontSize,ANCHOR_UPPER); }
      else if(SigBuf[k]==-1.0){ MkArrow(PREFIX+"A"+id,time[k],high[k]+off*a,234,InpSellColor,4,ANCHOR_BOTTOM); MkText(PREFIX+"L"+id,time[k],high[k]+(off+0.35)*a,"SELL",InpSellColor,InpFontSize,ANCHOR_LOWER); }
      if(ExitBuf[k]==1.0) MkText(PREFIX+"X"+id,time[k],high[k]+(off+0.2)*a,"CLOSE",InpCloseColor,InpFontSize,ANCHOR_LOWER);
   }
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
