//+------------------------------------------------------------------+
//|                                       AlphaGo_v11_Panel.mq5        |
//|  Panneau d'info SEPARE (hors indicateur de signal).               |
//|  Affiche le compte + l'etat de v11 (LONG / SHORT / FLAT + stop),  |
//|  lu en externe via iCustom. Carte propre en coin de graphique.    |
//+------------------------------------------------------------------+
#property copyright "AlphaGo project"
#property version   "1.0"
#property indicator_chart_window
#property indicator_plots 0

#define BUF_DIR   3
#define BUF_TRAIL 4

input string           InpIndiName = "AlphaGo_v11"; // indicateur a lire
input ENUM_TIMEFRAMES  InpReadTF   = PERIOD_CURRENT; // unite lue (etat)
input int    InpX = 12;            // position X (px depuis le coin)
input int    InpY = 22;            // position Y
input int    InpCorner = 0;        // 0=haut gauche,1=haut droite,2=bas gauche,3=bas droite
input color  InpCardColor = C'28,30,38';
input color  InpTextColor = clrWhiteSmoke;
input color  InpAccentColor = clrGoldenrod;
input int    InpFont = 9;

int hRead=INVALID_HANDLE;
string P="AGPANEL_";
int g_corner;

int OnInit()
{
   hRead=iCustom(_Symbol,InpReadTF,InpIndiName);
   if(hRead==INVALID_HANDLE){ Print("Panel: iCustom '",InpIndiName,"' echoue. Compile l'indicateur."); return(INIT_FAILED); }
   g_corner=InpCorner;
   BuildCard();
   EventSetTimer(1);
   return(INIT_SUCCEEDED);
}
void OnDeinit(const int reason){ EventKillTimer(); ObjectsDeleteAll(0,P); }

double Buf(int idx,int shift){ double a[]; ArraySetAsSeries(a,true); if(CopyBuffer(hRead,idx,shift,1,a)!=1) return(EMPTY_VALUE); return(a[0]); }

void Lbl(string name,int x,int y,string text,color c,int fs,string font="Consolas")
{
   string nm=P+name;
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_LABEL,0,0,0);
   ObjectSetInteger(0,nm,OBJPROP_CORNER,g_corner);
   ObjectSetInteger(0,nm,OBJPROP_XDISTANCE,x);
   ObjectSetInteger(0,nm,OBJPROP_YDISTANCE,y);
   ObjectSetInteger(0,nm,OBJPROP_COLOR,c);
   ObjectSetInteger(0,nm,OBJPROP_FONTSIZE,fs);
   ObjectSetString(0,nm,OBJPROP_FONT,font);
   ObjectSetString(0,nm,OBJPROP_TEXT,text);
   ObjectSetInteger(0,nm,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,nm,OBJPROP_HIDDEN,true);
}
void BuildCard()
{
   string nm=P+"CARD";
   if(ObjectFind(0,nm)<0) ObjectCreate(0,nm,OBJ_RECTANGLE_LABEL,0,0,0);
   ObjectSetInteger(0,nm,OBJPROP_CORNER,g_corner);
   ObjectSetInteger(0,nm,OBJPROP_XDISTANCE,InpX-6);
   ObjectSetInteger(0,nm,OBJPROP_YDISTANCE,InpY-16);
   ObjectSetInteger(0,nm,OBJPROP_XSIZE,210);
   ObjectSetInteger(0,nm,OBJPROP_YSIZE,168);
   ObjectSetInteger(0,nm,OBJPROP_BGCOLOR,InpCardColor);
   ObjectSetInteger(0,nm,OBJPROP_BORDER_TYPE,BORDER_FLAT);
   ObjectSetInteger(0,nm,OBJPROP_COLOR,InpAccentColor);
   ObjectSetInteger(0,nm,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,nm,OBJPROP_HIDDEN,true);
}

int OnCalculate(const int rates_total,const int prev_calculated,const int begin,const double &price[])
{
   Refresh();
   return(rates_total);
}
void OnTimer(){ Refresh(); }

void Refresh()
{
   int x=InpX, y=InpY, dy=18;
   double bal =AccountInfoDouble(ACCOUNT_BALANCE);
   double eq  =AccountInfoDouble(ACCOUNT_EQUITY);
   double fm  =AccountInfoDouble(ACCOUNT_MARGIN_FREE);
   double ml  =AccountInfoDouble(ACCOUNT_MARGIN_LEVEL);
   double spr =(SymbolInfoDouble(_Symbol,SYMBOL_ASK)-SymbolInfoDouble(_Symbol,SYMBOL_BID))/_Point;
   string cur =AccountInfoString(ACCOUNT_CURRENCY);

   double dir =Buf(BUF_DIR,1);
   double line=Buf(BUF_TRAIL,1);
   string etat="FLAT"; color ec=clrSilver;
   if(dir>0){ etat="LONG";  ec=clrLime; }
   else if(dir<0){ etat="SHORT"; ec=clrTomato; }
   string stopTxt=(line!=EMPTY_VALUE && line>0)?DoubleToString(line,_Digits):"-";

   Lbl("title",x,y,"ALPHAGO v11",InpAccentColor,InpFont+1,"Arial Black"); y+=dy+2;
   Lbl("sym",  x,y,_Symbol+"  "+EnumToString((ENUM_TIMEFRAMES)Period()),InpTextColor,InpFont); y+=dy;
   Lbl("etat", x,y,"Etat : "+etat+"   (stop "+stopTxt+")",ec,InpFont); y+=dy+4;
   Lbl("bal",  x,y,"Solde   : "+DoubleToString(bal,2)+" "+cur,InpTextColor,InpFont); y+=dy;
   Lbl("eq",   x,y,"Equity  : "+DoubleToString(eq,2)+" "+cur,InpTextColor,InpFont); y+=dy;
   Lbl("fm",   x,y,"Marge L.: "+DoubleToString(fm,2)+" "+cur,InpTextColor,InpFont); y+=dy;
   Lbl("ml",   x,y,"Niv.marge: "+(ml>0?DoubleToString(ml,0)+" %":"-"),InpTextColor,InpFont); y+=dy;
   Lbl("spr",  x,y,"Spread  : "+DoubleToString(spr,0)+" pts",InpTextColor,InpFont);
   ChartRedraw(0);
}
//+------------------------------------------------------------------+
