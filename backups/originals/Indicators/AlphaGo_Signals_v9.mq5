//+------------------------------------------------------------------+
//|                                        AlphaGo_Signals_v9.mq5     |
//|  Version EPUREE et PRECISE (esprit GainzAlgo).                    |
//|  - BUY / SELL / CLOSE colles a la bougie exacte.                  |
//|  - UN seul point d'alerte quand la compression se relache.        |
//|  - Pas de Parabolic SAR (ajoute-le toi-meme si besoin).           |
//|  - Couleurs lisibles sur fond blanc ET noir.                      |
//|  - Cercles de profit 1R..NR (tu choisis N, pas de limite a 3).    |
//|  - AUCUN panneau ici : il est dans un programme separe.           |
//|                                                                   |
//|  Buffers EA : 2=Signal 3=Dir 4=Trail 5=Exit                       |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "9.00"
#property indicator_chart_window
#property indicator_buffers 7
#property indicator_plots   2
#property indicator_label1  "Trail Long"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrForestGreen
#property indicator_width1  2
#property indicator_label2  "Trail Short"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrCrimson
#property indicator_width2  2

input group "--- Tendance ---"
input int    InpEmaFast   = 21;
input int    InpEmaSlow   = 50;
input bool   InpUseHTF    = false;
input ENUM_TIMEFRAMES InpHTF = PERIOD_CURRENT;
input int    InpHtfEma    = 50;

input group "--- Compression (un seul point d'alerte) ---"
input bool   InpUseSqueeze   = true;
input bool   InpShowAlert    = true;   // gros point quand la compression se relache
input int    InpBbPeriod     = 20;
input double InpBbDev         = 2.0;
input int    InpKcPeriod     = 20;
input double InpKcMult        = 1.5;
input color  InpAlertColor   = clrDodgerBlue;

input group "--- Cercles de profit (1R..NR, tu choisis N) ---"
input bool   InpShowProfit   = true;
input int    InpRMultiples    = 5;     // mets ce que tu veux, pas de limite a 3
input color  InpProfitColor  = clrDodgerBlue;

input group "--- Filtre Ichimoku (option, off) ---"
input bool   InpUseIchimoku = false;
input int    InpTenkan      = 9;
input int    InpKijun       = 26;
input int    InpSenkou      = 52;

input group "--- Filtre de regime ---"
input bool   InpUseAdx    = true;
input int    InpAdxPeriod = 14;
input double InpAdxMin     = 20.0;
input bool   InpUseChop   = true;
input int    InpChopPeriod= 14;
input double InpChopMax     = 61.8;

input group "--- Declencheurs d'entree ---"
input bool   InpUsePullback = true;
input bool   InpUseBreakout = true;
input int    InpBreakoutLookback = 20;
input int    InpReentryCooldown  = 3;

input group "--- Stop suiveur (baisse-le pour un CLOSE plus tot) ---"
input int    InpAtrPeriod    = 14;
input double InpTrailAtrMult  = 3.0;

input group "--- Affichage ---"
input int    InpVisibleBars = 500;
input int    InpFontSize     = 10;
input double InpSigOffsetAtr  = 0.25;  // distance signal<->bougie (petit = colle)
input color  InpBuyColor    = clrForestGreen;
input color  InpSellColor   = clrRed;
input color  InpCloseColor  = clrDarkOrange;

double TrailLong[],TrailShort[],SigBuf[],DirBuf[],TrailBuf[],ExitBuf[],SqzBuf[];
int hEmaF=INVALID_HANDLE,hEmaS=INVALID_HANDLE,hATR=INVALID_HANDLE,hADX=INVALID_HANDLE,hHTF=INVALID_HANDLE;
int hIchi=INVALID_HANDLE,hBB=INVALID_HANDLE,hKcMid=INVALID_HANDLE,hKcAtr=INVALID_HANDLE;
ENUM_TIMEFRAMES g_htf;
string PREFIX="AGv9_";
datetime g_lastBar=0;

ENUM_TIMEFRAMES g_tfl[]={PERIOD_M1,PERIOD_M5,PERIOD_M15,PERIOD_M30,PERIOD_H1,PERIOD_H4,PERIOD_D1,PERIOD_W1,PERIOD_MN1};
ENUM_TIMEFRAMES NextHigher(ENUM_TIMEFRAMES tf){ for(int i=0;i<ArraySize(g_tfl);i++) if(g_tfl[i]==tf) return g_tfl[(int)MathMin(i+1,ArraySize(g_tfl)-1)]; return tf; }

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
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_Signals_v9");

   g_htf=(InpHTF==PERIOD_CURRENT)?NextHigher(_Period):InpHTF;
   hEmaF =iMA(_Symbol,_Period,InpEmaFast,0,MODE_EMA,PRICE_CLOSE);
   hEmaS =iMA(_Symbol,_Period,InpEmaSlow,0,MODE_EMA,PRICE_CLOSE);
   hATR  =iATR(_Symbol,_Period,InpAtrPeriod);
   hADX  =iADX(_Symbol,_Period,InpAdxPeriod);
   hHTF  =iMA(_Symbol,g_htf,InpHtfEma,0,MODE_EMA,PRICE_CLOSE);
   hBB   =iBands(_Symbol,_Period,InpBbPeriod,0,InpBbDev,PRICE_CLOSE);
   hKcMid=iMA(_Symbol,_Period,InpKcPeriod,0,MODE_SMA,PRICE_CLOSE);
   hKcAtr=iATR(_Symbol,_Period,InpKcPeriod);
   hIchi =iIchimoku(_Symbol,_Period,InpTenkan,InpKijun,InpSenkou);
   if(hEmaF==INVALID_HANDLE||hEmaS==INVALID_HANDLE||hATR==INVALID_HANDLE||hADX==INVALID_HANDLE)
   { Print("v9: echec handle essentiel"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason)
{
   DeletePrefix();
   IndicatorRelease(hEmaF);IndicatorRelease(hEmaS);IndicatorRelease(hATR);IndicatorRelease(hADX);
   if(hHTF!=INVALID_HANDLE)IndicatorRelease(hHTF); if(hBB!=INVALID_HANDLE)IndicatorRelease(hBB);
   if(hKcMid!=INVALID_HANDLE)IndicatorRelease(hKcMid); if(hKcAtr!=INVALID_HANDLE)IndicatorRelease(hKcAtr);
   if(hIchi!=INVALID_HANDLE)IndicatorRelease(hIchi);
}

bool CopySeries(int h,int b,int n,double &a[]){ if(h==INVALID_HANDLE) return false; ArraySetAsSeries(a,true); return(CopyBuffer(h,b,0,n,a)==n); }
double Choppiness(const double &high[],const double &low[],const double &close[],int i,int n,int rt)
{
   if(i+n>=rt) return 50.0; double s=0,hh=high[i],ll=low[i];
   for(int j=i;j<i+n;j++){ double tr=MathMax(high[j]-low[j],MathMax(MathAbs(high[j]-close[j+1]),MathAbs(low[j]-close[j+1]))); s+=tr; if(high[j]>hh)hh=high[j]; if(low[j]<ll)ll=low[j]; }
   double r=hh-ll; if(r<=0||s<=0) return 50.0; return 100.0*MathLog10(s/r)/MathLog10((double)n);
}
double HTFDir(datetime t)
{
   if(!InpUseHTF||hHTF==INVALID_HANDLE) return 0.0;
   int sh=iBarShift(_Symbol,g_htf,t,false); if(sh<0) return 0.0;
   double e[1],c[1]; if(CopyBuffer(hHTF,0,sh,1,e)!=1) return 0.0; if(CopyClose(_Symbol,g_htf,sh,1,c)!=1) return 0.0;
   return (c[0]>e[0])?1.0:((c[0]<e[0])?-1.0:0.0);
}

int OnCalculate(const int rates_total,const int prev_calculated,
                const datetime &time[],const double &open[],const double &high[],
                const double &low[],const double &close[],const long &tick_volume[],
                const long &volume[],const int &spread[])
{
   int warmup=MathMax(InpEmaSlow,MathMax(InpSenkou,MathMax(InpBbPeriod,MathMax(InpKcPeriod,
              MathMax(InpAtrPeriod,MathMax(InpAdxPeriod,MathMax(InpChopPeriod,InpBreakoutLookback)))))))+5;
   if(rates_total<warmup+2) return(0);
   if(BarsCalculated(hEmaF)<rates_total||BarsCalculated(hEmaS)<rates_total||BarsCalculated(hATR)<rates_total||BarsCalculated(hADX)<rates_total) return(prev_calculated);

   ArraySetAsSeries(time,true);ArraySetAsSeries(high,true);ArraySetAsSeries(low,true);ArraySetAsSeries(close,true);ArraySetAsSeries(open,true);
   ArraySetAsSeries(TrailLong,true);ArraySetAsSeries(TrailShort,true);ArraySetAsSeries(SigBuf,true);
   ArraySetAsSeries(DirBuf,true);ArraySetAsSeries(TrailBuf,true);ArraySetAsSeries(ExitBuf,true);ArraySetAsSeries(SqzBuf,true);

   int toCopy=(prev_calculated==0)?rates_total:(rates_total-prev_calculated+InpBreakoutLookback+3);
   toCopy=(int)MathMin(toCopy,rates_total);
   double ef[],es[],atr[],adx[],spA[],spB[],bbU[],bbL[],kcM[],kcA[];
   if(!CopySeries(hEmaF,0,toCopy,ef)) return(prev_calculated);
   if(!CopySeries(hEmaS,0,toCopy,es)) return(prev_calculated);
   if(!CopySeries(hATR ,0,toCopy,atr))return(prev_calculated);
   if(!CopySeries(hADX ,0,toCopy,adx))return(prev_calculated);
   bool haveIchi=(InpUseIchimoku && CopySeries(hIchi,2,toCopy,spA) && CopySeries(hIchi,3,toCopy,spB));
   bool haveSqz =(CopySeries(hBB,1,toCopy,bbU)&&CopySeries(hBB,2,toCopy,bbL)&&CopySeries(hKcMid,0,toCopy,kcM)&&CopySeries(hKcAtr,0,toCopy,kcA));

   int limit;
   if(prev_calculated==0) limit=rates_total-warmup-1; else limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2); if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      TrailLong[i]=EMPTY_VALUE; TrailShort[i]=EMPTY_VALUE; SigBuf[i]=0.0; ExitBuf[i]=0.0; SqzBuf[i]=0.0;
      bool seed=(prev_calculated==0 && i==limit);
      double prevDir=seed?0.0:DirBuf[i+1], prevTr=seed?0.0:TrailBuf[i+1];
      double a=atr[i];

      bool slopeUp=es[i]>es[i+1], slopeDn=es[i]<es[i+1];
      double htf=HTFDir(time[i]);
      bool adxOk=!InpUseAdx||(adx[i]>=InpAdxMin);
      double chop=Choppiness(high,low,close,i,InpChopPeriod,rates_total);
      bool chopOk=!InpUseChop||(chop<=InpChopMax);
      bool ichiUp=!InpUseIchimoku||!haveIchi||(close[i]>MathMax(spA[i],spB[i]));
      bool ichiDn=!InpUseIchimoku||!haveIchi||(close[i]<MathMin(spA[i],spB[i]));
      bool trendUp=close[i]>es[i]&&slopeUp&&adxOk&&chopOk&&ichiUp&&(!InpUseHTF||htf>0);
      bool trendDn=close[i]<es[i]&&slopeDn&&adxOk&&chopOk&&ichiDn&&(!InpUseHTF||htf<0);

      bool sqzNow=false, fired=false;
      if(haveSqz){ double u0=kcM[i]+InpKcMult*kcA[i],l0=kcM[i]-InpKcMult*kcA[i],u1=kcM[i+1]+InpKcMult*kcA[i+1],l1=kcM[i+1]-InpKcMult*kcA[i+1];
                   sqzNow=(bbU[i]<u0&&bbL[i]>l0); bool sp=(bbU[i+1]<u1&&bbL[i+1]>l1); fired=(sp&&!sqzNow); }
      SqzBuf[i]=sqzNow?1.0:0.0;

      double hhPrev=high[i+1],llPrev=low[i+1];
      for(int b=2;b<=InpBreakoutLookback;b++){ if(high[i+b]>hhPrev)hhPrev=high[i+b]; if(low[i+b]<llPrev)llPrev=low[i+b]; }
      bool brkUp=InpUseBreakout&&close[i]>hhPrev, brkDn=InpUseBreakout&&close[i]<llPrev;
      bool pbUp=InpUsePullback&&close[i]>ef[i]&&close[i+1]<=ef[i+1];
      bool pbDn=InpUsePullback&&close[i]<ef[i]&&close[i+1]>=ef[i+1];
      bool sqUp=InpUseSqueeze&&fired, sqDn=InpUseSqueeze&&fired;
      bool enterLong=trendUp&&(brkUp||pbUp||sqUp), enterShort=trendDn&&(brkDn||pbDn||sqDn);

      bool recentExit=false; for(int b=1;b<=InpReentryCooldown;b++) if(i+b<rates_total&&ExitBuf[i+b]==1.0){recentExit=true;break;}

      double dir=prevDir, tr=prevTr; int sig=0, exit=0;
      if(prevDir==0&&enterLong&&!recentExit){ dir=1; tr=close[i]-InpTrailAtrMult*a; sig=1; }
      else if(prevDir==0&&enterShort&&!recentExit){ dir=-1; tr=close[i]+InpTrailAtrMult*a; sig=-1; }
      else if(prevDir==1){ double nt=close[i]-InpTrailAtrMult*a; if(nt>tr)tr=nt; if(close[i]<tr){dir=0;exit=1;} }
      else if(prevDir==-1){ double nt=close[i]+InpTrailAtrMult*a; if(nt<tr)tr=nt; if(close[i]>tr){dir=0;exit=1;} }

      DirBuf[i]=dir; TrailBuf[i]=tr; SigBuf[i]=sig; ExitBuf[i]=exit;
      if(dir==1)  TrailLong[i]=tr;
      if(dir==-1) TrailShort[i]=tr;
   }

   if(time[0]!=g_lastBar || prev_calculated==0)
   { g_lastBar=time[0]; RedrawLabels(rates_total,time,high,low,close,atr); }
   return(rates_total);
}

//============================ AFFICHAGE ===========================//
void DeletePrefix(){ for(int i=ObjectsTotal(0,-1,-1)-1;i>=0;i--){ string n=ObjectName(0,i,-1,-1); if(StringFind(n,PREFIX)==0) ObjectDelete(0,n);} }
void MkText(string nm,datetime t,double p,string txt,color c,int sz,ENUM_ANCHOR_POINT a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_TEXT,0,t,p); ObjectSetString(0,nm,OBJPROP_TEXT,txt); ObjectSetString(0,nm,OBJPROP_FONT,"Arial Black"); ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,sz); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }
void MkArrow(string nm,datetime t,double p,int code,color c,int w,ENUM_ARROW_ANCHOR a)
{ if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_ARROW,0,t,p); ObjectSetInteger(0,nm,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,nm,OBJPROP_COLOR,c); ObjectSetInteger(0,nm,OBJPROP_WIDTH,w); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a); }

void RedrawLabels(int rt,const datetime &time[],const double &high[],const double &low[],const double &close[],const double &atr[])
{
   DeletePrefix();
   int W=(int)MathMin(InpVisibleBars,rt-2);
   int aN=ArraySize(atr);
   double off=InpSigOffsetAtr;

   for(int k=W;k>=1;k--)
   {
      double a=(k<aN?atr[k]:(high[k]-low[k])); string id=(string)(long)time[k];
      // signaux colles a la bougie
      if(SigBuf[k]==1.0)
      {
         MkArrow(PREFIX+"A"+id,time[k],low[k]-off*a,233,InpBuyColor,4,ANCHOR_TOP);
         MkText (PREFIX+"L"+id,time[k],low[k]-(off+0.35)*a,"BUY",InpBuyColor,InpFontSize,ANCHOR_UPPER);
      }
      else if(SigBuf[k]==-1.0)
      {
         MkArrow(PREFIX+"A"+id,time[k],high[k]+off*a,234,InpSellColor,4,ANCHOR_BOTTOM);
         MkText (PREFIX+"L"+id,time[k],high[k]+(off+0.35)*a,"SELL",InpSellColor,InpFontSize,ANCHOR_LOWER);
      }
      if(ExitBuf[k]==1.0)
         MkText(PREFIX+"X"+id,time[k],high[k]+(off+0.2)*a,"CLOSE",InpCloseColor,InpFontSize,ANCHOR_LOWER);

      // UN seul gros point d'alerte : quand la compression vient de se relacher
      if(InpShowAlert && SqzBuf[k]==0.0 && (k+1<rt && SqzBuf[k+1]==1.0))
         MkArrow(PREFIX+"AL"+id,time[k],low[k]-(off+0.6)*a,159,InpAlertColor,6,ANCHOR_TOP);
   }

   // cercles de profit 1R..NR, trade par trade
   if(InpShowProfit)
   {
      bool active=false; int dir=0; double entry=0,R=0; bool reached[];
      ArrayResize(reached,InpRMultiples+1);
      for(int k=W;k>=1;k--)
      {
         double a=(k<aN?atr[k]:(high[k]-low[k]));
         if(!active && SigBuf[k]!=0.0){ active=true; dir=(int)SigBuf[k]; entry=close[k]; R=InpTrailAtrMult*a; for(int m=0;m<=InpRMultiples;m++) reached[m]=false; }
         else if(active)
         {
            for(int m=1;m<=InpRMultiples;m++)
            {
               if(reached[m]) continue;
               double level=entry+dir*m*R;
               bool hit=(dir>0?high[k]>=level:low[k]<=level);
               if(hit){ string id=(string)(long)time[k]+"_"+(string)m;
                        MkArrow(PREFIX+"R"+id,time[k],level,159,InpProfitColor,2,ANCHOR_TOP);
                        MkText (PREFIX+"RT"+id,time[k],level,(string)m+"R",InpProfitColor,8,(dir>0?ANCHOR_LOWER:ANCHOR_UPPER));
                        reached[m]=true; }
            }
            if(ExitBuf[k]==1.0) active=false;
         }
      }
   }
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
