# EXITS-AI — Conception de l'expérience (sortie ML, entrées intactes)

> Statut : SPEC / PROPOSITION. Aucune exécution, aucun déploiement. À déployer par l'orchestrateur après revue.
> Date : 2026-06-23. EA cible : `src/EA_CHOCH_H4.mq5`. Entrées NON touchées (CHoCH + OB inchangés).

## 0. Cadre et honnêteté de départ

**Constat mesuré ([[exits-portfolio-findings]])** : les sorties RÈGLE (TRAIL / PARTIAL / 2R / 3R) ne battent
PAS le TP fixe 1R. L'edge CHoCH/AGT est un edge de **timing court, pas de runner** : laisser courir rend du R
aux pertes. FIX1R est le seul mode positif robuste OOS.

**L'idée nouvelle testée ici** : non pas une *règle* de sortie, mais un **modèle ML** qui, *en cours de trade*,
à chaque barre, prédit s'il vaut mieux **sortir maintenant** que **tenir jusqu'à l'issue connue (TP/SL)**.
C'est une question différente de « 2R bat-il 1R ? » : on ne change pas la cible, on apprend à **abandonner tôt
les trades qui vont finir en SL** tout en **gardant** ceux qui vont toucher le TP.

**Pari implicite (à falsifier, pas à supposer)** : il existe, dans le chemin intra-trade (MFE/MAE/temps/momentum),
un signal exploitable que l'entrée ne contenait pas. **Ce pari peut parfaitement être faux** — auquel cas le
résultat honnête est « le chemin intra-trade n'informe pas la sortie mieux que tenir 1R », et on garde FIX1R.
C'est un résultat acceptable et probable. On construit l'expérience pour pouvoir **conclure ça proprement**,
pas pour fabriquer un edge.

**Garde-fous hérités (non négociables)** :
- Pas de pooling inter-paires pour juger (leçon AUC 0.498 poolé vs USDJPY 0.60 par paire). Walk-forward **par paire**.
- Prouver l'edge en Python OOS **AVANT** d'embarquer quoi que ce soit dans l'.ex5 (leçon V1→V7 + ONNX).
- L'IA reste **transparente** (XGBoost → ONNX), jamais une boîte noire « déguisée en science ».
- La sortie ML ne touche JAMAIS l'entrée. SL dur reste TOUJOURS en place (filet broker).

---

## 1. Données à logger (par trade ET par barre) — et POURQUOI

Problème critique : **les journaux actuels ne loggent QUE l'entrée et la clôture** (`OnTradeTransaction` → ligne
CLOSE). Le **chemin intra-trade n'existe pas**. Sans lui, aucun modèle de sortie n'est entraînable. Il faut donc
un **deuxième flux de log**, échantillonné **une fois par barre H4 close** tant qu'une position du Magic est ouverte.

### 1.1 Clé de liaison
- `trade_id` = ticket de position (POSITION_TICKET). Permet de raccrocher chaque snapshot de barre à l'entrée
  (features d'entrée déjà loggées) et à la clôture (issue réelle). **Indispensable** pour étiqueter sans look-ahead.

### 1.2 Snapshot par barre (nouveau CSV `intrabar`)
Pour chaque barre H4 close pendant laquelle la position est ouverte :

| Champ | Définition | POURQUOI |
|---|---|---|
| `trade_id` | ticket position | jointure entrée↔chemin↔issue |
| `symbol` | paire | filtre par paire (pas de pooling) |
| `bar_idx` | nb de barres H4 écoulées depuis l'entrée (0,1,2…) | **le temps dans le trade** : un CHoCH qui n'a pas payé en N barres est probablement mort (edge court) |
| `dt` | datetime de la barre | audit / merge news / DST |
| `dir` | +1/−1 | signe du R, momentum aligné ou non |
| `r_now` | (prix_courant − entry)/R signé, R = SL_ATR_Multiplier·ATR_entrée | **le P&L courant en unités R** : le cœur du signal |
| `mfe_r` | max favorable excursion depuis l'entrée, en R | un trade qui a touché +0.8R puis reflue ≠ un trade jamais parti |
| `mae_r` | max adverse excursion depuis l'entrée, en R | proximité du SL = probabilité de finir en SL |
| `bars_since_mfe` | barres depuis le pic de MFE | **reflux** : MFE atteint il y a 3 barres et ça redescend = signal de sortie |
| `dist_tp_r` | (TP − prix)/R signé (≥0 = pas encore atteint) | « combien de chemin reste » |
| `dist_sl_r` | (prix − SL)/R signé | « coussin avant le SL » |
| `atr_now` | ATR(14) H4 courant | régime de volatilité courant (peut diverger de l'ATR d'entrée) |
| `atr_ratio` | atr_now / atr_entrée | **expansion/contraction de vol** depuis l'entrée |
| `adx_now` | ADX(14) courant | force de tendance courante (déjà calculé dans l'EA) |
| `rsi_now` | RSI(14) courant | sur-achat/survente → essoufflement |
| `ema_dist_atr` | (close − EMA50)/atr_now signé selon dir | alignement structurel courant |
| `session` | session de la barre | comportement intra-trade dépend de la liquidité |
| `dist_news_min` | minutes à la prochaine HIGH (si dispo, sinon vide) | **optionnel** ; news = carburant mesuré ([[ai-news-architecture]]). Loggé si dispo, le modèle de prod tournera SANS (cf. piège dist_news ONNX) |

> Note : MFE/MAE doivent être calculés en intra-barre **borné par la barre close** (high/low de la barre),
> pas tick par tick, pour rester reproductible en backtest sur barres et cohérent entre backtest/démo.

### 1.3 Ce qui est déjà loggé et qu'on réutilise (ligne d'entrée + CLOSE)
- Entrée : `Entry, SL, TP, ATR(entrée), Dir, Session, Context(tendance/ADX/RSI)` → **features statiques d'entrée**.
- CLOSE : `Profit, ExitPrice, ExitReason(SL/TP/OTHER)` → **l'issue réelle** = la vérité pour étiqueter.

L'ATR d'entrée est requis pour normaliser tout en R **de façon figée** (le R d'un trade ne doit pas bouger
quand l'ATR bouge — sinon l'étiquette devient incohérente). On le récupère via la ligne ENTER du journal existant,
ou on le re-loggue dans le 1er snapshot (`bar_idx=0`).

---

## 2. La cible ML exacte et l'étiquetage SANS look-ahead

### 2.1 Question posée au modèle
À chaque barre `N` d'un trade ouvert : **« sortir au close de cette barre rapporte-t-il plus que laisser le
trade aller jusqu'à son issue connue (TP ou SL) ? »**

### 2.2 Étiquette (label binaire `should_exit_now`)
Pour un snapshot à la barre `N`, soit :
- `r_now[N]` = R réalisé si on sort **au close de la barre N**.
- `r_final` = R réalisé à l'issue **réelle** du trade (+RiskReward si TP, −1 si SL, valeur réelle si autre).

Définition :
```
should_exit_now = 1  si  r_now[N]  >  r_final + marge_couts
                = 0  sinon
```
- `marge_couts` (≈ 0.05–0.10 R) = on n'exige une sortie anticipée QUE si elle bat l'issue **nettement**,
  pour ne pas hacher des trades à gain quasi-identique (chaque sortie anticipée coûte spread+commission).
- **Pas de look-ahead** : `r_final` est l'issue *déjà connue* du trade au moment de l'**entraînement offline**
  (on a la clôture dans l'historique). Le modèle, lui, ne voit à l'inférence QUE les features disponibles à la
  barre N (`r_now, mfe_r, mae_r, bars_idx, adx_now…`) — **jamais** `r_final` ni aucune barre future. C'est le
  point clé : l'étiquette utilise le futur (légitimement, offline), les **features non**.

### 2.3 Variante de cible (à mesurer, pas à présumer)
Deux formulations à comparer en validation (la plus simple gagne en cas d'égalité) :
- **(A) Classification** `should_exit_now` (ci-dessus) → seuil de proba pour décider la sortie.
- **(B) Régression** : prédire `r_final − r_now[N]` (gain espéré à tenir). Sortir si prédiction < `−marge`.
  Plus informative mais plus dure à calibrer et plus exposée au surajustement → **(A) en priorité**.

### 2.4 Pièges d'étiquetage à éviter explicitement
- **Une position = plusieurs snapshots corrélés** (les barres d'un même trade ne sont PAS i.i.d.). → Le split
  train/test doit être **par trade entier** (et par bloc temporel), jamais par snapshot aléatoire, sinon des
  barres du même trade fuient entre train et test = AUC gonflée bidon.
- **Déséquilibre** : la plupart des barres auront `should_exit_now=0` (FIX1R est déjà bon). Mesurer en
  precision/recall sur la classe 1 + **gain économique simulé**, pas juste l'accuracy.
- **Le SL est toujours là** : même si le modèle dit « tenir », le SL dur protège. Le modèle n'ajoute qu'une
  **option de sortie anticipée**, il n'enlève jamais le filet.

---

## 3. Protocole de validation (walk-forward OOS, par paire)

Même discipline que pour les filtres d'entrée ([[ai-news-architecture]]), avec la rigueur tirée du désastre du pooling.

1. **Par paire, jamais poolé.** Un modèle de sortie par paire candidate (commencer par USDJPY/USDCHF qui ont
   déjà du signal exploitable ; tester EURUSD-OB et XAU mais s'attendre à du bruit, comme pour les entrées).
2. **Walk-forward temporel** : fenêtres glissantes (ex. train 2021–2023 → test 2024 ; avancer). Découpe **par
   trade** dans chaque fenêtre (aucun trade à cheval entre train et test). Reporter l'AUC OOS **agrégée sur les
   fenêtres OOS**, pas un holdout unique (un seul split = mirage, déjà vu PF 1.51 démenti).
3. **Métrique de décision = économique, pas l'AUC seule.** Rejouer la politique de sortie ML sur les trades OOS
   et comparer le P&L / PF / DD **vs FIX1R** sur les **mêmes trades, mêmes entrées**. Le seul juge qui compte :
   **« ML-exit bat-il FIX1R net de coûts, OOS, par paire ? »** Chaque sortie anticipée paie spread+commission ;
   l'inclure dans la simulation.
4. **Critère de réussite honnête** : amélioration OOS **stable sur ≥2 fenêtres** ET sur ≥1 paire indépendante,
   marge au-delà du bruit (n suffisant — USDJPY ~277 trades × ~plusieurs barres chacun = millier(s) de snapshots,
   mais le n **effectif** reste le nombre de **trades**, pas de snapshots). Si une seule fenêtre/paire passe →
   **multiple-testing**, exiger triple-confirmation (comme USDJPY pour les entrées).
5. **Baseline obligatoire** : comparer aussi à des **règles triviales de sortie** (« sortir si bars_idx>K »,
   « sortir si mae_r>0.7 », « sortir au 1er reflux après mfe_r>0.5 »). Si une règle 1-paramètre égale le ML,
   **garder la règle** (transparente, pas de modèle). Le ML doit *battre la meilleure règle simple*, pas juste FIX1R.

---

## 4. Modifications MQL5 pour logger l'intra-trade (`EA_CHOCH_H4.mq5`)

Principe : **ne touche pas la logique d'entrée/sortie**. Ajoute uniquement un **logger par barre** des positions
ouvertes du Magic, dans un **nouveau CSV** distinct du journal existant. On réutilise les handles ATR/ADX/RSI/EMA
déjà créés en `OnInit`.

### 4.1 Nouveaux inputs
```mql5
input bool   EnableIntrabarLog   = true;                       // log du chemin intra-trade (pour EXITS-AI)
input string IntrabarCSVFileName = "EA_CHOCH_H4_Intrabar.csv";
```

### 4.2 Structure de suivi par position (en-tête globals)
```mql5
struct PosTrack { ulong ticket; double entry; double sl; double tp; double atrEntry;
                  int dir; double mfe; double mae; int barIdx; int barIdxMFE; datetime tEntry; bool used; };
PosTrack g_track[];   // une entrée par position ouverte du Magic
```

### 4.3 Hook dans OnTick (après la détection d'entrée, une fois/barre)
`OnTick` ne s'exécute déjà qu'une fois par barre close (garde `t==g_lastBarTime`). On y ajoute l'appel logger
**après** `ProcessClosedBar()` :
```mql5
void OnTick()
{
   datetime t=iTime(g_symbol,Timeframe,0);
   if(t<=0 || t==g_lastBarTime) return;
   g_lastBarTime=t;
   ProcessClosedBar();
   if(EnableIntrabarLog) LogIntrabarSnapshots();   // <-- AJOUT : chemin intra-trade
}
```

### 4.4 Fonction de snapshot (nouvelle)
```mql5
void LogIntrabarSnapshots()
{
   // ATR/ADX/RSI/EMA courants (handles deja crees en OnInit), lus sur barre close shift 1
   double a[1],adx[1],rsi[1],ema[1];
   double atrNow=0, adxNow=0, rsiNow=0, emaNow=0;
   if(CopyBuffer(g_atrHandle,0,1,1,a)==1)   atrNow=a[0];
   if(CopyBuffer(g_adxHandle,0,1,1,adx)==1) adxNow=adx[0];
   if(CopyBuffer(g_rsiHandle,0,1,1,rsi)==1) rsiNow=rsi[0];
   if(CopyBuffer(g_emaHandle,0,1,1,ema)==1) emaNow=ema[0];
   double hi=iHigh(g_symbol,Timeframe,1), lo=iLow(g_symbol,Timeframe,1), cl=iClose(g_symbol,Timeframe,1);

   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong tk=PositionGetTicket(i); if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=g_symbol) continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC)!=MagicNumber) continue;

      int idx=FindTrack(tk);
      if(idx<0) idx=AddTrack(tk);                 // 1er snapshot de cette position -> fige entry/SL/TP/atrEntry
      if(idx<0) continue;

      int dir=g_track[idx].dir;
      double entry=g_track[idx].entry, R=MathAbs(entry-g_track[idx].sl);
      if(R<=0) continue;

      // MFE/MAE bornes par la barre close (reproductible backtest barres <-> demo)
      double favPx =(dir==1)?hi:lo;               // extreme favorable de la barre
      double advPx =(dir==1)?lo:hi;               // extreme defavorable
      double favR=(dir==1)?(favPx-entry)/R:(entry-favPx)/R;
      double advR=(dir==1)?(advPx-entry)/R:(entry-advPx)/R;   // >0 = en faveur
      if(favR>g_track[idx].mfe){ g_track[idx].mfe=favR; g_track[idx].barIdxMFE=g_track[idx].barIdx; }
      if(-advR>g_track[idx].mae) g_track[idx].mae=-advR;      // mae stocke en R positif adverse

      double rNow =(dir==1)?(cl-entry)/R:(entry-cl)/R;
      double tp=g_track[idx].tp, sl=g_track[idx].sl;
      double distTP=(dir==1)?(tp-cl)/R:(cl-tp)/R;
      double distSL=(dir==1)?(cl-sl)/R:(sl-cl)/R;
      double atrRatio=(g_track[idx].atrEntry>0)?atrNow/g_track[idx].atrEntry:0;
      double emaDistAtr=(atrNow>0)?((dir==1)?(cl-emaNow):(emaNow-cl))/atrNow:0;

      WriteIntrabar(tk, g_track[idx].barIdx, dir, rNow, g_track[idx].mfe, g_track[idx].mae,
                    g_track[idx].barIdx-g_track[idx].barIdxMFE, distTP, distSL,
                    atrNow, atrRatio, adxNow, rsiNow, emaDistAtr);

      g_track[idx].barIdx++;
   }
}

int  FindTrack(ulong tk){ for(int k=0;k<ArraySize(g_track);k++) if(g_track[k].used && g_track[k].ticket==tk) return k; return -1; }
int  AddTrack(ulong tk)
{
   if(!PositionSelectByTicket(tk)) return -1;
   int dir=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)?1:-1;
   double atrE=0; double a[1]; if(CopyBuffer(g_atrHandle,0,1,1,a)==1) atrE=a[0];
   int n=ArraySize(g_track); ArrayResize(g_track,n+1);
   g_track[n].ticket=tk; g_track[n].entry=PositionGetDouble(POSITION_PRICE_OPEN);
   g_track[n].sl=PositionGetDouble(POSITION_SL); g_track[n].tp=PositionGetDouble(POSITION_TP);
   g_track[n].atrEntry=atrE; g_track[n].dir=dir; g_track[n].mfe=0; g_track[n].mae=0;
   g_track[n].barIdx=0; g_track[n].barIdxMFE=0; g_track[n].tEntry=TimeCurrent(); g_track[n].used=true;
   return n;
}
```

### 4.5 Écriture CSV (nouveau fichier, en-tête figé = ordre des features)
```mql5
int OpenIntrabarCSV(){ int f=FILE_CSV|FILE_READ|FILE_WRITE|FILE_SHARE_READ|FILE_SHARE_WRITE;
                       if(UseCommonCSVFolder) f|=FILE_COMMON; return FileOpen(IntrabarCSVFileName,f,';'); }

void WriteIntrabar(ulong tk,int barIdx,int dir,double rNow,double mfe,double mae,int barsSinceMFE,
                   double distTP,double distSL,double atrNow,double atrRatio,double adx,double rsi,double emaDistAtr)
{
   if(!EnableIntrabarLog) return;
   int h=OpenIntrabarCSV(); if(h==INVALID_HANDLE) return;
   if(FileSize(h)==0)
      FileWrite(h,"trade_id","symbol","dt","bar_idx","dir","r_now","mfe_r","mae_r","bars_since_mfe",
                  "dist_tp_r","dist_sl_r","atr_now","atr_ratio","adx_now","rsi_now","ema_dist_atr","session");
   FileSeek(h,0,SEEK_END);
   FileWrite(h,(long)tk,g_symbol,TimeToString(TimeCurrent(),TIME_DATE|TIME_MINUTES),barIdx,
             (dir==1?"BUY":"SELL"),
             DoubleToString(rNow,4),DoubleToString(mfe,4),DoubleToString(mae,4),barsSinceMFE,
             DoubleToString(distTP,4),DoubleToString(distSL,4),DoubleToString(atrNow,_Digits),
             DoubleToString(atrRatio,4),DoubleToString(adx,1),DoubleToString(rsi,1),
             DoubleToString(emaDistAtr,4),CurrentSession());
   FileClose(h);
}
```

### 4.6 Nettoyage des positions fermées (optionnel mais propre)
À chaque appel de `LogIntrabarSnapshots`, marquer `used=false` les tracks dont le ticket n'est plus dans
`PositionsTotal()` (évite la croissance du tableau sur longs backtests). Pas indispensable pour la correction,
seulement pour la mémoire.

### 4.7 Phase 1 = LOG SEULEMENT (aucune action de sortie)
**Cette modif ne fait que LOGGER.** Elle ne sort d'aucun trade. On déploie d'abord ce logger en backtest +
démo, on accumule le dataset intra-trade, on entraîne/valide en Python OOS. **Seulement si** la validation OOS
par paire bat FIX1R *et* la meilleure règle simple, on ajoute en Phase 2 un `ExitMode=ML` (ONNX embarqué,
gate de sortie au close de barre, SL dur conservé). Tant que ce n'est pas prouvé : **rien ne sort, FIX1R reste**.

### 4.8 Jointure pour le dataset (Python, offline)
`intrabar.csv` (chemin) ⨝ `journal.csv` (ENTER → features statiques + CLOSE → `r_final`, exit_reason) **sur
`trade_id`**. `r_final` calculé depuis Profit/ExitPrice de la ligne CLOSE → étiquette `should_exit_now` (§2.2).
Cohérence backtest↔démo vérifiée comme pour ONNX (reproduire les mêmes lignes).

---

## 5. Risque de surajustement — et comment le cadrer

Le projet a déjà été piégé deux fois : **V1→V7** (paramètres optimisés in-sample qui meurent OOS) et le
**pooling** (AUC 0.498 poolé masquant USDJPY 0.60). EXITS-AI est **plus exposé**, pas moins, parce que :

- **n effectif faible.** Le dataset *paraît* gros (milliers de snapshots) mais les snapshots d'un même trade
  sont corrélés : le **n réel = nombre de trades** (USDJPY ~277, XAU ~55, EURUSD ~60). Entraîner un arbre sur
  des centaines de features-corrélées avec ~quelques centaines de trades = surajustement quasi-garanti si on
  n'est pas discipliné. → **Peu de features, peu de profondeur d'arbre, régularisation forte, split par trade.**
- **Multiple testing intra-trade.** Tester « sortir à barre 2 / 3 / au reflux / si mae>0.6 / si rsi… » sur les
  mêmes données génère mécaniquement un « gagnant » par hasard. → **Walk-forward + ≥2 fenêtres + ≥1 paire
  indépendante + comparaison à la règle simple.** Un gagnant sur 1 split = bruit, traité comme tel.
- **Le biais de l'étiquette.** `should_exit_now` connaît l'issue : un modèle qui sur-apprend peut « deviner »
  des configurations de barres spécifiques au dataset. → `marge_couts` non nulle, validation **économique** nette
  de coûts (et non l'AUC), et test sur paires/fenêtres jamais vues.

**Cadrage opérationnel (les règles dures de cette expérience) :**
1. **Borne supérieure de complexité** : XGBoost `max_depth ≤ 3`, `n_estimators` modéré, `min_child_weight` élevé,
   `subsample/colsample < 1`. Pas de LSTM tant que XGBoost n'a pas prouvé un signal.
2. **Split par trade et par temps** (jamais par snapshot aléatoire). Walk-forward, pas de holdout unique.
3. **Le ML doit battre la meilleure règle simple**, pas seulement FIX1R. Si une règle 1-paramètre suffit,
   on garde la règle (et on a quand même progressé : une sortie qui bat FIX1R, transparente).
4. **Juge = P&L net OOS par paire vs FIX1R**, marge au-delà du bruit, stable sur ≥2 fenêtres + triple-confirmation
   si une seule paire passe.
5. **Résultat « ça ne marche pas » est un succès méthodologique.** Le projet a déjà clos honnêtement le filtrage
   d'entrée générique, le grid, le scalping, DeepSeek-gate. Si le chemin intra-trade n'informe pas la sortie,
   on l'écrit, on garde FIX1R, et on n'embarque rien. **Ne jamais forcer un ExitMode=ML in-sample dans l'.ex5.**

**Honnêteté sur la difficulté** : c'est un projet **dur**. L'issue la plus probable, vu que FIX1R domine déjà et
que l'edge est « court », est que la marge ML soit petite et fragile par paire. Le livrable de valeur garanti est
le **dataset intra-trade** (qui manque aujourd'hui et débloque *toute* recherche de sortie, ML ou règle) et un
**verdict OOS propre**. Le gain de PF, lui, n'est pas acquis — et on ne le fabriquera pas.

---

## Résumé exécutable
- **Phase 0 (maintenant)** : ajouter le **logger intra-trade** à `EA_CHOCH_H4.mq5` (§4) — LOG SEULEMENT, aucune
  sortie modifiée, entrées intactes, nouveau CSV `*_Intrabar.csv`, clé `trade_id`.
- **Phase 1** : backtest+démo pour accumuler le chemin (MFE/MAE/R/temps/ADX/RSI/ATR par barre), joindre au
  journal existant sur `trade_id`, étiqueter `should_exit_now` sans look-ahead (§2).
- **Phase 2** : XGBoost peu profond, **walk-forward par paire**, jugé en **P&L net OOS vs FIX1R et vs la meilleure
  règle simple** (§3). Cadrage anti-surajustement strict (§5).
- **Phase 3 (conditionnelle)** : seulement si Phase 2 bat FIX1R OOS de façon stable → ExitMode=ML via ONNX,
  SL dur conservé. Sinon : on garde FIX1R et on documente le verdict.
