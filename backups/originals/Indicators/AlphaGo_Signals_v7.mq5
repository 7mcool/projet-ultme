//+------------------------------------------------------------------+
//|                                        AlphaGo_Signals_v7.mq5     |
//|  v7 = v6 reparee + SURPRISE : TTM Squeeze (John Carter).          |
//|                                                                   |
//|  CORRECTIF "ecran vide" : les filtres optionnels (Ichimoku) ne    |
//|  peuvent plus bloquer tout le calcul. Si une donnee optionnelle   |
//|  n'est pas prete, on l'ignore au lieu de tout rejeter. Ichimoku   |
//|  est desormais OFF par defaut -> tu vois des signaux tout de suite|
//|                                                                   |
//|  AJOUT TTM SQUEEZE : detecte la compression (Bollinger DANS       |
//|  Keltner) = le marche se "charge". Quand ca se relache (la        |
//|  compression "tire"), on entre dans le sens de la tendance ->     |
//|  on attrape le DEBUT des cassures de range.                       |
//|  Points aqua sous les bougies = compression en cours.             |
//|                                                                   |
//|  Buffers EA : 0 TrailLong | 1 TrailShort | 2 Signal | 3 Dir |     |
//|               4 Trail | 5 Exit | 6 Squeeze                        |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "7.00"
#property indicator_chart_window
#property indicator_buffers 7
#property indicator_plots   2
#property indicator_label1  "Trail Long"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrLime
#property indicator_width1  2
#property indicator_label2  "Trail Short"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_width2  2

input group "--- Tendance ---"
input int    InpEmaFast   = 21;
input int    InpEmaSlow   = 50;
input bool   InpUseHTF    = false;
input ENUM_TIMEFRAMES InpHTF = PERIOD_CURRENT;
input int    InpHtfEma    = 50;

input group "--- TTM Squeeze (cassure de consolidation) ---"
input bool   InpUseSqueeze  = true;
input bool   InpShowSqueeze = true;    // points de compression sous les bougies
input int    InpBbPeriod    = 20;
input double InpBbDev        = 2.0;
input int    InpKcPeriod    = 20;
input double InpKcMult       = 1.5;
input color  InpSqueezeColor = clrAqua;

input group "--- Filtre Ichimoku (OPTIONNEL, off par defaut) ---"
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

input group "--- Stop suiveur ---"
input int    InpAtrPeriod    = 14;
input double InpTrailAtrMult  = 3.0;

input group "--- Affichage ---"
input bool   InpShowPanel   = true;
input int    InpVisibleBars = 500;
input int    InpFontSize     = 11;
input color  InpBuyColor    = clrLime;
input color  InpSellColor   = clrRed;
input color  InpCloseColor  = clrGold;

double TrailLong[],TrailShort[],SigBuf[],DirBuf[],TrailBuf[],ExitBuf[],SqzBuf[];
int hEmaF=INVALID_HANDLE,hEmaS=INVALID_HANDLE,hATR=INVALID_HANDLE,hADX=INVALID_HANDLE,hHTF=INVALID_HANDLE;
int hIchi=INVALID_HANDLE,hBB=INVALID_HANDLE,hKcMid=INVALID_HANDLE,hKcAtr=INVALID_HANDLE;
ENUM_TIMEFRAMES g_htf;
string PREFIX="AGv7_";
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
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_Signals_v7");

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
   // seuls les handles ESSENTIELS sont bloquants :
   if(hEmaF==INVALID_HANDLE||hEmaS==INVALID_HANDLE||hATR==INVALID_HANDLE||hADX==INVALID_HANDLE)
   { Print("v7: echec handle essentiel"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   DeletePrefix();
   IndicatorRelease(hEmaF);IndicatorRelease(hEmaS);IndicatorRelease(hATR);IndicatorRelease(hADX);
   if(hHTF!=INVALID_HANDLE)IndicatorRelease(hHTF);
   if(hBB!=INVALID_HANDLE)IndicatorRelease(hBB);
   if(hKcMid!=INVALID_HANDLE)IndicatorRelease(hKcMid);
   if(hKcAtr!=INVALID_HANDLE)IndicatorRelease(hKcAtr);
   if(hIchi!=INVALID_HANDLE)IndicatorRelease(hIchi);
}

bool CopySeries(int h,int b,int n,double &a[]){ if(h==INVALID_HANDLE) return false; ArraySetAsSeries(a,true); return(CopyBuffer(h,b,0,n,a)==n); }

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
   if(!InpUseHTF||hHTF==INVALID_HANDLE) return 0.0;
   int sh=iBarShift(_Symbol,g_htf,t,false); if(sh<0) return 0.0;
   double e[1],c[1];
   if(CopyBuffer(hHTF,0,sh,1,e)!=1) return 0.0;
   if(CopyClose(_Symbol,g_htf,sh,1,c)!=1) return 0.0;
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
   // GUARD uniquement sur l'essentiel (jamais bloque par Ichimoku/Squeeze)
   if(BarsCalculated(hEmaF)<rates_total||BarsCalculated(hEmaS)<rates_total||
      BarsCalculated(hATR)<rates_total||BarsCalculated(hADX)<rates_total) return(prev_calculated);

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
   // OPTIONNELS : non bloquants
   bool haveIchi=(InpUseIchimoku && CopySeries(hIchi,2,toCopy,spA) && CopySeries(hIchi,3,toCopy,spB));
   bool haveSqz =(CopySeries(hBB,1,toCopy,bbU) && CopySeries(hBB,2,toCopy,bbL) &&
                  CopySeries(hKcMid,0,toCopy,kcM) && CopySeries(hKcAtr,0,toCopy,kcA));

   int limit;
   if(prev_calculated==0) limit=rates_total-warmup-1; else limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2); if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      TrailLong[i]=EMPTY_VALUE; TrailShort[i]=EMPTY_VALUE; SigBuf[i]=0.0; ExitBuf[i]=0.0; SqzBuf[i]=0.0;
      bool seed=(prev_calculated==0 && i==limit);
      double prevDir=seed?0.0:DirBuf[i+1];
      double prevTr =seed?0.0:TrailBuf[i+1];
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

      // squeeze : Bollinger DANS Keltner = compression
      bool sqzNow=false, fired=false;
      if(haveSqz)
      {
         double kcU0=kcM[i]+InpKcMult*kcA[i],   kcL0=kcM[i]-InpKcMult*kcA[i];
         double kcU1=kcM[i+1]+InpKcMult*kcA[i+1],kcL1=kcM[i+1]-InpKcMult*kcA[i+1];
         sqzNow =(bbU[i]<kcU0 && bbL[i]>kcL0);
         bool sqzPrev=(bbU[i+1]<kcU1 && bbL[i+1]>kcL1);
         fired=(sqzPrev && !sqzNow);   // la compression vient de se relacher
      }
      SqzBuf[i]=sqzNow?1.0:0.0;

      double hhPrev=high[i+1],llPrev=low[i+1];
      for(int b=2;b<=InpBreakoutLookback;b++){ if(high[i+b]>hhPrev)hhPrev=high[i+b]; if(low[i+b]<llPrev)llPrev=low[i+b]; }
      bool brkUp=InpUseBreakout&&close[i]>hhPrev, brkDn=InpUseBreakout&&close[i]<llPrev;
      bool pbUp=InpUsePullback&&close[i]>ef[i]&&close[i+1]<=ef[i+1];
      bool pbDn=InpUsePullback&&close[i]<ef[i]&&close[i+1]>=ef[i+1];
      bool sqUp=InpUseSqueeze&&fired, sqDn=InpUseSqueeze&&fired;

      bool enterLong =trendUp&&(brkUp||pbUp||sqUp);
      bool enterShort=trendDn&&(brkDn||pbDn||sqDn);

      bool recentExit=false;
      for(int b=1;b<=InpReentryCooldown;b++) if(i+b<rates_total && ExitBuf[i+b]==1.0){recentExit=true;break;}

      double dir=prevDir, tr=prevTr; int sig=0, exit=0;
      if(prevDir==0 && enterLong && !recentExit)      { dir=1;  tr=close[i]-InpTrailAtrMult*a; sig=1; }
      else if(prevDir==0 && enterShort && !recentExit){ dir=-1; tr=close[i]+InpTrailAtrMult*a; sig=-1; }
      else if(prevDir==1)  { double nt=close[i]-InpTrailAtrMult*a; if(nt>tr)tr=nt; if(close[i]<tr){dir=0;exit=1;} }
      else if(prevDir==-1) { double nt=close[i]+InpTrailAtrMult*a; if(nt<tr)tr=nt; if(close[i]>tr){dir=0;exit=1;} }

      DirBuf[i]=dir; TrailBuf[i]=tr; SigBuf[i]=sig; ExitBuf[i]=exit;
      if(dir==1)  TrailLong[i]=tr;
      if(dir==-1) TrailShort[i]=tr;
   }

   if(time[0]!=g_lastBar || prev_calculated==0)
   { g_lastBar=time[0]; RedrawLabels(rates_total,time,high,low,atr); DrawPanel(); }
   return(rates_total);
}

//============================ AFFICHAGE ===========================//
void DeletePrefix(){ for(int i=ObjectsTotal(0,-1,-1)-1;i>=0;i--){ string n=ObjectName(0,i,-1,-1); if(StringFind(n,PREFIX)==0) ObjectDelete(0,n);} }

void MkText(string nm,datetime t,double p,string txt,color c,ENUM_ANCHOR_POINT a)
{
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_TEXT,0,t,p);
   ObjectSetString(0,nm,OBJPROP_TEXT,txt); ObjectSetString(0,nm,OBJPROP_FONT,"Arial Black");
   ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,InpFontSize); ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a);
}
void MkArrow(string nm,datetime t,double p,int code,color c,int w,ENUM_ARROW_ANCHOR a)
{
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_ARROW,0,t,p);
   ObjectSetInteger(0,nm,OBJPROP_ARROWCODE,code); ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_WIDTH,w); ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a);
}
void MkLabel(string nm,int x,int y,string txt,color c,int sz)
{
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_LABEL,0,0,0);
   ObjectSetInteger(0,nm,OBJPROP_CORNER,CORNER_LEFT_UPPER);
   ObjectSetInteger(0,nm,OBJPROP_XDISTANCE,x); ObjectSetInteger(0,nm,OBJPROP_YDISTANCE,y);
   ObjectSetInteger(0,nm,OBJPROP_ANCHOR,ANCHOR_LEFT_UPPER);
   ObjectSetString(0,nm,OBJPROP_TEXT,txt); ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,sz); ObjectSetString(0,nm,OBJPROP_FONT,"Consolas");
}

void DrawPanel()
{
   if(!InpShowPanel) return;
   int dir=(int)DirBuf[0]; double tr=TrailBuf[0]; bool sqz=(SqzBuf[0]==1.0);
   string etat=(dir>0?"LONG (acheteur)":(dir<0?"SHORT (vendeur)":"A PLAT (attente)"));
   color  ec  =(dir>0?InpBuyColor:(dir<0?InpSellColor:clrSilver));
   MkLabel(PREFIX+"P0",10,18,"AlphaGo v7  -  Trend + Squeeze",clrWhite,11);
   MkLabel(PREFIX+"P1",10,40,"Ligne VERTE = stop suiveur LONG",InpBuyColor,9);
   MkLabel(PREFIX+"P2",10,56,"Ligne ROUGE = stop suiveur SHORT",InpSellColor,9);
   MkLabel(PREFIX+"P3",10,72,"Points AQUA = compression (ca se charge)",InpSqueezeColor,9);
   MkLabel(PREFIX+"P4",10,88,"BUY/SELL = entree | CLOSE = sortie",clrSilver,9);
   MkLabel(PREFIX+"P5",10,110,"Etat : "+etat,ec,10);
   MkLabel(PREFIX+"P6",10,128,"Compression : "+(sqz?"OUI (cassure proche)":"non"),sqz?InpSqueezeColor:clrSilver,10);
   if(dir!=0) MkLabel(PREFIX+"P7",10,146,"Stop actuel : "+DoubleToString(tr,_Digits),ec,10);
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
      if(InpShowSqueeze && SqzBuf[k]==1.0)
         MkArrow(PREFIX+"S"+id,time[k],low[k]-0.3*a,159,InpSqueezeColor,1,ANCHOR_TOP);
      if(SigBuf[k]==1.0)
      {
         MkArrow(PREFIX+"A"+id,time[k],low[k]-0.6*a,233,InpBuyColor,3,ANCHOR_TOP);
         MkText (PREFIX+"L"+id,time[k],low[k]-1.6*a,"BUY",InpBuyColor,ANCHOR_UPPER);
      }
      else if(SigBuf[k]==-1.0)
      {
         MkArrow(PREFIX+"A"+id,time[k],high[k]+0.6*a,234,InpSellColor,3,ANCHOR_BOTTOM);
         MkText (PREFIX+"L"+id,time[k],high[k]+1.6*a,"SELL",InpSellColor,ANCHOR_LOWER);
      }
      if(ExitBuf[k]==1.0)
         MkText(PREFIX+"X"+id,time[k],high[k]+0.9*a,"CLOSE",InpCloseColor,ANCHOR_LOWER);
   }
   DrawPanel();
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
