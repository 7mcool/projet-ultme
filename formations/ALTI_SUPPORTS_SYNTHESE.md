# SUPPORTS ALTI TRADING — cadre operationnel & complements (PDF, Excel, plans d'action)

> Complément écrit à `formations/LA_METHODE_FORMATIONS.md` (synthèse des transcriptions vidéo). Ce document ne couvre **que** ce que les fichiers *écrits* Alti (classeurs Excel + livres PDF DAYTRADER PRO / Mental Gagnant / BMP / Booster Patrimoine) apportent en plus. Chiffres et formules **verbatim** des cellules sources. Ancrage honnête (charte projet) : **cadre de risque/discipline câblable, PAS un edge** — aucun de ces supports ne contient de backtest costé, d'OOS, ni de performance mesurée.

---

## 0. Ce que ces supports ajoutent (ou pas) aux videos — verdict honnete

**Présomption de redondance ≈ 90 %.** Les PDF « livre » (DTP V2, DAYTRADER PRO) sont explicitement la **version texte des mêmes modules vidéo** (mêmes titres « APPLICATION EN LIVE », « Je passe à l'action »). Sur le **fond stratégique**, les écrits n'ajoutent quasiment rien aux vidéos déjà synthétisées. Réserve d'honnêteté : l'extraction n'a pas comparé ligne à ligne aux transcriptions — le jugement porte sur le fond conceptuel, presque certainement dupliqué.

**Le vrai apport est OPÉRATIONNEL / STRUCTUREL, pas conceptuel** — parce que ce sont des fichiers exécutables et des formules chiffrées, choses qu'une vidéo énonce mais ne livre pas :

| Statut | Contenu | Verdict |
|---|---|---|
| **NOUVEAU exploitable** | Formule de sizing Excel exacte + invariant bouclé ; 3 circuit-breakers chiffrés (−2 % session, 3 pertes, +1 %/j) ; table Stop→Lots ; taxonomie signal Ichimoku Valide/Non-Valide/Risqué ; matrice convergence 3 UT ; structure de journal avec drapeaux de discipline | À intégrer comme **garde-fous** (§1, §5) et, pour l'Ichimoku, comme **hypothèse Zone 1 non prouvée** (§3-§4) |
| **CONFIRMATION rassurante** | Risque 0,125–2 %, perte session 2–3 %, R:R 1/1–3/1, SL obligatoire, breakeven ~1R, cap 3–8 pertes, sorties FIX au niveau technique | Recoupe la doctrine « risque dosé » du ledger. **Zéro information nouvelle.** |
| **REDONDANT / à ignorer** | Théorie Ichimoku pure (9/26/52), chandeliers, Dow, Fibonacci, tout le registre coaching (« 80 % mental », Kiyosaki, 5 secondes), commercial (codes promo, upsells) | Chartisme générique + motivation — déjà dans les vidéos |

**Deux claims à traiter comme faux objectifs / pièges** (détaillés en §4) :
- **Compounding 1 %/jour → +1103 %/an** (répété dans ~6 supports) : mathématiquement exact, opérationnellement irréaliste (0 DD, 0 coût modélisé). **Marketing, pas objectif.**
- **« Sortie en 2X » (70/30, 50/50) + sorties partielles sur Points Pivots** : **contredisent** le finding mesuré `FIX 1R domine, trailing/partiel rejetés`, affirmées **sans aucun chiffre**. Ne pas réactiver sur cette seule base.

**Deux bugs détectés dans les fichiers, à NE PAS importer** : bug formule Actions v2 (`/10` en dur) ; feuilles `rentabilite` cassées (`#REF!` partout).

---

## 1. LE CADRE RISQUE / SIZING chiffre — le plus utile pour nos garde-fous de compte

### 1.1 LA formule à câbler (CFD/Forex, en points/pips)
Source : `DTP - Mon Tableau de Bord de Trading v3.xlsm`, feuille **Calculatrice de Position**, cellule `E18`.

**Verbatim Excel :**
```
E18 = ROUNDDOWN( ( E8 * E14 ) / ( E17 * E11 ) , 0 )   => 100
```

| Cellule | Rôle | Valeur exemple |
|---|---|---|
| `E8` | Capital | `10000` |
| `E14` | % risque accepté | `0.01` (1 %) |
| `E17` | Valeur du point / micro-lot | `0.1` |
| `E11` | Stop en points | `10` |
| `E18` | **Micro-lots à prendre** | **`100`** |

**Forme algébrique à coder :**
```
Lots = ROUNDDOWN( (Capital × %Risque) / (ValeurDuPoint_par_lot × Stop_en_points) , 0 )
```
- Numérateur `Capital × %Risque` = **risque en €** = 10000 × 0.01 = **100 €**
- Dénominateur `ValeurDuPoint × Stop` = **perte € d'UN lot si SL touché** = 0.1 × 10 = **1 €**
- `ROUNDDOWN(...,0)` = **arrondi entier INFÉRIEUR** = principe conservateur (jamais sur-risquer).

**Invariant de contrôle (le garde-fou est bouclé algébriquement) :**
```
E22 (€/point de la position) = E17 * E18   => 0.1 × 100 = 10
E26 (Perte prévisionnelle)   = -(E22 * E11) => -(10 × 10) = -100 €  = exactement 1% de 10000 ✓
```
→ Si l'EA calcule le lot par cette formule, la perte au SL est **mécaniquement plafonnée** au %Risque. **C'est le test d'invariant à répliquer côté module de sizing.**

**Table de sensibilité Stop → Lots** (capital 10000 / risque 1 % / valeur point 0.1) — formule `Ix = ROUNDDOWN( ($E$8*$E$14)/($E$17*Hx) , 0 )` :

| Stop (pts) | 15 | 14 | 13 | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Micro-lots** | 66 | 71 | 76 | 83 | 90 | 100 | 111 | 125 | 142 | 166 | 200 | 250 | 333 | 500 | 1000 |

→ **Ce n'est pas la taille de position mais la distance de stop qui fixe le risque.** Grille prête à poser un **plafond anti-scalp** (interdire > X lots quand le stop est trop serré).

**Variante « adaptée à PRT »** (ProRealTime) : formules identiques, seul `E17` change (`= 1 €/point` au lieu de `0.1`) → `E18 = 10` micro-lots (table ÷10). **Le seul paramètre à recaler entre courtiers/plateformes = la valeur du point** — point de vigilance direct pour le calcul de lot MT5.

**Cohérence vérifiée sur 3 fichiers (même formule) :** `Tableau v2` `E15 = ROUNDDOWN(((E5*E11)/(E14*E8)),0)` (cap 1000, 1 %, stop 3.2 → **31 micro-lots**) · `MPPEB v3` `I15 = ROUNDDOWN(((I5*I11)/(I14*I8)),0)` (cap 1000, 1 %, stop 70 → **1 micro-lot**).

### 1.2 Formule sizing ACTIONS (cash, anti-levier)
Source : `Calculatrice BMP v3.xlsm`, cellule `E16` (**version CORRIGÉE**).
```
E16 = IF( ((((E13/((E9-E10)/E9)*E6))/E9)*E9) > E6 , E6/E9 , ((E13/((E9-E10)/E9)*E6))/E9 )  => 19.76744186046509
```
Mapping : `E6`=capital `850` · `E9`=entrée `7.53` · `E10`=stop `7.10` · `E13`=risque `0.01`. Le cœur se simplifie :
```
Nb actions = (Capital × %Risque) / (PrixEntrée − PrixStop) = 8.5 / 0.43 = 19.77
Garde-fou anti-levier (le IF) : si nb × prix > capital → plafonner à Capital / PrixEntrée (0 levier)
```
⚠️ **Bug à ne pas recopier** — `Tableau v2` `E36 = ((E33/((E29-E30)/E29)*E26))/10` : le `/10` en dur (au lieu du prix `E29`) donne 19.357 actions au lieu de 14.28 et **casse l'invariant de risque**. Utiliser **uniquement** BMP v3.

### 1.3 Bloc « Impact / Performance » pré-trade (projection R:R avant d'entrer)
DTP v3, même feuille (verbatim) :
```
E21 Objectif à                = 30           (objectif en points)
E22 € le point                = E17*E18      => 10
E25 Gain prévisionnel         = E21*E22      => 300
E26 Perte prévisionnelle      = -(E22*E11)   => -100
E27 Niveau de Risk Rendement  = -(E25/E26)   => 3      (R:R)
E28 % Evolution Capital       = E25/E8       => 0.03   (3% si objectif atteint)
```
→ Exemple type = **R:R 3** (30 pts objectif / 10 pts stop).

### 1.4 Règles de RISQUE verbatim
**Plan de Trading (DTP v3) :** `E12` objectif journalier **`0.01`** (1 % / 20 pips) · `E13` risque/trade **`Entre 0,5% et 2%`** · `E14` pertes consécutives acceptables **`3`** (libellé « entre 3 et 10 ») · `E15` **arrêt de session si perte > `0.02`** (2 %) · `E20` UT `M15` · `E21` valeur pip `0,5€ ou 1€` · `E22` `Séance de 3h de 9h à 12h` · `E23` sens `Toujours en tendance` · `E24` SL `Oui à chaque position`.

**Bornes du livre (verbatim) :** risque/trade **0,125 %–2 %** (max 2 % ; « casino » > 5 %) · perte max session **2 %–3 %** (casino > 5-10 %) · objectif session **0,5 % / 1 % / 2 %** · pertes consécutives **3 à 8** selon confiance, **en range → 3** · R:R **1/1 à 3/1**, démo **1,5/1 ou 2/1** · valeur pip **< 1 €/pip** au départ · **breakeven à +1R** (jamais en range) · **SL sur niveau technique** (sous/au-dessus de la bougie qui casse la Kijun, jamais arbitraire) · horaires Paris **8h-12h**, éviter 12h-14h et après 19h · **3 facteurs de sizing** : capital, risque max %, distance du SL.

**Conversion lot :** `1 lot = 100 000` (/100 actions) · `1 mini-lot = 10 000` (/10) · `1 micro-lot = 1 000` (/1 action).

---

## 2. Le JOURNAL DE TRADING et le BACKTEST Alti — a rapprocher de notre logger shadow

### 2.1 Journal par trade — « JOURNAL CFD-FOREX » (DTP v3)
`CAPITAL DÉPART E3 = 1000`. Colonnes verbatim : `C ACTIF` · `D ORDRE` · `F NIVEAU D'ENTRÉE` · `G NB LOTS` · `H VALEUR DU POINT` · `K NIVEAU DE SORTIE` · `L ECART PIPS` · `M GAINS/PERTES = H×L` · `O CAPITAL = O_préc + M` · `P G&P CUMULÉES` · `Q RENTABILITE % = (O−$E$3)/$E$3` · `S STRATEGIES` · **`T CLÔTURE = Objectif atteint / Stop Loss Touché / Clôture manuelle`** · `U UT` · **`V RESPECT DES REGLES DE LA STRATEGIE ? = OUI / Pas vraiment / Non`**.
→ Colonnes d'**audit process** (T, V) séparées du P&L = brique discipline directement journalisable.

### 2.2 Journal KPI par jour — « TraderRentable » (DTP v3, le plus riche)
`CAPITAL DÉPART E3 = 2000`. KPI verbatim :
```
F % TRADES GAGNANTS (winrate) = IF(AND(D="",E=""),"",D/(D+E))
G NIVEAU (note winrate 1-5)   = IF(F="","",IF(F<50%,1,IF(AND(F>=50%,F<60%),2,IF(AND(F>=60%,F<70%),3,IF(AND(F>=70%,F<80%),4,5)))))
J RATIO PROFIT / PERTE        = IF(I="","",IF(I=0,100,-(H/I)))     (≈ profit factor du jour)
K NIVEAU (note ratio 1-5)     = IF(J="","",IF(J<1.5,1,IF(AND(J>=1.5,J<2),2,IF(AND(J>=2,J<3),3,IF(AND(J>=3,J<4),4,5)))))
L GAINS/PERTES JOUR = H + I    M CAPITAL = L + M_préc    N RENTA % = (M−$E$3)/$E$3
```
Colonnes qualitatives : `O NIVEAU DE CONFIANCE (BON/MOYEN/FAIBLE)` · `P POINTS D'AMÉLIORATION`.

**Barèmes de scoring 1-5 (réutilisables pour classer nos backtests) :**
- **Winrate** : `<50 %`→1 · `50-60 %`→2 · `60-70 %`→3 · `70-80 %`→4 · `≥80 %`→5
- **Ratio Profit/Perte** : `<1.5`→1 · `1.5-2`→2 · `2-3`→3 · `3-4`→4 · `≥4`→5

### 2.3 Journal par séance en points — « PerfomanceMensuel » (DTP v3)
Grille calendaire (jusqu'à 20 trades/jour E→X), objectif fixe **20 pts/jour** : `D = IF(E="",0,1)` (flag jour) · `Y = COUNTIF(E:X,"<0")` · `Z = COUNTIF(E:X,">=0")` · `AB = SUMIF(E:X,"<0")` pips perdus · `AC = SUMIF(E:X,">=0")` pips gagnés · `AD = SUM(AB:AC)` net jour · `AE` cumul · `AF = 20` objectif · journées gagnantes `= COUNTIFS(AD,">0",D,"1")` · segmentation petites pertes `= COUNTIFS(E:X,">-15",E:X,"<0")`.

### 2.4 KPI natifs vs ABSENTS — le pont avec notre logger shadow
| KPI | Statut chez Alti | Chez nous (OMNI shadow) |
|---|---|---|
| **Winrate** | ✅ natif + score 1-5 | déjà mesuré |
| **Profit factor** | ⚠️ non nommé, dérivable (`J = -(H/I)`, granularité jour) | mesuré (PF appairé) |
| **R moyen** | ❌ inexistant (R:R seulement en **projection** pré-trade `E27`) | ✅ `avg_r` — **on est déjà au-dessus** |
| **Drawdown** | ❌ **jamais calculé nulle part** | ✅ maxDD calculé — **on est déjà au-dessus** |
| Rentabilité % / Equity | ✅ double (pips ET €) | mesuré |

**Rapprochement à notre logger shadow :** ce qu'Alti apporte, ce **ne sont pas** les KPI (nous avons déjà PF, avg_r, maxDD que ces classeurs n'ont pas), c'est la **couche d'audit process** absente de notre logger : colonnes **`Respect des règles ? (OUI/NON)`**, **`Clôture = Objectif / SL / Manuelle`**, **`Journée Trading ? (1/0)`**, **niveau de confiance**, **points d'amélioration**. À ajouter côté **Journal d'écart en R (Zone 2)** — consigner fills réels vs plan et respect-règles au moment du réel. Les **barèmes 1-5** (winrate, ratio P/P) peuvent servir de **classement rapide de buckets de backtest**.

### 2.5 Le « backtest » Mental Gagnant — journal MANUEL, pas un moteur
Source : `BackTest - Mental Gagnant.xlsx`. Cartouche verbatim :
```
Backtest Scalping Ichimoku : EUR/USD
Ouverture : Croisement Prix et Tenkan à la cloture (sens tendance)
Cloture  : Croisement Prix et Kijun à la cloture
Stop : 12 pips   Risque : Premier montant au dessus de 20€
UT : m1   Symbole : EUR/USD   € le pip : 2   (soit 1000€ de capital)
```
Formules : `G11 = E11*$I$7 => 6` (pips→€, €/pip FIXE=2) · `Y58 = SUMIF(G11:G102,">0") => 226.4` · `Y59 = SUMIF(...,"<0") => -65.4` · `E103 = AVERAGE(E11:E102) => 3.5` · `G103 = SUM(G11:G102) => 161`.
**Résultat échantillon (23 trades, 1 semaine, NON costé) :** net **+161 €** · moy **3,5 pips/trade** · WR ≈ **60,9 %** (14G/9P) · PF déduit ≈ **3,46**.
⚠️ **Limite méthodo :** PF 3,46 / WR 61 % sur **23 trades d'une seule semaine, spreads/commissions absents** = exactement l'échantillon trop petit / non robuste que le ledger rejette. **Protocole démo du livre (9 étapes) :** 1-2 actifs max → UT M15 → Plan de Trading → tendance + Points Pivots → signaux/faux-signaux → taille + SL + TP au ratio 1,5/1 ou 2/1 → laisser aller jusqu'à SL/TP → journal → analyse. **Objectif Phase 2 : ≥ 60 % de trades gagnants** (1-5 semaines) avant le réel.

---

## 3. Les plans d'action / checklists d'entree (fiches DAYTRADER PRO)

> Statut honnête : ces fiches sont **codables** mais **non testées / non costées** dans le projet. Le signal Ichimoku (cassure Kijun/Tenkan hors nuage + Points Pivots, MM50/MM200 pour BMP) n'a **aucun backtest costé ni OOS**. À traiter comme **hypothèse Zone 1**, jamais comme performance validée — cohérent avec le finding « les indicateurs classiques ne battent pas ~PF 1.16 ».

**3.1 Fiche Plan de Trading (à remplir avant la séance)** — reprend `E12→E24` (§1.4) : objectif +1 %/20 pips, risque 0,5–2 %, cap 3 pertes, arrêt −2 %, UT M15, séance 9h-12h, **toujours en tendance**, SL à chaque position.

**3.2 Taxonomie de qualité de signal Ichimoku — Valide / Non Valide / Risqué** (BOOT CAMP Erika, DTP livre). Le plus « codable » du lot : cassures Kijun / Tenkan classées avec conditions précises (touchette Kijun, cassure S1 horaire, franchise de la cassure, position dans la tendance). Jeu de règles multi-TF **entièrement spécifié** — utilisable **si** on voulait tester un flux Ichimoku en Zone 1.

**3.3 Matrice de convergence 3 UT** (DTP livre, BOOT CAMP François) : haussier / neutre / baissier → verdicts « à éviter ». **Filtre de régime directionnel formalisé**, transposable en règle de confluence (écho de la doctrine vidéo « convergence de plusieurs UT alignées », déjà en §0 de LA_METHODE).

**3.4 Checklist d'entrée pré-trade** : lire tendance (Dow, 2 pics + 2 creux) → Points Pivots (S1/R1) → signal valide (corps clôturant au-delà, pas la mèche) → calcul taille via §1.1 → **SL sur niveau technique** → projeter R:R via `E27` (viser 1,5–3) → **breakeven à +1R** (jamais en range) → journaliser (§2). **Horaires** 8h-12h Paris.

⚠️ Deux pièges de fiche à ne pas importer : la sortie **« en 2X » (70/30, 50/50)** et les **sorties partielles sur Points Pivots** contredisent `FIX 1R domine` — **garder FIX 1R**.

---

## 4. Complements de strategie tires des livres/supports (nouveau vs redondant)

**NOUVEAU (structurel, déjà couvert §1-§3) :** formule sizing exacte + invariant, 3 circuit-breakers chiffrés, table Stop→Lots, taxonomie Ichimoku Valide/Risqué, matrice 3 UT, drapeaux de discipline du journal.

**Complément hors périmètre MT5 — culture actions / PEA** (Booster Patrimoine, BOOT CAMP Viken) : PEA vs CTO, plafond **150 k€**, frais courtier **~80 % d'économie** possible, gestion des gaps, **hedge 50/50 TLT** (obligations vs actions). Le hedge 50/50 par actif anti-corrélé rejoint **conceptuellement** le pilier projet « flux décorrélés » (EURUSD-OB / USDJPY / XAU) — mais sans mesure, simple analogie.

**CONFIRMATION (rien à faire, rassurant) :** money management 0,125–2 %, session 2–3 %, R:R 1/1–3/1, SL obligatoire, breakeven ~1R, cap 3–8 pertes → recoupe le ledger. **Sorties FIX au niveau technique** (dernier plus haut / chiffre rond, Booster Patrimoine) → cohérent avec `FIX 1R domine`. **Indicateur classique = plafond honnête** → rien ici ne bat un système d'indicateurs standard.

**REDONDANT / motivationnel / commercial (à ignorer) :** Ichimoku pur 9/26/52, chandeliers (dojis, marteau, avalement, harami), Dow, 3 contacts trendline, Fibonacci ; registre coaching (Étoile du Trader, « 80 % mental / 20 % stratégie », Triangle de la réussite, TVM, Kiyosaki, 7 causes de procrastination, 13 habitudes, 5 secondes, decks BOOT CAMP ~95 % motivation) ; commercial (MENTALPRO / DMRB10 / DMRB20, Club Privé, séminaire 4★).

**Deux claims à traiter en faux objectifs :**
- **Compounding 1 %/jour → +1103 %/an** : suppose 1 % net quotidien constant, **zéro DD, zéro coût**. Feuilles `rentabilite` par ailleurs **cassées** (`=(B_préc*#REF!)+B_préc` → `#REF!` partout, taux supprimé). **Argument marketing, pas objectif.**
- **« Sortie en 2X » / partiels Points Pivots** : contredisent `trailing/partiel rejetés`, **sans chiffre**. Ne pas réactiver.

---

## 5. Ce qui se raccroche a nos 5 tests prioritaires (surtout Test 2 garde-fous de compte)

Rappel des 5 tests (source `formations/PLAN_APPLICATION_OMNI.md` §4). Verdict honnête : les supports Alti **ne touchent qu'UN** des cinq — le Test 2. Les autres relèvent du SMC/algo costé, univers méthodologique étranger à l'Ichimoku retail d'Alti.

**Test 2 — Garde-fous de compte câblés AVANT le réel** *(protection, pas edge — le moins cher du projet)* → **C'est ici, et seulement ici, que les écrits Alti alimentent directement un test prioritaire.**
- Ce que le Test 2 exige (verbatim OMNI) : stop journalier **−2 %**, arrêt **3 pertes consécutives**, cap **2 positions / 2R par heure-cluster** ; **seuil : aucun à battre**, contrainte = **ne pas amputer les rebonds gagnants** ; actif en démo avant tout basculement Zone 2. Motivé par le risque-cluster mesuré **63,7 % vs 52,7 %**, jusqu'à 4 exécutables simultanés.
- Ce qu'Alti fournit clé en main pour ce test :
  - **Stop journalier −2 %** = `E15 = 0.02` verbatim (Plan de Trading DTP v3) — même valeur exacte.
  - **Arrêt 3 pertes consécutives** = `E14 = 3` (libellé « entre 3 et 10 » ; livre « 3 à 8 » ; **range → 3**).
  - **Objectif +1 %/jour** (anti-overtrading) = `E12 = 0.01` — halt-on-target, complément côté « gagnant ».
  - **Sizing borné** = la formule `ROUNDDOWN((Cap×%risk)/(pt×stop),0)` (§1.1) + son **invariant** (perte SL = exactement %risque) = la brique qui rend le cap **mécanique** et **testable en rejeu shadow** (equity AVEC vs SANS caps, maxDD / pire jour).
  - **Cap anti-levier actions** = le `IF` de `E16` (§1.2), équivalent conceptuel du cap d'exposition.
- **Pseudocode consolidé (verbatim Alti, à rejouer en shadow) :**
```python
DAILY_LOSS_LIMIT    = 0.02      # E15 -> arrêt session
MAX_CONSEC_LOSSES   = 3         # E14 (3-10 plan / 3-8 livre / range=3)
DAILY_PROFIT_TARGET = 0.01      # E12 -> stop trading si atteint (anti-overtrading)
RISK_PER_TRADE      = 0.01      # 1% ; borne dure 2% ; plancher livre 0.125%
def lots(cap, risk, stop_pts, pt_val):        # E18
    return math.floor((cap*risk) / (pt_val*stop_pts))   # INVARIANT: pt_val*lots*stop_pts == cap*risk
```
→ Ces seuils sont **de simples valeurs de départ crédibles** (protection, pas edge) : le Test 2 les rejoue tels quels, sans seuil à battre.

**Test 1 — FVG near=Y & mit≤1 hors SCALP** (PF anchor 1.65) : **aucun apport Alti** (SMC absent de l'Ichimoku Alti). Neutre.

**Test 3 — Famille MEAN-REVERSION** (PF 1.23, n faible) : Alti est **trend-following strict** (`E23 = Toujours en tendance`) → **contredit** l'esprit mean-reversion, aucune donnée. Neutre/contra.

**Test 4 — Qualité du displacement du CHoCH H4** : simple **écho conceptuel** — la doctrine Alti « une cassure ne compte que si le **corps** clôture au-delà du niveau, pas la mèche » ressemble au ratio corps/amplitude à bucketiser. Mais **zéro mesure** côté Alti ; ne change rien au protocole (réparer logger, ≥ 200 CHoCH, seuil t-jour ≥ 2).

**Test 5 — Entrée −0.70 ATR + malus « chasser FVG lointaine »** : Alti entre **à la clôture sur croisement** (pas de limite ATR profonde) → pas d'apport sur le mode d'entrée. Léger écho discipline : la projection R:R pré-trade (`E27 = 3`) et le principe « ne pas chasser » recoupent le malus, sans le chiffrer.

**Verdict §5 :** un seul branchement réel — **Test 2**, pour lequel Alti fournit **les valeurs de seuil verbatim (−2 %, 3 pertes, +1 %/j) et la mécanique de sizing invariante**. C'est le **garde-fou le moins cher du projet**, à rejouer en shadow puis activer en démo **avant tout passage Zone 2**. Tout le reste des supports = confirmation de doctrine ou hors périmètre.

---

**Fichiers sources (verbatim) :** `…/scratchpad/corpus/alti/DTP_-_Mon_Tableau_de_Bord_de_Trading_v3.xlsx.txt` (sizing E18 + journaux + impact E21-E28) · `Calculatrice BMP v3.xlsx.txt` (actions E16) · `BackTest - Mental Gagnant.xlsx.txt` · `Plan de trading - Mental Gagnant.xlsx.txt` · `Mon Tableau de Bord de Trading v2.xlsx.txt` (bug `/10`) · livres PDF DAYTRADER PRO / Mental Gagnant / Booster Patrimoine + decks BOOT CAMP. Ancrage 5 tests : `C:\Users\hp\Documents\PROJET_ULTME\formations\PLAN_APPLICATION_OMNI.md` §4.

---

# ANNEXE A — Cadre risque/sizing reconstitue (brut)

I now have all the load-bearing formulas verbatim from the source files. I have enough to reconstruct the full framework precisely. Here is the deliverable.

---

# Cadre opérationnel RISQUE / SIZING / JOURNAL — Formation Alti Trading (DAYTRADER PRO / Mental Gagnant / BMP)

Reconstitué à partir des classeurs Excel sources (formules de cellules verbatim) + livres PDF. Objectif : câbler ces garde-fous dans le système. Les valeurs `=> X` sont les résultats calculés dans le fichier d'origine.

> Note d'ancrage honnête (charte projet) : ce cadre est un **module de sizing/risque/discipline sain et directement câblable**, PAS un edge. Aucun de ces supports ne contient de backtest costé, d'OOS, ni de performance mesurée. Deux tools (`rentabilite`) sont littéralement cassés (`#REF!`), une formule Actions v2 a un bug (`/10`), et les projections de compounding 1%/jour sont du marketing. Détails en §8.

---

## 1. LA formule à câbler (CFD/Forex, en points/pips)

Source : `DTP - Mon Tableau de Bord de Trading v3.xlsm`, feuille **Calculatrice de Position**, cellule `E18`.

**Formule Excel verbatim :**
```
E18 = ROUNDDOWN( ( E8 * E14 ) / ( E17 * E11 ) , 0 )   => 100
```

**Mapping des cellules (valeurs verbatim du fichier) :**
| Cellule | Rôle | Valeur exemple |
|---|---|---|
| `E8` | Montant du capital | `10000` |
| `E14` | % du risque accepté | `0.01` (1 %) |
| `E17` | « un micro lot par point = » (valeur du point / micro-lot) | `0.1` |
| `E11` | Stop placé à X points | `10` |
| `E18` | **Nombre de micro-lots à prendre** | **`100`** |

**Forme algébrique (à coder) :**
```
Lots = ROUNDDOWN( (Capital × %Risque) / (ValeurDuPoint_par_lot × Stop_en_points) , 0 )
```
- Numérateur `Capital × %Risque` = **risque en €** = 10000 × 0.01 = **100 €**
- Dénominateur `ValeurDuPoint × Stop` = **perte € d'UN lot si SL touché** = 0.1 × 10 = **1 €**
- Quotient = nombre de lots pour que la perte au stop = exactement le risque toléré → 100
- `ROUNDDOWN(...,0)` = **arrondi entier INFÉRIEUR** = principe conservateur (jamais sur-risquer)

**Invariant de contrôle (le garde-fou est bouclé algébriquement) :**
```
E22 (€/point de la position) = E17 * E18   => 0.1 × 100 = 10
E26 (Perte prévisionnelle)   = -(E22 * E11) => -(10 × 10) = -100 €  = exactement 1% de 10000 ✓
```
→ Si l'EA calcule le lot par cette formule, la perte au SL est **mécaniquement plafonnée** au %Risque. C'est le test d'invariant à répliquer côté module de sizing.

### Table de sensibilité Stop → Lots (verbatim, capital 10000 / risque 1% / valeur point 0.1)
Formule répétée : `Ix = ROUNDDOWN( ( $E$8 * $E$14 ) / ( $E$17 * Hx ) , 0 )` (seul le stop `Hx` varie)

| Stop (pts) | 15 | 14 | 13 | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Micro-lots** | 66 | 71 | 76 | 83 | 90 | 100 | 111 | 125 | 142 | 166 | 200 | 250 | 333 | 500 | 1000 |

→ Confirme que **ce n'est pas la taille de position mais la distance de stop qui fixe le risque**. Utile pour poser un plafond anti-scalp (interdire > X lots quand le stop est trop serré).

### Variante « adaptée à PRT » (ProRealTime)
Feuille `Calculatrice adapter à PRT` : **formules identiques**, seul `E17` change (`= 1 €/point` au lieu de `0.1`). Conséquence : `E18 = (10000×0.01)/(1×10) = 10` micro-lots (table ÷10).
→ **Le seul paramètre à recaler entre courtiers/plateformes = la valeur du point.** Point de vigilance direct pour le calcul de lot MT5.

### Autres instanciations de la MÊME formule (cohérence vérifiée sur 3 fichiers)
- `Mon Tableau de Bord v2` : `E15 = ROUNDDOWN(((E5*E11)/(E14*E8)),0)` → capital 1000, risque 1%, stop 3.2 pts, valeur 0.1 → **31 micro-lots**
- `MPPEB v3` : `I15 = ROUNDDOWN(((I5*I11)/(I14*I8)),0)` → capital 1000, risque 1%, stop 70 pts, valeur 0.1 → **1 micro-lot**

---

## 2. Formule de sizing ACTIONS (cash, plafonné, sans levier)

Source : `Calculatrice BMP v3.xlsm`, cellule `E16` (**version CORRIGÉE, à utiliser**).

**Formule Excel verbatim :**
```
E16 = IF( ((((E13/((E9-E10)/E9)*E6))/E9)*E9) > E6 ,  E6/E9 ,  ((E13/((E9-E10)/E9)*E6))/E9 )   => 19.76744186046509
```
Mapping : `E6`=capital `850` · `E9`=entrée `7.53` · `E10`=stop `7.10` · `E13`=%risque `0.01`

**Forme algébrique (le cœur se simplifie) :**
```
Nombre d'actions = (Capital × %Risque) / (PrixEntrée − PrixStop)
                 = (850 × 0.01) / (7.53 − 7.10) = 8.5 / 0.43 = 19.77
```
- Garde-fou anti-levier (le `IF`) : si valeur de la position (nb × prix) > capital → **plafonner à `Capital / PrixEntrée`** (100 % du capital investi, 0 levier). À répliquer côté actions/CFD cash.

⚠️ **Bug à NE PAS recopier** — `Mon Tableau de Bord v2`, cellule `E36 = ((E33/((E29-E30)/E29)*E26))/10` : le `/10` est un **diviseur en dur** au lieu du prix d'entrée `E29`. Donne 19.357 actions au lieu de 14.28 et casse l'invariant de risque. **Utiliser uniquement la version BMP v3 (÷ prix d'entrée).**

---

## 3. Bloc « Impact / Performance » pré-trade (projection R:R avant d'entrer)

Source DTP v3, même feuille Calculatrice (verbatim) :
```
E21  Objectif à                 = 30          (objectif en points)
E22  Représentant / € le point  = E17*E18      => 10
E25  Gain prévisionnel          = E21*E22      => 300
E26  Perte prévisionnelle       = -(E22*E11)   => -100
E27  Niveau de Risk Rendement   = -(E25/E26)   => 3      (R:R)
E28  % Evolution Capital        = E25/E8       => 0.03   (3% si objectif atteint)
```
→ R:R = Gain prévisionnel / Perte prévisionnelle. L'exemple type vise **R:R = 3** (30 pts objectif / 10 pts stop).

---

## 4. Règles de RISQUE (verbatim)

### 4.1 Depuis le Plan de Trading (DTP v3, feuille « Plan de Trading »)
| Cellule | Libellé verbatim | Valeur |
|---|---|---|
| `E12` | Objectif de gains journalier (**1% du mon capital, 20 pips**,…) | `0.01` |
| `E13` | Taille de position – Niveau de risque par trade (0,5%, 1%…) | **`Entre 0,5% et 2%`** |
| `E14` | Nombre de pertes consécutives acceptables (**entre 3 et 10**) | `3` |
| `E15` | **Arrêt de la session de trading si perte supérieure à X% du capital** | `0.02` (2 %) |
| `E20` | Unité de temps | `M15` |
| `E21` | Valeur d'un Pips | `0,5€ ou 1€` |
| `E22` | Horaires / durée | `Séance de 3h de 9h à 12h` |
| `E23` | Sens des trades | `Toujours en tendance` |
| `E24` | Stop Loss de protection | `Oui à chaque position` |

### 4.2 Bornes du livre DAYTRADER PRO / decks (chiffres verbatim)
- **Risque par trade** : entre **0,125 % et 2 %** du capital (max 2 %). (« casino » = > 5 %)
- **Perte max par session** : **2 % à 3 %** du capital. (casino = > 5-10 %)
- **Objectif de gains par session** : **0,5 %, 1 % ou 2 %** (viser la régularité).
- **Pertes consécutives acceptables** : **entre 3 et 8** selon confiance ; **en range, limiter à 3**.
- **Ratio Risk/Rendement (R:R)** : entre **1/1 et 3/1** ; en démo viser **1,5/1 ou 2/1**.
- **Valeur du pip** : garder **< 1 €/pip** au départ, monter progressivement (changer = jouer l'effet de levier).
- **Breakeven** : remonter le SL à l'entrée dès que le gain latent ≥ distance entrée→SL initiale (**+1R**). **Pas de breakeven en range.**
- **Placement SL** : sur niveau technique — juste sous/au-dessus de la bougie qui a cassé la Kijun (jamais arbitraire).
- **Horaires (Paris)** : actif **8h-12h** ; **éviter 12h-14h et après 19h** (marché stagnant).
- **3 facteurs de sizing** (énoncés) : (1) taille du capital, (2) risque max en %, (3) distance du Stop Loss.

### 4.3 Lot / unités (conversion)
`1 lot = 100 000` (devise) / 100 actions · `1 mini-lot = 10 000` / 10 actions · `1 micro-lot = 1 000` / 1 action.

---

## 5. Structure du JOURNAL de trading (3 journaux, colonnes + KPI verbatim)

### 5.1 Journal par trade — « JOURNAL CFD-FOREX » (DTP v3)
`CAPITAL DÉPART E3 = 1000` · `RENTABILITÉ L3 = Q76`

| Col | En-tête verbatim | Formule / valeurs |
|---|---|---|
| B | (n° trade) | 1,2,3… |
| C | ACTIF | EUR/USD |
| D | ORDRE | ACHAT / VENTE |
| E | DATE (entrée) | |
| F | NIVEAU D'ENTRÉE | |
| G | NOMBRE DE LOTS | |
| H | VALEUR DU POINT | |
| J | DATE (sortie) | |
| K | NIVEAU DE SORTIE | |
| L | ECART PIPS | |
| M | GAINS ou PERTES | `= H × L` |
| O | CAPITAL | `= O_préc + M` (1er : `= E3 + M`) |
| P | GAINS & PERTES CUMULEES | `= P_préc + M` |
| Q | RENTABILITE TOTALE (en %) | `= (O − $E$3) / $E$3` |
| S | STRATEGIES | ex. « 2MM » |
| T | CLÔTURE DU TRADE | **Objectif atteint / Stop Loss Touché / Clôture manuelle** |
| U | UT | M1, M15… |
| V | **RESPECT DES REGLES DE LA STRATEGIE ?** | **OUI / Pas vraiment / Non** |

→ Colonnes d'audit **process** (T, V) séparées du P&L = brique discipline directement journalisable.

### 5.2 Journal KPI par jour — « TraderRentable » (DTP v3) — le plus riche en KPI
`CAPITAL DÉPART E3 = 2000`

| Col | En-tête verbatim | Formule verbatim |
|---|---|---|
| D | NOMBRE DE TRADES GAGNANTS | (saisi) |
| E | NOMBRE DE TRADES PERDANTS | (saisi) |
| F | % DE TRADES GAGNANTS (**winrate**) | `=IF(AND(D="",E=""),"",D/(D+E))` |
| G | NIVEAU DE TRADING (note winrate 1-5) | `=IF(F="","",IF(F<50%,1,IF(AND(F>=50%,F<60%),2,IF(AND(F>=60%,F<70%),3,IF(AND(F>=70%,F<80%),4,5)))))` |
| H | GAINS CUMULÉS DE LA JOURNÉE | (saisi) |
| I | PERTES CUMULÉES DE LA JOURNÉE | (saisi, négatif) |
| J | **RATIO PROFIT / PERTE** (≈ profit factor du jour) | `=IF(I="","",IF(I=0,100,-(H/I)))` |
| K | NIVEAU DE TRADING (note ratio 1-5) | `=IF(J="","",IF(J<1.5,1,IF(AND(J>=1.5,J<2),2,IF(AND(J>=2,J<3),3,IF(AND(J>=3,J<4),4,5)))))` |
| L | GAINS/PERTES DE LA JOURNÉE | `= H + I` |
| M | CAPITAL APRES LA JOURNÉE | `= L + M_préc` (1er : `= E3 + L`) |
| N | RENTABILITE TOTALE (en %) | `= (M − $E$3) / $E$3` |
| O | NIVEAU DE CONFIANCE | BON / MOYEN / FAIBLE |
| P | POINTS D'AMÉLIORATION | (texte) |

**Barèmes de scoring 1-5 (verbatim) — réutilisables pour classer nos backtests :**
- **Winrate** : `<50 %`→1 · `50-60 %`→2 · `60-70 %`→3 · `70-80 %`→4 · `≥80 %`→5
- **Ratio Profit/Perte** : `<1.5`→1 · `1.5-2`→2 · `2-3`→3 · `3-4`→4 · `≥4`→5

### 5.3 Journal par séance en points — « PerfomanceMensuel » (DTP v3)
Grille calendaire, jusqu'à 20 trades/jour (colonnes E→X), objectif fixe **20 pts/jour** :
- `D` (Journée Trading ?) `=IF(E="",0,1)` — flag jour actif
- `Y` nb perdants `=COUNTIF(E:X,"<0")` · `Z` nb gagnants `=COUNTIF(E:X,">=0")` · `AA` total `=SUM(Y:Z)`
- `AB` pips perdus `=SUMIF(E:X,"<0")` · `AC` pips gagnés `=SUMIF(E:X,">=0")` · `AD` net jour `=SUM(AB:AC)`
- `AE` cumul `=AD+AE_préc` · `AF` objectif `=20` · `AG` objectif cumulé `=AF+AG_préc`
- Journées gagnantes/perdantes : `=COUNTIFS(AD,">0",D,"1")` / `=COUNTIFS(AD,"<0",D,"1")`
- Segmentation queue de pertes : `=COUNTIFS(E:X,">-15",E:X,"<0")` (petites pertes)

### 5.4 KPI natifs vs KPI ABSENTS (à combler côté système)
| KPI demandé | Statut dans les tools Alti |
|---|---|
| **Winrate** | ✅ natif (`F = D/(D+E)`) + score 1-5 |
| **Profit factor** | ⚠️ pas nommé, mais **dérivable/quasi présent** : `J = -(H/I)` = gains/|pertes| (granularité jour) ; backtest = `SUMIF>0 / SUMIF<0` |
| **R moyen** | ❌ pas de R-multiple. Plus proche = **moyenne pips/trade** (`=AVERAGE`) et le ratio P/P journalier. Le R:R n'existe qu'en **projection pré-trade** (`E27`) |
| **Drawdown** | ❌ **jamais calculé** nulle part — seulement lisible « à l'œil » sur la colonne equity cumulée (O / M / AE). **À implémenter nous-mêmes.** |
| Rentabilité % | ✅ natif (`Q`/`N = (Capital−Départ)/Départ`) |
| Equity curve | ✅ double (pips ET €) via cumuls |

---

## 6. Méthode de BACKTEST — « BackTest - Mental Gagnant.xlsx »

C'est un **journal de backtest MANUEL** (rejouer trade par trade dans un tableur), pas un moteur. Cartouche de config verbatim :

```
Backtest Scalping Ichimoku : EUR/USD
Ouverture : Croisement Prix et Tenkan à la cloture (sens tendance)
Cloture  : Croisement Prix et Kijun à la cloture
Stop     : 12 pips
Risque   : Premier montant au dessus de 20€
UT       : m1        Symbole : EUR/USD
€ le pip : 2         (soit 1000€ de capital)
```

**Colonnes :** `B Journées · C Trades(1→92) · D Date · E En pips · F Cumulé(pips) · G En €(=E×$I$7) · H Cumulé(€)`
On ne saisit que **E (pips)** ; le reste se calcule.

**Formules verbatim :**
```
F11 = E11                    (amorce cumul pips)
F12 = E12 + F11              (equity pips)
G11 = E11 * $I$7   => 6      (conversion pips→€, €/pip FIXE = 2)
H12 = G12 + H11             (equity €)
Y58 = SUMIF(G11:G102,">0")   => 226.4    (Gains)
Y59 = SUMIF(G11:G102,"<0")   => -65.4    (Pertes)
E103 = AVERAGE(E11:E102)     => 3.5       (moyenne pips/trade)
G103 = SUM(G11:G102)         => 161       (résultat net €)
```

**Résultat de l'échantillon** (23 trades saisis, 1 semaine, **NON costé**) : net **+161 €** · gains 226,4 € / pertes −65,4 € · moy **3,5 pips/trade** · win rate ≈ **60,9 %** (14G/9P) · profit factor déduit ≈ **3,46**.

**Protocole démo/backtest du livre (9 étapes) :** 1-2 actifs max → UT M15 → remplir Plan de Trading → lire tendance + Points Pivots → identifier signaux/faux-signaux → calculer taille + SL + TP au ratio 1,5/1 ou 2/1 → laisser aller jusqu'au SL ou TP → remplir journal → analyser. **Objectif Phase 2 : ≥ 60 % de trades gagnants** (1-5 semaines) avant de passer en réel.

⚠️ Limite méthodo : PF ≈ 3,46 / WR ≈ 61 % sur **23 trades d'une seule semaine, spreads/commissions absents** = exactement l'échantillon trop petit/non robuste que le ledger du projet rejette.

---

## 7. Pseudocode prêt à câbler (garde-fous)

```python
# --- SIZING (CFD/Forex, points) ---
def lots(capital, risk_pct, stop_points, point_value_per_lot):
    risk_eur = capital * risk_pct                 # ex: 10000*0.01 = 100
    loss_per_lot = point_value_per_lot * stop_points  # ex: 0.1*10 = 1
    return math.floor(risk_eur / loss_per_lot)    # ROUNDDOWN -> 100
    # INVARIANT à asserter: point_value_per_lot * lots * stop_points == risk_eur

# --- SIZING (Actions cash, anti-levier) ---
def shares(capital, risk_pct, entry, stop):
    n = (capital * risk_pct) / (entry - stop)     # 850*0.01/0.43 = 19.77
    return min(n, capital / entry)                # plafond 100% capital, 0 levier

# --- CIRCUIT-BREAKERS journaliers (verbatim Alti) ---
DAILY_PROFIT_TARGET = 0.01      # +1% / 20 pts  -> stop trading si atteint (anti-overtrading)
DAILY_LOSS_LIMIT    = 0.02      # -2% capital   -> arrêt de session
MAX_CONSEC_LOSSES   = 3         # (range) ; 3-8 selon confiance ; 3-10 dans le plan
RISK_PER_TRADE      = 0.01      # 1% ; borne dure 2% ; plancher livre 0.125%
RR_TARGET           = (1.5, 3)  # démo 1.5-2 ; cap 3
BREAKEVEN_AT        = 1.0       # +1R (désactivé en range)
```

---

## 8. Caveats honnêtes pour l'intégration (ancrage projet)

1. **C'est un cadre de risque/discipline, pas un edge.** Le signal sous-jacent (Ichimoku : cassure Kijun/Tenkan hors nuage + Points Pivots, MM50/MM200 pour BMP) n'a **aucun backtest costé ni OOS**. À traiter comme hypothèse Zone 1, jamais comme performance validée. Reste cohérent avec le finding projet : les indicateurs classiques ne battent pas ~PF 1.16.
2. **Le drawdown n'est calculé par AUCUN tool Alti** — c'est le KPI de risque le plus important qui manque. Notre système doit l'ajouter (max DD sur les colonnes equity O/M/AE).
3. **Profit factor** non affiché (dérivable) ; **R moyen** inexistant (seulement moyenne-pips et R:R pré-trade). Si on veut un journal « sérieux », ajouter PF, R moyen, DD, espérance, nb trades — absents ici.
4. **Feuilles `rentabilite` cassées** : projection compounding en `=(B_préc*#REF!)+B_préc` → **tout renvoie `#REF!`** (le taux a été supprimé). Inexploitable. Les projections « 1 %/jour → +1103 %/an » sont un **argument marketing** (aucune perte/DD/coût modélisé), pas un objectif.
5. **Bug actions v2 (`/10`)** : ne recopier que la version BMP v3 (÷ prix d'entrée).
6. **Valeur du point = seul paramètre à recaler** entre plateformes (0.1 standard vs 1 sur PRT) — vigilance pour MT5.
7. **Conflit mesuré à ne pas réactiver** : les techniques Alti « sortie en 2X » (70/30, 50/50) et sorties partielles sur Points Pivots vont à l'**encontre** du finding projet (**FIX 1R domine, trailing/partiel rejetés**), et sont affirmées **sans aucune preuve chiffrée**. Garder FIX 1R.

**Fichiers sources (verbatim) :** `...\scratchpad\corpus\alti\DTP_-_Mon_Tableau_de_Bord_de_Trading_v3.xlsx.txt` (sizing E18 + journaux) · `Calculatrice BMP v3.xlsx.txt` (actions E16) · `BackTest - Mental Gagnant.xlsx.txt` (backtest) · `Plan de trading - Mental Gagnant.xlsx.txt` · `Mon Tableau de Bord de Trading v2.xlsx.txt` (bug /10).

---

# ANNEXE B — Nouveautes vs videos (brut)

# Ce que les supports écrits Alti AJOUTENT vs les transcriptions vidéo

> **Réserve d'honnêteté préalable** : plusieurs extractions le disent elles-mêmes — l'analyse n'a **pas eu accès aux transcriptions vidéo** pour comparer ligne à ligne. Les PDF "livre" (DTP V2, DAYTRADER PRO) sont explicitement **la version texte des mêmes modules vidéo** (mêmes titres "APPLICATION EN LIVE", "Je passe à l'action"). Donc sur le **fond stratégique**, la présomption est : **≈ 90 % redondant avec les vidéos**. Le vrai apport des écrits est **opérationnel/structurel** (fichiers Excel, formules, checklists), pas conceptuel.

---

## (1) VRAI CONTENU NOUVEAU / PRÉCIS — à intégrer

Ce qui n'existe que dans les écrits parce que ce sont des **fichiers exécutables ou des formules chiffrées**, choses qu'une vidéo énonce mais ne livre pas :

| Apport | Source | Pourquoi c'est neuf |
|---|---|---|
| **Formule de sizing Excel exacte et vérifiée** : `Lots = ROUNDDOWN((Capital × %Risque) / (ValeurPoint × StopPoints), 0)` | Tableau de Bord v3, MPPEB, v2 | Les vidéos disent "risque 1 %" sans donner la mécanique. Ici le calcul est complet, vérifié numériquement, et l'invariant est bouclé algébriquement (perte au SL = exactement %risque du capital). Directement transposable en garde-fou EA. |
| **Garde-fous chiffrés cohérents** : arrêt session −2 %, max 3 pertes consécutives (plage 3–8), objectif +1 %/jour, ROUNDDOWN conservateur, plafond anti-levier (IF cappe à 100 % du capital sur actions) | Tableau de Bord v3, MPPEB | Câblables tels quels comme daily-stop / loss-streak-halt. Confirme la logique "risque/sizing 1×/jour" de la charte. |
| **Table de sensibilité Stop→Lots** (15→1 pts) | Calculatrices | Grille de bornes prête à comparer à un plafond de lot (anti-scalp-suicide). |
| **Taxonomie de qualité de signal Ichimoku** : cassures Kijun / Tenkan classées **Valide / Non Valide / Risqué** avec conditions précises (touchette Kijun, cassure S1 horaire, franchise, position dans la tendance) | BOOT CAMP Erika, DTP livre | Le plus "codable" du lot : si on voulait tester un flux Ichimoku en Zone 1, c'est un jeu de règles multi-TF entièrement spécifié. **Non testé/costé dans le projet.** |
| **Matrice de convergence 3 UT** (haussier/neutre/baissier → verdicts "à éviter") | DTP livre, BOOT CAMP François | Filtre de régime directionnel formalisé, transposable en règle de confluence. |
| **Structure de journal + drapeaux de discipline** : colonnes "Respect des règles ? (Oui/Non)", "Journée Trading ? (1/0)", niveau de confiance, points d'amélioration | Tous les classeurs | Dimension process/discipline opérationnalisée en colonnes journalisables — utile comme check-list de logging. |
| **Culture actions/PEA** (PEA vs CTO, plafond 150 k€, frais courtier ~80 % d'économie, gaps, hedge 50/50 TLT) | Booster Patrimoine, BOOT CAMP Viken | Domaine hors périmètre MT5, mais le hedge 50/50 par actif anti-corrélé rejoint conceptuellement le pilier "flux décorrélés". |

**⚠️ Deux pièges à NE PAS importer** (bugs/artefacts détectés dans les fichiers) :
- **Bug formule Actions v2** : `/10` codé en dur au lieu du prix d'entrée → 19,36 actions au lieu de 14,28, perte réelle 13,55 € vs "10 €" affichée. Ne recopier que la version corrigée.
- **Feuille `rentabilite` cassée** (#REF! partout) dans plusieurs classeurs.

---

## (2) SIMPLE CONFIRMATION — rassurant, rien à faire

Les écrits **confirment sans ajouter de mesure** ce que le projet tient déjà :

- **Money management** : risque 0,125–2 % (max 2 %), perte session 2–3 %, R:R 1/1 à 3/1, SL obligatoire à l'invalidation, breakeven à ~1R, cap pertes consécutives 3–8. → Recoupe la doctrine "risque dosé" de la charte. Rassurant que la formation grand public et le ledger convergent, mais **zéro information nouvelle**.
- **FIX au niveau technique domine** : Booster Patrimoine énonce des sorties FIX (dernier plus haut / chiffre rond) sans runner sophistiqué → cohérent avec le finding mesuré "FIX 1R domine".
- **Approche indicateur classique = plafond honnête** : rien dans ces supports ne bat un système d'indicateurs standard ; cohérent avec "PF plafonne ~1,16, le forcer = surajustement".

---

## (3) REDONDANT / MOTIVATIONNEL — à ignorer

- **Théorie Ichimoku pure** (6 paramètres 9/26/52), chandeliers (dojis, marteau, avalement, harami), théorie de Dow, 3 contacts pour une trendline, Fibonacci → chartisme générique, **certainement déjà dans les vidéos** dont ces PDF sont le support écrit.
- **Tout le registre coaching** : Étoile du Trader, "80 % mental / 20 % stratégie", Triangle de la réussite, méthode TVM, mindset riche/pauvre (Kiyosaki), 7 causes de procrastination, 13 habitudes, technique des 5 secondes, decks BOOT CAMP (Alex, Erika, François, Viken à ~95 % motivation).
- **Commercial** : code promo MENTALPRO/DMRB10/DMRB20, upsells, Club Privé, séminaire hôtel 4★.
- **⚠️ Claim marketing à traiter comme faux objectif** : compounding **1 %/jour → +1103 %/an** (répété dans ~6 supports). Mathématiquement exact, **opérationnellement irréaliste** (suppose 1 % net quotidien constant, zéro DD, zéro coût). Exactement le type de sur-promesse que le ledger rejette.
- **⚠️ Contredit un finding mesuré, sans preuve** : "sortie en 2X" (70/30 ou 50/50) et sorties partielles sur Points Pivots vont **à l'encontre** de "trailing/partiel rejetés". Affirmé sans aucun chiffre costé → **ne pas réactiver sur cette seule base.**

---

## Verdict honnête

**L'essentiel du FOND était déjà dans les vidéos.** Les supports écrits n'apportent **aucun edge mesurable, aucun backtest, aucun chiffre de performance vérifié** (le seul "backtest" du lot = 23 trades sur 1 semaine non costé, PF 3,46 → exactement l'échantillon surajusté que le projet rejette).

Le **seul apport réellement nouveau et exploitable** est **opérationnel, pas stratégique** :
1. les **formules de sizing Excel exactes** + les **3 seuils de circuit-breaker** (−2 % session, 3 pertes, +1 %/jour) → briques directes pour un garde-fou EA Zone 2 ;
2. la **taxonomie de signal Ichimoku Valide/Non-Valide/Risqué + matrice 3 UT** → un jeu de règles codable **si** on voulait tester un flux Ichimoku en Zone 1 (statut : hypothèse non prouvée, à coster/OOS avant tout crédit) ;
3. le **format de journal avec drapeaux de discipline**.

Tout le reste = **confirmation rassurante** de la doctrine risque déjà en place, ou **contenu motivationnel/commercial à ignorer**. Rien ne touche les leviers spécifiques du projet (CHoCH H4, Order Blocks, AlphaGo+sweep, portefeuille décorrélé, coûts réalistes) — univers méthodologique différent (retail discrétionnaire Ichimoku vs edges algo SMC costés).