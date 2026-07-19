//+------------------------------------------------------------------+
//|                                        AlphaGo_v11.mq5            |
//|  Base v9 (qui marchait) : tendance EMA + filtre regime + entree   |
//|  (cassure / pullback / compression) + ligne suiveuse ATR qui      |
//|  EPOUSE la tendance. On entre, on ride, CLOSE quand la ligne casse|
//|  -> UN seul CLOSE par trade (fini les "close partout").           |
//|                                                                   |
//|  + Cercles R (1R,2R,3R... auto, sans limite, stables) pour        |
//|    cloture partielle / consolidation.                            |
//|  + Compression : nombre de points = puissance du mouvement.       |
//|  PAS de zones grises, pas d'Ichimoku, pas de Parabolic SAR.       |
//|                                                                   |
//|  Buffers EA : 2=Signal 3=Dir 4=Trail 5=Exit                       |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "11.2"
#property indicator_chart_window
#property indicator_buffers 7
#property indicator_plots   2
#property indicator_label1  "Tendance Haut"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrForestGreen
#property indicator_width1  2
#property indicator_label2  "Tendance Bas"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrCrimson
#property indicator_width2  2

input group "--- Tendance ---"
input int    InpEmaFast   = 21;
input int    InpEmaSlow   = 50;

input group "--- LA CLE : filtre unite de temps superieure ---"
input bool             InpUseHTF  = false;          // n'acheter que si le H4 monte / vendre que s'il baisse
input ENUM_TIMEFRAMES  InpTrendTF = PERIOD_H4;     // unite de temps de tendance de fond
input int              InpHtfEma  = 50;            // EMA de tendance sur cette unite

input group "--- Filtre de regime (eviter le plat) ---"
input bool   InpUseAdx    = true;
input int    InpAdxPeriod = 14;
input double InpAdxMin     = 20.0;   // monte=plus strict, baisse=plus de trades
input bool   InpUseChop   = true;
input int    InpChopPeriod= 14;
input double InpChopMax     = 61.8;

input group "--- Declencheurs d'entree ---"
input bool   InpUsePullback = true;
input bool   InpUseRsiDip   = true;    // n'acheter le repli QUE si vrai creux (RSI court survendu) -> meilleures entrees
input int    InpRsiDipPeriod = 3;
input double InpRsiDipLevel  = 30.0;   // creux si RSI sous ce niveau (achat) / au-dessus de 100-niveau (vente)
input int    InpRsiDipLookback = 3;    // fenetre pour repérer le creux
input bool   InpUseBreakout = true;
input int    InpBreakoutLookback = 20;
input double InpBreakoutBufAtr = 0.10; // filtre de bruit : casser d'au moins ce x ATR
input double InpMaxStretchAtr  = 99.0; // anti-epuisement OFF par defaut (baisse a 3-4 pour activer)
input bool   InpUseSqueeze    = true;  // entrer aussi sur relachement de compression
input int    InpMinSqueezeDots = 3;    // patience compression (plus bas = plus reactif)
input bool   InpHoldThroughSqueeze = true; // tenir pendant les consolidations sans cloturer
input int    InpReentryCooldown  = 3;  // bougies d'attente apres un CLOSE

input group "--- Ligne suiveuse (sortie) ---"
input int    InpAtrPeriod    = 14;
input double InpTrailAtrMult  = 3.0;   // baisse=CLOSE plus tot, monte=laisse courir

input group "--- Compression = puissance (nombre de points) ---"
input bool   InpShowPower    = true;
input int    InpBbPeriod     = 20;
input double InpBbDev         = 2.0;
input int    InpKcPeriod     = 20;
input double InpKcMult        = 1.5;
input int    InpBarsPerDot   = 3;
input int    InpMaxDots      = 6;
input color  InpPowerColor   = clrDodgerBlue;

input group "--- Cercles R (auto, sans limite) ---"
input bool   InpShowProfit   = true;
input int    InpMaxRcap      = 60;
input double InpRStepAtr     = 0.75; // un cercle a chaque nouvel extreme gagnant espace d'au moins ce x ATR (baisse=plus de cercles)
input color  InpProfitColor  = clrDeepSkyBlue;

input group "--- Affichage ---"
input int    InpVisibleBars = 600;
input int    InpFontSize     = 10;
input double InpSigOffsetAtr  = 0.25;
input color  InpBuyColor    = clrForestGreen;
input color  InpSellColor   = clrRed;
input color  InpCloseColor  = clrDarkOrange;

double TrailLong[],TrailShort[],SigBuf[],DirBuf[],TrailBuf[],ExitBuf[],SqzBuf[];
int hEmaF=INVALID_HANDLE,hEmaS=INVALID_HANDLE,hATR=INVALID_HANDLE,hADX=INVALID_HANDLE;
int hBB=INVALID_HANDLE,hKcMid=INVALID_HANDLE,hKcAtr=INVALID_HANDLE,hHtf=INVALID_HANDLE,hRsiDip=INVALID_HANDLE;
string PREFIX="AGv11_";
datetime g_lastBar=0;

int OnInit()
{
   SetIndexBuffer(0,TrailLong ,INDICATOR_DATA);
   SetIndexBuffer(1,TrailShort,INDICATOR_DATA);
   SetIndexBuffer(2,SigBuf    ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(3,DirBuf    ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(4,TrailBuf  ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(5,ExitBuf   ,INDICATOR_CALCULATIONS);
   SetIndexBuffer(6,SqzBuf    ,INDICATOR_CALCULATIONS);
   PlotIndexSetDouble(0,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   PlotIndexSetDouble(1,PLOT_EMPTY_VALUE,EMPTY_VALUE);
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_v11T");

   hEmaF =iMA(_Symbol,_Period,InpEmaFast,0,MODE_EMA,PRICE_CLOSE);
   hEmaS =iMA(_Symbol,_Period,InpEmaSlow,0,MODE_EMA,PRICE_CLOSE);
   hATR  =iATR(_Symbol,_Period,InpAtrPeriod);
   hADX  =iADX(_Symbol,_Period,InpAdxPeriod);
   hBB   =iBands(_Symbol,_Period,InpBbPeriod,0,InpBbDev,PRICE_CLOSE);
   hKcMid=iMA(_Symbol,_Period,InpKcPeriod,0,MODE_SMA,PRICE_CLOSE);
   hKcAtr=iATR(_Symbol,_Period,InpKcPeriod);
   if(InpUseHTF) hHtf=iMA(_Symbol,InpTrendTF,InpHtfEma,0,MODE_EMA,PRICE_CLOSE);
   if(InpUseRsiDip) hRsiDip=iRSI(_Symbol,_Period,InpRsiDipPeriod,PRICE_CLOSE);
   if(hEmaF==INVALID_HANDLE||hEmaS==INVALID_HANDLE||hATR==INVALID_HANDLE||hADX==INVALID_HANDLE){ Print("v10: echec handle"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason)
{
   DeletePrefix();
   IndicatorRelease(hEmaF);IndicatorRelease(hEmaS);IndicatorRelease(hATR);IndicatorRelease(hADX);
   if(hBB!=INVALID_HANDLE)IndicatorRelease(hBB); if(hKcMid!=INVALID_HANDLE)IndicatorRelease(hKcMid); if(hKcAtr!=INVALID_HANDLE)IndicatorRelease(hKcAtr);
   if(hHtf!=INVALID_HANDLE)IndicatorRelease(hHtf);
   if(hRsiDip!=INVALID_HANDLE)IndicatorRelease(hRsiDip);
}

// tendance de l'unite superieure a l'instant t : +1 monte, -1 baisse, 0 indecis
int HtfTrend(datetime t)
{
   if(!InpUseHTF||hHtf==INVALID_HANDLE) return 0;
   int sh=iBarShift(_Symbol,InpTrendTF,t,false); if(sh<1) sh=1;
   double e[]; ArraySetAsSeries(e,true);
   if(CopyBuffer(hHtf,0,sh,2,e)!=2) return 0;
   double c=iClose(_Symbol,InpTrendTF,sh);
   if(c>e[0] && e[0]>e[1]) return 1;
   if(c<e[0] && e[0]<e[1]) return -1;
   return 0;
}

bool CopySer(int h,int b,int n,double &a[]){ if(h==INVALID_HANDLE) return false; ArraySetAsSeries(a,true); return(CopyBuffer(h,b,0,n,a)==n); }
double Chop(const double &high[],const double &low[],const double &close[],int i,int n,int rt)
{
   if(i+n>=rt) return 50.0; double s=0,hh=high[i],ll=low[i];
   for(int j=i;j<i+n;j++){ double tr=MathMax(high[j]-low[j],MathMax(MathAbs(high[j]-close[j+1]),MathAbs(low[j]-close[j+1]))); s+=tr; if(high[j]>hh)hh=high[j]; if(low[j]<ll)ll=low[j]; }
   double r=hh-ll; if(r<=0||s<=0) return 50.0; return 100.0*MathLog10(s/r)/MathLog10((double)n);
}

int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
{
   int warmup=MathMax(InpEmaSlow,MathMax(InpBbPeriod,MathMax(InpAtrPeriod,MathMax(InpAdxPeriod,MathMax(InpChopPeriod,InpBreakoutLookback)))))+5;
   if(rates_total<warmup+2) return(0);
   // (tester) garde BarsCalculated assouplie ci-dessous

   ArraySetAsSeries(time,true);ArraySetAsSeries(high,true);ArraySetAsSeries(low,true);ArraySetAsSeries(close,true);ArraySetAsSeries(open,true);
   ArraySetAsSeries(TrailLong,true);ArraySetAsSeries(TrailShort,true);ArraySetAsSeries(SigBuf,true);ArraySetAsSeries(DirBuf,true);
   ArraySetAsSeries(TrailBuf,true);ArraySetAsSeries(ExitBuf,true);ArraySetAsSeries(SqzBuf,true);

   int toCopy=(prev_calculated==0)?rates_total:(rates_total-prev_calculated+InpBreakoutLookback+3);
   toCopy=(int)MathMin(toCopy,rates_total);
   int bcMin=(int)MathMin(BarsCalculated(hEmaF),MathMin(BarsCalculated(hEmaS),MathMin(BarsCalculated(hATR),BarsCalculated(hADX)))); if(bcMin>0) toCopy=(int)MathMin(toCopy,bcMin); if(toCopy<2) return(prev_calculated);
   double ef[],es[],atr[],adx[],bbU[],bbL[],kcM[],kcA[],rsiD[];
   if(!CopySer(hEmaF,0,toCopy,ef)||!CopySer(hEmaS,0,toCopy,es)||!CopySer(hATR,0,toCopy,atr)||!CopySer(hADX,0,toCopy,adx)) return(prev_calculated);
   bool haveSqz=(CopySer(hBB,1,toCopy,bbU)&&CopySer(hBB,2,toCopy,bbL)&&CopySer(hKcMid,0,toCopy,kcM)&&CopySer(hKcAtr,0,toCopy,kcA));
   bool haveRsi=(InpUseRsiDip && CopySer(hRsiDip,0,toCopy,rsiD));

   int limit;
   if(prev_calculated==0) limit=rates_total-warmup-1; else limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2); if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      TrailLong[i]=EMPTY_VALUE; TrailShort[i]=EMPTY_VALUE; SigBuf[i]=0.0; ExitBuf[i]=0.0; SqzBuf[i]=0.0;
      bool seed=(prev_calculated==0 && i==limit);
      double prevDir=seed?0.0:DirBuf[i+1], prevTr=seed?0.0:TrailBuf[i+1];
      double a=atr[i]; if(a<=0) a=high[i]-low[i];

      bool slopeUp=es[i]>es[i+1], slopeDn=es[i]<es[i+1];
      bool adxOk=!InpUseAdx||(adx[i]>=InpAdxMin);
      bool chopOk=!InpUseChop||(Chop(high,low,close,i,InpChopPeriod,rates_total)<=InpChopMax);
      bool trendUp=close[i]>es[i]&&slopeUp&&adxOk&&chopOk;
      bool trendDn=close[i]<es[i]&&slopeDn&&adxOk&&chopOk;

      bool sqzNow=false, fired=false;
      if(haveSqz){ double u0=kcM[i]+InpKcMult*kcA[i],l0=kcM[i]-InpKcMult*kcA[i],u1=kcM[i+1]+InpKcMult*kcA[i+1],l1=kcM[i+1]-InpKcMult*kcA[i+1];
                   sqzNow=(bbU[i]<u0&&bbL[i]>l0); bool sp=(bbU[i+1]<u1&&bbL[i+1]>l1); fired=(sp&&!sqzNow); }
      SqzBuf[i]=sqzNow?1.0:0.0;

      int sqRun=0; if(haveSqz){ for(int j=i+1;j<rates_total && SqzBuf[j]==1.0 && sqRun<500;j++) sqRun++; }
      bool runOK=(sqRun>=InpMinSqueezeDots);
      double hhPrev=high[i+1],llPrev=low[i+1];
      for(int b=2;b<=InpBreakoutLookback;b++){ if(high[i+b]>hhPrev)hhPrev=high[i+b]; if(low[i+b]<llPrev)llPrev=low[i+b]; }
      double buf=InpBreakoutBufAtr*a;
      bool brkUp=InpUseBreakout&&close[i]>hhPrev+buf, brkDn=InpUseBreakout&&close[i]<llPrev-buf;
      bool dipUp=true,dipDn=true;
      if(haveRsi){ dipUp=false; dipDn=false; int rN=ArraySize(rsiD); for(int b=0;b<=InpRsiDipLookback;b++){ if(i+b>=rN)break; if(rsiD[i+b]<InpRsiDipLevel)dipUp=true; if(rsiD[i+b]>100.0-InpRsiDipLevel)dipDn=true; } }
      bool pbUp=InpUsePullback&&close[i]>ef[i]&&close[i+1]<=ef[i+1]&&dipUp;
      bool pbDn=InpUsePullback&&close[i]<ef[i]&&close[i+1]>=ef[i+1]&&dipDn;
      double kcMid=haveSqz?kcM[i]:es[i];
      bool sqUp=InpUseSqueeze&&fired&&runOK&&close[i]>kcMid, sqDn=InpUseSqueeze&&fired&&runOK&&close[i]<kcMid;
      int htf=InpUseHTF?HtfTrend(time[i]):0;
      bool htfUp=!InpUseHTF||htf>=0, htfDn=!InpUseHTF||htf<=0;
      bool notStretched=(MathAbs(close[i]-es[i])<=InpMaxStretchAtr*a);
      bool enterLong=trendUp&&htfUp&&notStretched&&(brkUp||pbUp||sqUp), enterShort=trendDn&&htfDn&&notStretched&&(brkDn||pbDn||sqDn);

      bool recentExit=false; for(int b=1;b<=InpReentryCooldown;b++) if(i+b<rates_total&&ExitBuf[i+b]==1.0){recentExit=true;break;}
      bool inSqz=(haveSqz&&sqzNow);  // consolidation en cours : on tient, on ne cloture pas (patience)

      double dir=prevDir, tr=prevTr; int sig=0, ex=0;
      if(prevDir==0&&enterLong&&!recentExit){ dir=1; tr=close[i]-InpTrailAtrMult*a; sig=1; }
      else if(prevDir==0&&enterShort&&!recentExit){ dir=-1; tr=close[i]+InpTrailAtrMult*a; sig=-1; }
      else if(prevDir==1){ double nt=close[i]-InpTrailAtrMult*a; if(nt>tr)tr=nt; if(close[i]<tr && !(InpHoldThroughSqueeze&&inSqz)){dir=0;ex=1;} }
      else if(prevDir==-1){ double nt=close[i]+InpTrailAtrMult*a; if(nt<tr)tr=nt; if(close[i]>tr && !(InpHoldThroughSqueeze&&inSqz)){dir=0;ex=1;} }

      DirBuf[i]=dir; TrailBuf[i]=tr; SigBuf[i]=sig; ExitBuf[i]=ex;
      if(dir==1)  TrailLong[i]=tr;
      if(dir==-1) TrailShort[i]=tr;
   }

   if(time[0]!=g_lastBar || prev_calculated==0)
   { g_lastBar=time[0]; Redraw(rates_total,time,high,low,close,atr); }
   return(rates_total);
}

//============================ AFFICHAGE ===========================//
void DeletePrefix(){ for(int i=ObjectsTotal(0,-1,-1)-1;i>=0;i--){ string n=ObjectName(0,i,-1,-1); if(StringFind(n,PREFIX)==0) ObjectDelete(0,n);} }
void MkText(string nm,datetime t,double p,string txt,color c,int sz,ENUM_ANCHOR_POINT a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_TEXT,0,t,p); ObjectSetString(0,nm,OBJPROP_TEXT,txt); ObjectSetString(0,nm,OBJPROP_FONT,"Arial Black"); ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,sz); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }
void MkArrow(string nm,datetime t,double p,int code,color c,int w,ENUM_ARROW_ANCHOR a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_ARROW,0,t,p); ObjectSetInteger(0,nm,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_WIDTH,w); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }

void Redraw(int rt,const datetime &time[],const double &high[],const double &low[],const double &close[],const double &atr[])
{
   DeletePrefix();
   int W=(int)MathMin(InpVisibleBars,rt-2);
   int start=(int)MathMin(rt-2,W+500);
   int aN=ArraySize(atr);
   double off=InpSigOffsetAtr;

   for(int k=W;k>=1;k--)
   {
      double a=(k<aN?atr[k]:(high[k]-low[k])); string id=(string)(long)time[k];
      if(SigBuf[k]==1.0){ MkArrow(PREFIX+"A"+id,time[k],low[k]-off*a,233,InpBuyColor,4,ANCHOR_TOP); MkText(PREFIX+"L"+id,time[k],low[k]-(off+0.35)*a,"BUY",InpBuyColor,InpFontSize,ANCHOR_UPPER); }
      else if(SigBuf[k]==-1.0){ MkArrow(PREFIX+"A"+id,time[k],high[k]+off*a,234,InpSellColor,4,ANCHOR_BOTTOM); MkText(PREFIX+"L"+id,time[k],high[k]+(off+0.35)*a,"SELL",InpSellColor,InpFontSize,ANCHOR_LOWER); }
      if(ExitBuf[k]==1.0) MkText(PREFIX+"X"+id,time[k],high[k]+(off+0.2)*a,"CLOSE",InpCloseColor,InpFontSize,ANCHOR_LOWER);

      if(InpShowPower && SqzBuf[k]==0.0 && (k+1<rt && SqzBuf[k+1]==1.0))
      {
         int run=0; for(int j=k+1;j<rt && SqzBuf[j]==1.0 && run<400;j++) run++;
         int dots=(int)MathMin(InpMaxDots,MathMax(1,(int)MathCeil((double)run/InpBarsPerDot)));
         for(int dd=0;dd<dots;dd++)
            MkArrow(PREFIX+"P"+id+"_"+(string)dd,time[k],low[k]-(off+0.6+0.45*dd)*a,159,InpPowerColor,5,ANCHOR_TOP);
      }
   }

   // cercles R : un point NET et etiquete (1R,2R,3R...) sur chaque nouvel extreme gagnant, qui grimpe
   if(InpShowProfit)
   {
      bool active=false; int dir=0; double entry=0,ext=0; int count=0;
      for(int k=start;k>=1;k--)
      {
         double a=(k<aN?atr[k]:(high[k]-low[k]));
         if(!active && SigBuf[k]!=0.0){ active=true; dir=(int)SigBuf[k]; entry=close[k]; ext=entry; count=0; }
         else if(active)
         {
            double step=InpRStepAtr*a; if(step<=0) step=a;
            if(dir>0 && high[k]>=ext+step && count<InpMaxRcap)
            {
               count++; ext=high[k];
               if(k<=W){ string id=(string)(long)time[k];
                         MkArrow(PREFIX+"R"+id,time[k],high[k]+0.30*a,159,InpProfitColor,4,ANCHOR_BOTTOM);
                         MkText (PREFIX+"RT"+id,time[k],high[k]+0.75*a,(string)count+"R",InpProfitColor,9,ANCHOR_LOWER); }
            }
            else if(dir<0 && low[k]<=ext-step && count<InpMaxRcap)
            {
               count++; ext=low[k];
               if(k<=W){ string id=(string)(long)time[k];
                         MkArrow(PREFIX+"R"+id,time[k],low[k]-0.30*a,159,InpProfitColor,4,ANCHOR_TOP);
                         MkText (PREFIX+"RT"+id,time[k],low[k]-0.75*a,(string)count+"R",InpProfitColor,9,ANCHOR_UPPER); }
            }
            if(ExitBuf[k]==1.0){ active=false; }
         }
      }
   }
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
