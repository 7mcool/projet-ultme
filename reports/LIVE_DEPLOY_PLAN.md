# LIVE_DEPLOY_PLAN.md — Déploiement live correct + garde-équité

> Date : 2026-06-24. Auteur : agent (plan/spec/code uniquement — **AUCUNE exécution VPS**).
> L'orchestrateur déploie après revue.
>
> **ANCRAGE HONNÊTE (à répéter à l'utilisateur avant tout passage réel)** :
> - L'edge est **réel mais petit et régime-favorable**. Portefeuille B costé 2021-2026 = **PF ~1.16**
>   (régime clément, 1 seul macro-régime, zéro crise dans la fenêtre). USDJPY mesuré **PF 1.18 (clément)
>   → 0.86 (crise 2008)**.
> - Périmètre validé = **EURUSD (filtre Order Block)** + **USDJPY (CHoCH mécanique)**. Les autres majeures
>   n'ont **pas d'edge**. AlphaGo/Or = basse fréquence, complémentaire mais peu de signaux.
> - **Espérances de risque MESURÉES** (proxy CHoCH, `tools/portfolio_risk_scale.py` + `regime_sizer.py`) :
>   1 % → DD ~18 % (calme) / jusqu'à 33 % avec garde-équité en crise ;
>   2 % → DD ~34 % ; 5 % → DD 56 % ; **10 % → DD 93 %** ; **20 % → ruine en ~9 mois** ; **50 % → ruine en jours**.
>   Ces chiffres ne sont **pas négociables** : un compte « haut risque » est conçu pour mourir, c'est une
>   **observation**, pas une stratégie.
> - Le **garde-équité** (réduire le lot quand le drawdown courant dépasse 8 %/16 %) **MARCHE** : il halve le DD
>   de crise (USDJPY 2008 : −64 %→−31 %, DD 66.8 %→33.2 %) au prix d'un peu de gain en calme. C'est la
>   **première brique de protection** qui survit au test crise. Caveat : mesuré sur proxy CHoCH ; principe
>   robuste, à reconfirmer sur le vrai EA en démo.

---

## 0. Constat de départ (bug live diagnostiqué)

- Conteneur LIVE = `metatrader-5-8haa-mt5-1`. L'EA `EA_FOREX` y est attaché à **UN SEUL graphique `EURJPYz`**
  → il ne trade **que EURJPY**, qui est **HORS périmètre validé**. C'est le bug à corriger.
- Cible correcte : `EA_FOREX` doit tourner sur **`EURUSDz` (avec `RequireOBContext=true`)** + **`USDJPYz`
  (CHoCH mécanique, OB off)**. `EA_AG_TRADER` reste sur `XAUUSD` (0 signal = normal, basse fréquence).
- **Règle d'or** : on valide d'abord sur le **banc d'essai `metatrader-5-umed-mt5-1`**, JAMAIS directement sur
  le conteneur LIVE `8haa` (ne jamais tuer son terminal).
- L'EA déployé est `src/EA_FOREX.mq5` (variante de `EA_CHOCH_H4` avec **cap d'exposition agrégé** déjà présent
  via GlobalVariables : `EnablePortfolioCap` / `MaxAggregateRiskPct` / `RiskLedgerPrefix`).

> Note importante (un graphique = une instance, un symbole) : en MT5, **une instance d'EA ne trade QUE le
> symbole de son graphique**. Pour trader 2 paires il faut **2 graphiques**, chacun portant sa propre
> instance d'`EA_FOREX` avec son `.set`. Il n'existe pas de mode « multi-symboles » dans cet EA
> (`g_symbol = _Symbol` au `OnInit`). C'est exactement la cause du bug EURJPY-seul.

---

## 1. Attacher correctement les EA validés sur le banc d'essai `metatrader-5-umed-mt5-1`

### 1.1 Fichiers `.set` à utiliser (déjà au repo, ou à créer)

| Graphique | EA | `.set` | Réglages clés |
|---|---|---|---|
| `EURUSDz` H4 | `EA_FOREX` | `sets/EA_FOREX_EURUSD_OB.set` (nouveau) | `RequireOBContext=true`, `MagicNumber=2026061790`, `RiskPercentBase=1.0` |
| `USDJPYz` H4 | `EA_FOREX` | `sets/EA_FOREX_USDJPY.set` (nouveau) | `RequireOBContext=false`, `MagicNumber=2026061791`, `RiskPercentBase=1.0` |
| `XAUUSD` H4 | `EA_AG_TRADER` | `sets/EA_AG_TRADER_validated.set` | inchangé |

> **MagicNumber distinct par paire** : impératif. Toutes les routines de comptage (`HasOpenPositionOnSymbol`,
> `CountTradesToday`, `GetDrawdownPercent`) filtrent par `(symbol, magic)`. Deux instances `EA_FOREX` avec le
> **même** magic sur 2 symboles ne se gênent pas (le filtre symbole les sépare), mais des magics distincts
> rendent le journal et le registre de risque (`RISKLEDGER.<magic>.<symbol>`) non ambigus. **USDJPY → 2026061791.**

Contenu proposé de `sets/EA_FOREX_EURUSD_OB.set` (dérivé de `EA_FOREX.set` + OB on) :

```
; EA_FOREX - EURUSDz - CHoCH H4 + filtre Order Block (perimetre valide). Demo banc d'essai d'abord.
SymbolToTrade=
RequireOBContext=true||false||0||true||N
MagicNumber=2026061790||2026061790||1||20260617900||N
SL_ATR_Multiplier=2.0||2.0||0.200000||2.0||N
RiskReward=1.0||1.0||0.200000||1.0||N
Swing_Left_Bars=2||2||1||2||N
Swing_Right_Bars=2||2||1||2||N
RiskPercentBase=1.0||1.0||0.200000||1.0||N
CommissionPerLotPerSide=0.0||0.0||0.350000||0.0||N
EnablePortfolioCap=true||false||0||true||N
MaxAggregateRiskPct=4.0||4.0||2.000000||20.0||N
MaxDrawdownPercent=12.0||12.0||1.200000||12.0||N
MaxTradesPerDay=3||3||1||3||N
AllowDemoOnly=true||false||0||true||N
DiagnosticOnly=false||false||0||true||N
EnableCSVJournal=true||false||0||true||N
CSVFileName=EA_FOREX_EURUSD.csv
```

Contenu proposé de `sets/EA_FOREX_USDJPY.set` :

```
; EA_FOREX - USDJPYz - CHoCH H4 mecanique (OB OFF, perimetre valide). Demo banc d'essai d'abord.
SymbolToTrade=
RequireOBContext=false||false||0||true||N
MagicNumber=2026061791||2026061791||1||20260617910||N
SL_ATR_Multiplier=2.0||2.0||0.200000||2.0||N
RiskReward=1.0||1.0||0.200000||1.0||N
Swing_Left_Bars=2||2||1||2||N
Swing_Right_Bars=2||2||1||2||N
RiskPercentBase=1.0||1.0||0.200000||1.0||N
CommissionPerLotPerSide=0.0||0.0||0.350000||0.0||N
EnablePortfolioCap=true||false||0||true||N
MaxAggregateRiskPct=4.0||4.0||2.000000||20.0||N
MaxDrawdownPercent=12.0||12.0||1.200000||12.0||N
MaxTradesPerDay=3||3||1||3||N
AllowDemoOnly=true||false||0||true||N
DiagnosticOnly=false||false||0||true||N
EnableCSVJournal=true||false||0||true||N
CSVFileName=EA_FOREX_USDJPY.csv
```

> Les deux instances partagent le **même préfixe de registre** (`RiskLedgerPrefix="RISKLEDGER."` par défaut) →
> le cap agrégé `MaxAggregateRiskPct` voit bien la somme des risques ouverts des deux paires. Garder le préfixe
> identique sur EURUSD, USDJPY (et idéalement EA_AG_TRADER si on veut le cap or-inclus).

### 1.2 Pré-requis symboles (piège broker)

- Vérifier les **suffixes exacts** chez le broker du conteneur : `EURUSDz`, `USDJPYz`, `XAUUSD` (ou `XAUUSDz`).
  Le `z` est le suffixe Exness Zero. Si un symbole n'est **pas dans le Market Watch**, l'EA échoue au
  `SymbolSelect` (`CHOCH|INIT_FAIL|SELECT`). **Ajouter les 3 symboles au Market Watch avant d'attacher.**
- `Timeframe` est un input mais **le testeur/graphique impose la période** : ouvrir chaque graphique en **H4**.
  (Mémoire `tester-inputs-injectable` : tout `.set` s'injecte SAUF le Timeframe, qui suit le graphique.)

### 1.3 Procédure — compilation headless (préférée)

Le compile se fait dans le conteneur de backtest/banc via MetaEditor en ligne de commande (mémoire
`vps-forward-test` : compile headless OK, piège = chemin relatif → utiliser un chemin **absolu**).

```bash
# (orchestrateur, sur le VPS — NE PAS exécuter ici ; plan only)
# 1. Copier les sources à jour dans le MQL5/Experts du conteneur banc d'essai
docker cp src/EA_FOREX.mq5      metatrader-5-umed-mt5-1:/config/.wine/drive_c/.../MQL5/Experts/EA_FOREX.mq5
docker cp src/EA_AG_TRADER.mq5  metatrader-5-umed-mt5-1:/config/.wine/drive_c/.../MQL5/Experts/EA_AG_TRADER.mq5
docker cp src/AlphaGo_v11T.mq5  metatrader-5-umed-mt5-1:/config/.wine/drive_c/.../MQL5/Indicators/AlphaGo_v11T.mq5

# 2. Compiler headless (chemin ABSOLU obligatoire)
docker exec metatrader-5-umed-mt5-1 wine 'C:\\...\\MetaEditor64.exe' \
   /compile:'C:\\...\\MQL5\\Experts\\EA_FOREX.mq5' /log
# Vérifier "0 errors, 0 warnings" dans le .log ; un .ex5 doit apparaître à côté du .mq5.
```

> **Limite headless** : MetaEditor compile sans GUI, mais **attacher un EA à un graphique live ne se scripte
> PAS proprement** dans MT5 (pas d'API CLI pour « attach EA to chart »). Le forward-test live se pilote donc
> par la **GUI (VNC/KasmVNC)** — ou en pré-câblant la config dans le profil/`config/*.ini` au démarrage du
> terminal. Pour le banc d'essai, la voie GUI VNC ci-dessous est la plus sûre et observable.

### 1.4 Procédure — GUI VNC (banc d'essai `umed`)

1. **Se connecter** au KasmVNC du conteneur `metatrader-5-umed-mt5-1` (port VNC mappé du conteneur).
2. **Market Watch** : clic droit → *Symbols* → ajouter `EURUSDz`, `USDJPYz`, `XAUUSD` → *Show*.
3. **Autoriser le trading algo** : bouton *Algo Trading* (barre d'outils) **vert/ON**. Tools → Options →
   Expert Advisors → cocher *Allow Algorithmic Trading*. (Compte = **DÉMO** sur le banc d'essai.)
4. **Graphique EURUSDz H4** : File → New Chart → `EURUSDz` ; période **H4**. Glisser `EA_FOREX` dessus.
   Onglet *Inputs* → *Load* → `EA_FOREX_EURUSD_OB.set`. Vérifier `RequireOBContext=true`,
   `MagicNumber=2026061790`. OK.
5. **Graphique USDJPYz H4** : New Chart → `USDJPYz` H4. Glisser `EA_FOREX`. *Load* → `EA_FOREX_USDJPY.set`.
   Vérifier `RequireOBContext=false`, `MagicNumber=2026061791`. OK.
6. **Graphique XAUUSD H4** : New Chart → `XAUUSD` H4. Glisser `EA_AG_TRADER`. *Load* →
   `EA_AG_TRADER_validated.set`. OK.
7. **Vérifier l'attache** : chaque graphique doit afficher la **frimousse souriante** (EA actif) en haut à
   droite. Onglet *Experts* du terminal → lire les lignes `CHOCH|INIT_OK|sym=EURUSDz ...`,
   `...|sym=USDJPYz ...`, et `mode=DEMO` + `ORDRES AUTORISES`.
8. **Sauver le profil** : File → Profiles → *Save As* → `forward_validated` (réattache automatiquement les 3
   graphiques+EA au prochain démarrage du terminal). C'est la parade au bug « 1 graphique seul ».
9. **Laisser tourner 2-4 semaines** en démo, observer le CSV journal + Telegram + email avant tout LIVE.

### 1.5 Promotion vers le conteneur LIVE `8haa` (après revue, par l'orchestrateur)

- **Ne jamais tuer le terminal `8haa`.** Reproduire le profil `forward_validated` (3 graphiques + bons `.set`),
  **retirer/détacher l'attache EURJPYz seule** (= le bug), sauver le profil.
- Vérifier dans l'onglet *Experts* que les 3 `INIT_OK` apparaissent avec les **bons symboles** et le bon mode
  de compte. Si le compte `8haa` est RÉEL et `AllowDemoOnly=true`, l'EA **journalise seulement** (observation,
  zéro ordre) — c'est voulu par la charte tant que l'utilisateur n'a pas explicitement décidé le réel.

---

## 2. Spec MQL5 — GARDE-ÉQUITÉ dans `EA_FOREX` / `EA_CHOCH_H4`

### 2.1 Principe (mesuré, `tools/regime_sizer.py`)

Anti-martingale sur la **courbe d'équité** : on suit le **pic d'équité** et on calcule le drawdown courant
`ddNow = (peak - equity) / peak`. Plus le DD courant est profond, plus on **réduit** le lot :

| Drawdown courant | Multiplicateur de risque | Risque effectif (base 1 %) |
|---|---|---|
| `ddNow < 8 %`  | ×1.00 | 1.00 % |
| `8 % ≤ ddNow < 16 %` | ×0.50 | 0.50 % |
| `ddNow ≥ 16 %` | ×0.25 | 0.25 % |

Réactif (ne **prédit pas** le régime, **réagit** aux pertes), transparent, zéro surajustement. Quand l'équité
remonte au-dessus des seuils, le multiplicateur revient automatiquement à 1.0 (le pic est mémorisé, donc le
DD se réduit dès que l'équité repart).

### 2.2 Choix de conception

- **Pic suivi en `GlobalVariable`** (persiste entre redémarrages du terminal, par compte+magic+symbole) :
  clé `EQPEAK.<magic>.<symbol>`. Initialisé au max(equity, peak persistant) à chaque tick de barre.
- **Lecture `AccountInfoDouble(ACCOUNT_EQUITY)`** (équité **temps réel**, flottant inclus) — c'est l'équité
  qui compte pour la ruine, pas le balance. (NB : sur un terminal multi-EA, `ACCOUNT_EQUITY` est l'équité du
  **compte entier** ; en forward-test mono-stratégie c'est correct. Si plusieurs stratégies décorrélées
  partagent le compte, le garde réagit au DD agrégé — comportement souhaité pour protéger le capital réel.)
- **Input on/off** : `EquityGuard` (défaut `true` en réel, peut être `false` en démo pour observer la ruine).
- Le scaler **multiplie le risque** dans `CalculateLot`, donc le SL/TP en prix sont inchangés ; seul le
  **volume** baisse. Le registre de risque agrégé (`RISKLEDGER...`) doit alors enregistrer le risque
  **effectif** (scalé), pas `RiskPercentBase` brut — corrigé ci-dessous.

### 2.3 Nouveaux inputs (à ajouter au bloc PARAMETRES)

```mql5
input bool   EquityGuard         = true;   // garde-equite : reduit le lot quand le DD courant se creuse
input double EquityGuardDD1      = 8.0;    // seuil 1 (%) : DD courant >= EquityGuardDD1 -> mult = EquityGuardMult1
input double EquityGuardMult1    = 0.50;   // multiplicateur de risque a partir du seuil 1
input double EquityGuardDD2      = 16.0;   // seuil 2 (%) : DD courant >= EquityGuardDD2 -> mult = EquityGuardMult2
input double EquityGuardMult2    = 0.25;   // multiplicateur de risque a partir du seuil 2
input string EquityPeakPrefix    = "EQPEAK."; // prefixe GlobalVariable du pic d'equite suivi
```

### 2.4 Code concret — suivi du pic + scaler de lot

Ajouter ces helpers (par ex. juste après `GetRiskBaseCapital()`), `g_symbol` et `MagicNumber` étant
disponibles globalement :

```mql5
//====================================================================
// GARDE-EQUITE : suit le pic d'equite (GlobalVariable persistant) et
// renvoie le multiplicateur de risque selon le drawdown COURANT.
// Mesure (tools/regime_sizer.py) : halve le DD de crise (USDJPY 2008
// -64%->-31%, DD 66.8%->33.2%). Reactif, transparent, zero surajustement.
//====================================================================
string EquityPeakKey() { return EquityPeakPrefix+IntegerToString((int)MagicNumber)+"."+g_symbol; }

// Met a jour le pic d'equite et renvoie le drawdown courant en % (0 si pas de DD).
double UpdateEquityDrawdownPct()
{
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0) eq = AccountInfoDouble(ACCOUNT_BALANCE);
   if(eq<=0) return 0.0;

   string key = EquityPeakKey();
   double peak = GlobalVariableCheck(key) ? GlobalVariableGet(key) : eq;
   if(eq>peak) { peak=eq; }                 // nouveau pic
   GlobalVariableSet(key, peak);            // persiste (survit aux redemarrages)
   if(peak<=0) return 0.0;
   double ddNow = (peak-eq)/peak*100.0;
   return (ddNow>0.0 ? ddNow : 0.0);
}

// Multiplicateur de risque selon le DD courant (1.0 si garde off ou DD faible).
double EquityGuardMultiplier()
{
   if(!EquityGuard) return 1.0;
   double dd = UpdateEquityDrawdownPct();
   if(dd >= EquityGuardDD2) return EquityGuardMult2;   // >=16% -> 0.25x
   if(dd >= EquityGuardDD1) return EquityGuardMult1;   // >=8%  -> 0.50x
   return 1.0;                                          // <8%   -> plein risque
}
```

### 2.5 Intégration dans `CalculateLot` (le scaler de lot)

Remplacer, dans `CalculateLot`, la ligne :

```mql5
   double riskPct=RiskPercentBase;                 // FIXE (jamais adaptatif)
```

par :

```mql5
   double guardMult=EquityGuardMultiplier();       // garde-equite : 1.0 / 0.5 / 0.25 selon DD courant
   double riskPct=RiskPercentBase*guardMult;       // risque effectif = base x multiplicateur de garde
```

Le reste de `CalculateLot` est inchangé : `BoostRiskToMinLot` continue de fonctionner, mais **attention** —
le boost min-lot peut **remonter** le risque vers `RiskPercentMax` et **annuler** la réduction du garde sur
petit capital. Pour que le garde **prime**, plafonner le boost au risque scalé :

```mql5
   double reqRiskMinLot=lossPerLot*minLot;
   if(BoostRiskToMinLot){ double need=reqRiskMinLot/base*100.0; if(need>riskPct && need<=RiskPercentMax) riskPct=need; }
   // GARDE-EQUITE PRIME : ne jamais depasser le risque scale par le garde (sinon le boost min-lot annule la protection)
   if(EquityGuard){ double capScaled=RiskPercentBase*guardMult; if(riskPct>capScaled) riskPct=capScaled; }
```

> Conséquence honnête sur **petit capital** (compte cent 10 $) : si le min-lot exige plus que le risque scalé,
> `lotCalc<minLot` → l'EA **ne prend pas le trade** (`LOT_OR_MARGIN`). C'est volontaire : en drawdown profond
> sur micro-compte, mieux vaut sauter le trade que sur-risquer. À documenter pour l'utilisateur.

### 2.6 Cohérence du registre de risque agrégé

Dans `OpenTrade`, la ligne actuelle enregistre le risque **brut** :

```mql5
   if(EnablePortfolioCap) GlobalVariableSet(RiskLedgerPrefix+IntegerToString((int)MagicNumber)+"."+g_symbol, RiskPercentBase);
```

Pour que le cap agrégé reflète le risque **réellement engagé** (scalé par le garde), faire remonter le
`riskPct` calculé par `CalculateLot` (déjà retourné dans `riskPctOut`) et enregistrer **cette** valeur :

```mql5
   if(EnablePortfolioCap) GlobalVariableSet(RiskLedgerPrefix+IntegerToString((int)MagicNumber)+"."+g_symbol, riskPct);
```

(`riskPct` est la variable locale de `OpenTrade` remplie par `CalculateLot`.)

### 2.7 BUG À CORRIGER (fuite du registre de risque) — indépendant du garde

Le registre `RISKLEDGER.<magic>.<symbol>` est **écrit à l'ouverture** mais **jamais effacé à la fermeture** —
il n'est purgé qu'au `OnInit`. En live, après le 1er trade fermé, le cap agrégé croit qu'un risque est
toujours ouvert → il **sur-bloque** les entrées suivantes (`BLOCK_EXPOSURE`). Correctif : remettre le registre
à 0 quand la position du symbole est fermée. Ajouter dans `OnTradeTransaction`, après détection d'un deal de
sortie (`DEAL_ENTRY_OUT/INOUT`) sur le symbole/magic :

```mql5
   if(EnablePortfolioCap && !HasOpenPositionOnSymbol())
      GlobalVariableSet(RiskLedgerPrefix+IntegerToString((int)MagicNumber)+"."+g_symbol, 0.0);
```

> Ce correctif est **prioritaire** : sans lui, le cap d'exposition de §4 ne fonctionne pas correctement en
> continu.

---

## 3. Observer plusieurs profils de risque EN SÉCURITÉ (comptes séparés)

**Règle de séparation du capital** : le profil « haut risque » ne doit JAMAIS partager le compte du capital
principal. Un drawdown de 50-90 % sur le compte d'observation ne doit pas toucher l'argent sérieux.

### 3.1 Architecture multi-comptes proposée

| Profil | Compte | Capital | Réglages | Espérance MESURÉE |
|---|---|---|---|---|
| **PRINCIPAL (1 %)** | compte réel sérieux | capital réel | `RiskPercentBase=1.0`, `EquityGuard=true` | edge réel petit, **PF ~1.16 régime clément** ; DD ~18 % calme, ~33 % crise avec garde ; **croissance lente, c'est le mode défendable** |
| **OBSERVATION 5 %** | compte réel **séparé**, petit capital **sacrifiable** | petit (ex. 50-200 $) | `RiskPercentBase=5.0`, `EquityGuard=true` | **DD ~56 %** mesuré ; ruine probable en crise. À OBSERVER, pas à utiliser pour grossir |
| **OBSERVATION 10 %** | compte réel **séparé**, sacrifiable | petit | `RiskPercentBase=10.0`, `EquityGuard=true` | **DD ~93 %** mesuré ; **quasi-ruine attendue** |
| **OBSERVATION 20-50 %** | compte réel **séparé**, sacrifiable | minuscule (ce qu'on accepte de perdre) | `RiskPercentBase=20.0` ou `50.0`, `EquityGuard` au choix | **RUINE MESURÉE** : 20 % → ruine en ~9 mois ; **50 % → ruine en jours**. C'est une démonstration de ruine, rien d'autre |

### 3.2 Mise en œuvre

- **Comptes distincts chez le broker** (login différent par profil) → cloisonnement total du capital. Un
  conteneur MT5 = un login ; pour observer plusieurs profils réels en parallèle, soit **un terminal/conteneur
  par compte**, soit basculer le login (un seul à la fois). Recommandé : **conteneur dédié `observation`**
  (séparé de `8haa` LIVE 1 % et de `umed` banc d'essai), connecté au petit compte sacrifiable.
- Chaque profil = **un `.set` qui ne change QUE `RiskPercentBase`** (et `MagicNumber` si même terminal).
  Tout le reste identique au périmètre validé (EURUSD-OB + USDJPY).
- **Telegram + email** (cf. §4 infra existante) sur **chaque** compte → l'utilisateur observe la ruine en
  temps réel, sans rien décider à chaud.
- **`EquityGuard=true` même sur les profils haut risque** : le garde ne « sauve » pas un risque de 50 %
  (l'edge est trop fin), mais il **ralentit** la ruine et la rend lisible. Le mettre `false` montre la ruine
  brute, plus rapide. À l'utilisateur de choisir — l'agent **dit** seulement la vérité mesurée.

### 3.3 Ancrage honnête (à afficher à côté de chaque profil dans les rapports)

> « Profil X % : espérance MESURÉE = DD Y %. Au-delà de ~2 %, on ne fait pas grossir le compte plus vite, on
> augmente la probabilité de ruine. 20 % et 50 % sont des **profils de ruine** : ils existent pour OBSERVER
> la courbe de mort, conformément au désir de l'utilisateur de la voir lui-même. Ils ne sont PAS un chemin de
> croissance. Le seul levier de croissance défendable = compounding lent (1 %) × flux décorrélés. »

---

## 4. Multi-positions : 1 trade/paire + plusieurs paires + cap d'exposition agrégé

### 4.1 Politique

- **1 position par paire** : `EA_FOREX` impose déjà `OnePositionOnly=true` → `HasOpenPositionOnSymbol()`
  bloque toute 2e position sur le même symbole (`BLOCK_POSITION_OPEN`). (Équivaut à
  `MaxPositionsPerSymbol=1` de `EA_CHOCH_H4`.) **Ne PAS empiler** sur une paire.
- **Plusieurs paires simultanées** : EURUSD + USDJPY (+ Or) peuvent avoir chacune une position ouverte en même
  temps — flux décorrélés, c'est le levier validé (`exits-portfolio-findings`).
- **Cap d'exposition agrégé** : la somme des risques **ouverts** (toutes paires/EA du terminal) ne dépasse
  pas `MaxAggregateRiskPct`. Déjà implémenté via le registre GlobalVariables `RISKLEDGER.*` et le test
  `AggregateOpenRiskPct()+RiskPercentBase > MaxAggregateRiskPct → BLOCK_EXPOSURE`.

### 4.2 Réglage recommandé du cap

À 1 % par paire et 3 flux (EURUSD, USDJPY, Or), risque ouvert max ≈ 3 %. Mettre `MaxAggregateRiskPct=4.0`
(marge) plutôt que 20.0 : le 20.0 d'origine ne plafonne **rien** en pratique à 1 %/paire. Le cap devient utile
quand l'utilisateur monte le risque (profils observation) : il borne l'exposition simultanée totale.

> **Pré-requis pour que le cap fonctionne en continu** : appliquer le **correctif §2.7** (purge du registre à
> la fermeture). Sans lui, le registre gonfle et bloque tout après quelques trades.

### 4.3 Code du scaler (risque effectif par trade, avec garde + cap)

Le « scaler » complet = garde-équité (§2) × respect du cap agrégé. Le garde scale le **volume** ;
le cap **bloque l'entrée** si l'exposition totale serait dépassée. Pour rendre le cap cohérent avec le risque
scalé (et non le brut), remplacer dans `ProcessClosedBar` :

```mql5
   if(EnablePortfolioCap && AggregateOpenRiskPct()+RiskPercentBase > MaxAggregateRiskPct) { LogRow("BLOCK_EXPOSURE",dir,0,0,0,0,0,0,atr); return; }
```

par une estimation du risque **effectif** de ce trade (base × garde) :

```mql5
   double plannedRisk = RiskPercentBase * EquityGuardMultiplier();   // risque effectif de CE trade
   if(EnablePortfolioCap && AggregateOpenRiskPct()+plannedRisk > MaxAggregateRiskPct)
      { LogRow("BLOCK_EXPOSURE",dir,0,0,0,0,0,0,atr); return; }
```

Combiné au §2.6 (le registre enregistre `riskPct` effectif à l'ouverture) et au §2.7 (purge à la fermeture),
le cap agrégé reflète exactement le risque ouvert réel.

---

## RÉSUMÉ EXÉCUTIF

- **Bug live** : `EA_FOREX` attaché à `EURJPYz` seul (hors périmètre). **Fix** = profil à 3 graphiques
  (`EURUSDz` OB-on, `USDJPYz` OB-off, `XAUUSD`), magics distincts, validé d'abord sur le banc `umed` en démo,
  puis répliqué sur `8haa` LIVE **sans tuer son terminal** (sauver un profil `forward_validated`).
- **Une instance EA = un symbole** : 2 paires ⇒ 2 graphiques + 2 `.set` (fournis : `EA_FOREX_EURUSD_OB.set`,
  `EA_FOREX_USDJPY.set`). Compile headless OK ; l'attache aux graphiques se fait en GUI VNC (pas d'API CLI).
- **Garde-équité** : nouveaux inputs `EquityGuard/DD1/Mult1/DD2/Mult2`, pic d'équité en `GlobalVariable`
  persistant, multiplicateur **1.0 / 0.5 / 0.25** selon DD courant **8 %/16 %**, branché dans `CalculateLot`
  (scale le volume), avec garde qui **prime** sur `BoostRiskToMinLot`. Mesuré : halve le DD de crise.
- **Bug annexe corrigé** : le registre de risque (`RISKLEDGER.*`) fuit (jamais purgé à la fermeture) →
  correctif §2.7, **prérequis** au cap d'exposition.
- **Profils de risque** : comptes **séparés** sacrifiables (5/10/20/50 %), distincts du compte principal 1 %.
  Espérances **mesurées** affichées : 5 %→DD 56 %, 10 %→DD 93 %, **20 %→ruine ~9 mois, 50 %→ruine en jours**.
  Ce sont des **observations de ruine**, pas un chemin de croissance.
- **Multi-positions** : 1/paire (`OnePositionOnly` déjà en place), plusieurs paires en parallèle, cap agrégé
  `MaxAggregateRiskPct=4.0` (au lieu de 20.0 inopérant), aligné sur le risque effectif scalé.

### Code clé — scaler de lot (garde-équité), à insérer dans EA_FOREX.mq5 / EA_CHOCH_H4.mq5

```mql5
string EquityPeakKey() { return EquityPeakPrefix+IntegerToString((int)MagicNumber)+"."+g_symbol; }

double UpdateEquityDrawdownPct()
{
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0) eq = AccountInfoDouble(ACCOUNT_BALANCE);
   if(eq<=0) return 0.0;
   string key = EquityPeakKey();
   double peak = GlobalVariableCheck(key) ? GlobalVariableGet(key) : eq;
   if(eq>peak) peak=eq;
   GlobalVariableSet(key, peak);
   if(peak<=0) return 0.0;
   double ddNow = (peak-eq)/peak*100.0;
   return (ddNow>0.0 ? ddNow : 0.0);
}

double EquityGuardMultiplier()
{
   if(!EquityGuard) return 1.0;
   double dd = UpdateEquityDrawdownPct();
   if(dd >= EquityGuardDD2) return EquityGuardMult2;   // >=16% -> 0.25x
   if(dd >= EquityGuardDD1) return EquityGuardMult1;   // >=8%  -> 0.50x
   return 1.0;
}

// Dans CalculateLot, remplacer  double riskPct=RiskPercentBase;  par :
//   double guardMult=EquityGuardMultiplier();
//   double riskPct=RiskPercentBase*guardMult;
// puis, apres le boost min-lot :
//   if(EquityGuard){ double capScaled=RiskPercentBase*guardMult; if(riskPct>capScaled) riskPct=capScaled; }
```
