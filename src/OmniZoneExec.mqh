//+------------------------------------------------------------------+
//| OmniZoneExec.mqh                                                 |
//| Exécuteur zone-based (méthode des cours) piloté par FEED.        |
//|                                                                  |
//| Le cerveau Python (service omni-strategy) calcule biais + POI +  |
//| confirmation et écrit POI_<SYM>.txt / BIAS_<SYM>.txt dans le     |
//| Common/Files. L'EA :                                             |
//|  1. EXPORTE les bougies closes (BARS_<SYM>_<TF>.csv) + ACCT.txt  |
//|  2. LIT POI_<SYM>.txt et pose UN ordre LIMITE par setup armé     |
//|     (SL distal, TP 1R déjà calculés côté Python)                 |
//|  3. ANNULE les pending dont le setup_id a disparu (désarmé)      |
//|  4. LOG ENTER/CLOSE via LogRow (monitor.sh ingère -> mesure)     |
//|                                                                  |
//| Garde-fous compte réappliqués ICI (double garde). DÉMO seulement.|
//| Inclus À LA FIN de EA_OMNI.mq5 : voit tous les globals/fonctions.|
//+------------------------------------------------------------------+
#ifndef OMNI_ZONE_EXEC_MQH
#define OMNI_ZONE_EXEC_MQH

// Détecteurs de nouvelle bougie par TF (pour l'export)
datetime g_zx_lastD1=0, g_zx_lastH4=0, g_zx_lastM15=0;
datetime g_zx_lastHeavy=0;   // throttle des scans HistorySelect lourds (ACCT + clôtures) : au plus 1×/15s

// ================= OMNI_v2 : garde-fous ZONE-ONLY (indépendants du legacy) =================
// Calculés UNIQUEMENT sur les deals du système zone (magic 3e9), pour que les pertes de l'ancien
// système (legacy) ne mettent JAMAIS en pause OMNI_v2. Bornes magic zone : [3.0e9, 4.0e9).
bool ZX_IsZoneMagic(ulong mg){ return (mg>=3000000000 && mg<4000000000); }

double ZX_ZoneDayPnL()   // P&L net des trades ZONE clôturés AUJOURD'HUI (devise compte)
{
   MqlDateTime dtm; TimeToStruct(TimeCurrent(),dtm); dtm.hour=0; dtm.min=0; dtm.sec=0;
   datetime day0=StructToTime(dtm);
   if(!HistorySelect(day0,TimeCurrent()+60)) return 0.0;
   double pnl=0.0; int tot=HistoryDealsTotal();
   for(int i=0;i<tot;i++)
   {
      ulong tk=HistoryDealGetTicket(i); if(tk==0) continue;
      if(!ZX_IsZoneMagic((ulong)HistoryDealGetInteger(tk,DEAL_MAGIC))) continue;
      pnl+=HistoryDealGetDouble(tk,DEAL_PROFIT)+HistoryDealGetDouble(tk,DEAL_SWAP)+HistoryDealGetDouble(tk,DEAL_COMMISSION);
   }
   return pnl;
}
double ZX_ZoneDayLossPct()   // perte du jour (valeur positive) en % de l'equity ; 0 si gain
{
   double pnl=ZX_ZoneDayPnL(), eq=AccountInfoDouble(ACCOUNT_EQUITY);
   return (pnl<0.0 && eq>0.0) ? (-pnl/eq*100.0) : 0.0;
}
double ZX_ZoneDayProfitPct()
{
   double pnl=ZX_ZoneDayPnL(), eq=AccountInfoDouble(ACCOUNT_EQUITY);
   return (pnl>0.0 && eq>0.0) ? (pnl/eq*100.0) : 0.0;
}
int ZX_ZoneLossStreak()   // pertes ZONE consécutives (deals de SORTIE récents, du + récent au + ancien)
{
   if(!HistorySelect(TimeCurrent()-7*24*3600,TimeCurrent()+60)) return 0;   // fenêtre bornée (perf) : 7 jours suffisent
   int streak=0;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
   {
      ulong tk=HistoryDealGetTicket(i); if(tk==0) continue;
      if(!ZX_IsZoneMagic((ulong)HistoryDealGetInteger(tk,DEAL_MAGIC))) continue;
      if(HistoryDealGetInteger(tk,DEAL_ENTRY)!=DEAL_ENTRY_OUT) continue;
      double p=HistoryDealGetDouble(tk,DEAL_PROFIT)+HistoryDealGetDouble(tk,DEAL_SWAP)+HistoryDealGetDouble(tk,DEAL_COMMISSION);
      if(p<0.0) streak++; else break;
   }
   return streak;
}

//--- écrit les N dernières bougies CLÔTURÉES d'un TF (d'un SYMBOLE quelconque) dans BARS_<SYM>_<TF>.csv (Common) ---
void ZX_ExportTF(string sym,ENUM_TIMEFRAMES tf,string tfName,int nbars)
{
   int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);   // digits DU SYMBOLE (pas du chart)
   string fn=StringFormat("BARS_%s_%s.csv",sym,tfName);
   int h=FileOpen(fn,FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return;
   FileWriteString(h,"ts;open;high;low;close;volume\n");
   for(int s=nbars; s>=1; s--)   // shift nbars..1 = bougies closes, de la plus ancienne à la plus récente
   {
      datetime bt=iTime(sym,tf,s);
      if(bt<=0) continue;
      long ms=(long)bt*1000;
      string line=StringFormat("%I64d;%s;%s;%s;%s;%.0f\n",ms,
         DoubleToString(iOpen(sym,tf,s),dg), DoubleToString(iHigh(sym,tf,s),dg),
         DoubleToString(iLow(sym,tf,s),dg),  DoubleToString(iClose(sym,tf,s),dg),
         (double)iTickVolume(sym,tf,s));
      FileWriteString(h,line);
   }
   FileClose(h);
}

// Liste des instruments à exporter EN PLUS du chart (les 11 + indices + DXY macro). Constante (pas un input :
// évite le piège de persistance d'input par chart). L'EXÉCUTION reste chart-par-chart ; ici c'est LECTURE SEULE
// (le cerveau Python voit ainsi les 16 pour SIGNALER/mesurer, même si l'EA n'est attaché qu'à BTC/ETH).
string ZX_ExtraSymbols()
{
   return "EURUSDm,GBPUSDm,USDJPYm,AUDUSDm,NZDUSDm,USDCADm,USDCHFm,USDSGDm,"
          "XAUUSDm,XAGUSDm,BTCUSDm,ETHUSDm,USTECm,US500m,JP225m,AUS200m,DXY";
}

//--- exporte un TF pour TOUS les symboles de la liste (skip propre si pas d'historique) ---
void ZX_ExportExtras(ENUM_TIMEFRAMES tf,string tfName,int nbars)
{
   string list=ZX_ExtraSymbols();
   string arr[];
   int n=StringSplit(list,',',arr);
   for(int i=0;i<n;i++)
   {
      string sym=arr[i];
      StringTrimLeft(sym); StringTrimRight(sym);
      if(sym=="" || sym==g_symbol) continue;     // le chart est déjà exporté par ZX_ExportBars
      SymbolSelect(sym,true);                      // s'assurer que le symbole est dans le Market Watch
      if(iTime(sym,tf,1)<=0) continue;             // historique pas (encore) dispo → skip sans erreur
      ZX_ExportTF(sym,tf,tfName,nbars);
   }
}

void ZX_ExportBars()
{
   datetime d1=iTime(g_symbol,PERIOD_D1,0);
   if(d1>g_zx_lastD1){ g_zx_lastD1=d1; ZX_ExportTF(g_symbol,PERIOD_D1,"D1",400); ZX_ExportExtras(PERIOD_D1,"D1",400); }
   datetime h4=iTime(g_symbol,PERIOD_H4,0);
   if(h4>g_zx_lastH4){ g_zx_lastH4=h4; ZX_ExportTF(g_symbol,PERIOD_H4,"H4",400); ZX_ExportExtras(PERIOD_H4,"H4",400); }
   datetime m15=iTime(g_symbol,PERIOD_M15,0);
   if(m15>g_zx_lastM15){ g_zx_lastM15=m15; ZX_ExportTF(g_symbol,PERIOD_M15,"M15",300); ZX_ExportExtras(PERIOD_M15,"M15",300); }
}

//--- exporte l'état de compte pour le cerveau (informational ; les garde-fous sont aussi côté EA) ---
void ZX_ExportAcct()
{
   int h=FileOpen("ACCT.txt",FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return;
   double eq=AccountInfoDouble(ACCOUNT_EQUITY), bal=AccountInfoDouble(ACCOUNT_BALANCE);
   // Legacy (compat) + métriques ZONE-ONLY (zday_loss/zday_profit/zstreak) = garde-fous OMNI_v2 indépendants.
   FileWriteString(h,StringFormat("equity=%.2f|balance=%.2f|day_loss_pct=%.2f|day_profit_pct=%.2f|positions=%d|streak=%d|zday_loss=%.2f|zday_profit=%.2f|zstreak=%d",
      eq,bal,GetDailyLossPercent(),GetDailyProfitPercent(),PositionsTotal(),g_closedStreak,
      ZX_ZoneDayLossPct(),ZX_ZoneDayProfitPct(),ZX_ZoneLossStreak()));
   FileClose(h);
}

// Journal zone DÉDIÉ (ZONE_EVENTS.csv), écrit INCONDITIONNELLEMENT (bypass EnableCSVJournal qui est
// désactivé sur les charts). Confirme la pose d'ordre ET restaure la mesure (ingéré par omni-strategy).
void ZX_Event(string reason,string setup_id,int dir,double entry,double sl,double tp,double lot)
{
   int h=FileOpen("ZONE_EVENTS.csv",FILE_READ|FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE) return;
   FileSeek(h,0,SEEK_END);
   FileWriteString(h,StringFormat("%s;%s;%s;%d;%s;%s;%s;%.2f;%s\n",
      TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),g_symbol,reason,dir,
      DoubleToString(entry,_Digits),DoubleToString(sl,_Digits),DoubleToString(tp,_Digits),lot,setup_id));
   FileClose(h);
}

//--- une ligne de POI parsée ---
struct ZXPoi { string setup_id; string key; int dir; double entry; double sl; double tp; double risk_pct; bool armed; string block; };

string ZX_field(string line,string key)
{
   string pfx=key+"=";
   int p=StringFind(line,pfx); if(p<0) return "";
   int start=p+StringLen(pfx);
   int end=StringFind(line,"|",start); if(end<0) end=StringLen(line);
   return StringSubstr(line,start,end-start);
}

// Clé STABLE et COURTE dérivée du setup_id (hash djb2 -> 8 hex). MÊME clé stockée dans le comment et
// recherchée -> dedup/annulation fiables (le setup_id complet dépasse la limite de comment MT5).
string ZX_key(string sid)
{
   ulong h=5381;
   for(int i=0;i<StringLen(sid);i++) h=((h<<5)+h)+(ulong)StringGetCharacter(sid,i);
   return "ZL:"+StringFormat("%08X",(uint)(h & 0xFFFFFFFF));
}

// Magic ZONE par symbole, namespace 3e9 DISTINCT des EA legacy (2e9) → les ordres zone et legacy ne se
// gèrent JAMAIS mutuellement. La GESTION (annuler/compter) se fait par commentaire "ZL:" + symbole (robuste
// aux anciens ordres) ; le magic ne sert qu'à l'attribution.
ulong ZX_Magic(string sym)
{
   ulong h=5381;
   for(int i=0;i<StringLen(sym);i++) h=((h<<5)+h)+(ulong)StringGetCharacter(sym,i);
   return 3000000000 + (h % 1000000000);
}

// Journal ZONE_EVENTS.csv pour un SYMBOLE quelconque (digits du symbole) — flux « trade exécuté » côté Python.
void ZX_EventSym(string sym,string reason,string setup_id,int dir,double entry,double sl,double tp,double lot)
{
   int h=FileOpen("ZONE_EVENTS.csv",FILE_READ|FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE) return;
   FileSeek(h,0,SEEK_END);
   int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
   FileWriteString(h,StringFormat("%s;%s;%s;%d;%s;%s;%s;%.2f;%s\n",
      TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),sym,reason,dir,
      DoubleToString(entry,dg),DoubleToString(sl,dg),DoubleToString(tp,dg),lot,setup_id));
   FileClose(h);
}

// Lit POI_<sym>.txt ; -1 si la LECTURE a ÉCHOUÉ (fichier absent/verrouillé) -> distinct du feed vide.
int ZX_ReadPoiFor(string sym,ZXPoi &out[])
{
   string fn=StringFormat("POI_%s.txt",sym);
   int h=FileOpen(fn,FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return -1;   // échec de lecture : NE PAS réconcilier (sinon on annule à tort)
   int n=0;
   while(!FileIsEnding(h))
   {
      string line=FileReadString(h);
      if(StringLen(line)<8 || StringFind(line,"setup_id=")<0) continue;
      ZXPoi z;
      z.setup_id=ZX_field(line,"setup_id");
      z.key=ZX_key(z.setup_id);
      z.dir=(ZX_field(line,"dir")=="long")?1:-1;
      z.entry=StringToDouble(ZX_field(line,"entry"));
      z.sl=StringToDouble(ZX_field(line,"sl"));
      z.tp=StringToDouble(ZX_field(line,"tp"));
      z.risk_pct=StringToDouble(ZX_field(line,"risk_pct"));
      z.armed=(ZX_field(line,"armed")=="1");
      z.block=ZX_field(line,"block");
      ArrayResize(out,n+1); out[n]=z; n++;
   }
   FileClose(h);
   return n;
}

//--- un ordre limite zone (comment==key) existe-t-il déjà pour CE symbole ? (gestion par commentaire) ---
bool ZX_HasPendingSym(string sym,string key)
{
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(OrderGetString(ORDER_SYMBOL)!=sym) continue;
      if(OrderGetString(ORDER_COMMENT)==key) return true;
   }
   return false;
}

//--- positions zone ("ZL:") ouvertes sur CE symbole (cap d'exposition par symbole) ---
int ZX_CountZonePosSym(string sym)
{
   int c=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=sym) continue;
      if(StringFind(PositionGetString(POSITION_COMMENT),"ZL:")==0) c++;
   }
   return c;
}

//--- une POSITION zone portant ce commentaire (z.key) existe-t-elle déjà sur ce symbole ? DÉDUP PAR ZONE (finding #2) :
//    sans ça, une fois le pending REMPLI (il quitte OrdersTotal), l'EA re-poserait le même z.key à chaque tick tant
//    que le POI reste armé (le fill n'est PAS une clôture) → jusqu'à N positions et N× le risque sur UNE zone. ---
bool ZX_HasZonePosKey(string sym,string key)
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=sym) continue;
      if(PositionGetString(POSITION_COMMENT)==key) return true;
   }
   return false;
}

//--- ce chart doit-il JOURNALISER (ENTER/EXIT) ce symbole ? (finding #6 : évite le double-log inter-charts, race TOCTOU).
//    Le maître BTCUSDm possède BTC + tous les non-crypto ; chaque autre chart possède son g_symbol ; ETH = son chart. ---
bool ZX_OwnsSymbol(string sym)
{
   if(sym==g_symbol) return true;
   if(g_symbol=="BTCUSDm" && sym!="ETHUSDm") return true;
   return false;
}

//--- annule TOUS les ordres limites zone ("ZL:") de TOUS les symboles (halt / garde / kill-switch) ---
void ZX_CancelAllZonePending()
{
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(StringFind(OrderGetString(ORDER_COMMENT),"ZL:")==0) trade.OrderDelete(tk);
   }
}

//--- lot à risque PLAT (RiskPercentBase) pour un SYMBOLE quelconque. Invariant : perte au SL == %risque ;
//    si le lot cible < lot min, on NE trade PAS (jamais de boost au lot min qui dépasserait le risque). ---
double ZX_FlatLotSym(string sym,double R)
{
   double tickVal=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_VALUE);
   double tickSize=SymbolInfoDouble(sym,SYMBOL_TRADE_TICK_SIZE);
   if(tickVal<=0.0 || tickSize<=0.0 || R<=0.0) return 0.0;
   double riskAmt=AccountInfoDouble(ACCOUNT_EQUITY)*RiskPercentBase/100.0;
   double lossPerLot=(R/tickSize)*tickVal;               // perte, en devise du compte, pour 1.0 lot au SL
   if(lossPerLot<=0.0) return 0.0;
   double lot=riskAmt/lossPerLot;
   // IA SIZING défensif SEULEMENT : AI_RISK peut RÉDUIRE le lot (régime dangereux), jamais l'augmenter (plafond 1.0).
   double aiMult=AIRiskMultiplier(); if(aiMult>1.0) aiMult=1.0; if(aiMult<0.1) aiMult=0.1;
   lot*=aiMult;
   double step=SymbolInfoDouble(sym,SYMBOL_VOLUME_STEP);
   double minLot=SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN);
   double maxLot=SymbolInfoDouble(sym,SYMBOL_VOLUME_MAX);
   if(step>0.0) lot=MathFloor(lot/step)*step;
   if(lot<minLot) return 0.0;                            // trop petit pour le risque cible -> pas de trade
   if(maxLot>0.0 && lot>maxLot) lot=maxLot;
   return lot;
}

//--- garde-fous compte (double garde EA) : retourne "" si OK, sinon un code BLOCK_* ---
string ZX_GuardReason()
{
   // OMNI_v2 : garde-fous sur les trades ZONE UNIQUEMENT (les pertes legacy ne bloquent JAMAIS v2).
   if(ZX_ZoneDayLossPct()   >= MaxDailyLossPercent)  return "BLOCK_DAILY_LOSS";
   if(StopWinDailyPct>0.0 && ZX_ZoneDayProfitPct() >= StopWinDailyPct) return "BLOCK_DAILY_TARGET";
   if(UseConsecutiveLossStop && ZX_ZoneLossStreak() >= 3) return "BLOCK_LOSS_STREAK";
   return "";
}

// Interrupteur de PRISE D'ORDRE via fichier Common ZONE_LIVE.txt (contient "1" = live démo). Absent/0 =
// DRY-RUN (défaut sûr). Découplé des inputs persistés par chart → bascule sans restart, sans lutte de persistance.
bool ZX_LiveEnabled()
{
   int h=FileOpen("ZONE_LIVE.txt",FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return false;
   string s=FileReadString(h); FileClose(h);
   return (StringToInteger(s)==1);
}

//--- synchronise les ordres limites zone d'UN symbole (pose/annule d'après POI_<sym>.txt) ---
void ZX_SyncOrdersForSym(string sym)
{
   ZXPoi pois[];
   int n=ZX_ReadPoiFor(sym,pois);
   if(n<0) return;   // lecture échouée (collision os.replace) : ne rien réconcilier ce tick pour ce symbole

   // 1) annuler les pending zone de CE symbole dont la clé n'est plus armée/non bloquée dans le feed
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(OrderGetString(ORDER_SYMBOL)!=sym) continue;
      string cmt=OrderGetString(ORDER_COMMENT);
      if(StringFind(cmt,"ZL:")!=0) continue;   // pas un ordre zone (on ne touche jamais aux ordres legacy)
      bool keep=false;
      for(int k=0;k<n;k++)
         if(pois[k].armed && pois[k].block=="" && pois[k].key==cmt){ keep=true; break; }
      if(!keep) trade.OrderDelete(tk);
   }

   // 2) poser un ordre limite par setup armé non bloqué et non déjà présent
   for(int k=0;k<n;k++)
   {
      ZXPoi z=pois[k];
      if(!z.armed || z.block!="") continue;
      if(ZX_HasPendingSym(sym,z.key)) continue;
      if(ZX_HasZonePosKey(sym,z.key)) continue;          // #2 : DÉJÀ une position sur cette zone → ne PAS re-poser (anti N× risque)
      if(ZX_CountZonePosSym(sym) >= MeasureMaxPositionsPerSymbol) continue;

      double R=MathAbs(z.entry-z.sl); if(R<=0) continue;
      string flk="ZFL."+z.key;                           // #7 : latch d'émission des échecs/non-dimensionnés (sinon 1 event/tick)
      double lot=ZX_FlatLotSym(sym,R);                   // risque PLAT RiskPercentBase, par symbole
      if(lot<=0.0)
      {
         if(!GlobalVariableCheck(flk)){ GlobalVariableSet(flk,1); ZX_EventSym(sym,"LOT_OR_MARGIN",z.setup_id,z.dir,z.entry,z.sl,z.tp,0); }
         continue;
      }
      int digits=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
      double entry=NormalizeDouble(z.entry,digits), sl=NormalizeDouble(z.sl,digits), tp=NormalizeDouble(z.tp,digits);
      trade.SetExpertMagicNumber(ZX_Magic(sym));          // magic zone distinct (par symbole)
      // Type d'ordre AUTO selon la position de l'entrée vs le marché : LIMIT (repli) ou STOP (cassure).
      double mkt=(z.dir==1)?SymbolInfoDouble(sym,SYMBOL_ASK):SymbolInfoDouble(sym,SYMBOL_BID);
      if(mkt<=0.0) mkt=entry;                             // pas de quote (marché fermé) → défaut limite
      bool ok; string otype;
      if(z.dir==1)
      {
         if(entry<=mkt){ ok=trade.BuyLimit(lot,entry,sym,sl,tp,ORDER_TIME_GTC,0,z.key); otype="BUY_LIMIT"; }
         else          { ok=trade.BuyStop (lot,entry,sym,sl,tp,ORDER_TIME_GTC,0,z.key); otype="BUY_STOP";  }
      }
      else
      {
         if(entry>=mkt){ ok=trade.SellLimit(lot,entry,sym,sl,tp,ORDER_TIME_GTC,0,z.key); otype="SELL_LIMIT"; }
         else          { ok=trade.SellStop (lot,entry,sym,sl,tp,ORDER_TIME_GTC,0,z.key); otype="SELL_STOP";  }
      }
      if(!ok)
      {
         if(!GlobalVariableCheck(flk)){ GlobalVariableSet(flk,1); ZX_EventSym(sym,"ZONE_PENDING_FAIL_"+IntegerToString((int)trade.ResultRetcode()),z.setup_id,z.dir,entry,sl,tp,lot); }
      }
      else { GlobalVariableDel(flk); ZX_EventSym(sym,"ZONE_PENDING_"+otype,z.setup_id,z.dir,entry,sl,tp,lot); }
   }
}

//--- pose/synchronise TOUS les instruments (Stage 2). Chart MAÎTRE (BTCUSDm) exécute BTC + tous les non-crypto ;
//    les autres charts zone n'exécutent QUE leur propre symbole (chaque symbole traité par exactement 1 chart). ---
void ZX_SyncOrders()
{
   // dry-run (défaut) / compte réel bloqué : AUCUNE opération d'ordre (ni pose ni annulation) — contrat respecté
   if(DiagnosticOnly || IsRealAccountBlocked() || !ZX_LiveEnabled()) return;

   // halt global (Global-SL) OU garde compte (perte jour / streak / DD / target) : annuler TOUT, ne rien poser
   string guard=ZX_GuardReason();
   if(GlobalHalted() || guard!=""){ if(guard!="") LogRow(guard,0,0,0,0,0,0,0,0); ZX_CancelAllZonePending(); return; }

   if(g_symbol=="BTCUSDm")
   {
      ZX_SyncOrdersForSym("BTCUSDm");
      string arr[]; int m=StringSplit(ZX_ExtraSymbols(),',',arr);
      for(int i=0;i<m;i++)
      {
         string s=arr[i]; StringTrimLeft(s); StringTrimRight(s);
         if(s=="" || s=="DXY" || s=="BTCUSDm" || s=="ETHUSDm") continue;   // DXY=macro (pas tradé) ; ETH géré par son chart
         ZX_SyncOrdersForSym(s);
      }
   }
   else
   {
      ZX_SyncOrdersForSym(g_symbol);
   }
}

//--- log ENTER une fois par position zone ("ZL:") ouverte, TOUS symboles → flux « TRADE EXÉCUTÉ » (Python) ---
void ZX_LogFills()
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(StringFind(PositionGetString(POSITION_COMMENT),"ZL:")<0) continue;   // seulement les positions zone
      string psym=PositionGetString(POSITION_SYMBOL);
      if(!ZX_OwnsSymbol(psym)) continue;                 // #6 : seul le chart PROPRIÉTAIRE journalise (pas de double-log inter-charts)
      // POSITION_IDENTIFIER = INVARIANT (le ticket peut changer sur swap/overnight crypto) → clé de jointure canonique.
      long pid=PositionGetInteger(POSITION_IDENTIFIER);
      string key="ZLOG."+IntegerToString(pid);
      if(GlobalVariableCheck(key)) continue;
      GlobalVariableSet(key,1);
      int dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)?1:-1;
      // setup_id du champ = POSITION_IDENTIFIER → jointure ENTER↔EXIT côté Python (ledger omni_trades).
      ZX_EventSym(psym,(dir==1?"ENTER_BUY":"ENTER_SELL"),IntegerToString(pid),dir,
                  PositionGetDouble(POSITION_PRICE_OPEN),PositionGetDouble(POSITION_SL),
                  PositionGetDouble(POSITION_TP),PositionGetDouble(POSITION_VOLUME));
   }
}

//--- log EXIT une fois par position zone CLÔTURÉE (magic [3e9,4e9)) → flux « TRADE CLÔTURÉ (réel) » + mesure ---
//    Convention ZONE_EVENTS pour un EXIT : prix de SORTIE dans le champ `entry`, PROFIT (net) dans le champ `lot`.
void ZX_LogCloses()
{
   if(!HistorySelect(TimeCurrent()-3*24*3600,TimeCurrent()+60)) return;   // fenêtre 3 jours (les sorties sont récentes)
   int tot=HistoryDealsTotal();
   for(int i=tot-1;i>=0;i--)
   {
      ulong tk=HistoryDealGetTicket(i); if(tk==0) continue;
      if(!ZX_IsZoneMagic((ulong)HistoryDealGetInteger(tk,DEAL_MAGIC))) continue;
      if(HistoryDealGetInteger(tk,DEAL_ENTRY)!=DEAL_ENTRY_OUT) continue;   // sorties uniquement
      string psym=HistoryDealGetString(tk,DEAL_SYMBOL);
      if(!ZX_OwnsSymbol(psym)) continue;                 // #6 : seul le chart PROPRIÉTAIRE journalise (pas de double EXIT)
      long posid=(long)HistoryDealGetInteger(tk,DEAL_POSITION_ID);
      string gk="ZCLOSE."+IntegerToString(posid);
      if(GlobalVariableCheck(gk)) continue;
      GlobalVariableSet(gk,1);
      long dr=HistoryDealGetInteger(tk,DEAL_REASON);
      string reason=(dr==DEAL_REASON_TP)?"EXIT_TP":((dr==DEAL_REASON_SL)?"EXIT_SL":"EXIT_OTHER");
      int dir=(HistoryDealGetInteger(tk,DEAL_TYPE)==DEAL_TYPE_SELL)?1:-1;   // deal de sortie opposé → sens de la position
      double profit=HistoryDealGetDouble(tk,DEAL_PROFIT)+HistoryDealGetDouble(tk,DEAL_SWAP)+HistoryDealGetDouble(tk,DEAL_COMMISSION);
      double exitP=HistoryDealGetDouble(tk,DEAL_PRICE);
      ZX_EventSym(psym,reason,IntegerToString(posid),dir,exitP,0.0,0.0,profit);
   }
}

//--- point d'entrée appelé depuis OnTick quand UseZoneFeed=true ---
void OmniZoneExec_OnTick()
{
   ZX_ExportBars();                       // gated sur nouvelle bougie (déjà léger)
   ZX_SyncOrders();                       // à chaque tick : réactivité des ordres
   ZX_LogFills();                         // à chaque tick : positions ouvertes (léger, pas de HistorySelect)
   // Scans HistorySelect lourds (ACCT zone-only + capture des clôtures) : au plus 1×/15s (perf 24/7).
   if(TimeCurrent()-g_zx_lastHeavy>=15)
   {
      g_zx_lastHeavy=TimeCurrent();
      ZX_ExportAcct();
      ZX_LogCloses();
   }
}

#endif // OMNI_ZONE_EXEC_MQH
