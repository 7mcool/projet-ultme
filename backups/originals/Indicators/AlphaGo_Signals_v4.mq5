//+------------------------------------------------------------------+
//|                                        AlphaGo_Signals_v4.mq5     |
//|  Affichage facon TradingView :                                    |
//|   - Fleche + label BUY/SELL gros et colore SUR la bougie d'entree |
//|   - Case TP (verte) + case SL (rouge) qui partent de l'entree et  |
//|     se PROJETTENT vers la droite (le futur)                       |
//|   - Un seul CLOSE par trade, place quand le prix touche TP ou SL  |
//|   - Zone grise = consolidation (le marche stagne -> pas de signal)|
//|  Non-repaint : signal fige a la cloture de sa bougie.             |
//|                                                                   |
//|  Buffers exposes a un EA : 0 Signal | 1 TP | 2 SL | 3 Regime      |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "4.00"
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
input group "--- Frequence des signaux ---"
input double InpBodyAtrMin    = 0.50;   // corps/ATR mini (baisse = plus de signaux)
input bool   InpRequireEngulf = true;   // exiger un engloutissement
input bool   InpUseMomentum   = false;  // achat sur repli / vente sur rebond (off = plus de signaux)
input int    InpMomLookback   = 10;
input bool   InpUseRsiFilter  = true;
input int    InpRsiPeriod     = 14;
input double InpRsiUpper       = 80.0;
input double InpRsiLower         = 20.0;
input int    InpCooldownBars     = 3;   // espacement mini entre signaux

input group "--- Filtre consolidation (anti faux-signal) ---"
input bool   InpUseChop       = true;
input int    InpChopPeriod    = 14;
input double InpChopMax        = 61.8;
input bool   InpUseAdx        = false;
input int    InpAdxPeriod     = 14;
input double InpAdxMin         = 23.0;
input int    InpTrendEma       = 50;
input bool   InpUseTrendFilter = false;

input group "--- TP / SL ---"
input int    InpAtrPeriod      = 14;
input double InpTpAtrMult        = 2.0;
input double InpSlAtrMult          = 1.5;

input group "--- Affichage ---"
input bool   InpShowConsolidation = true;   // fond gris en consolidation
input int    InpVisibleBars        = 300;   // bougies recentes affichees
input int    InpProjectBars        = 10;    // longueur des cases vers le futur
input int    InpFontSize           = 11;
input color  InpBuyColor    = clrLime;
input color  InpSellColor   = clrRed;
input color  InpCloseColor  = clrGold;
input color  InpTpZone      = clrSeaGreen;     // case verte (profit)
input color  InpSlZone      = clrFireBrick;    // case rouge (risque)
input color  InpChopColor    = clrDimGray;

//============================ BUFFERS =============================//
double SigBuf[],TpBuf[],SlBuf[],RegimeBuf[];
int hEMA=INVALID_HANDLE,hATR=INVALID_HANDLE,hADX=INVALID_HANDLE,hRSI=INVALID_HANDLE;
string PREFIX="AGv4_";
datetime g_lastBar=0;

//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0,SigBuf   ,INDICATOR_DATA);
   SetIndexBuffer(1,TpBuf    ,INDICATOR_DATA);
   SetIndexBuffer(2,SlBuf    ,INDICATOR_DATA);
   SetIndexBuffer(3,RegimeBuf,INDICATOR_DATA);
   IndicatorSetString(INDICATOR_SHORTNAME,"AlphaGo_Signals_v4");

   hEMA=iMA (_Symbol,_Period,InpTrendEma,0,MODE_EMA,PRICE_CLOSE);
   hATR=iATR(_Symbol,_Period,InpAtrPeriod);
   hADX=iADX(_Symbol,_Period,InpAdxPeriod);
   hRSI=iRSI(_Symbol,_Period,InpRsiPeriod,PRICE_CLOSE);
   if(hEMA==INVALID_HANDLE||hATR==INVALID_HANDLE||hADX==INVALID_HANDLE||hRSI==INVALID_HANDLE)
   { Print("AlphaGo_Signals_v4 : echec handle"); return(INIT_FAILED); }
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   DeletePrefix();
   if(hEMA!=INVALID_HANDLE) IndicatorRelease(hEMA);
   if(hATR!=INVALID_HANDLE) IndicatorRelease(hATR);
   if(hADX!=INVALID_HANDLE) IndicatorRelease(hADX);
   if(hRSI!=INVALID_HANDLE) IndicatorRelease(hRSI);
}

bool CopySeries(int h,int b,int n,double &a[]){ ArraySetAsSeries(a,true); return(CopyBuffer(h,b,0,n,a)==n); }

double Choppiness(const double &high[],const double &low[],const double &close[],int i,int n,int rt)
{
   if(i+n>=rt) return 50.0;
   double sumTR=0,hh=high[i],ll=low[i];
   for(int j=i;j<i+n;j++)
   {
      double tr=MathMax(high[j]-low[j],MathMax(MathAbs(high[j]-close[j+1]),MathAbs(low[j]-close[j+1])));
      sumTR+=tr; if(high[j]>hh)hh=high[j]; if(low[j]<ll)ll=low[j];
   }
   double rng=hh-ll;
   if(rng<=0||sumTR<=0) return 50.0;
   return 100.0*MathLog10(sumTR/rng)/MathLog10((double)n);
}

int LastSignalDir(int i,int look,int rt)
{
   for(int b=1;b<=look;b++) if(i+b<rt && SigBuf[i+b]!=0.0) return (int)SigBuf[i+b];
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
   if(rates_total<warmup+2) return(0);
   if(BarsCalculated(hEMA)<rates_total||BarsCalculated(hATR)<rates_total||
      BarsCalculated(hADX)<rates_total||BarsCalculated(hRSI)<rates_total) return(prev_calculated);

   ArraySetAsSeries(time,true);ArraySetAsSeries(open,true);ArraySetAsSeries(high,true);
   ArraySetAsSeries(low,true); ArraySetAsSeries(close,true);
   ArraySetAsSeries(SigBuf,true);ArraySetAsSeries(TpBuf,true);
   ArraySetAsSeries(SlBuf,true); ArraySetAsSeries(RegimeBuf,true);

   int toCopy=(prev_calculated==0)?rates_total:(rates_total-prev_calculated+InpCooldownBars+2);
   toCopy=(int)MathMin(toCopy,rates_total);
   double ema[],atr[],adx[],rsi[];
   if(!CopySeries(hEMA,0,toCopy,ema)) return(prev_calculated);
   if(!CopySeries(hATR,0,toCopy,atr)) return(prev_calculated);
   if(!CopySeries(hADX,0,toCopy,adx)) return(prev_calculated);
   if(!CopySeries(hRSI,0,toCopy,rsi)) return(prev_calculated);

   int limit;
   if(prev_calculated==0) limit=rates_total-warmup-1; else limit=rates_total-prev_calculated+1;
   limit=(int)MathMin(limit,toCopy-2); if(limit<0) limit=0;

   for(int i=limit;i>=0;i--)
   {
      SigBuf[i]=0.0; TpBuf[i]=EMPTY_VALUE; SlBuf[i]=EMPTY_VALUE; RegimeBuf[i]=1.0;
      if(i==0) continue;

      double chop=Choppiness(high,low,close,i,InpChopPeriod,rates_total);
      bool chopOk=!InpUseChop || (chop<=InpChopMax);
      bool adxOk =!InpUseAdx  || (adx[i]>=InpAdxMin);
      RegimeBuf[i]=(chop<=InpChopMax)?1.0:0.0;
      if(atr[i]<=0.0) continue;

      double body=MathAbs(close[i]-open[i]);
      bool stable=(body/atr[i]>=InpBodyAtrMin);
      bool nowBull=close[i]>open[i], prevBear=close[i+1]<open[i+1];
      bool nowBear=close[i]<open[i], prevBull=close[i+1]>open[i+1];
      bool engBull=!InpRequireEngulf || (close[i]>=open[i+1] && open[i]<=close[i+1]);
      bool engBear=!InpRequireEngulf || (close[i]<=open[i+1] && open[i]>=close[i+1]);
      bool rsiBuy =!InpUseRsiFilter || (rsi[i]<InpRsiUpper);
      bool rsiSell=!InpUseRsiFilter || (rsi[i]>InpRsiLower);
      bool momBuy =!InpUseMomentum  || (close[i]<close[i+InpMomLookback]);
      bool momSell=!InpUseMomentum  || (close[i]>close[i+InpMomLookback]);
      bool trBuy  =!InpUseTrendFilter|| (close[i]>ema[i]);
      bool trSell =!InpUseTrendFilter|| (close[i]<ema[i]);

      bool recent=false;
      for(int b=1;b<=InpCooldownBars;b++) if(i+b<rates_total && SigBuf[i+b]!=0.0){recent=true;break;}
      int lastDir=LastSignalDir(i,200,rates_total);

      bool buy = nowBull&&prevBear&&engBull&&stable&&rsiBuy&&momBuy&&trBuy&&chopOk&&adxOk&&!recent&&(lastDir!=1);
      bool sell= nowBear&&prevBull&&engBear&&stable&&rsiSell&&momSell&&trSell&&chopOk&&adxOk&&!recent&&(lastDir!=-1);

      if(buy){ SigBuf[i]=1.0; TpBuf[i]=close[i]+InpTpAtrMult*atr[i]; SlBuf[i]=close[i]-InpSlAtrMult*atr[i]; }
      else if(sell){ SigBuf[i]=-1.0; TpBuf[i]=close[i]-InpTpAtrMult*atr[i]; SlBuf[i]=close[i]+InpSlAtrMult*atr[i]; }
   }

   if(time[0]!=g_lastBar || prev_calculated==0)
   { g_lastBar=time[0]; RedrawObjects(rates_total,time,open,high,low,close,atr); }
   return(rates_total);
}

//============================ OBJETS ==============================//
void DeletePrefix()
{
   for(int i=ObjectsTotal(0,-1,-1)-1;i>=0;i--)
   { string nm=ObjectName(0,i,-1,-1); if(StringFind(nm,PREFIX)==0) ObjectDelete(0,nm); }
}

void MkText(string nm,datetime t,double p,string txt,color c,int sz,ENUM_ANCHOR_POINT a)
{
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_TEXT,0,t,p);
   ObjectSetString (0,nm,OBJPROP_TEXT,txt);
   ObjectSetString (0,nm,OBJPROP_FONT,"Arial Black");
   ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,sz);
   ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a);
}

void MkArrow(string nm,datetime t,double p,int code,color c,ENUM_ARROW_ANCHOR a)
{
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_ARROW,0,t,p);
   ObjectSetInteger(0,nm,OBJPROP_ARROWCODE,code);
   ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_WIDTH,2);
   ObjectSetInteger(0,nm,OBJPROP_ANCHOR,a);
}

void MkZone(string nm,datetime t1,double p1,datetime t2,double p2,color c)
{
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_RECTANGLE,0,t1,p1,t2,p2);
   else { ObjectMove(0,nm,0,t1,p1); ObjectMove(0,nm,1,t2,p2); }
   ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_FILL,true);
   ObjectSetInteger(0,nm,OBJPROP_BACK,true);
}

//--- dessine l'entree + les cases TP/SL + (option) le CLOSE
void DrawTrade(datetime t1,datetime t2,int dir,double entry,double tp,double sl,double atrE)
{
   string id=(string)(long)t1;
   // cases : verte = entree->TP (profit), rouge = entree->SL (risque)
   MkZone(PREFIX+"G_"+id,t1,entry,t2,tp,InpTpZone);
   MkZone(PREFIX+"R_"+id,t1,entry,t2,sl,InpSlZone);
   // fleche + label sur la bougie d'entree
   if(dir>0)
   {
      MkArrow(PREFIX+"A_"+id,t1,entry-0.4*atrE,233,InpBuyColor,ANCHOR_TOP);
      MkText (PREFIX+"L_"+id,t1,entry-1.4*atrE,"BUY",InpBuyColor,InpFontSize,ANCHOR_UPPER);
   }
   else
   {
      MkArrow(PREFIX+"A_"+id,t1,entry+0.4*atrE,234,InpSellColor,ANCHOR_BOTTOM);
      MkText (PREFIX+"L_"+id,t1,entry+1.4*atrE,"SELL",InpSellColor,InpFontSize,ANCHOR_LOWER);
   }
}

void RedrawObjects(int rt,const datetime &time[],const double &open[],const double &high[],
                   const double &low[],const double &close[],const double &atr[])
{
   DeletePrefix();
   int W=(int)MathMin(InpVisibleBars,rt-2);
   int atrN=ArraySize(atr);
   long step=PeriodSeconds(_Period);

   // --- fond gris des consolidations (segments contigus) ---
   if(InpShowConsolidation)
   {
      int s=-1; double hi=0,lo=0;
      for(int k=W;k>=1;k--)
      {
         bool conso=(RegimeBuf[k]==0.0);
         if(conso){ if(s<0){s=k;hi=high[k];lo=low[k];} else {if(high[k]>hi)hi=high[k]; if(low[k]<lo)lo=low[k];} }
         if((!conso||k==1)&&s>=0)
         {
            int e=(conso?k:k+1);
            MkZone(PREFIX+"C_"+(string)(long)time[s],time[s],hi,time[e],lo,InpChopColor);
            MkText(PREFIX+"CT_"+(string)(long)time[s],time[s],hi,"RANGE",InpChopColor,8,ANCHOR_LEFT_LOWER);
            s=-1;
         }
      }
   }

   // --- simulation de trades : entree -> TP/SL -> CLOSE unique ---
   bool active=false; int dir=0; double e_entry=0,e_tp=0,e_sl=0,e_atr=0; datetime e_time=0;
   for(int k=W;k>=1;k--)
   {
      double a=(k<atrN?atr[k]:(high[k]-low[k]));
      if(!active)
      {
         if(SigBuf[k]!=0.0)
         { active=true; dir=(int)SigBuf[k]; e_entry=close[k]; e_tp=TpBuf[k]; e_sl=SlBuf[k]; e_time=time[k]; e_atr=a; }
      }
      else
      {
         bool slHit=(dir>0?low[k]<=e_sl:high[k]>=e_sl);
         bool tpHit=(dir>0?high[k]>=e_tp:low[k]<=e_tp);
         bool opp=(SigBuf[k]!=0.0 && (int)SigBuf[k]==-dir);
         if(slHit||tpHit||opp)
         {
            DrawTrade(e_time,time[k],dir,e_entry,e_tp,e_sl,e_atr);
            color cc=(slHit?InpSlZone:(tpHit?InpTpZone:InpCloseColor));
            MkText(PREFIX+"X_"+(string)(long)time[k],time[k],
                   (dir>0?high[k]+0.6*a:low[k]-0.6*a),"CLOSE",cc,InpFontSize-2,
                   dir>0?ANCHOR_LOWER:ANCHOR_UPPER);
            active=false; dir=0;
            if(opp){ active=true; dir=(int)SigBuf[k]; e_entry=close[k]; e_tp=TpBuf[k]; e_sl=SlBuf[k]; e_time=time[k]; e_atr=a; }
         }
      }
   }
   // trade encore ouvert : cases projetees vers le futur
   if(active)
   {
      datetime fut=(datetime)((long)time[1]+InpProjectBars*step);
      DrawTrade(e_time,fut,dir,e_entry,e_tp,e_sl,e_atr);
   }
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
