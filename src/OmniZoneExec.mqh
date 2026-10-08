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
datetime g_zx_lastD1=0, g_zx_lastH4=0, g_zx_lastH1=0, g_zx_lastM15=0, g_zx_lastM1=0;
datetime g_zx_lastCatchUp=0; // LOT 6 : throttle du rattrapage d'export (balayage des fichiers périmés)
datetime g_zx_lastHeavy=0;   // throttle des scans HistorySelect lourds (ACCT + clôtures) : au plus 1×/15s
datetime g_zx_lastLatchPrune=0;

string ZX_MasterHeartbeatKey(){ return "ZX.MASTER.HEARTBEAT"; }

bool ZX_ListContains(string csv,string sym)
{
   string arr[];
   int n=StringSplit(csv,',',arr);
   for(int i=0;i<n;i++)
   {
      StringTrimLeft(arr[i]); StringTrimRight(arr[i]);
      if(arr[i]==sym) return true;
   }
   return false;
}

bool ZX_MasterCovers(string sym){ return ZX_ListContains(ZX_ExtraSymbols(),sym) && sym!="DXY"; }
bool ZX_IsMasterChart(){ return (g_symbol=="BTCUSDm"); }
bool ZX_MasterActive()
{
   if(ZX_IsMasterChart()) return true;
   if(!GlobalVariableCheck(ZX_MasterHeartbeatKey())) return false;
   return ((long)TimeGMT()-(long)GlobalVariableGet(ZX_MasterHeartbeatKey()) <= 30);
}

bool ZX_OwnsExecution(string sym)
{
   // Un seul écrivain pour les ordres et le journal. Si le maître est absent, on s'arrête
   // proprement au lieu de laisser plusieurs charts prendre la main en même temps.
   return ZX_IsMasterChart() && ZX_MasterCovers(sym);
}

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

double ZX_ZoneFloatingPnL()
{
   double pnl=0.0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(!ZX_IsZoneMagic((ulong)PositionGetInteger(POSITION_MAGIC))) continue;
      pnl+=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP);
   }
   return pnl;
}

double ZX_ZoneRiskBase()
{
   double bal=AccountInfoDouble(ACCOUNT_BALANCE);
   if(bal>0.0) return bal;
   return AccountInfoDouble(ACCOUNT_EQUITY);
}

double ZX_ZoneDayLossPct()   // perte du jour (valeur positive) en % de l'equity ; 0 si gain
{
   double pnl=ZX_ZoneDayPnL()+ZX_ZoneFloatingPnL(), base=ZX_ZoneRiskBase();
   return (pnl<0.0 && base>0.0) ? (-pnl/base*100.0) : 0.0;
}
double ZX_ZoneDayProfitPct()
{
   // L'objectif quotidien porte sur le gain réalisé. Un pic flottant transitoire
   // ne doit pas verrouiller la journée ; la perte conserve, elle, le flottant.
   double pnl=ZX_ZoneDayPnL(), base=ZX_ZoneRiskBase();
   return (pnl>0.0 && base>0.0) ? (pnl/base*100.0) : 0.0;
}
// Pertes ZONE consécutives de la SÉANCE EN COURS (deals de sortie, du + récent au + ancien).
//
// IMPASSE DU 21/07 (corrigée ici) : le compteur regardait 7 JOURS et ne retombait à zéro que sur un
// trade GAGNANT — or, une fois la garde armée, plus aucun trade ne pouvait avoir lieu : le système
// est resté figé 3 h 22 avec 21 zones prêtes et 0 ordre, sans possibilité de repartir seul.
// Les cours parlent d'un « arrêt de SÉANCE après 3 pertes consécutives » (anti-tilt), pas d'un arrêt
// définitif : on ne compte donc que la séance en cours, et la séance suivante repart naturellement.
// Reprise manuelle possible : le fichier Common SESSION_RESUME.txt porte l'heure GMT à partir de
// laquelle on ignore les pertes antérieures (écrit depuis Telegram).
datetime ZX_SessionStart()
{
   datetime now=TimeGMT();
   datetime day=now-(now%86400);                        // minuit GMT = début de séance
   // Reprise explicite demandée depuis Telegram : elle prime si elle est plus récente.
   int h=FileOpen("SESSION_RESUME.txt",FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h!=INVALID_HANDLE)
   {
      string s=FileReadString(h); FileClose(h);
      datetime r=(datetime)StringToInteger(s);
      if(r>day && r<=now) day=r;
   }
   return day;
}

int ZX_ZoneLossStreak()
{
   datetime from=ZX_SessionStart();
   if(!HistorySelect(from,TimeCurrent()+60)) return 0;
   int streak=0;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
   {
      ulong tk=HistoryDealGetTicket(i); if(tk==0) continue;
      if(!ZX_IsZoneMagic((ulong)HistoryDealGetInteger(tk,DEAL_MAGIC))) continue;
      if(HistoryDealGetInteger(tk,DEAL_ENTRY)!=DEAL_ENTRY_OUT) continue;
      if((datetime)HistoryDealGetInteger(tk,DEAL_TIME)<from) break;   // séance précédente : on s'arrête
      double p=HistoryDealGetDouble(tk,DEAL_PROFIT)+HistoryDealGetDouble(tk,DEAL_SWAP)+HistoryDealGetDouble(tk,DEAL_COMMISSION);
      if(p<0.0) streak++; else break;
   }
   return streak;
}

// ===== LOT 6 (2026-07-20) — SUIVI DES EXPORTS (rattrapage) =========================================
// Mémoire (en RAM, par instance d'EA) de la DERNIÈRE bougie close réellement écrite dans
// BARS_<SYM>_<TF>.csv. Sert au RATTRAPAGE : jusqu'ici l'export n'avait lieu qu'à la NAISSANCE d'une
// bougie du CHART MAÎTRE ; si un symbole n'avait pas encore son historique à cet instant précis
// (iTime<=0) il était sauté SANS reprise → fichier périmé pendant des heures (mesure du 20/07 :
// 8 symboles /16 en « H1 périmé », ETHUSDm mort > 3 h). Perdre cette mémoire au redémarrage est
// SANS DANGER : un état vide déclenche un ré-export immédiat (c'est même le comportement voulu).
string   g_zx_expKey[];    // "H1|EURUSDm"
datetime g_zx_expVal[];    // bougie close exportée pour cette clé

int ZX_ExpIdx(string key)
{
   for(int i=ArraySize(g_zx_expKey)-1;i>=0;i--) if(g_zx_expKey[i]==key) return i;
   return -1;
}

void ZX_ExpMark(string sym,string tfName,datetime bt)
{
   string key=tfName+"|"+sym;
   int i=ZX_ExpIdx(key);
   if(i<0)
   {
      i=ArraySize(g_zx_expKey);
      ArrayResize(g_zx_expKey,i+1); ArrayResize(g_zx_expVal,i+1);
      g_zx_expKey[i]=key;
   }
   g_zx_expVal[i]=bt;
}

datetime ZX_ExpLast(string sym,string tfName)
{
   int i=ZX_ExpIdx(tfName+"|"+sym);
   return (i<0)?(datetime)0:g_zx_expVal[i];
}

//--- écrit les N dernières bougies CLÔTURÉES d'un TF (d'un SYMBOLE quelconque) dans BARS_<SYM>_<TF>.csv (Common) ---
//    ÉCRITURE ATOMIQUE (LOT 6) : on écrit un .tmp puis FileMove le substitue d'un coup. Sans ça le
//    cerveau Python peut lire le fichier PENDANT le truncate-then-write et voir une série tronquée
//    (même correctif que TG_ExportPositions).
void ZX_ExportTF(string sym,ENUM_TIMEFRAMES tf,string tfName,int nbars)
{
   int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);   // digits DU SYMBOLE (pas du chart)
   string fn=StringFormat("BARS_%s_%s.csv",sym,tfName);
   string tmp=StringFormat("BARS_%s_%s.tmp",sym,tfName);
   int h=FileOpen(tmp,FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return;
   FileWriteString(h,"ts;open;high;low;close;volume\n");
   datetime newest=0;
   for(int s=nbars; s>=1; s--)   // shift nbars..1 = bougies closes, de la plus ancienne à la plus récente
   {
      datetime bt=iTime(sym,tf,s);
      if(bt<=0) continue;
      if(bt>newest) newest=bt;
      long ms=(long)bt*1000;
      string line=StringFormat("%I64d;%s;%s;%s;%s;%.0f\n",ms,
         DoubleToString(iOpen(sym,tf,s),dg), DoubleToString(iHigh(sym,tf,s),dg),
         DoubleToString(iLow(sym,tf,s),dg),  DoubleToString(iClose(sym,tf,s),dg),
         (double)iTickVolume(sym,tf,s));
      FileWriteString(h,line);
   }
   FileClose(h);
   if(newest<=0){ FileDelete(tmp,FILE_COMMON); return; }   // rien d'exploitable : on NE remplace PAS le fichier en place
   if(FileMove(tmp,FILE_COMMON,fn,FILE_COMMON|FILE_REWRITE))
      ZX_ExpMark(sym,tfName,newest);
}

// Liste des instruments à exporter EN PLUS du chart (les 11 + indices + DXY macro). Constante (pas un input :
// évite le piège de persistance d'input par chart). L'EXÉCUTION reste chart-par-chart ; ici c'est LECTURE SEULE
// (le cerveau Python voit ainsi les 16 pour SIGNALER/mesurer, même si l'EA n'est attaché qu'à BTC/ETH).
string ZX_ExtraSymbols()
{
   // 20/07 : USDSGDm retiré (demande utilisateur) et remplacé par le pétrole WTI. Si le broker ne
   // cote pas USOILm, l'export saute proprement (ZX_ExportTF ignore un symbole sans historique) et
   // il n'y aura simplement pas de BARS_USOILm_*.csv → c'est notre test d'existence.
   // 23/07 : ajout d'instruments (demande utilisateur). MÊME test d'existence que USOILm : un nom
   // qu'Exness ne cote pas est SAUTÉ proprement (iTime<=0 → pas de BARS_<sym>_*.csv), rien ne casse.
   // Noms Exness CONFIRMÉS par le broker (BARS exportés) : UK100m/STOXX50m/XPTUSDm/USDCNHm/HK50m/
   // EURGBPm/EURJPYm, puis DE30m (Allemagne/DAX) + FR40m (France) confirmés par l'utilisateur.
   // (GER40m/FRA40m/CN50m testés puis retirés : Exness ne les cote pas ; la Chine n'existe pas ici.)
   return "EURUSDm,GBPUSDm,USDJPYm,AUDUSDm,NZDUSDm,USDCADm,USDCHFm,USOILm,UKOILm,XNGUSDm,"
          "XAUUSDm,XAGUSDm,BTCUSDm,ETHUSDm,USTECm,US500m,JP225m,AUS200m,"
          "UK100m,STOXX50m,XPTUSDm,USDCNHm,HK50m,EURGBPm,EURJPYm,DE30m,FR40m,"
          "DXY";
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
      if(iTime(sym,tf,1)<=0) continue;             // historique pas (encore) dispo → le RATTRAPAGE (ZX_CatchUpExports) reprendra ce symbole
      ZX_ExportTF(sym,tf,tfName,nbars);
   }
}

// ===== LOT 6 — RATTRAPAGE D'EXPORT ================================================================
// Un fichier est PÉRIMÉ quand (a) une bougie close plus récente que la dernière exportée existe ET
// (b) la dernière exportée date de plus d'une bougie de l'UT + marge. La condition (a) évite de
// réécrire en boucle le week-end / hors session (le marché n'avance pas → rien à rattraper) ;
// la condition (b) évite de doubler le chemin normal (naissance de bougie), qui reste la voie
// principale. Aucun état absent = ré-export immédiat (démarrage / nouveau symbole).
void ZX_CatchUpTF(string sym,ENUM_TIMEFRAMES tf,string tfName,int nbars,int &budget)
{
   if(budget<=0) return;
   long secs=(long)PeriodSeconds(tf);
   if(secs<=0) return;
   datetime cur=iTime(sym,tf,1);                   // dernière bougie CLOSE réellement disponible
   if(cur<=0) return;                              // pas d'historique → rien à rattraper (retenté au prochain passage)
   datetime last=ZX_ExpLast(sym,tfName);
   if(cur<=last) return;                           // le fichier porte déjà cette bougie
   long margin=(long)MathMax(60.0,(double)secs/4.0);
   if(last>0 && (long)TimeCurrent()-(long)last<=secs+margin) return;   // pas encore périmé
   ZX_ExportTF(sym,tf,tfName,nbars);
   budget--;
}

void ZX_CatchUpExports()
{
   if(TimeCurrent()-g_zx_lastCatchUp<20) return;   // throttle : au plus 1 balayage /20 s
   g_zx_lastCatchUp=TimeCurrent();
   int budget=8;                                   // au plus 8 ré-exports par balayage : la boucle OnTick reste légère
   string arr[]; int n=0;
   if(ZX_IsMasterChart()) n=StringSplit(ZX_ExtraSymbols(),',',arr);
   else { ArrayResize(arr,1); arr[0]=g_symbol; n=1; }
   for(int i=0;i<n && budget>0;i++)
   {
      string sym=arr[i]; StringTrimLeft(sym); StringTrimRight(sym);
      if(sym=="") continue;
      if(sym!=g_symbol) SymbolSelect(sym,true);
      ZX_CatchUpTF(sym,PERIOD_D1 ,"D1" ,400,budget);
      ZX_CatchUpTF(sym,PERIOD_H4 ,"H4" ,400,budget);
      ZX_CatchUpTF(sym,PERIOD_H1 ,"H1" ,400,budget);
      ZX_CatchUpTF(sym,PERIOD_M15,"M15",300,budget);
      ZX_CatchUpTF(sym,PERIOD_M1 ,"M1" ,300,budget);
   }
}

void ZX_ExportBars()
{
   datetime d1=iTime(g_symbol,PERIOD_D1,0);
   if(d1>g_zx_lastD1)
   {
      g_zx_lastD1=d1;
      ZX_ExportTF(g_symbol,PERIOD_D1,"D1",400);
      if(ZX_IsMasterChart()) ZX_ExportExtras(PERIOD_D1,"D1",400);
   }
   datetime h4=iTime(g_symbol,PERIOD_H4,0);
   if(h4>g_zx_lastH4)
   {
      g_zx_lastH4=h4;
      ZX_ExportTF(g_symbol,PERIOD_H4,"H4",400);
      if(ZX_IsMasterChart()) ZX_ExportExtras(PERIOD_H4,"H4",400);
   }
   // K4 (2026-07-20) : horizon "day" = cartographie H1. MÊME mécanisme (ZX_ExportTF/ZX_ExportExtras),
   // même cadence (déclenché par la naissance d'une bougie), même format que D1/H4/M15.
   datetime h1=iTime(g_symbol,PERIOD_H1,0);
   if(h1>g_zx_lastH1)
   {
      g_zx_lastH1=h1;
      ZX_ExportTF(g_symbol,PERIOD_H1,"H1",400);
      if(ZX_IsMasterChart()) ZX_ExportExtras(PERIOD_H1,"H1",400);
   }
   datetime m15=iTime(g_symbol,PERIOD_M15,0);
   if(m15>g_zx_lastM15)
   {
      g_zx_lastM15=m15;
      ZX_ExportTF(g_symbol,PERIOD_M15,"M15",300);
      if(ZX_IsMasterChart()) ZX_ExportExtras(PERIOD_M15,"M15",300);
   }
   // LOT 6 (2026-07-20) : export M1 — le cerveau en a besoin comme DÉCLENCHEUR du flux intraday
   // (sans lui il retombe sur M15, donc réagit avec 15 min de retard). Profondeur 300 (5 h), même
   // format et même mécanique (naissance de bougie + rattrapage) que les autres UT. Cadence
   // naturellement bornée à 1×/minute : c'est le throttle par UT.
   datetime m1=iTime(g_symbol,PERIOD_M1,0);
   if(m1>g_zx_lastM1)
   {
      g_zx_lastM1=m1;
      ZX_ExportTF(g_symbol,PERIOD_M1,"M1",300);
      if(ZX_IsMasterChart()) ZX_ExportExtras(PERIOD_M1,"M1",300);
   }
   ZX_CatchUpExports();   // LOT 6 : reprise des fichiers périmés (throttlée, budgetée)
}

//--- exporte l'état de compte pour le cerveau (informational ; les garde-fous sont aussi côté EA) ---
void ZX_ExportAcct()
{
   int h=FileOpen("ACCT.txt",FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return;
   double eq=AccountInfoDouble(ACCOUNT_EQUITY), bal=AccountInfoDouble(ACCOUNT_BALANCE);
   // Legacy (compat) + métriques ZONE-ONLY + exposition de TOUT le compte.
   int zpos=0,zpending=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk>0 && ZX_IsZoneMagic((ulong)PositionGetInteger(POSITION_MAGIC))) zpos++;
   }
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk>0 && StringFind(OrderGetString(ORDER_COMMENT),"ZL:")==0) zpending++;
   }
   bool acctUnbounded=false;
   double acctRisk=ZX_AccountExposureRiskPct(acctUnbounded);
   bool dayUnbounded=false;
   double dayCommitted=ZX_ZoneCommittedDayLossPct(dayUnbounded);
   FileWriteString(h,StringFormat("equity=%.2f|balance=%.2f|day_loss_pct=%.2f|day_profit_pct=%.2f|positions=%d|orders=%d|streak=%d|zday_loss=%.2f|zday_profit=%.2f|zstreak=%d|zpos=%d|zpending=%d|zrisk=%.4f|zfilled_risk=%.4f|zpending_risk=%.4f|zcommitted=%.4f|zday_committed=%.4f|acct_risk=%.4f|acct_filled_risk=%.4f|acct_pending_risk=%.4f|acct_committed=%.4f|acct_unbounded=%d|zdd=%.2f|day_loss_cap=%.4f|day_committed_cap=%.4f|risk_cap=%.4f",
      eq,bal,GetDailyLossPercent(),GetDailyProfitPercent(),PositionsTotal(),OrdersTotal(),g_closedStreak,
      ZX_ZoneDayLossPct(),ZX_ZoneDayProfitPct(),ZX_ZoneLossStreak(),zpos,zpending,
      ZX_ZoneExposureRiskPct(),ZX_ZoneFilledRiskPct(),ZX_ZonePendingRiskPct(),ZX_ZoneExposureRiskPct(),
      dayCommitted,acctRisk,ZX_AccountFilledRiskPct(),ZX_AccountPendingRiskPct(),acctRisk,
      (acctUnbounded || dayUnbounded)?1:0,ZX_AccountDrawdownPct(),
      ZoneMaxDailyLossPct,ZoneMaxCommittedRiskPctV2,
      MathMin(ZoneMaxAggregateRiskPct,ZoneMaxCommittedRiskPctV2)));
   FileClose(h);
}

// Journal zone DÉDIÉ (ZONE_EVENTS.csv), écrit INCONDITIONNELLEMENT (bypass EnableCSVJournal qui est
// désactivé sur les charts). Confirme la pose d'ordre ET restaure la mesure (ingéré par omni-strategy).
bool ZX_Event(string reason,string setup_id,int dir,double entry,double sl,double tp,double lot)
{
   int h=FileOpen("ZONE_EVENTS.csv",FILE_READ|FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE) return false;
   FileSeek(h,0,SEEK_END);
   FileWriteString(h,StringFormat("%s;%s;%s;%d;%s;%s;%s;%.2f;%s\n",
      TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),g_symbol,reason,dir,
      DoubleToString(entry,_Digits),DoubleToString(sl,_Digits),DoubleToString(tp,_Digits),lot,setup_id));
   FileClose(h);
   return true;
}

//--- une ligne de POI parsée ---
struct ZXPoi
{
   string setup_id;
   string key;
   string tf;              // K5 : unité de temps de CARTOGRAPHIE de la zone ("H4" swing | "H1" day | "M15" intraday)
   int dir;
   double entry;
   double sl;
   double tp;
   double risk_pct;
   bool armed;
   string block;
   long generated_ms;
   long expiry_ms;
   // LOT 4 (2026-07-20) — SCÉNARIO du plan, porté par le feed :
   //   order_kind = "limit" (scénario A, repli — comportement historique) | "stop" (scénario B, cassure)
   //   trigger    = prix de déclenchement du scénario B (0 si limit)
   // Champs ABSENTS (ancien feed) = "limit"/0 → comportement STRICTEMENT identique à avant.
   string order_kind;
   double trigger;
   // QUALITÉ du setup (20/07) : sert UNIQUEMENT de dérogation à la garde souple de rythme.
   // Champs absents = 0 → qualité inconnue → aucune dérogation (comportement prudent).
   double q100;            // note de confluence /100 calculée par le cerveau
   int    stars;           // 0..5 (0 = signal standard)
   string twin;            // setup_id du scénario JUMEAU (A↔B de la MÊME zone), vide si aucun
};

// LOT 4 — le plan est-il un STOP (scénario B, cassure) ? Tout ce qui n'est pas exactement "stop"
// (champ absent, vide, valeur inconnue) reste un LIMIT : compatibilité ascendante fail-safe.
bool ZX_IsStopKind(ZXPoi &z){ return (z.order_kind=="stop"); }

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
string ZX_HashOf(string sid)
{
   ulong h=5381;
   for(int i=0;i<StringLen(sid);i++) h=((h<<5)+h)+(ulong)StringGetCharacter(sid,i);
   return StringFormat("%08X",(uint)(h & 0xFFFFFFFF));
}

// K5 (2026-07-20) — UNITÉ DE TEMPS normalisée (A-Z0-9, 3 caractères max) : "H4" | "H1" | "M15".
// "" si inexploitable → on retombe alors sur l'ancien format de commentaire.
string ZX_TfTag(string tf)
{
   string t=tf;
   StringTrimLeft(t); StringTrimRight(t);
   StringToUpper(t);
   string tag="";
   for(int i=0;i<StringLen(t) && StringLen(tag)<3;i++)
   {
      ushort c=StringGetCharacter(t,i);
      if((c>='A' && c<='Z') || (c>='0' && c<='9')) tag+=StringSubstr(t,i,1);
      else break;
   }
   return tag;
}

// K5 — le COMMENTAIRE de l'ordre porte désormais l'horizon : "ZL:<UT>:<HASH8>" (ex "ZL:H1:1A2B3C4D",
// 14-15 caractères, très en dessous de la limite MT5 ; l'ancien format faisait 11).
// CHOIX (le plus simple et le plus sûr) : le commentaire est la seule donnée qui VOYAGE avec l'ordre
// puis la position, survit à un redémarrage du terminal et est lisible à froid depuis
// OrdersTotal()/PositionsTotal() — donc le plafond par horizon se recalcule sans état externe
// (ni GlobalVariable à réconcilier, ni fichier). Le préfixe "ZL:" est INCHANGÉ : tous les tests
// StringFind(cmt,"ZL:")==0 existants (annulation, comptage, TG, ACCT) restent vrais.
string ZX_key(string sid,string tf="")
{
   string tag=ZX_TfTag(tf);
   if(tag=="") return "ZL:"+ZX_HashOf(sid);
   return "ZL:"+tag+":"+ZX_HashOf(sid);
}

// Hash porté par un commentaire zone, QUEL QUE SOIT le format ("ZL:<HASH8>" d'avant K5 ou
// "ZL:<UT>:<HASH8>"). Sert à apparier un ordre déjà en place avec sa ligne de feed : l'appariement
// ne dépend donc pas du format → les ordres posés AVANT cette version restent reconnus (et ne sont
// pas annulés à tort au premier cycle après mise à jour).
string ZX_HashFromComment(string cmt)
{
   if(StringFind(cmt,"ZL:")!=0) return "";
   int p=StringLen(cmt);
   while(p>0 && StringGetCharacter(cmt,p-1)!=':') p--;
   return StringSubstr(cmt,p);
}

// UT portée par un commentaire zone ; "" pour un ordre d'avant K5 (aucun horizon attribué : il ne
// compte alors que dans le plafond GLOBAL par symbole, jamais dans un seau d'horizon).
string ZX_TfFromComment(string cmt)
{
   if(StringFind(cmt,"ZL:")!=0) return "";
   string rest=StringSubstr(cmt,3);
   int p=StringFind(rest,":");
   if(p<0) return "";
   return StringSubstr(rest,0,p);
}

// Deux commentaires/clés désignent-ils le MÊME setup ? (comparaison par hash, tolérante au format)
bool ZX_SameZone(string cmtA,string cmtB)
{
   string a=ZX_HashFromComment(cmtA);
   return (a!="" && a==ZX_HashFromComment(cmtB));
}

// UT déduite du zone_id ("EURUSDm:H1:FVG:demand:…") quand le champ tf= manque dans la ligne de feed.
string ZX_TfFromSetupId(string sid)
{
   int p1=StringFind(sid,":");
   if(p1<0) return "";
   int p2=StringFind(sid,":",p1+1);
   if(p2<0) return "";
   return StringSubstr(sid,p1+1,p2-p1-1);
}

long ZX_NowUtcMs()
{
   datetime now=TimeGMT();
   if(now<=0) now=TimeCurrent();
   return (long)now*1000;
}

bool ZX_PoiDataValid(ZXPoi &z)
{
   if(z.setup_id=="" || (z.dir!=1 && z.dir!=-1)) return false;
   if(z.entry<=0.0 || z.sl<=0.0 || z.tp<=0.0 || z.risk_pct<=0.0) return false;
   if(z.dir==1 && !(z.sl<z.entry && z.entry<z.tp)) return false;
   if(z.dir==-1 && !(z.tp<z.entry && z.entry<z.sl)) return false;
   long now=ZX_NowUtcMs();
   if(z.generated_ms<=0 || z.expiry_ms<=z.generated_ms || z.expiry_ms<=now) return false;
   if(z.generated_ms>now+5*60*1000) return false;
   if(ZoneFeedMaxAgeMinutes<=0) return false;
   if(now-z.generated_ms>(long)ZoneFeedMaxAgeMinutes*60*1000) return false;
   return true;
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
bool ZX_EventSym(string sym,string reason,string setup_id,int dir,double entry,double sl,double tp,double lot,
                 double riskPct=0.0,string zoneKey="")
{
   int h=FileOpen("ZONE_EVENTS.csv",FILE_READ|FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h==INVALID_HANDLE) return false;
   FileSeek(h,0,SEEK_END);
   int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
   FileWriteString(h,StringFormat("%s;%s;%s;%d;%s;%s;%s;%.2f;%s;%.4f;%s;%I64d\n",
      TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES|TIME_SECONDS),sym,reason,dir,
      DoubleToString(entry,dg),DoubleToString(sl,dg),DoubleToString(tp,dg),lot,setup_id,
      riskPct,zoneKey,ZX_NowUtcMs()));
   FileClose(h);
   return true;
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
      // K5 : horizon = champ tf= du feed ; repli sur le 2e segment du zone_id ("SYM:H1:FVG:…").
      z.tf=ZX_TfTag(ZX_field(line,"tf"));
      if(z.tf=="") z.tf=ZX_TfTag(ZX_TfFromSetupId(z.setup_id));
      z.key=ZX_key(z.setup_id,z.tf);
      string d=ZX_field(line,"dir");
      z.dir=(d=="long")?1:((d=="short")?-1:0);
      z.entry=StringToDouble(ZX_field(line,"entry"));
      z.sl=StringToDouble(ZX_field(line,"sl"));
      z.tp=StringToDouble(ZX_field(line,"tp"));
      z.risk_pct=StringToDouble(ZX_field(line,"risk_pct"));
      z.armed=(ZX_field(line,"armed")=="1");
      z.block=ZX_field(line,"block");
      z.generated_ms=(long)StringToInteger(ZX_field(line,"generated"));
      z.expiry_ms=(long)StringToInteger(ZX_field(line,"expiry"));
      // LOT 4 — scénario du plan. Normalisation minuscule ; champ absent (ancien feed) => "limit".
      string ok_=ZX_field(line,"order_kind");
      StringTrimLeft(ok_); StringTrimRight(ok_); StringToLower(ok_);
      z.order_kind=(ok_=="stop")?"stop":"limit";
      z.trigger=StringToDouble(ZX_field(line,"trigger"));
      if(z.trigger<0.0) z.trigger=0.0;
      // Le prix RÉELLEMENT posé pour un scénario B est le DÉCLENCHEMENT. On aligne donc `entry`
      // dessus AVANT toute validation : la géométrie (SL/TP), le sizing (R = |entry-SL|), la
      // tolérance de dérive et le journal restent tous cohérents avec UN seul prix — celui de
      // l'ordre. Un trigger incohérent est rejeté par ZX_PoiDataValid (fail-closed, pas de trade).
      if(z.order_kind=="stop" && z.trigger>0.0) z.entry=z.trigger;
      // QUALITÉ (dérogation au rythme). Absents = 0 = pas de dérogation.
      z.q100=StringToDouble(ZX_field(line,"q100"));
      z.stars=(int)StringToInteger(ZX_field(line,"stars"));
      z.twin=ZX_field(line,"twin");        // scénario jumeau (vide si le plan est seul)
      if(!ZX_PoiDataValid(z)) continue;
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
      // K5 : appariement par HASH (tolérant au format de commentaire) → un ordre posé avant la
      // mise à jour compte toujours comme « cette zone est déjà couverte » (pas de doublon).
      if(ZX_SameZone(OrderGetString(ORDER_COMMENT),key)) return true;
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
      if(ZX_SameZone(PositionGetString(POSITION_COMMENT),key)) return true;   // K5 : par HASH (cf. ZX_HasPendingSym)
   }
   return false;
}

//--- ce chart doit-il JOURNALISER (ENTER/EXIT) ce symbole ? (finding #6 : évite le double-log inter-charts, race TOCTOU).
//    Le maître BTCUSDm possède BTC + tous les non-crypto ; chaque autre chart possède son g_symbol ; ETH = son chart. ---
bool ZX_OwnsSymbol(string sym)
{
   return ZX_OwnsExecution(sym);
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

void ZX_CancelZonePendingForSym(string sym)
{
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(OrderGetString(ORDER_SYMBOL)!=sym) continue;
      if(StringFind(OrderGetString(ORDER_COMMENT),"ZL:")==0) trade.OrderDelete(tk);
   }
}

// Retire l'ordre en attente d'UNE zone precise (utilise pour le jumeau A/B : une idee = une position).
void ZX_CancelPendingByKey(string sym,string key,string why)
{
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(OrderGetString(ORDER_SYMBOL)!=sym) continue;
      string cmt=OrderGetString(ORDER_COMMENT);
      if(!ZX_SameZone(cmt,key)) continue;
      if(trade.OrderDelete(tk))
         ZX_EventSym(sym,"ZONE_CANCEL_"+why,cmt,0,OrderGetDouble(ORDER_PRICE_OPEN),
                     OrderGetDouble(ORDER_SL),OrderGetDouble(ORDER_TP),0);
   }
}

void ZX_EmergencyCloseAllZone(string reason)
{
   ZX_CancelAllZonePending();
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(!ZX_IsZoneMagic((ulong)PositionGetInteger(POSITION_MAGIC))) continue;
      trade.PositionClose(tk);
   }
   string latch="ZX.EMERGENCY."+reason;
   if(!GlobalVariableCheck(latch))
   {
      GlobalVariableSet(latch,(double)TimeGMT());
      Print("OMNI|ZONE_EMERGENCY|",reason);
   }
}

string ZX_SymbolBridgeKey(string sym)
{
   string s=sym;
   int n=StringLen(s),end=0;
   for(int i=0;i<n;i++)
   {
      ushort c=StringGetCharacter(s,i);
      bool ok=((c>='A' && c<='Z') || (c>='0' && c<='9'));
      if(!ok) break;
      end=i+1;
   }
   if(end>=3) return StringSubstr(s,0,end);
   return StringSubstr(s,0,MathMin(n,6));
}

double ZX_AIRiskMultiplierFor(string sym)
{
   if(!UseAIRisk) return 1.0;
   string pf="AI_RISK_"+ZX_SymbolBridgeKey(sym)+".txt";
   int h=FileOpen(pf,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) h=FileOpen(AIRiskFile,FILE_READ|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return MathMax(0.1,MathMin(AISafeMultOnFail,1.0));   // B9 fail-safe (chemin zone live) : panne -> risque REDUIT, pas plein
   bool stale=AIFileStaleH(h);
   string s=FileReadString(h); FileClose(h);
   if(stale) return MathMax(0.1,MathMin(AISafeMultOnFail,1.0));   // B9 fail-safe : fichier perime -> risque reduit
   double m=StringToDouble(s);
   if(m<0.2 || m>2.0) return MathMax(0.1,MathMin(AISafeMultOnFail,1.0));   // B9 fail-safe : valeur invalide -> risque reduit
   return MathMax(0.1,MathMin(m,1.0));                    // zone : IA défensive seulement
}

double ZX_FinalRiskPct(string sym,double feedRiskPct)
{
   if(feedRiskPct<=0.0 || ZoneRiskPercentMax<=0.0 || RiskPercentMax<=0.0) return 0.0;
   double rawRisk=feedRiskPct;
   double multiplied=rawRisk*ZX_AIRiskMultiplierFor(sym);
   double hardCap=MathMin(ZoneRiskPercentMax,RiskPercentMax);
   return MathMax(0.0,MathMin(multiplied,hardCap));       // plafond FINAL, après tous les multiplicateurs
}

double ZX_LossPerLot(string sym,int dir,double entry,double sl)
{
   double profit=0.0;
   ENUM_ORDER_TYPE typ=(dir==1)?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   if(!OrderCalcProfit(typ,sym,1.0,entry,sl,profit)) return 0.0;
   return MathAbs(profit);
}

//--- lot broker-exact. Invariant : perte au SL <= risque final ; jamais de boost au lot minimum. ---
double ZX_FlatLotSym(string sym,int dir,double entry,double sl,double finalRiskPct)
{
   if(finalRiskPct<=0.0) return 0.0;
   double lossPerLot=ZX_LossPerLot(sym,dir,entry,sl);
   if(lossPerLot<=0.0) return 0.0;
   double riskAmt=AccountInfoDouble(ACCOUNT_EQUITY)*finalRiskPct/100.0;
   double lot=riskAmt/lossPerLot;
   double step=SymbolInfoDouble(sym,SYMBOL_VOLUME_STEP);
   double minLot=SymbolInfoDouble(sym,SYMBOL_VOLUME_MIN);
   double maxLot=SymbolInfoDouble(sym,SYMBOL_VOLUME_MAX);
   if(step>0.0) lot=MathFloor(lot/step)*step;
   if(lot<minLot) return 0.0;                            // trop petit pour le risque cible -> pas de trade
   if(maxLot>0.0 && lot>maxLot) lot=maxLot;
   double margin=0.0;
   ENUM_ORDER_TYPE typ=(dir==1)?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   if(!OrderCalcMargin(typ,sym,lot,entry,margin)) return 0.0;
   if(margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)*0.90) return 0.0;
   return lot;
}

bool ZX_IsPendingType(long typ)
{
   return (typ==ORDER_TYPE_BUY_LIMIT || typ==ORDER_TYPE_SELL_LIMIT ||
           typ==ORDER_TYPE_BUY_STOP || typ==ORDER_TYPE_SELL_STOP ||
           typ==ORDER_TYPE_BUY_STOP_LIMIT || typ==ORDER_TYPE_SELL_STOP_LIMIT);
}

int ZX_OrderDirection(long typ)
{
   return (typ==ORDER_TYPE_BUY_LIMIT || typ==ORDER_TYPE_BUY_STOP ||
           typ==ORDER_TYPE_BUY_STOP_LIMIT)?1:-1;
}

double ZX_RiskPctFromMoney(double money)
{
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   return (eq>0.0)?MathMax(0.0,money)/eq*100.0:0.0;
}

double ZX_ZoneFilledRiskMoney(bool &unbounded)
{
   unbounded=false;
   double riskMoney=0.0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(!ZX_IsZoneMagic((ulong)PositionGetInteger(POSITION_MAGIC))) continue;
      string sym=PositionGetString(POSITION_SYMBOL);
      double entry=PositionGetDouble(POSITION_PRICE_OPEN), sl=PositionGetDouble(POSITION_SL);
      double volume=PositionGetDouble(POSITION_VOLUME);
      if(sl<=0.0 || volume<=0.0){ unbounded=true; continue; }
      int dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)?1:-1;
      double loss=ZX_LossPerLot(sym,dir,entry,sl);
      if(loss<=0.0){ unbounded=true; continue; }
      riskMoney+=loss*volume;
   }
   return riskMoney;
}

double ZX_ZonePendingRiskMoney(bool &unbounded)
{
   unbounded=false;
   double riskMoney=0.0;
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(StringFind(OrderGetString(ORDER_COMMENT),"ZL:")!=0) continue;
      long typ=OrderGetInteger(ORDER_TYPE); if(!ZX_IsPendingType(typ)) continue;
      string sym=OrderGetString(ORDER_SYMBOL);
      double entry=OrderGetDouble(ORDER_PRICE_OPEN), sl=OrderGetDouble(ORDER_SL);
      double volume=OrderGetDouble(ORDER_VOLUME_CURRENT);
      if(sl<=0.0 || volume<=0.0){ unbounded=true; continue; }
      double loss=ZX_LossPerLot(sym,ZX_OrderDirection(typ),entry,sl);
      if(loss<=0.0){ unbounded=true; continue; }
      riskMoney+=loss*volume;
   }
   return riskMoney;
}

double ZX_AccountFilledRiskMoney(bool &unbounded)
{
   unbounded=false;
   double riskMoney=0.0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      string sym=PositionGetString(POSITION_SYMBOL);
      double entry=PositionGetDouble(POSITION_PRICE_OPEN), sl=PositionGetDouble(POSITION_SL);
      double volume=PositionGetDouble(POSITION_VOLUME);
      if(sl<=0.0 || volume<=0.0){ unbounded=true; continue; }
      int dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)?1:-1;
      double loss=ZX_LossPerLot(sym,dir,entry,sl);
      if(loss<=0.0){ unbounded=true; continue; }
      riskMoney+=loss*volume;
   }
   return riskMoney;
}

double ZX_AccountPendingRiskMoney(bool &unbounded)
{
   unbounded=false;
   double riskMoney=0.0;
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      long typ=OrderGetInteger(ORDER_TYPE); if(!ZX_IsPendingType(typ)) continue;
      string sym=OrderGetString(ORDER_SYMBOL);
      double entry=OrderGetDouble(ORDER_PRICE_OPEN), sl=OrderGetDouble(ORDER_SL);
      double volume=OrderGetDouble(ORDER_VOLUME_CURRENT);
      if(sl<=0.0 || volume<=0.0){ unbounded=true; continue; }
      double loss=ZX_LossPerLot(sym,ZX_OrderDirection(typ),entry,sl);
      if(loss<=0.0){ unbounded=true; continue; }
      riskMoney+=loss*volume;
   }
   return riskMoney;
}

double ZX_ZoneFilledRiskPct()
{
   bool unbounded=false;
   return ZX_RiskPctFromMoney(ZX_ZoneFilledRiskMoney(unbounded));
}

double ZX_ZonePendingRiskPct()
{
   bool unbounded=false;
   return ZX_RiskPctFromMoney(ZX_ZonePendingRiskMoney(unbounded));
}

// Risque engagé = positions déjà remplies + ordres prêts à se déclencher.
double ZX_ZoneExposureRiskPct()
{
   bool uf=false,up=false;
   return ZX_RiskPctFromMoney(ZX_ZoneFilledRiskMoney(uf)+ZX_ZonePendingRiskMoney(up));
}

double ZX_AccountFilledRiskPct()
{
   bool unbounded=false;
   return ZX_RiskPctFromMoney(ZX_AccountFilledRiskMoney(unbounded));
}

double ZX_AccountPendingRiskPct()
{
   bool unbounded=false;
   return ZX_RiskPctFromMoney(ZX_AccountPendingRiskMoney(unbounded));
}

// Risque engagé de TOUT le compte. Une position ou un ordre sans SL rend l'exposition non bornée.
double ZX_AccountExposureRiskPct(bool &unbounded)
{
   bool uf=false,up=false;
   double money=ZX_AccountFilledRiskMoney(uf)+ZX_AccountPendingRiskMoney(up);
   unbounded=(uf || up);
   return ZX_RiskPctFromMoney(money);
}

// Perte maximale de la journée si toutes les expositions zone restantes touchent leur SL.
// Les gains déjà réalisés compensent ce budget ; les pertes déjà réalisées le consomment.
double ZX_ZoneCommittedDayLossPct(bool &unbounded)
{
   bool uf=false,up=false;
   double committed=ZX_ZoneFilledRiskMoney(uf)+ZX_ZonePendingRiskMoney(up)-ZX_ZoneDayPnL();
   unbounded=(uf || up);
   double base=ZX_ZoneRiskBase();
   return (base>0.0)?MathMax(0.0,committed)/base*100.0:0.0;
}

int ZX_CountZoneExposureSym(string sym)
{
   int c=ZX_CountZonePosSym(sym);
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(OrderGetString(ORDER_SYMBOL)==sym && StringFind(OrderGetString(ORDER_COMMENT),"ZL:")==0) c++;
   }
   return c;
}

//--- K5 : exposition zone (positions + pending "ZL:") d'UN symbole sur UNE unité de temps.
//    Trois flux exécutés en parallèle sur le même symbole (H4 swing / H1 day / M15 intraday) : le
//    plafond de simultanéité se compte PAR HORIZON, l'UT étant lue dans le commentaire de l'ordre.
//    Un ordre d'avant K5 (commentaire sans UT) ne tombe dans AUCUN seau : il reste compté par
//    ZX_CountZoneExposureSym (plafond global), jamais deux fois.
int ZX_CountZoneExposureSymTF(string sym,string tf)
{
   string tag=ZX_TfTag(tf);
   if(tag=="") return 0;                    // horizon inconnu → seul le plafond global s'applique
   int c=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=sym) continue;
      if(ZX_TfFromComment(PositionGetString(POSITION_COMMENT))==tag) c++;
   }
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(OrderGetString(ORDER_SYMBOL)!=sym) continue;
      if(ZX_TfFromComment(OrderGetString(ORDER_COMMENT))==tag) c++;
   }
   return c;
}

int ZX_ZoneEntriesLastHour()
{
   datetime now=TimeCurrent();
   if(!HistorySelect(now-3600,now+60)) return 0;
   int c=0;
   for(int i=0;i<HistoryDealsTotal();i++)
   {
      ulong tk=HistoryDealGetTicket(i); if(tk==0) continue;
      if(!ZX_IsZoneMagic((ulong)HistoryDealGetInteger(tk,DEAL_MAGIC))) continue;
      long e=HistoryDealGetInteger(tk,DEAL_ENTRY);
      if(e==DEAL_ENTRY_IN || e==DEAL_ENTRY_INOUT) c++;
   }
   return c;
}

double ZX_AccountDrawdownPct()
{
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0.0) return 0.0;
   string key=EquityPeakPrefix+"ACCOUNT";
   double peak=GlobalVariableCheck(key)?GlobalVariableGet(key):eq;
   if(peak<=0.0) peak=eq;
   if(eq>peak){ peak=eq; GlobalVariableSet(key,peak); }
   return MathMax(0.0,100.0*(peak-eq)/peak);
}

//--- garde-fous compte (double garde EA). DEUX NATURES depuis le 20/07 (décision utilisateur) :
//    DURE  = le capital est en jeu → on annule TOUT et on ne pose plus (un ordre en attente peut se
//            remplir et aggraver la situation).
//    SOUPLE= simple question de RYTHME → on ne pose plus de NOUVEAU, mais on n'annule RIEN.
//    Avant, les deux étaient confondues : 2 remplissages dans l'heure balayaient les 9 ordres en
//    attente (constaté le 20/07 à 14h10). Un ordre en attente ne coûte rien tant qu'il dort.
string ZX_HardGuardReason()
{
   // OMNI_v2 : garde-fous sur les trades ZONE UNIQUEMENT (les pertes legacy ne bloquent JAMAIS v2).
   if(ZoneMaxDailyLossPct<=0.0 || ZoneMaxCommittedRiskPctV2<=0.0) return "BLOCK_CONFIG_RISK";
   if(ZX_ZoneDayLossPct() >= ZoneMaxDailyLossPct) return "BLOCK_DAILY_LOSS";
   if(StopWinDailyPct>0.0 && ZX_ZoneDayProfitPct() >= StopWinDailyPct) return "BLOCK_DAILY_TARGET";
   if(UseConsecutiveLossStop && ZX_ZoneLossStreak() >= 3) return "BLOCK_LOSS_STREAK";
   if(ZoneMaxDrawdownPct<=0.0 || ZX_AccountDrawdownPct() >= ZoneMaxDrawdownPct) return "BLOCK_DRAWDOWN";
   if(ZoneIncludeAllAccountExposure)
   {
      bool unbounded=false;
      ZX_AccountExposureRiskPct(unbounded);
      if(unbounded) return "BLOCK_ACCOUNT_UNBOUNDED";
      if(ZoneMaxAggregateRiskPct<=0.0) return "BLOCK_CONFIG_RISK";
   }
   // Atteindre le plafond engagé bloque les NOUVELLES poses dans ZX_SyncOrdersForSym.
   // Ce n'est pas un motif d'annulation des ordres déjà réservés, sinon annulation/repose en boucle.
   return "";
}

// SOUPLE : rythme d'entrées. N'annule jamais ; empêche seulement de poser du nouveau — et un setup
// de bonne qualité (q100 >= ZoneHighQualityScore ou 4 étoiles) y échappe (demande utilisateur :
// « du moment où les signaux sont bons voire très bons il n'y a pas de problème »).
string ZX_SoftGuardReason()
{
   if(ZoneMaxEntriesPerHour>0 && ZX_ZoneEntriesLastHour() >= ZoneMaxEntriesPerHour) return "BLOCK_CLUSTER";
   return "";
}

// Somme des deux : conservée pour l'affichage/journal existant (ACCT, panneau, LogRow).
string ZX_GuardReason()
{
   string h=ZX_HardGuardReason();
   if(h!="") return h;
   return ZX_SoftGuardReason();
}

// Interrupteur de PRISE D'ORDRE via fichier Common ZONE_LIVE.txt (contient "1" = live démo). Absent/0 =
// DRY-RUN (défaut sûr). Découplé des inputs persistés par chart → bascule sans restart, sans lutte de persistance.
int ZX_LiveState()
{
   if(!FileIsExist("ZONE_LIVE.txt",FILE_COMMON)) return 0;
   int h=FileOpen("ZONE_LIVE.txt",FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return -1;                       // fichier présent mais momentanément verrouillé
   string s=FileReadString(h); FileClose(h);
   StringTrimLeft(s); StringTrimRight(s);
   if(s=="1") return 1;
   if(s=="0") return 0;
   return -1;                                             // écriture partielle : ne rien modifier
}

bool ZX_PoiMarketAlive(string sym,ZXPoi &z)
{
   double bid=SymbolInfoDouble(sym,SYMBOL_BID), ask=SymbolInfoDouble(sym,SYMBOL_ASK);
   if(bid<=0.0 || ask<=0.0) return false;
   if(z.dir==1 && bid<=z.sl) return false;
   if(z.dir==-1 && ask>=z.sl) return false;
   return true;
}

bool ZX_IsLimitSide(string sym,ZXPoi &z)
{
   double bid=SymbolInfoDouble(sym,SYMBOL_BID), ask=SymbolInfoDouble(sym,SYMBOL_ASK);
   if(bid<=0.0 || ask<=0.0) return false;
   return (z.dir==1)?(z.entry<ask):(z.entry>bid);
}

// LOT 4 — côté valide pour un ordre STOP (scénario B) : MIROIR EXACT de ZX_IsLimitSide.
//   achat  : le déclenchement est AU-DESSUS du marché (cassure haussière) ;
//   vente  : le déclenchement est EN-DESSOUS du marché.
// Si le prix a déjà franchi le déclenchement, la cassure a eu lieu sans nous : l'entrée est PASSÉE
// (on ne convertit jamais en ordre au marché). Pas de prix (marché fermé) => false, comme le limit ;
// ZX_PoiMarketAlive court-circuite déjà ce cas en amont.
bool ZX_IsStopSide(string sym,ZXPoi &z)
{
   double bid=SymbolInfoDouble(sym,SYMBOL_BID), ask=SymbolInfoDouble(sym,SYMBOL_ASK);
   if(bid<=0.0 || ask<=0.0) return false;
   return (z.dir==1)?(z.entry>ask):(z.entry<bid);
}

// Côté correct du plan, quel que soit son scénario.
//  - scénario B (stop) : contrôle TOUJOURS appliqué (indépendant de ZoneLimitOrdersOnly, car ce n'est
//    pas une conversion silencieuse mais un plan de cassure explicite du cerveau) ;
//  - scénario A (limit) : contrôle appliqué UNIQUEMENT si ZoneLimitOrdersOnly — comportement inchangé.
bool ZX_IsRightSide(string sym,ZXPoi &z)
{
   if(ZX_IsStopKind(z)) return ZX_IsStopSide(sym,z);
   if(!ZoneLimitOrdersOnly) return true;
   return ZX_IsLimitSide(sym,z);
}

//--- synchronise les ordres limites zone d'UN symbole (pose/annule d'après POI_<sym>.txt) ---
void ZX_SyncOrdersForSym(string sym)
{
   ZXPoi pois[];
   int n=ZX_ReadPoiFor(sym,pois);
   if(n<0)
   {
      ZX_CancelZonePendingForSym(sym);                    // fail-closed : un feed illisible ne laisse aucun ordre orphelin
      string lk="ZX.FEEDERR."+sym;
      if(!GlobalVariableCheck(lk)){ GlobalVariableSet(lk,(double)TimeGMT()); Print("OMNI|ZONE_FEED_UNREADABLE|",sym); }
      return;
   }
   GlobalVariableDel("ZX.FEEDERR."+sym);

   // 1) synchroniser les pending zone de CE symbole — AMORTISSEUR anti-churn (fix 2026-07-19) :
   //    - chaque annulation est JOURNALISÉE avec sa raison précise (ZONE_CANCEL_<POURQUOI>) ;
   //    - raisons MOLLES (setup absent/désarmé/bloqué) : vie minimale 120 s + 2e constat >= 20 s
   //      avant d'annuler (un hoquet de feed/lecture ne fait plus valser les ordres) ;
   //    - raisons DURES (SL franchi, mauvais côté) : annulation immédiate comme avant ;
   //    - dérive du plan (entry/SL/TP) sous la MÊME clé : OrderModify au lieu d'annuler+re-poser.
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      if(OrderGetString(ORDER_SYMBOL)!=sym) continue;
      string cmt=OrderGetString(ORDER_COMMENT);
      if(StringFind(cmt,"ZL:")!=0) continue;   // pas un ordre zone (on ne touche jamais aux ordres legacy)
      double oe=OrderGetDouble(ORDER_PRICE_OPEN), os=OrderGetDouble(ORDER_SL), ot=OrderGetDouble(ORDER_TP);
      string why="ABSENT";                     // aucune ligne du feed ne porte cette clé
      bool keep=false; int match=-1;
      for(int k=0;k<n;k++)
      {
         if(!ZX_SameZone(pois[k].key,cmt)) continue;   // K5 : par HASH, insensible au format du commentaire
         match=k;
         if(!pois[k].armed)                        { why="DISARMED"; break; }
         if(pois[k].block!="")                     { why=pois[k].block; break; }
         if(!ZX_PoiMarketAlive(sym,pois[k]))       { why="SL_CROSSED"; break; }
         if(!ZX_IsRightSide(sym,pois[k]))          { why="WRONG_SIDE"; break; }   // LOT 4 : limit OU stop selon order_kind
         keep=true; break;
      }
      if(keep)
      {
         GlobalVariableDel("ZX.GONE."+cmt);
         // Dérive du plan sous clé stable (ex. ATR au close H4) → on DÉPLACE l'ordre, on ne le tue pas.
         int dg=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
         double fe=NormalizeDouble(pois[match].entry,dg), fs=NormalizeDouble(pois[match].sl,dg), ft=NormalizeDouble(pois[match].tp,dg);
         double tol=MathMax(2.0*SymbolInfoDouble(sym,SYMBOL_POINT), 0.02*MathAbs(fe-fs));
         if(MathAbs(fe-oe)>tol || MathAbs(fs-os)>tol || MathAbs(ft-ot)>tol)
         {
            datetime bex=(datetime)OrderGetInteger(ORDER_TIME_EXPIRATION);
            if(trade.OrderModify(tk,fe,fs,ft,ORDER_TIME_SPECIFIED,bex))
               ZX_EventSym(sym,"ZONE_MODIFY",pois[match].setup_id,pois[match].dir,fe,fs,ft,
                           OrderGetDouble(ORDER_VOLUME_CURRENT),0.0,cmt);
         }
         continue;
      }
      // CHAISES MUSICALES (fix 2026-07-19 22h) : le cap de simultanéité (BLOCK_CLUSTER) ne doit
      // bloquer que les NOUVELLES poses — jamais faire annuler un ordre DÉJÀ posé. Sinon le
      // garde-fou tourne entre les setups (annule → libère → bloque d'autres → re-pose…).
      // L'ordre en place est l'INCUMBENT : il garde sa chaise jusqu'à une vraie raison.
      if(StringFind(why,"BLOCK_CLUSTER")==0)
      {
         GlobalVariableDel("ZX.GONE."+cmt);
         continue;
      }
      bool hard=(why=="SL_CROSSED" || why=="WRONG_SIDE");
      if(!hard)
      {
         double posed=GlobalVariableCheck("ZX.POSED."+cmt)?GlobalVariableGet("ZX.POSED."+cmt):0.0;
         if(posed>0.0 && (double)TimeGMT()-posed<120.0) continue;              // vie minimale : trop jeune
         string gk="ZX.GONE."+cmt;
         if(!GlobalVariableCheck(gk)) { GlobalVariableSet(gk,(double)TimeGMT()); continue; }   // 1er constat
         if((double)TimeGMT()-GlobalVariableGet(gk)<90.0) continue;            // 2e constat >= 90 s (couvre la contention Wine du cron :07)
      }
      if(trade.OrderDelete(tk))
      {
         GlobalVariableDel("ZX.GONE."+cmt); GlobalVariableDel("ZX.POSED."+cmt);
         PrintFormat("OMNI|ZONE_CANCEL|%s|%s|%s",sym,cmt,why);
         ZX_EventSym(sym,"ZONE_CANCEL_"+why,cmt,0,oe,os,ot,0.0);
      }
   }

   // 2) poser un ordre limite par setup armé non bloqué et non déjà présent
   for(int k=0;k<n;k++)
   {
      ZXPoi z=pois[k];
      if(!z.armed || z.block!="") continue;
      if(!ZX_PoiMarketAlive(sym,z)) continue;
      string entryPassedKey="ZX.ENTRY_PASSED."+z.key;
      if(GlobalVariableCheck(entryPassedKey)) continue;          // cette occurrence a déjà été manquée
      // LOT 4 : le contrôle de côté dépend du SCÉNARIO (A limite / B stop) — cf. ZX_IsRightSide.
      if(!ZX_IsRightSide(sym,z))
      {
         GlobalVariableSet(entryPassedKey,(double)TimeGMT());
         ZX_EventSym(sym,"ZONE_ENTRY_PASSED",z.setup_id,z.dir,z.entry,z.sl,z.tp,0);
         continue;
      }
      if(ZX_HasPendingSym(sym,z.key)) continue;
      if(ZX_HasZonePosKey(sym,z.key)) continue;          // #2 : DÉJÀ une position sur cette zone → ne PAS re-poser (anti N× risque)
      // UNE IDÉE = UNE POSITION (21/07) : si le scénario JUMEAU (A↔B de la même zone) est déjà
      // REMPLI, on ne pose pas l'autre — et on retire son ordre s'il dort encore. Sinon on double
      // le risque sur une seule idée (même zone, même invalidant), ce qui a coûté 2 pertes USDCHF.
      if(z.twin!="")
      {
         string tkey=ZX_key(z.twin,z.tf);
         if(ZX_HasZonePosKey(sym,tkey))
         {
            ZX_CancelPendingByKey(sym,tkey,"TWIN_FILLED");
            continue;
         }
      }
      // VIABILITÉ FACE AU COÛT (21/07) : la nuit, un plan M15 forex visait 2,5 pips alors que le
      // spread en mange une bonne part — on ne peut pas gagner contre son propre péage. Les cours :
      // l'objectif doit être cohérent avec le range de l'actif (« SL 10 → TP 20 est plus atteignable
      // que 40 → 80 »). On exige donc une cible d'au moins N× le spread du moment.
      if(ZoneMinTpSpreadRatio>0.0)
      {
         double pt=SymbolInfoDouble(sym,SYMBOL_POINT);
         double spread=(double)SymbolInfoInteger(sym,SYMBOL_SPREAD)*pt;
         double target=MathAbs(z.tp-z.entry);
         if(spread>0.0 && target < ZoneMinTpSpreadRatio*spread)
         {
            string ck="ZX.COST."+z.key;
            if(!GlobalVariableCheck(ck))
            {
               GlobalVariableSet(ck,(double)TimeGMT());
               ZX_EventSym(sym,"ZONE_SKIP_COST",z.setup_id,z.dir,z.entry,z.sl,z.tp,0,spread);
            }
            continue;
         }
      }
      // GARDE SOUPLE (rythme d'entrées) appliquée À LA POSE : elle n'annule rien, elle retient
      // seulement les NOUVEAUX ordres — et un setup bon/très bon y échappe (décision utilisateur).
      if(ZX_SoftGuardReason()!="")
      {
         bool bon=(z.q100>=ZoneHighQualityScore && ZoneHighQualityScore>0.0) || z.stars>=4;
         if(!bon) continue;
         string qk="ZX.QBYPASS."+z.key;
         if(!GlobalVariableCheck(qk))
         {
            GlobalVariableSet(qk,(double)TimeGMT());
            ZX_EventSym(sym,"ZONE_QUALITY_BYPASS",z.setup_id,z.dir,z.entry,z.sl,z.tp,z.q100);
         }
      }
      // K5 + LOT 4 — deux plafonds, dans cet ordre :
      //  1) GLOBAL par symbole, tous horizons confondus (ZoneMaxPosPerSymbolAllAB, défaut 6
      //     = 3 horizons × 2 scénarios) ;
      //  2) par HORIZON (ZoneMaxPosPerFluxAB, défaut 2 = scénario A repli + scénario B cassure du
      //     MÊME flux), pour que les 3 flux (H4 swing / H1 day / M15 intraday) puissent coexister
      //     sans qu'un horizon confisque la place des deux autres. Aucun autre garde-fou n'est
      //     touché (exposition agrégée, cluster, verrou démo, anti-churn restent identiques) :
      //     c'est l'exposition en % qui borne le risque, pas ce compteur.
      // 21/07 — CES DEUX PLAFONDS REFUSAIENT EN SILENCE. Un simple `continue;` : aucun evenement,
      // aucune trace. Consequence mesuree : impossible de savoir combien de setups ils ecartent,
      // donc impossible de juger s'ils aident ou s'ils coutent. Un garde-fou qu'on ne peut pas
      // mesurer est un garde-fou qu'on ne peut pas defendre (charte : mesure avant tout poids).
      // L'evenement est emis UNE fois par cle (latch), sinon il partirait a chaque tick.
      // ATTENTION AU LECTEUR : sur ces deux evenements BLOCK_CAP_*, le 10e champ du CSV porte le
      // COMPTEUR d'expositions au moment du refus, PAS un risque en %. (Deja deux analyses faussees
      // aujourd'hui par un champ lu selon le mauvais type d'evenement — c'est ecrit ici pour que ca
      // n'arrive plus.)
      if(ZoneMaxPosPerSymbolAllAB<=0 || ZX_CountZoneExposureSym(sym) >= ZoneMaxPosPerSymbolAllAB)
      {
         string csk="ZX.CAPSYM."+z.key;
         if(!GlobalVariableCheck(csk))
         {
            GlobalVariableSet(csk,(double)TimeGMT());
            ZX_EventSym(sym,"BLOCK_CAP_SYMBOLE",z.setup_id,z.dir,z.entry,z.sl,z.tp,0,
                        (double)ZX_CountZoneExposureSym(sym),z.key);
         }
         continue;
      }
      if(ZoneMaxPosPerFluxAB<=0 || ZX_CountZoneExposureSymTF(sym,z.tf) >= ZoneMaxPosPerFluxAB)
      {
         string cfk="ZX.CAPFLUX."+z.key;
         if(!GlobalVariableCheck(cfk))
         {
            GlobalVariableSet(cfk,(double)TimeGMT());
            ZX_EventSym(sym,"BLOCK_CAP_HORIZON",z.setup_id,z.dir,z.entry,z.sl,z.tp,0,
                        (double)ZX_CountZoneExposureSymTF(sym,z.tf),z.key);
         }
         continue;
      }

      double R=MathAbs(z.entry-z.sl); if(R<=0) continue;
      string flk="ZFL."+z.key;                           // latch d'échec : émission d'event 1× ET backoff de retry
      // BACKOFF (fix 2026-07-19) : après un échec (send/lot/expiry), pas de nouvelle tentative
      // pour cette clé pendant 60 s — fini le retry à chaque tick.
      if(GlobalVariableCheck(flk) && (double)TimeGMT()-GlobalVariableGet(flk)<60.0) continue;
      double finalRisk=ZX_FinalRiskPct(sym,z.risk_pct);
      if(finalRisk<=0.0) continue;
      bool unbounded=false;
      double currentRisk=ZoneIncludeAllAccountExposure
                         ?ZX_AccountExposureRiskPct(unbounded):ZX_ZoneExposureRiskPct();
      double effectiveRiskCap=MathMin(ZoneMaxAggregateRiskPct,ZoneMaxCommittedRiskPctV2);
      if(unbounded || effectiveRiskCap<=0.0 || currentRisk+finalRisk>effectiveRiskCap)
      {
         string exk="ZX.EXPOSURE."+z.key;
         if(!GlobalVariableCheck(exk)){ GlobalVariableSet(exk,(double)TimeGMT()); ZX_EventSym(sym,"BLOCK_ZONE_EXPOSURE",z.setup_id,z.dir,z.entry,z.sl,z.tp,0,finalRisk,z.key); }
         continue;
      }
      bool dayUnbounded=false;
      double committedDayLoss=ZX_ZoneCommittedDayLossPct(dayUnbounded);
      if(dayUnbounded || ZoneMaxCommittedRiskPctV2<=0.0 ||
         committedDayLoss+finalRisk>ZoneMaxCommittedRiskPctV2)
      {
         string dck="ZX.DAYCOMMIT."+z.key;
         if(!GlobalVariableCheck(dck))
         {
            GlobalVariableSet(dck,(double)TimeGMT());
            ZX_EventSym(sym,"BLOCK_DAILY_COMMITTED",z.setup_id,z.dir,z.entry,z.sl,z.tp,
                        0,finalRisk,z.key);
         }
         continue;
      }
      double lot=ZX_FlatLotSym(sym,z.dir,z.entry,z.sl,finalRisk);
      if(lot<=0.0)
      {
         if(!GlobalVariableCheck(flk)){ GlobalVariableSet(flk,(double)TimeGMT()); ZX_EventSym(sym,"LOT_OR_MARGIN",z.setup_id,z.dir,z.entry,z.sl,z.tp,0,finalRisk,z.key); }
         continue;
      }
      int digits=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
      double entry=NormalizeDouble(z.entry,digits), sl=NormalizeDouble(z.sl,digits), tp=NormalizeDouble(z.tp,digits);
      trade.SetExpertMagicNumber(ZX_Magic(sym));          // magic zone distinct (par symbole)
      trade.SetTypeFillingBySymbol(sym);
      // Type d'ordre AUTO selon la position de l'entrée vs le marché : LIMIT (repli) ou STOP (cassure).
      double mkt=(z.dir==1)?SymbolInfoDouble(sym,SYMBOL_ASK):SymbolInfoDouble(sym,SYMBOL_BID);
      if(mkt<=0.0) continue;
      // z.expiry_ms est de l'UTC (validé contre ZX_NowUtcMs()=TimeGMT()*1000). Or MT5 interprète l'expiration
      // d'un pending en heure SERVEUR → il FAUT convertir UTC→serveur, sinon l'ordre expire décalé du
      // GMT-offset du broker (Exness ≈ GMT+2/+3 → ~2-3 h TROP TÔT) et le garde ci-dessous se déclenche à tort.
      // TimeTradeServer() et PAS TimeCurrent() : TimeCurrent() est l'heure du DERNIER TICK, elle GÈLE le
      // week-end / si le feed coupe. Le gel s'annule dans la comparaison mais PAS dans la valeur envoyée au
      // serveur → l'expiration partirait trop tôt du montant du gel (avec 48 h de validité + un week-end, elle
      // peut tomber DANS LE PASSÉ → retcode 10022 / ordre mort-né). TimeTradeServer() avance sans tick.
      // Cast en `long` AVANT la soustraction (datetime est 64-bit non signé : sinon wrap sur serveur GMT<0).
      datetime srvNow=TimeTradeServer(); if(srvNow<=0) srvNow=TimeCurrent();   // repli si indisponible
      datetime utcNow=TimeGMT();
      long srvOffset=(utcNow>0 && srvNow>0)?((long)srvNow-(long)utcNow):0;     // offset 0 = pas de décalage inventé
      datetime brokerExpiry=(datetime)((long)(z.expiry_ms/1000)+srvOffset);
      if(brokerExpiry<=srvNow+60)
      {
         if(!GlobalVariableCheck(flk)){ GlobalVariableSet(flk,(double)TimeGMT()); ZX_EventSym(sym,"BLOCK_EXPIRY_TOO_SOON",z.setup_id,z.dir,entry,sl,tp,lot,finalRisk,z.key); }
         continue;
      }
      long expirationModes=SymbolInfoInteger(sym,SYMBOL_EXPIRATION_MODE);
      if((expirationModes & (long)SYMBOL_EXPIRATION_SPECIFIED)==0)
      {
         if(!GlobalVariableCheck(flk)){ GlobalVariableSet(flk,(double)TimeGMT()); ZX_EventSym(sym,"BLOCK_EXPIRY_UNSUPPORTED",z.setup_id,z.dir,entry,sl,tp,lot,finalRisk,z.key); }
         continue;
      }
      bool ok=false; string otype="";
      if(ZX_IsStopKind(z))
      {
         // LOT 4 — SCÉNARIO B (cassure) : ordre STOP posé au déclenchement, MÊME si
         // ZoneLimitOrdersOnly=true. Ce n'est pas la conversion silencieuse d'une zone dépassée
         // (ce que cette option interdit toujours pour le scénario A) : c'est un plan de cassure
         // EXPLICITEMENT demandé par le cerveau via order_kind=stop. Le côté a déjà été vérifié
         // (ZX_IsRightSide → ZX_IsStopSide), donc entry est bien au-delà du marché.
         if(z.dir==1){ ok=trade.BuyStop(lot,entry,sym,sl,tp,ORDER_TIME_SPECIFIED,brokerExpiry,z.key);  otype="BUY_STOP"; }
         else        { ok=trade.SellStop(lot,entry,sym,sl,tp,ORDER_TIME_SPECIFIED,brokerExpiry,z.key); otype="SELL_STOP"; }
      }
      else if(z.dir==1)
      {
         if(entry<=mkt){ ok=trade.BuyLimit(lot,entry,sym,sl,tp,ORDER_TIME_SPECIFIED,brokerExpiry,z.key); otype="BUY_LIMIT"; }
         else if(!ZoneLimitOrdersOnly){ ok=trade.BuyStop(lot,entry,sym,sl,tp,ORDER_TIME_SPECIFIED,brokerExpiry,z.key); otype="BUY_STOP"; }
         else { continue; }
      }
      else
      {
         if(entry>=mkt){ ok=trade.SellLimit(lot,entry,sym,sl,tp,ORDER_TIME_SPECIFIED,brokerExpiry,z.key); otype="SELL_LIMIT"; }
         else if(!ZoneLimitOrdersOnly){ ok=trade.SellStop(lot,entry,sym,sl,tp,ORDER_TIME_SPECIFIED,brokerExpiry,z.key); otype="SELL_STOP"; }
         else { continue; }
      }
      if(!ok)
      {
         if(!GlobalVariableCheck(flk)){ GlobalVariableSet(flk,(double)TimeGMT()); ZX_EventSym(sym,"ZONE_PENDING_FAIL_"+IntegerToString((int)trade.ResultRetcode()),z.setup_id,z.dir,entry,sl,tp,lot,finalRisk,z.key); }
      }
      else
      {
         GlobalVariableDel(flk);
         GlobalVariableSet("ZX.POSED."+z.key,(double)TimeGMT());   // horodatage de pose → vie minimale anti-churn
         ZX_EventSym(sym,"ZONE_PENDING_"+otype,z.setup_id,z.dir,entry,sl,tp,lot,finalRisk,z.key);
      }
   }
}

//--- pose/synchronise TOUS les instruments (Stage 2). Chart MAÎTRE (BTCUSDm) exécute BTC + tous les non-crypto ;
//    les autres charts zone n'exécutent QUE leur propre symbole (chaque symbole traité par exactement 1 chart). ---
void ZX_SyncOrders()
{
   if(!ZX_IsMasterChart()) return;                         // défense en profondeur : un seul écrivain
   int liveState=ZX_LiveState();
   if(liveState<0)
   {
      string lk="ZX.LIVEFILE.UNKNOWN";
      if(!GlobalVariableCheck(lk))
      {
         GlobalVariableSet(lk,(double)TimeGMT());
         Print("OMNI|ZONE_LIVE_UNREADABLE|aucun ordre modifie");
      }
      return;                                              // état transitoire : ni pose, ni annulation
   }
   GlobalVariableDel("ZX.LIVEFILE.UNKNOWN");
   // Une bascule en dry-run/compte bloqué doit aussi retirer les pending déjà posés : aucun ordre orphelin.
   if(DiagnosticOnly || IsRealAccountBlocked() || liveState==0)
   {
      ZX_CancelAllZonePending();
      return;
   }

   // Halt global (Global-SL) ou garde DURE (perte jour / streak / drawdown / objectif / exposition)
   // = le capital est en jeu → annuler TOUT, ne rien poser. La garde SOUPLE (rythme d'entrées) ne
   // passe PLUS par ici : elle est appliquée à la pose, ordre par ordre (voir ZX_SyncOrdersForSym).
   string guard=ZX_HardGuardReason();
   if(GlobalHalted() || guard!="")
   {
      if(guard!="") LogRow(guard,0,0,0,0,0,0,0,0);
      if(guard=="BLOCK_DRAWDOWN") ZX_EmergencyCloseAllZone(guard);
      else ZX_CancelAllZonePending();
      return;
   }

   if(ZX_IsMasterChart())
   {
      string arr[]; int m=StringSplit(ZX_ExtraSymbols(),',',arr);
      for(int i=0;i<m;i++)
      {
         string s=arr[i]; StringTrimLeft(s); StringTrimRight(s);
         if(s=="" || s=="DXY") continue;                    // DXY=macro synthétique, jamais tradé
         ZX_SyncOrdersForSym(s);
      }
   }
   else if(ZX_OwnsExecution(g_symbol))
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
      if(StringFind(PositionGetString(POSITION_COMMENT),"ZL:")!=0) continue;  // seulement les positions zone (préfixe STRICT, comme partout ailleurs)
      string psym=PositionGetString(POSITION_SYMBOL);
      if(!ZX_OwnsSymbol(psym)) continue;                 // #6 : seul le chart PROPRIÉTAIRE journalise (pas de double-log inter-charts)
      // POSITION_IDENTIFIER = INVARIANT (le ticket peut changer sur swap/overnight crypto) → clé de jointure canonique.
      long pid=PositionGetInteger(POSITION_IDENTIFIER);
      string key="ZLOG."+IntegerToString(pid);
      if(GlobalVariableCheck(key)) continue;
      int dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)?1:-1;
      double eq=AccountInfoDouble(ACCOUNT_EQUITY);
      double rp=(eq>0.0)?ZX_LossPerLot(psym,dir,PositionGetDouble(POSITION_PRICE_OPEN),
                    PositionGetDouble(POSITION_SL))*PositionGetDouble(POSITION_VOLUME)/eq*100.0:0.0;
      string zkey=PositionGetString(POSITION_COMMENT);
      // setup_id du champ = POSITION_IDENTIFIER → jointure ENTER↔EXIT côté Python (ledger omni_trades).
      if(ZX_EventSym(psym,(dir==1?"ENTER_BUY":"ENTER_SELL"),IntegerToString(pid),dir,
                     PositionGetDouble(POSITION_PRICE_OPEN),PositionGetDouble(POSITION_SL),
                     PositionGetDouble(POSITION_TP),PositionGetDouble(POSITION_VOLUME),rp,zkey))
        {
         GlobalVariableSet(key,(double)TimeGMT());
         // FLUSH IMMEDIAT (21/07). Les GlobalVariables ne sont ecrites sur disque qu'a un ARRET
         // PROPRE du terminal. Or nos deploiements font `docker restart` = arret brutal : le verrou
         // etait perdu, et TOUTES les positions encore ouvertes etaient re-journalisees d'un coup au
         // redemarrage. Mesure du 21/07 : 49 evenements ENTER pour 39 tickets distincts — 9 tickets
         // comptes deux fois, groupes a la meme seconde (15:54:20, 09:52:44), juste apres un
         // redemarrage. Le ledger omni_trades absorbait le doublon (cle primaire position_id), mais
         // toute analyse menee directement sur ZONE_EVENTS.csv sur-comptait — j'en ai fait plusieurs.
         GlobalVariablesFlush();
        }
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
      long dr=HistoryDealGetInteger(tk,DEAL_REASON);
      string reason=(dr==DEAL_REASON_TP)?"EXIT_TP":((dr==DEAL_REASON_SL)?"EXIT_SL":"EXIT_OTHER");
      int dir=(HistoryDealGetInteger(tk,DEAL_TYPE)==DEAL_TYPE_SELL)?1:-1;   // deal de sortie opposé → sens de la position
      double profit=HistoryDealGetDouble(tk,DEAL_PROFIT)+HistoryDealGetDouble(tk,DEAL_SWAP)+HistoryDealGetDouble(tk,DEAL_COMMISSION);
      double exitP=HistoryDealGetDouble(tk,DEAL_PRICE);
      if(ZX_EventSym(psym,reason,IntegerToString(posid),dir,exitP,0.0,0.0,profit))
         GlobalVariableSet(gk,(double)TimeGMT());
   }
}

// Purge les verrous horodatés du moteur afin qu'une instance 24/7 ne les
// accumule pas indéfiniment. Les autres GlobalVariables restent intactes.
void ZX_PruneLatches()
{
   if(TimeCurrent()-g_zx_lastLatchPrune<3600) return;
   g_zx_lastLatchPrune=TimeCurrent();
   long nowg=(long)TimeGMT(), maxAge=3*24*3600;
   for(int i=GlobalVariablesTotal()-1;i>=0;i--)
   {
      string nm=GlobalVariableName(i);
      bool ours=(StringFind(nm,"ZX.ENTRY_PASSED.")==0 || StringFind(nm,"ZX.EXPOSURE.")==0 ||
                 StringFind(nm,"ZX.DAYCOMMIT.")==0    ||
                 StringFind(nm,"ZX.EMERGENCY.")==0    || StringFind(nm,"ZX.FEEDERR.")==0 ||
                 StringFind(nm,"ZLOG.")==0            || StringFind(nm,"ZCLOSE.")==0);
      if(!ours) continue;
      double v=GlobalVariableGet(nm);
      if(v>100000.0 && nowg-(long)v>maxAge) GlobalVariableDel(nm);
   }
}

//=== PONT DE COMMANDE TELEGRAM (actions MANUELLES uniquement, démo) ============================
// Le moteur automatique n'est PAS concerné : il continue d'exécuter seul ses setups.
// Fichiers Common : TG_CMD_ON.txt (1=actif) · TG_CMD_SECRET.txt (secret partagé bot↔EA) ·
// TG_CMD.txt (une commande signée) · TG_CMD_RES.txt (réponses id;statut;détail, append) ·
// TG_POS.txt (photo positions/ordres réels, export ~15 s).
// Sécurité (dans l'ordre) : pont actif → format v1 → anti-rejeu (id) → signature SHA-256
// (secret;payload) → péremption ±120 s → VERROU DÉMO DUR → validation par action (risque ≤ 1 %,
// SL obligatoire du bon côté, ticket/symbole cohérents). Magic manuel DISTINCT du magic zone :
// les trades manuels ne polluent jamais la mesure du moteur automatique.

// La commande vit dans le SOUS-DOSSIER tg_bridge (seule zone inscriptible par le conteneur
// bot — montage subpath rw ; tout le reste du volume lui est monté en LECTURE SEULE).
#define TG_CMD_FILE "tg_bridge\\TG_CMD.txt"

string g_tg_lastId="";

ulong TG_Magic(string sym)
{
   ulong h=5381;
   for(int i=0;i<StringLen(sym);i++) h=((h<<5)+h)+(ulong)StringGetCharacter(sym,i);
   // Plage [4.0e9, 4.1e9) : DISJOINTE du legacy (<3e9) ET du zone ZX_Magic [3e9,4e9)
   // (fix revue 19/07 : l'ancienne plage 2.9e9 était un sous-ensemble du namespace legacy).
   return 4000000000 + (h % 100000000);
}

string TG_ReadAll(string name)
{
   int h=FileOpen(name,FILE_READ|FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return "";
   string s="";
   while(!FileIsEnding(h)) s+=FileReadString(h)+"\n";
   FileClose(h);
   StringTrimLeft(s); StringTrimRight(s);
   return s;
}

bool TG_BridgeOn() { return StringToInteger(TG_ReadAll("TG_CMD_ON.txt"))==1; }

string TG_Sha256Hex(string data)
{
   uchar src[],key[],out[];
   StringToCharArray(data,src,0,StringLen(data),CP_UTF8);
   if(CryptEncode(CRYPT_HASH_SHA256,src,key,out)<=0) return "";
   string hex="";
   for(int i=0;i<ArraySize(out);i++) hex+=StringFormat("%02x",out[i]);
   return hex;
}

void TG_Result(string id,string status,string detail)
{
   int h=FileOpen("TG_CMD_RES.txt",FILE_READ|FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h!=INVALID_HANDLE)
   {
      // Rotation (fix revue : croissance illimitée) : au-delà de ~64 Ko on repart du neuf.
      if(FileSize(h)>65536) { FileClose(h); h=FileOpen("TG_CMD_RES.txt",FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI); }
      if(h!=INVALID_HANDLE)
      {
         FileSeek(h,0,SEEK_END);
         FileWriteString(h,id+";"+status+";"+detail+"\n");
         FileClose(h);
      }
   }
   FileDelete(TG_CMD_FILE,FILE_COMMON);   // commande consommée, succès OU échec (jamais rejouée)
   PrintFormat("[TG_CMD] %s -> %s (%s)",id,status,detail);
}

void TG_DoClose(string id,string sym,string tk)
{
   CTrade t; t.SetDeviationInPoints(50);
   if(tk=="ALL")
   {
      int closed=0;
      for(int i=PositionsTotal()-1;i>=0;i--)
      {
         ulong ticket=PositionGetTicket(i);
         if(ticket>0 && PositionGetString(POSITION_SYMBOL)==sym && t.PositionClose(ticket)) closed++;
      }
      TG_Result(id,"OK",StringFormat("%d position(s) fermee(s) sur %s",closed,sym));
      return;
   }
   ulong ticket=(ulong)StringToInteger(tk);
   if(ticket==0 || !PositionSelectByTicket(ticket)) { TG_Result(id,"ERR","position introuvable"); return; }
   if(PositionGetString(POSITION_SYMBOL)!=sym)      { TG_Result(id,"REFUSE","ticket/symbole incoherents"); return; }
   ulong pmagic=(ulong)PositionGetInteger(POSITION_MAGIC);
   string note=ZX_IsZoneMagic(pmagic)?" (position du moteur AUTO fermee a la main : sa mesure enregistrera cette cloture)":"";
   if(t.PositionClose(ticket)) TG_Result(id,"OK","position fermee"+note);
   else TG_Result(id,"ERR",StringFormat("echec fermeture retcode=%d",(int)t.ResultRetcode()));
}

void TG_DoCancel(string id,string sym,string tk)
{
   CTrade t;
   if(tk=="ALL")
   {
      int n=0;
      for(int i=OrdersTotal()-1;i>=0;i--)
      {
         ulong ticket=OrderGetTicket(i);
         if(ticket>0 && OrderGetString(ORDER_SYMBOL)==sym && t.OrderDelete(ticket)) n++;
      }
      TG_Result(id,"OK",StringFormat("%d ordre(s) annule(s) sur %s",n,sym));
      return;
   }
   ulong ticket=(ulong)StringToInteger(tk);
   if(ticket==0 || !OrderSelect(ticket))       { TG_Result(id,"ERR","ordre introuvable"); return; }
   if(OrderGetString(ORDER_SYMBOL)!=sym)       { TG_Result(id,"REFUSE","ticket/symbole incoherents"); return; }
   string note=(StringFind(OrderGetString(ORDER_COMMENT),"ZL:")==0)
      ?" (ordre du moteur AUTO : tant que la zone reste armee, il sera RE-POSE au prochain cycle)":"";
   if(t.OrderDelete(ticket)) TG_Result(id,"OK","ordre annule"+note);
   else TG_Result(id,"ERR",StringFormat("echec annulation retcode=%d",(int)t.ResultRetcode()));
}

void TG_DoModify(string id,string sym,string tk,string slS,string tpS)
{
   ulong ticket=(ulong)StringToInteger(tk);
   if(ticket==0 || !PositionSelectByTicket(ticket)) { TG_Result(id,"ERR","position introuvable"); return; }
   if(PositionGetString(POSITION_SYMBOL)!=sym)      { TG_Result(id,"REFUSE","ticket/symbole incoherents"); return; }
   double sl=StringToDouble(slS), tp=StringToDouble(tpS);
   if(sl<=0.0) sl=PositionGetDouble(POSITION_SL);    // 0 = conserver la valeur actuelle
   if(tp<=0.0) tp=PositionGetDouble(POSITION_TP);
   bool isBuy=((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY);
   double cur=isBuy?SymbolInfoDouble(sym,SYMBOL_BID):SymbolInfoDouble(sym,SYMBOL_ASK);
   if(sl>0.0 && (( isBuy && sl>=cur) || (!isBuy && sl<=cur)))
      { TG_Result(id,"REFUSE","SL du mauvais cote du prix"); return; }
   CTrade t;
   if(t.PositionModify(ticket,sl,tp)) TG_Result(id,"OK","SL/TP modifies");
   else TG_Result(id,"ERR",StringFormat("echec modification retcode=%d",(int)t.ResultRetcode()));
}

void TG_DoOpen(string id,string sym,string dirS,string riskS,string slS)
{
   int dir=(dirS=="BUY")?1:((dirS=="SELL")?-1:0);
   if(dir==0)                       { TG_Result(id,"REFUSE","sens invalide"); return; }
   // GARDE-FOUS COMPTE (fix revue : l'ouverture manuelle ne contourne PLUS les protections —
   // perte du jour, halt +1%, série de pertes, drawdown, exposition agrégée).
   string guard=ZX_GuardReason();
   if(guard!="")                    { TG_Result(id,"REFUSE","garde-fou compte actif: "+guard); return; }
   // Plafond CUMULÉ manuel : au plus 5 positions manuelles simultanées (fix revue).
   int manualOpen=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i);
      if(tk>0){ ulong m=(ulong)PositionGetInteger(POSITION_MAGIC); if(m>=4000000000 && m<4100000000) manualOpen++; }
   }
   if(manualOpen>=5)                { TG_Result(id,"REFUSE","plafond manuel atteint (5 positions)"); return; }
   double risk=StringToDouble(riskS);
   if(risk<=0.0 || risk>1.0)        { TG_Result(id,"REFUSE","risque hors limite (0<r<=1%)"); return; }
   double slp=StringToDouble(slS);
   if(slp<=0.0)                     { TG_Result(id,"REFUSE","SL obligatoire"); return; }
   if(!SymbolSelect(sym,true))      { TG_Result(id,"ERR","symbole inconnu"); return; }
   double price=(dir>0)?SymbolInfoDouble(sym,SYMBOL_ASK):SymbolInfoDouble(sym,SYMBOL_BID);
   if(price<=0.0)                   { TG_Result(id,"ERR","pas de prix (marche ferme ?)"); return; }
   if((dir>0 && slp>=price) || (dir<0 && slp<=price))
                                    { TG_Result(id,"REFUSE","SL du mauvais cote du prix"); return; }
   double lot=ZX_FlatLotSym(sym,dir,price,slp,risk);
   if(lot<=0.0)                     { TG_Result(id,"ERR","lot incalculable (risque trop petit pour le lot minimum, ou marge)"); return; }
   int d=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
   double tp=NormalizeDouble(price+dir*MathAbs(price-slp),d);   // TP FIX 1R (regle mesuree)
   CTrade t; t.SetExpertMagicNumber(TG_Magic(sym)); t.SetDeviationInPoints(50);
   bool ok=(dir>0)?t.Buy(lot,sym,0.0,slp,tp,"TG:"+id):t.Sell(lot,sym,0.0,slp,tp,"TG:"+id);
   if(ok) TG_Result(id,"OK",StringFormat("%s %s %.2f lot @ marche, SL %s, TP 1R %s",
            dirS,sym,lot,DoubleToString(slp,d),DoubleToString(tp,d)));
   else   TG_Result(id,"ERR",StringFormat("echec ouverture retcode=%d",(int)t.ResultRetcode()));
}

void TG_DoLimit(string id,string sym,string dirS,string riskS,string p3)
{
   // Prise MANUELLE du plan d'un signal : ordre LIMITE/STOP au plan exact.
   // p3 = "sl:entry:tp" — le TP manuel est OPTIONNEL. L'ancienne forme "sl:entry" (2 champs)
   // reste acceptee telle quelle (compatibilite pont) et garde le TP 1R fixe.
   string lv[];
   int nlv=StringSplit(p3,':',lv);
   if(nlv<2)                     { TG_Result(id,"ERR","parametres limite invalides"); return; }
   double slp=StringToDouble(lv[0]), entry=StringToDouble(lv[1]);
   string tpRaw=(nlv>=3)?lv[2]:"";
   StringTrimLeft(tpRaw); StringTrimRight(tpRaw);
   double tpAsk=(tpRaw!="")?StringToDouble(tpRaw):0.0;   // 0 / vide / absent => on garde le 1R
   int dir=(dirS=="BUY")?1:((dirS=="SELL")?-1:0);
   if(dir==0)                    { TG_Result(id,"REFUSE","sens invalide"); return; }
   string guard=ZX_GuardReason();
   if(guard!="")                 { TG_Result(id,"REFUSE","garde-fou compte actif: "+guard); return; }
   int manualOpen=0;
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i);
      if(tk>0){ ulong m=(ulong)PositionGetInteger(POSITION_MAGIC); if(m>=4000000000 && m<4100000000) manualOpen++; }
   }
   if(manualOpen>=5)             { TG_Result(id,"REFUSE","plafond manuel atteint (5 positions)"); return; }
   double risk=StringToDouble(riskS);
   if(risk<=0.0 || risk>1.0)     { TG_Result(id,"REFUSE","risque hors limite (0<r<=1%)"); return; }
   if(slp<=0.0 || entry<=0.0)    { TG_Result(id,"REFUSE","SL et entree obligatoires"); return; }
   if((dir>0 && slp>=entry) || (dir<0 && slp<=entry))
                                 { TG_Result(id,"REFUSE","SL du mauvais cote de l'entree"); return; }
   if(!SymbolSelect(sym,true))   { TG_Result(id,"ERR","symbole inconnu"); return; }
   double ask=SymbolInfoDouble(sym,SYMBOL_ASK), bid=SymbolInfoDouble(sym,SYMBOL_BID);
   if(ask<=0.0 || bid<=0.0)      { TG_Result(id,"ERR","pas de prix (marche ferme ?)"); return; }
   // Choix AUTO du type d'ordre selon la position du prix vs l'entree du plan (prise MANUELLE
   // d'un signal etudie par l'humain — decision utilisateur 19/07 : limite ET stop possibles) :
   //   ACHAT  : prix AU-DESSUS de l'entree -> LIMITE (repli) ; prix EN-DESSOUS -> STOP (cassure).
   //   VENTE  : symetrique. Le verdict indique le type reellement pose.
   bool useStop=(dir>0 && entry>ask) || (dir<0 && entry<bid);
   double lot=ZX_FlatLotSym(sym,dir,entry,slp,risk);
   if(lot<=0.0)                  { TG_Result(id,"ERR","lot incalculable (risque trop petit pour le lot minimum, ou marge)"); return; }
   int d=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
   double tp=NormalizeDouble(entry+dir*MathAbs(entry-slp),d);   // TP FIX 1R (regle mesuree) par defaut
   // TP MANUEL : accepte seulement s'il est coherent (du BON cote de l'entree selon le sens).
   // Sinon on retombe honnetement sur le 1R et on le DIT dans le verdict (pas de silence).
   string tpNote=StringFormat("TP 1R %s",DoubleToString(tp,d));
   if(nlv>=3)
   {
      if(tpRaw=="" || tpAsk<=0.0)
         tpNote=StringFormat("TP ignore (absent/invalide) -> 1R %s",DoubleToString(tp,d));
      else if((dir>0 && tpAsk<=entry) || (dir<0 && tpAsk>=entry))
         tpNote=StringFormat("TP ignore (incoherent : mauvais cote de l'entree) -> 1R %s",DoubleToString(tp,d));
      else
      {
         tp=NormalizeDouble(tpAsk,d);
         tpNote=StringFormat("TP manuel %s",DoubleToString(tp,d));
      }
   }
   CTrade t; t.SetExpertMagicNumber(TG_Magic(sym)); t.SetDeviationInPoints(50);
   bool ok; string typ;
   if(useStop)
   {
      ok=(dir>0)?t.BuyStop(lot,entry,sym,slp,tp,ORDER_TIME_GTC,0,"TG:"+id)
                :t.SellStop(lot,entry,sym,slp,tp,ORDER_TIME_GTC,0,"TG:"+id);
      typ="STOP (cassure : le prix n'a pas encore atteint l'entree)";
   }
   else
   {
      ok=(dir>0)?t.BuyLimit(lot,entry,sym,slp,tp,ORDER_TIME_GTC,0,"TG:"+id)
                :t.SellLimit(lot,entry,sym,slp,tp,ORDER_TIME_GTC,0,"TG:"+id);
      typ="LIMITE (repli : le prix doit revenir a l'entree)";
   }
   if(ok) TG_Result(id,"OK",StringFormat("%s %s %.2f lot @ %s, SL %s, %s — type %s",
            dirS,sym,lot,DoubleToString(entry,d),DoubleToString(slp,d),tpNote,typ));
   else   TG_Result(id,"ERR",StringFormat("echec pose ordre retcode=%d (trop proche du prix ?)",(int)t.ResultRetcode()));
}

void TG_DoSet(string id,string target,string valS)
{
   // ⚙️ Interrupteurs depuis Telegram (panneau Réglages) — liste blanche STRICTE, écrit le
   // fichier Common correspondant (même pattern que les bascules manuelles historiques).
   int v=(int)StringToInteger(valS);
   if(v!=0 && v!=1)              { TG_Result(id,"REFUSE","valeur invalide (0/1)"); return; }
   // REPRISE DE SÉANCE (21/07) : après 3 pertes consécutives, la séance s'arrête (règle des cours).
   // Elle repart d'elle-même à la séance suivante ; ce bouton permet de reprendre AVANT, en toute
   // conscience. On écrit l'heure GMT de la reprise : les pertes antérieures ne comptent plus.
   if(target=="SESSION_RESUME")
   {
      int hr=FileOpen("SESSION_RESUME.txt",FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
      if(hr==INVALID_HANDLE)     { TG_Result(id,"ERR","ecriture impossible"); return; }
      if(v==1) FileWriteString(hr,StringFormat("%d",(int)TimeGMT()));   // reprise maintenant
      else     FileWriteString(hr,"0");                                 // annule la reprise
      FileClose(hr);
      PrintFormat("[TG_SET] SESSION_RESUME=%d",v);
      TG_Result(id,"OK",v==1?"seance reprise (les pertes precedentes ne comptent plus)"
                           :"reprise annulee (garde de seance reactivee)");
      return;
   }
   string f="";
   if(target=="ZONE_LIVE")       f="ZONE_LIVE.txt";
   else if(target=="LEGACY_OFF") f="LEGACY_OFF.txt";
   else if(target=="TG_CMD_ON")  f="TG_CMD_ON.txt";
   else if(target=="CLOSE_ALL")  f="CLOSE_ALL.txt";
   else                          { TG_Result(id,"REFUSE","cible hors liste blanche"); return; }
   int h=FileOpen(f,FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE)         { TG_Result(id,"ERR","ecriture impossible"); return; }
   FileWriteString(h,StringFormat("%d|regle via Telegram %s UTC",v,
      TimeToString(TimeGMT(),TIME_DATE|TIME_MINUTES)));
   FileClose(h);
   PrintFormat("[TG_SET] %s=%d",target,v);
   TG_Result(id,"OK",StringFormat("%s = %d applique",target,v));
}

void TG_ProcessCommand()
{
   if(!FileIsExist(TG_CMD_FILE,FILE_COMMON)) return;
   string raw=TG_ReadAll(TG_CMD_FILE);
   if(raw=="") { FileDelete(TG_CMD_FILE,FILE_COMMON); return; }
   // Parse D'ABORD pour répondre sous le VRAI id (fix revue : un verdict sous « off »/« fmt »
   // n'était jamais vu par le bot, qui affichait un faux TIMEOUT).
   string parts[];
   int n=StringSplit(raw,';',parts);
   string id=(n>=2 ? parts[1] : "fmt");
   if(n<10)             { TG_Result(id,"ERR","format invalide"); return; }
   string ver=parts[0], tss=parts[2], uid=parts[3], action=parts[4], sym=parts[5];
   string p1=parts[6], p2=parts[7], p3=parts[8], sig=parts[9];
   if(!TG_BridgeOn())   { TG_Result(id,"REFUSE","pont desactive (TG_CMD_ON != 1)"); return; }
   if(ver!="v1")        { TG_Result(id,"ERR","version inconnue"); return; }
   // Anti-rejeu PERSISTANT (fix revue : survit au redémarrage du terminal via GlobalVariables,
   // purgées avec les latches). Posé APRÈS signature+fraîcheur, AVANT exécution.
   string replayKey="ZX.TGID."+id;
   if(id==g_tg_lastId || GlobalVariableCheck(replayKey)) { FileDelete(TG_CMD_FILE,FILE_COMMON); return; }
   string secret=TG_ReadAll("TG_CMD_SECRET.txt");
   if(secret=="")       { TG_Result(id,"ERR","secret absent cote EA"); return; }
   string payload=ver+";"+id+";"+tss+";"+uid+";"+action+";"+sym+";"+p1+";"+p2+";"+p3;
   if(TG_Sha256Hex(secret+";"+payload)!=sig) { TG_Result(id,"REFUSE","signature invalide"); return; }
   long ts=StringToInteger(tss);
   // Péremption 25 s < attente bot (30 s) : après le TIMEOUT bot, la commande ne peut PLUS
   // s'exécuter même si le terminal était gelé (fix revue : fenêtre de double exécution).
   if(MathAbs((long)TimeGMT()-ts)>25)        { TG_Result(id,"REFUSE","commande perimee (>25 s)"); return; }
   g_tg_lastId=id;
   GlobalVariableSet(replayKey,(double)TimeGMT());
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)
                                             { TG_Result(id,"REFUSE","compte NON demo : pont verrouille"); return; }
   // Le fichier est consommé AVANT l'exécution (fix revue : un crash entre trade et résultat
   // ne doit jamais laisser la commande rejouable). Le verdict part ensuite via TG_Result.
   FileDelete(TG_CMD_FILE,FILE_COMMON);
   PrintFormat("[TG_CMD] id=%s uid=%s action=%s %s",id,uid,action,sym);
   if(action=="CLOSE")  { TG_DoClose(id,sym,p1);          return; }
   if(action=="CANCEL") { TG_DoCancel(id,sym,p1);         return; }
   if(action=="MODIFY") { TG_DoModify(id,sym,p1,p2,p3);   return; }
   if(action=="OPEN")   { TG_DoOpen(id,sym,p1,p2,p3);     return; }
   if(action=="LIMIT")  { TG_DoLimit(id,sym,p1,p2,p3);    return; }
   if(action=="SET")    { TG_DoSet(id,sym,p1);            return; }
   TG_Result(id,"ERR","action inconnue");
}

void TG_ExportPositions()
{
   // Écriture ATOMIQUE (fix revue : photo partielle lisible pendant le truncate-then-write) :
   // on écrit un .tmp puis FileMove le remplace d'un coup.
   int h=FileOpen("TG_POS.tmp",FILE_WRITE|FILE_COMMON|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) return;
   FileWriteString(h,StringFormat("T;%I64d\n",(long)TimeGMT()));
   // Les champs AJOUTES le sont toujours EN FIN de ligne : le bot lit par index, inserer au milieu
   // casserait silencieusement son parseur.
   double floatPnl=0.0;
   double eqNow=AccountInfoDouble(ACCOUNT_EQUITY);   // pour exprimer le risque de chaque position en %
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      string sym=PositionGetString(POSITION_SYMBOL);
      int d=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
      bool isBuy=((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY);
      ulong m=(ulong)PositionGetInteger(POSITION_MAGIC);
      // origine : AUTO (moteur zone), MANUEL (pont Telegram) ou LEGACY (ancien systeme)
      string org=ZX_IsZoneMagic(m)?"AUTO":((m>=4000000000&&m<4100000000)?"MANUEL":"LEGACY");
      double pnl=PositionGetDouble(POSITION_PROFIT);
      floatPnl+=pnl;
      // commentaire de position : porte la cle de zone "ZL:..." -> relie la position au signal.
      // On neutralise ';' et retours ligne, sinon le commentaire decalerait les colonnes du bot.
      string cmt=PositionGetString(POSITION_COMMENT);
      StringReplace(cmt,";","/"); StringReplace(cmt,"\n"," "); StringReplace(cmt,"\r"," ");
      // RISQUE REEL DE LA POSITION, en % d'equite (21/07). Ajoute en 13e colonne, a la FIN, pour ne
      // decaler aucun lecteur existant. Pourquoi l'EA et pas le cerveau : lui seul connait la valeur
      // du point du broker (OrderCalcProfit). Cote Python on ne pouvait que la DEVINER — donc mentir.
      // Sert a mesurer en shadow le cumul de risque par actif ET par sens (le vrai empilement).
      double posRisk=0.0;
      double pOpen=PositionGetDouble(POSITION_PRICE_OPEN), pSl=PositionGetDouble(POSITION_SL);
      if(pSl>0.0 && eqNow>0.0)
      {
         double lpl=ZX_LossPerLot(sym,isBuy?1:-1,pOpen,pSl);
         if(lpl>0.0) posRisk=lpl*PositionGetDouble(POSITION_VOLUME)/eqNow*100.0;
      }
      FileWriteString(h,StringFormat("P;%I64u;%s;%s;%.2f;%s;%s;%s;%.2f;%s;%I64d;%s;%.4f\n",tk,sym,isBuy?"BUY":"SELL",
         PositionGetDouble(POSITION_VOLUME),DoubleToString(PositionGetDouble(POSITION_PRICE_OPEN),d),
         DoubleToString(PositionGetDouble(POSITION_SL),d),DoubleToString(PositionGetDouble(POSITION_TP),d),
         pnl,org,(long)PositionGetInteger(POSITION_TIME),cmt,posRisk));
   }
   // Photo compte prise au meme instant que les positions ci-dessus (le rappel matinal doit pouvoir
   // dire equity/balance/flottant sans recouper un autre fichier ecrit a une autre seconde).
   double eq=AccountInfoDouble(ACCOUNT_EQUITY), bal=AccountInfoDouble(ACCOUNT_BALANCE);
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong tk=OrderGetTicket(i); if(tk==0) continue;
      string sym=OrderGetString(ORDER_SYMBOL);
      int d=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
      string typ=EnumToString((ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE));
      StringReplace(typ,"ORDER_TYPE_","");
      ulong om=(ulong)OrderGetInteger(ORDER_MAGIC);
      string oorg=ZX_IsZoneMagic(om)?"AUTO":((om>=4000000000&&om<4100000000)?"MANUEL":"LEGACY");
      // Le COMMENTAIRE ("ZL:<UT>:<hash>") est ajoute en FIN de ligne : c'est lui qui identifie la
      // ZONE. Sans lui, le rapprochement appariait un ordre a un plan par PROXIMITE DE PRIX et
      // confondait deux horizons (21/07 : ordre USOIL M15 compare au plan H4, 3,5 cents d'ecart).
      string ocmt=OrderGetString(ORDER_COMMENT);
      StringReplace(ocmt,";","/");
      FileWriteString(h,StringFormat("O;%I64u;%s;%s;%.2f;%s;%s;%s;%s;%s\n",tk,sym,typ,
         OrderGetDouble(ORDER_VOLUME_CURRENT),DoubleToString(OrderGetDouble(ORDER_PRICE_OPEN),d),
         DoubleToString(OrderGetDouble(ORDER_SL),d),DoubleToString(OrderGetDouble(ORDER_TP),d),oorg,ocmt));
   }
   // TOTAUX en fin de fichier. Le flottant est la SOMME des profits des lignes P ci-dessus
   // (donc sans swap/commission) : coherent avec ce que le bot affiche ligne par ligne.
   FileWriteString(h,StringFormat("A;%.2f;%.2f;%.2f\n",eq,bal,floatPnl));
   FileClose(h);
   FileMove("TG_POS.tmp",FILE_COMMON,"TG_POS.txt",FILE_COMMON|FILE_REWRITE);
}

//--- point d'entrée appelé depuis OnTick quand UseZoneFeed=true ---
void OmniZoneExec_OnTick()
{
   bool master=ZX_IsMasterChart();
   if(master) GlobalVariableSet(ZX_MasterHeartbeatKey(),(double)TimeGMT());
   bool exportOwner=master || !ZX_MasterActive() || !ZX_MasterCovers(g_symbol);
   if(exportOwner) ZX_ExportBars();        // les charts secondaires peuvent seulement maintenir les données
   if(master) ZX_SyncOrders();             // ordres, annulations et journal : maître unique
   if(master) ZX_LogFills();
   if(master) TG_ProcessCommand();         // pont Telegram MANUEL (démo) : un seul exécuteur
   // Scans HistorySelect lourds (ACCT zone-only + capture des clôtures) : au plus 1×/15s (perf 24/7).
   if(master && TimeCurrent()-g_zx_lastHeavy>=15)
   {
      g_zx_lastHeavy=TimeCurrent();
      ZX_ExportAcct();
      ZX_LogCloses();
      ZX_PruneLatches();
      TG_ExportPositions();                         // photo positions/ordres pour le menu Telegram
   }
}

#endif // OMNI_ZONE_EXEC_MQH
