# OUTILS EXCEL & VBA — Tableaux de bord, Journal, Backtest, Calculatrice, Sizing
### Manuel exhaustif du corpus ALTI Trading (6 fichiers) — la brique la plus opérationnelle du corpus

> **Nature de la formation.** Ce n'est pas un cours de stratégie mais une **boîte à outils Excel/VBA** : des calculatrices de position (sizing par risque fixe), des journaux de trades, un modèle de backtest manuel, des feuilles de suivi mensuel, un journal émotionnel, une feuille d'objectifs et une macro VBA. C'est **le matériel directement câblable** dans les garde-fous de compte et le logger d'OMNI : toutes les formules de sizing/risque et toutes les structures de colonnes du journal/backtest sont recopiées ici verbatim, avec leurs valeurs.

---

## 0. Cartographie du corpus, redondances et fusion

Les 6 sources se répartissent en **une famille redondante** (5 classeurs « Tableau de Bord / Journal ») + **un modèle de backtest** + **un kit d'outils périphériques**.

| # | Fichier | Feuilles | Qualité | Ce qui est **unique** |
|---|---------|----------|---------|-----------------------|
| 1 | **DTP – Tableau de Bord v3** (DAYTRADER PRO v3) | 7 | dense | Stratégie **Ichimoku + Points Pivots** (8 setups), **abaque de sizing** par stop, feuille **PerfomanceMensuel** (points), feuille **#TRADERRENTABLE** (scoring niveaux 1-5), version calculatrice **PRT** |
| 2 | **Tableau de Bord v5** | 5 | moyen | Calculatrice **Actions** avec cap anti-levier + **Projection jour par jour** + **Projection mensuelle**, journal **ACTIONS** |
| 3 | **Tableau de Bord v2** | 5 | moyen | Quasi identique à v5 ; **deltas de valeurs** + variante « /10 » de la formule Actions |
| 4 | **Journal – Mental Gagnant** | 4 | moyen | Feuille **AVANCÉ** (agrégation hebdo, **profit factor par ligne**, double-ligne/jour, ligne RÉSULTAT) |
| 5 | **BackTest – Mental Gagnant** | 1 | moyen | **Modèle de backtest manuel** : Scalping Ichimoku M1 EUR/USD, **double equity curve pips/€**, KPI de synthèse |
| 6 | **Petits outils** (MPPEB v3, Objectifs, Plan, Journal Émotionnel, Calculatrice BMP, **VBA**) | 6 fichiers | moyen | Exemple **MM50/MM200**, **Journal Émotionnel** (échelles 1-10), **Objectifs de vie**, **macro VBA** FXCM |

### Redondance assumée et fusion
Les fichiers **1, 2, 3, 4 et le kit MPPEB (6)** partagent **le même squelette conceptuel** :
- checklist pré-session ;
- **sizing par risque fixe fractionnaire** (`ROUNDDOWN`) ;
- **stop obligatoire à chaque position** ;
- **« rentrer dans la tendance de fond »** ;
- feuille **compounding** (`rentabilite`) ;
- journal avec **P&L net de frais** et flag **« Respect des règles ? Oui/Non »** ;
- consigne **« Ne modifier que les cases en violet »** (v2/v5/MPPEB) / **« en jaune »** (v3).

**Décision de rédaction :** je **fusionne ce socle une seule fois** (sections 1 à 6) et je **signale explicitement chaque delta** (valeurs d'exemple différentes, la variante « /10 » de la formule Actions, les 5 vs 3 points de checklist, etc.). Les éléments **uniques** (stratégie Ichimoku DTP, TraderRentable, AVANCÉ, Backtest, Journal Émotionnel, Objectifs, VBA) ont leur propre section.

---

## 1. Philosophie : mesure-first, points plutôt qu'argent, process vs résultat

Trois principes traversent tout le corpus.

1. **On ne juge pas « au feeling », on mesure.** La taille de position est **calculée**, jamais choisie ; une stratégie se **backteste** trade par trade et se **journalise** ; les KPI se lisent en fin de période pour **valider ou rejeter** avant tout passage en réel. Le titre « Mental Gagnant » relie explicitement **discipline de journalisation** et **confiance** : *on ne trade en confiance que ce qu'on a mesuré soi-même*.

2. **Raisonner en POINTS/PIPS découple l'émotion du montant.** Les journaux de suivi mensuel saisissent des **points** (pas des euros) : additionner des points, viser un objectif de points, mesurer un profit factor sur points → neutralise l'émotion liée à la somme et rend comparables des trades de tailles différentes. La courbe **en pips** mesure la **qualité pure de l'edge** (indépendante du sizing) ; la courbe **en euros** mesure l'**impact compte**.

3. **On note le PROCESS séparément du RÉSULTAT.** Le flag « Respect des règles ? Oui/Non » et le Journal Émotionnel jugent le **processus** indépendamment du P&L : *un trade gagnant par chance mais indiscipliné reste une faute de process ; un trade perdant mais discipliné est un bon process*.

---

## 2. Le Plan de Trading (charte écrite) — socle commun

### 2.1 Checklist pré-session

**Delta important :** la v3 (DTP) impose **5 étapes**, les autres classeurs (v2/v5/MPPEB) **3 étapes**.

**Version DTP v3 — 5 points (verbatim) :**
> « À FAIRE AVANT CHAQUE SESSION :
> 1. Choisir les actifs sur lesquels on est spécialiste
> 2. Déterminer la tendance de fond
> 3. Repérer les supports et les résistances
> 4. Vérifier la présence de nouvelles économiques ou non
> 5. Décider si c'est le bon moment de trader l'actif choisi »

**Version v2 / v5 / MPPEB — 3 points (verbatim) :**
> « À FAIRE AVANT CHAQUE SESSION : 1. Déterminer la tendance de fond ; 2. Repérer les supports et les résistances ; 3. Vérifier la présence de nouvelles économiques ou non »

C'est une **routine de go/no-go** : si une étape échoue (news imminente, pas de tendance claire), **on ne trade pas**. Les points 1 (périmètre de spécialité) et 5 (bon moment) sont **spécifiques à la v3**.

### 2.2 Objectif & gestion du risque (bloc verbatim DTP v3)

| Paramètre | Valeur | Cellule / libellé |
|-----------|--------|-------------------|
| **Objectif de gains journalier** | **1 %** du capital (≈ 20 pips / 20 points) | E12 = 0.01 — *« Objectif de gains journalier (1% du mon capital, 20 pips,...) »* |
| **Risque par trade** | **entre 0,5 % et 2 %** (défaut 1 %) | E13 = « Entre 0,5% et 2% » ; E14 = 0.01 |
| **Pertes consécutives max** | **3** (plage autorisée 3 à 10) | C14 « Nombre de pertes consécutives acceptables (entre 3 et 10) » → E14 = 3 |
| **Stop journalier** | **perte > 2 %** du capital → arrêt de séance | C15 « Arrêt de la session de trading si perte supérieure à X% du capital » → E15 = 0.02 |

- **Objectif-plafond** : viser un gain modeste et régulier (1 %) puis **arrêter** pour ne pas « rendre » les gains ; borné par la séance courte de 3 h.
- **Limite de pertes consécutives = coupe-circuit comportemental** : au-delà de 3 SL d'affilée, on arrête la séance (anti-tilt).
- **Stop journalier = daily loss limit** : dès -2 % cumulé sur le jour, on ferme la plateforme, quel que soit le nombre de trades.

*La version v2/v5/MPPEB laisse le seuil ouvert :* **« ARRÊT DE LA SESSION DE TRADING si : Perte supérieure à X% du capital »** (X à fixer par le trader).

### 2.3 Paramètres de la stratégie (DTP v3, verbatim)

| Champ | Valeur |
|-------|--------|
| Stratégie | **DAYTRADER PRO** (E18) |
| Indicateurs | **Ichimoku + Points Pivots** (E19) |
| Unité de temps | **M15** (E20) |
| Valeur d'un pip | **0,5 € ou 1 €** (E21) |
| Horaires | **Séance de 3 h, de 9 h à 12 h** (E22) |
| Sens | **Toujours en tendance** (E23) |
| Stop Loss | **Oui à chaque position** (E24) |

*Version template (v2/v5/MPPEB) — champs vierges à renseigner :* « Quel indicateur technique ? Marchés ? / Horaires précises ? / Unité de temps ? » ; **Sens du trade : Rentrer dans la tendance de fond** ; **Taille de position : À calculer** ; **Stop : Oui, à chaque position** ; **Fermeture : Objectif atteint (quel objectif ?) / Stop**.

### 2.4 Règles de fermeture (commun)

- **Sortie gagnante** = 3 options au choix : *« selon le Risk Rendement, selon un niveau technique ou selon un signal de vente de la stratégie »*.
- **Sortie perdante** = unique et mécanique : *« Quand le prix va toucher le Stop Loss »* (aucune sortie discrétionnaire en perte).

---

## 3. Stratégie DAYTRADER PRO (Ichimoku + Points Pivots) — unique à la v3

Trade en **M15**, **uniquement dans le sens de la tendance**, séance **9 h-12 h**. Deux familles d'outils : **Ichimoku** (nuage **Kumo**, ligne rapide **Tenkan**, ligne lente **Kijun**) pour le signal, **Points Pivots** pour les S/R. **Stop Loss obligatoire**.

### 3.1 Les 4 règles d'ACHAT (verbatim D28→D31)
1. *« Cassure de la Kijun au-dessus de la Tenkan et au-dessus du nuage Kumo »* (alignement haussier complet — **débutant**).
2. *« Entrée sur mèche lors de la cassure de la Kijun au-dessus du nuage Kumo »* (entrée anticipée sur rejet de mèche — avancé).
3. *« Rebond du prix sur la Kijun dans une tendance haussière marquée »* (pullback sur support dynamique — avancé).
4. *« Cassure de la Tenkan au-dessus du nuage Kumo (attention après 3 cassures) »* (avancé ; **signal considéré épuisé au-delà de 3 cassures successives**).

### 3.2 Les 4 règles de VENTE (miroir, verbatim D33→D36)
1. *« Cassure de la Kijun en-dessous de la Tenkan et en-dessous du nuage Kumo »*.
2. *« Entrée sur mèche lors de la cassure de la Kijun en-dessous du nuage Kumo »*.
3. *« Rebond du prix sur la Kijun dans une tendance baissière marquée »* (Kijun = résistance dynamique).
4. *« Cassure de la Tenkan en-dessous du nuage Kumo (attention après 3 cassures) »*.

### 3.3 Setups reproductibles DTP (8)

| Code | UT / contexte | Signal exact | Filtre | Stop / objectif |
|------|---------------|--------------|--------|-----------------|
| **DTP-ACHAT-1** (débutant) | M15, tendance haussière, 9h-12h | Cassure Kijun **au-dessus** Tenkan **ET** Kumo | — | SL obligatoire ; objectif au choix (RR ~3:1 / pivot / signal inverse) |
| **DTP-ACHAT-2** (avancé) | M15, haussier | Entrée **sur mèche** à la cassure Kijun > Kumo | — | SL obligatoire |
| **DTP-ACHAT-3** (avancé) | M15, haussier marqué | **Rebond** du prix sur la Kijun (support dyn.) | — | SL obligatoire |
| **DTP-ACHAT-4** (avancé) | M15, haussier | Cassure **Tenkan > Kumo** | **Éviter après 3 cassures** | SL obligatoire |
| **DTP-VENTE-1** (débutant) | M15, baissier, 9h-12h | Cassure Kijun **sous** Tenkan **ET** Kumo | — | SL obligatoire |
| **DTP-VENTE-2** (avancé) | M15, baissier | Entrée **sur mèche** à la cassure Kijun < Kumo | — | SL obligatoire |
| **DTP-VENTE-3** (avancé) | M15, baissier marqué | **Rejet** du prix sur la Kijun (résistance dyn.) | — | SL obligatoire |
| **DTP-VENTE-4** (avancé) | M15, baissier | Cassure **Tenkan < Kumo** | **Éviter après 3 cassures** | SL obligatoire |

### 3.4 Autres setups « exemples » du corpus (non validés, simples illustrations)

- **MM50/MM200 (MPPEB, suivi de tendance)** — verbatim :
  > *« Achat si : le prix croise à la hausse la MM50 uniquement si au-dessus de la MM200 ; Vente si : le prix croise à la baisse la MM50 uniquement si en dessous de la MM200. »*
  Filtre de tendance (MM200) + déclencheur (croisement MM50). Stop obligatoire, sortie objectif/stop.

- **Scalping Ichimoku Tenkan/Kijun (BackTest Mental Gagnant)** — le seul setup **réellement backtesté** du corpus :
  - UT **M1**, instrument **EUR/USD** ;
  - **Entrée** = croisement **Prix × Tenkan** à la clôture, **dans le sens de la tendance** ;
  - **Sortie** = croisement **Prix × Kijun** à la clôture (laisse courir tant que la micro-tendance tient) ;
  - **Stop fixe 12 pips** ; sizing **2 €/pip** (capital 1000 € → **risque 24 € = 2,4 %**) ;
  - Profil mesuré sur 23 trades : **winrate ~60,9 %, +3,5 pips/trade, PF ~3,46, net +161 € (+16,1 %)**, gains extrêmes +31,5 et +21 pips, pertes bornées ~-6 pips.

---

## 4. LES CALCULATRICES DE POSITION (SIZING) — cœur opérationnel

> **À câbler tel quel dans le module sizing d'OMNI.** Toutes les instances sont recopiées ci-dessous.

### 4.1 Principe : risque fixe fractionnaire (fixed-fractional)
On ne choisit **jamais** la taille au hasard : on la **dérive** du risque accepté. On fixe (1) le capital, (2) le **% du capital** qu'on accepte de perdre si le stop saute, (3) la **distance de stop**, (4) la **valeur monétaire d'un point** pour un micro-lot. La taille est telle que **perte au stop = risque cible**. **`ROUNDDOWN`** (arrondi **inférieur**) garantit qu'on **ne dépasse jamais** le risque visé (dans le doute, on prend **moins**, jamais plus). Sur lot minimum broker, cela peut renvoyer **0** → le trade n'est pas pris (protection ; **piège capital insuffisant** connu du projet).

### 4.2 Sizing CFD / Forex (micro-lots) — formule CANONIQUE (identique dans tous les fichiers)

```
Nb_micro_lots = ROUNDDOWN( (Capital × Risque%) / (Valeur_point_par_lot × Stop_en_points) , 0 )
```
- Numérateur `Capital × Risque%` = **montant risqué en €**.
- Dénominateur `Valeur_point × Stop_points` = **perte € d'UN micro-lot** si le stop est touché.

**Toutes les instances verbatim :**

| Fichier | Formule cellule | Capital | Risque | Valeur/pt | Stop | **Résultat** |
|---------|-----------------|---------|--------|-----------|------|--------------|
| **DTP v3** | `=ROUNDDOWN(((E8*E14)/(E17*E11)),0)` | 10000 | 1 % | 0.1 | 10 pts | **100 micro-lots** |
| **DTP v3 (PRT)** | idem, valeur/pt = **1** | 10000 | 1 % | **1** | 10 pts | **10 lots** |
| **v5** | `=ROUNDDOWN(((E5*E11)/(E14*E8)),0)` | 5000 | 1 % | 0.1 | 10 pts | **50 micro-lots** |
| **v2** | `=ROUNDDOWN(((E5*E11)/(E14*E8)),0)` | 1000 | 1 % | 0.1 | 3.2 pts | **31 micro-lots** (ROUNDDOWN de 31.25) |
| **MPPEB / BMP** | `=ROUNDDOWN(((I5*I11)/(I14*I8)),0)` | 1000 | 1 % | 0.10 | 70 pts | **1 micro-lot** (calcul 1.43 → arrondi bas) |

### 4.3 Grandeurs dérivées de la calculatrice CFD (verbatim DTP v3)

```
Valeur du point (position entière) = Valeur_point_par_lot × Nb_lots
   E22 = E17*E18 = 0.1 × 100 = 10 €/point
Gain prévisionnel      = Objectif_en_points × €/point
   E25 = E21*E22 = 30 × 10 = 300 €
Perte prévisionnelle   = -(€/point × Stop_en_points)
   E26 = -(E22*E11) = -(10 × 10) = -100 €
Risk-Rendement (RR)    = -(Gain_prév / Perte_prév)
   E27 = -(E25/E26) = -(300 / -100) = 3      → RR 3:1
% évolution capital si TP = Gain_prév / Capital
   E28 = E25/E8 = 300 / 10000 = 0.03          → 3 %
```
Instances CFD des autres fichiers :
- **v5** : objectif 26,5 pts, €/point 5 → **gain prévisionnel 132,5 €**.
- **v2** : objectif 26,5 pts, €/point 3,1 → **gain prévisionnel 82,15 €** ; RR théorique 26,5/3,2 ≈ 8,28:1.

### 4.4 Abaque de sizing par distance de stop (unique à DTP v3)

Table latérale : pour chaque distance de stop (à capital et risque constants), le nombre de lots. Relation **inverse** : plus le stop est serré, plus on peut empiler de lots à risque € égal.
Formule : `I6 = ROUNDDOWN((($E$8*$E$14))/($E$17*H6),0)`.

| Stop (pts) | Lots (0,1 €/pt) | Lots (PRT 1 €/pt) |
|-----------:|----------------:|------------------:|
| 15 | 66 | 6 |
| 14 | 71 | 7 |
| 13 | 76 | 7 |
| 12 | 83 | 8 |
| 11 | 90 | 9 |
| **10** | **100** | **10** |
| 9 | 111 | 11 |
| 8 | 125 | 12 |
| 7 | 142 | 14 |
| 6 | 166 | 16 |
| 5 | 200 | 20 |
| 4 | 250 | 25 |
| 3 | 333 | 33 |
| 2 | 500 | 50 |
| 1 | 1000 | 100 |

### 4.5 Sizing ACTIONS — **DEUX variantes** (delta explicite)

**Variante A — correcte, avec cap anti-levier (v5 et MPPEB/BMP).**
```
=IF( ((((E33/((E29-E30)/E29)*E26))/E29)*E29) > E26 ,
     E26/E29 ,
     ((E33/((E29-E30)/E29)*E26))/E29 )
```
Décodage algébrique : **`Nb_actions = (Risque% × Capital) / (Entrée − Stop)`**, où `(Entrée−Stop)/Entrée` est le % de perte par action. Le `IF` est un **garde-fou anti-levier** : si la valeur de position (`Nb_actions × Entrée`) dépasse le capital, on **plafonne à `Capital/Entrée`** (= 100 % investi, **pas de marge**).

- **v5** : capital 930, entrée 15,96, stop 14,62 (distance 8,4 %), risque 1 % → **6,94 actions** ; perte prév 9,3 € ; objectif 20 → gain prév 28,04 € ; % évol 3,01 %.
- **MPPEB/BMP** : capital 850, entrée 7,53, stop 7,10 (distance 0,43 ≈ 5,71 %), risque 1 % → **19,767 actions** ; perte prév 8,50 € (= 1 % de 850) ; objectif 10 → gain prév 48,83 € ; % évol 5,74 % ; RR ≈ 5,7:1.

**Variante B — « /10 » (v2 uniquement).**
```
=((E33/((E29-E30)/E29)*E26))/10   → 19.357
```
Ici on divise par **10** au lieu du prix d'entrée : le calcul `(0.01/0.05166×1000)=193.57` puis `/10 = 19.357`. **C'est un « facteur d'ajustement propre au classeur »** (l'extraction le signale « à clarifier ») : il **réduit mécaniquement la position d'un facteur 10** et **n'inclut pas le cap anti-levier**. **Delta à retenir : ne pas répliquer cette variante — retenir la variante A** (mathématiquement juste : montant de position / prix = nb d'actions).

**Grandeurs dérivées Actions (verbatim) :**
```
Montant investi        G8 = F8*E8            (nombre × niveau d'entrée)  ex. 20×20 = 400
Perte prévisionnelle   = (Entrée − Stop) × Nb_actions   (≈ Capital × Risque%)
Gain prévisionnel      = (Objectif − Entrée) × Nb_actions
% évolution capital    = Gain_prév / Capital
```

### 4.6 Sizing en « € par pip » (BackTest Mental Gagnant)
Sizing **figé sur la période** (pas recalculé sur l'equity) : **2 €/pip pour 1000 € de capital**. Toute la colonne € découle de cette constante `$I$7`. Conséquence risque : **stop 12 pips × 2 € = 24 € = 2,4 %** du capital. Contrainte micro-compte : *« Risque : Premier montant au dessus de 20€ »* (granularité du lot minimum ; écho du piège « capital 10 $ / lot minimum »).

### 4.7 Récapitulatif — toutes les valeurs de calculatrices (verbatim)

| | DTP v3 | v5 | v2 | MPPEB/BMP | BackTest |
|---|---|---|---|---|---|
| Capital CFD | 10000 | 5000 | 1000 | 1000 | 1000 |
| Risque/trade | 1 % (0,5-2 %) | 1 % | 1 % | 1 % | 2,4 % (déduit) |
| Valeur/point | 0,1 (PRT 1) | 0,1 | 0,1 | 0,10 | 2 €/pip |
| Stop | 10 pts | 10 pts | 3,2 pts | 70 pts | 12 pips |
| **Nb lots** | **100 / 10** | **50** | **31** | **1** | — |
| Objectif | 30 pts | 26,5 pts | 26,5 pts | — | — |
| €/point position | 10 | 5 | 3,1 | 0,10 | 2 |
| Gain prév | 300 | 132,5 | 82,15 | — | — |
| Perte prév | -100 | — | — | — | — |
| RR | 3 | ~2,65 | ~8,28 | — | ~3,46 (réalisé) |
| % évol capital | 3 % | — | — | — | +16,1 % (période) |
| Capital Actions | — | 930 | 1000 | 850 | — |
| Entrée / Stop | — | 15,96 / 14,62 | 13,55 / 12,85 | 7,53 / 7,10 | — |
| **Nb actions** | — | **6,94** | **19,357** (/10) | **19,767** | — |

**Remarque UI (verbatim) :** *« Ne modifier que les cases en jaune »* (DTP v3) / *« Ne modifier que les cases en violet »* (v2, v5, MPPEB) — séparation stricte **cellules d'entrée** vs **cellules de calcul** (protection des formules).

---

## 5. Le compounding (feuille `rentabilite`)

### 5.1 Formule (identique partout)
```
Solde(n) = Solde(n-1) × (1 + taux)     écrit  Bn = (B(n-1) × taux) + B(n-1)
```
Récurrence dupliquée sur **544 périodes (jours)** et **12 mois** (colonnes D/E : Janvier→Décembre).

### 5.2 Projections chiffrées (v5 / v2, verbatim)
- **Quotidien, 1 %/jour, départ 500 €** : `B1 = 505`, `B21 = 616,195970…` (**+23,24 % sur 21 jours de bourse**), `B250 = 6016,077884…` (**×12,03**), `B544 = 112 149,50`.
  - `Somme finale = OFFSET(rentabilite!B1, K8-1, 0,,)` avec K8 = 250 jours → 6016,08.
  - `Rentabilité mensuelle = (K12-K6)/K6 = 0,23239` ; `Multiplicateur = K14/K6 = 12,032`.
- **Mensuel, 1 %/mois, départ 1000 €** : `E1 (Jan) = 1010` → `E12 (Déc) = 1126,825…` (**+12,68 %**).

### 5.3 Avertissement honnête (l'extraction le dit elle-même)
> Enseignement **ambivalent** : mathématiquement exact, mais **1 %/jour réinvesti est une hypothèse de rendement irréaliste et régulière que le marché ne fournit pas** — c'est le piège classique de la courbe de compounding « de rêve » (aucun drawdown, pas de variance). En revanche, le **fixed-fractional** (grossir la taille avec l'equity) est, lui, une **mécanique de compounding légitime**.

### 5.4 Feuilles cassées
Dans **DTP v3** et **Mental Gagnant**, le taux référencé a été supprimé → **toutes les cellules renvoient `#REF!`** (`B2 = (B1*#REF!)+B1`). Le **concept** (intérêts composés) est clair, mais **aucune valeur n'est exploitable** — à **re-brancher** sur un taux réel.

---

## 6. LES JOURNAUX — structures exactes (colonnes + KPI) à recopier dans le logger

> **À câbler tel quel dans le schéma du logger / Postgres `trading-pg`.**

### 6.1 Journal CFD-FOREX détaillé (DTP v3) — 1 ligne = 1 trade

**Colonnes exactes :**
```
[N°][ACTIF][ORDRE achat/vente][DATE entrée][NIVEAU D'ENTRÉE][NOMBRE DE LOTS][VALEUR DU POINT]
 | [DATE sortie][NIVEAU DE SORTIE][ECART PIPS][GAINS ou PERTES]
 | [CAPITAL][GAINS & PERTES CUMULEES][RENTABILITE TOTALE %]
 | [STRATEGIES][CLÔTURE DU TRADE][UT][RESPECT DES REGLES ?]
```
**Formules :**
```
Gain/Perte du trade      M7 = H7*L7            (valeur du point × écart pips signé)
Capital courant          O7 = E3 + M7          (E3 = capital départ = 1000)   ;   O8 = O7 + M8
P&L cumulé               P8 = P7 + M8
Rentabilité totale %     Q7 = (O7 - $E$3)/$E$3
```
**Champs texte structurants :** STRATEGIES (ex. « 2MM ») ; **CLÔTURE DU TRADE** = *Objectif atteint / Stop Loss Touché / Clôture manuelle* ; UT (M1…) ; **RESPECT DES REGLES ?** = **OUI / Pas vraiment / Non** (le lien discipline↔résultat).
**Exemple (verbatim) :** EUR/USD ACHAT, entrée 1.3294, 200 lots, valeur point 1, écart +19 pips → M7 = 19 ; O7 = 1000+19 = 1019 ; Q7 = 1,9 %. Trade 2 : écart -27 → « Stop Loss Touché », Respect = « Pas vraiment ». Écarts de la série : **+19, -27, +32, +47, -31 pips** ; capital final exemple **1040**, rentabilité **4 %**.

### 6.2 Journal ACTIONS (v2 / v5 / Mental Gagnant / MPPEB) — P&L net de frais

**Colonnes exactes :**
```
[B n°][C Titre][D Date entrée][E Niveau entrée][F Nombre][G Montant=F×E]
 | [I Date sortie][J Niveau sortie][K Frais][L Gains/pertes][M Cumul]
 | [O Respect des règles ? Oui/Non][P Divers / stratégie]
En-tête : D4 = capital départ ; P4 = rentabilité mensuelle
```
**Formules :**
```
Montant investi     G8 = F8*E8
P&L NET de frais     L8 = (-E8*F8 + J8*F8) - K8      (frais TOUJOURS soustraits)
Équité cumulée       M9 = L9 + M8
Performance mensuelle L28 = SUM(L8:L27)
Rentabilité mensuelle P4 = L28/D4
```
**Chiffres (verbatim) :** capital départ **1000 €** ; **frais 2 €/trade** ; **20 lignes max**.
- **v5 / Mental Gagnant** : Ubisoft 20→21 (+18) ; puis 5,35→5,25 (-3,5) ; 1,1→1,2 (+8) ; 20→22 (+28) ; 5,35→5,3 (-2,75) ; 1,1→1,5 (+30) ; 32→35 (+43) ; 5,35→4,82 (-9,95) ; 1,1→1,57 (+23,85) ; 6,2→6,5 (+11,5). **Performance 146,15 € → rentabilité 14,615 %.** Trades perdants marqués « Non ».
- **MPPEB (delta)** : Ubisoft **sortie 21,5 → +28** ; cumul **181,65 € → rentabilité 18,17 %** (numéros d'exemple différents).
- **Mental Gagnant** précise les tailles : 5,35 **×15**, 1,1 **×100**, 20 **×15**, 1,1 **×80**, 32 **×15**, 5,35 **×15**, 1,1 **×55**, 6,2 **×45**.

### 6.3 Suivi mensuel en POINTS (PerfomanceMensuel v3 / CFD-FOREX JANVIER v2/v5/MG)

Grille de **20 trades/jour** (colonnes E→X, en points), 1 ligne = 1 jour, sur 31 jours.
**Colonnes & formules exactes :**
```
D  Journée tradée ?   = IF(E="",0,1)   (1 si ≥ 1 trade saisi)
Y  Nb perdants        = IF(D=0,"",IF(E="","",COUNTIF(E:X,"<0")))
Z  Nb gagnants        = COUNTIF(E:X,">=0")                (breakeven compté côté gain)
AA Total trades       = SUM(Y:Z)
AB Points perdus (gross loss) = SUMIF(E:X,"<0")
AC Points gagnés (gross win)  = SUMIF(E:X,">=0")
AD Net du jour        = SUM(AB:AC)
AE Cumul (equity pts) = AD + AE_précédent
AF Objectif           = 20  (fixe/jour)
AG Objectif cumulé    = AF + AG_précédent      (20, 40, 60, … 400)
```
**Légende / RÉPARTITION (histogramme de dispersion) :**
```
Petites pertes = COUNTIFS(E:X,">-15",E:X,"<0")
Breakeven      = COUNTIF(E:X,0)
Gains          = COUNTIFS(E:X,"<1000",E:X,">0")   (v2/v5 : borne "<15")
```
**JOURNÉES :**
```
Journées perdantes = COUNTIFS(AD:AD,"<0",D:D,"1")
Journées gagnantes = COUNTIFS(AD:AD,">0",D:D,"1")
Jours tradés       = COUNTIF(D:D,"1")
```
**Chiffres (verbatim) :**
- **DTP v3** : jour 03/01 → trades 15,-7,-5,-3,-8,21 → 4 perdants, 2 gagnants, AB = -23, AC = +36, **net +13** ; légende **11 petites pertes**, **1 breakeven**, **12 gains** ; **6 jours tradés → 5 positives, 1 négative** ; total mois **AD37 = +158, AB37 = -84, AC37 = +242**.
- **v2 / v5 / MG** : **19 jours tradés** en janvier ; objectif cumulé fin de mois **400 points** ; seuils buckets **±15**. **MG** exemple 04/01 : -2,-3,-4,42,0 → 3 pertes, 2 gains, AB -9, AC 42, **net 33** ; répartition 3 petites pertes / 1 breakeven / 1 gain.

**KPI dérivables (non affichés mais calculables) :** `Profit Factor = AC/|AB|` ; `Winrate trade = Z/(Y+Z)` ; `Winrate jour = journées gagnantes/(gagnantes+perdantes)` ; `R moyen = net/nb trades`.

### 6.4 Feuille AVANCÉ (Mental Gagnant) — agrégation hebdo + Profit Factor par ligne

Même moteur que 6.3, **enrichi** :
```
Étiquette semaine   colonne B : S18, S19, S20, S21
Profit factor/jour  AI = IFERROR(IF(E="","", AC/-AB), 2)     (défaut 2 si pas de perte)
Pts semaine         AJ = AD19+AD21+AD23+AD25+AD27            (nets journaliers de la semaine)
Double-ligne/jour   deux lignes de trades par date (ex. suivi de 2 variantes en parallèle)
```
**Ligne RÉSULTAT (49) — bilan mensuel :**
```
D49 = jours tradés (21) ; Y49 = nb pertes (70) ; Z49 = nb gains (114) ;
AA49 = total trades (184) ; AB49 = somme pertes (-336,9) ; AC49 = somme gains (1427,1) ;
AD49 = net (297,3)
→ PF global déduit = 1427,1/336,9 ≈ 4,24 ;  Winrate trade = 114/184 ≈ 62 %
```
**Chiffres (verbatim) :** Pts semaine 257,7 (S19) ; 33,8. Nets journaliers exemples : +5,8 ; -10,3 ; +31,7 ; +41,3 ; +112,4 ; +102,5 ; +175,9 ; -6,5 ; +55,6 ; +130,7 ; +236,2 ; -2,0 ; +33,5 ; -18,3 ; +10,0 ; +54,1 ; +101,2. Profit factors journaliers : 1,41 ; 7,39 ; 0,68 ; 2,44 ; 3,53 ; 10,53 ; 7,45 ; 16,30 ; 0,84 ; 2,76 ; 10,98 ; 19,03 ; 0,94 ; 2,41 ; 0 ; 1,72 ; 5,07 ; 11,33. (Dates modèle 2050-07.)

### 6.5 Journal #TRADERRENTABLE (DTP v3) — scoring winrate + ratio en niveaux 1-5

Journal **par séance** centré sur **deux KPI notés 1-5**.
**Colonnes exactes :**
```
[DATE séance][D Nb gagnants][E Nb perdants][F % gagnants][G Niveau winrate 1-5]
 | [H Gains cumulés jour][I Pertes cumulées jour][J Ratio P/P][K Niveau ratio 1-5]
 | [L P&L jour][M Capital après][N Rentabilité %][Niveau confiance][Points d'amélioration]
```
**Formules :**
```
% gagnants        F = IF(AND(D="",E=""),"", D/(D+E))
Niveau winrate    G = IF(F<50%,1, IF(AND(F>=50%,F<60%),2, IF(AND(F>=60%,F<70%),3,
                       IF(AND(F>=70%,F<80%),4, 5))))
Ratio profit/perte J = IF(I="","", IF(I=0,100, -(H/I)))        (H gains, I pertes<0 ; 100 si aucune perte)
Niveau ratio      K = IF(J<1.5,1, IF(AND(J>=1.5,J<2),2, IF(AND(J>=2,J<3),3,
                       IF(AND(J>=3,J<4),4, 5))))
P&L jour          L = H + I
Capital après     M = E3 + L  (1ʳᵉ ligne) puis L + M_précédent
Rentabilité       N = (M - $E$3)/$E$3
```
**Paliers de scoring (verbatim) :**
| Winrate | Niveau | | Ratio P/P | Niveau |
|--------:|:------:|-|----------:|:------:|
| < 50 % | 1 | | < 1,5 | 1 |
| 50-60 % | 2 | | 1,5-2 | 2 |
| 60-70 % | 3 | | 2-3 | 3 |
| 70-80 % | 4 | | 3-4 | 4 |
| ≥ 80 % | 5 | | ≥ 4 | 5 |

**Chiffres (verbatim) :** capital départ **2000 €**.
- Séance 1 : 4G/1P → **80 % (niv 5)** ; gains 145, pertes -75 → **ratio 1,93 (niv 2)** ; +70 → **2070 (+3,5 %)**, confiance **BON**, « Positionnement du SL ».
- Séance 2 : 5G/2P → 71,4 % (niv 4) ; ratio 10 (niv 5) ; +225 → 2295 (+14,75 %).
- Séance 3 : 2G/4P → 33,3 % (niv 1) ; +25 → 2320 (+16 %), confiance **FAIBLE**, « Mauvaise tendance ».
- Séance 4 : 6G/1P → 85,7 % (niv 5) ; +266 → 2586 (+29,3 %).
- **TOTAL : 17G/8P = 68 % (niv 3) ; gains 775 / pertes -189 → ratio 4,10 (niv 5) ; capital 2586, +29,3 %.**
- Niveau de confiance qualitatif : **BON / MOYEN / FAIBLE** ; points d'amélioration nommés (ex. « Positionnement du SL », « Erreurs signal d'ouverture », « Mauvaise tendance »).
La **double notation** force à regarder **winrate ET RR ensemble**, jamais l'un sans l'autre.

---

## 7. Le modèle de BACKTEST (BackTest Mental Gagnant) — structure exacte

Fichier mono-feuille « Modèle BackTest ». **Philosophie :** rejouer une stratégie trade par trade, consigner chaque résultat, laisser le tableur cumuler et calculer les KPI, **valider/rejeter avant tout réel**.

### 7.1 Cartouche paramètres (B2→J7, verbatim)
```
B2  Backtest Scalping Ichimoku : EUR/USD
C4  Ouverture : Croisement Prix et Tenkan à la clôture (sens tendance)
H4  Période : semaine du X au X (horaires?)        (placeholder)
C5  Risque : Premier montant au dessus de 20€
H5  UT : m1
C6  Clôture : Croisement Prix et Kijun à la clôture
H6  Symbole : EUR/USD
C7  Stop : 12 pips
H7  € le pip : 2   /   soit 1000€ de capital
```

### 7.2 Colonnes du journal de backtest (lignes 9-102 ; 92 lignes gabarit, 23 remplies)
```
[B Journées][C Trades (n° 1..92)][D Date] | (groupe "PIPS") [E En pips][F Cumulé pips]
                                          | (groupe "CA")   [G En €][H Cumulé €]
```

### 7.3 Formules — double equity curve pips / €
```
Cumul pips   F11 = E11        ;   Fn = En + F(n-1)
Conversion € Gn  = En * $I$7   ($I$7 = 2 €/pip, référence absolue)
Cumul €      H11 = G11        ;   Hn = Gn + H(n-1)
```
Séparer les deux courbes : **pips = qualité pure de l'edge** (indépendante du sizing) ; **€ = impact compte**. Même profil, échelle ×2.

### 7.4 KPI de synthèse (verbatim + dérivés)
```
Gains        Y58 = SUMIF(G11:G102,">0")  => 226,4 €
Pertes       Y59 = SUMIF(G11:G102,"<0")  => -65,4 €
Somme (compteur) Y57 = 1
Pips moyens/trade E103 = AVERAGE(E11:E102) => 3,5
Résultat net €    G103 = SUM(G11:G102)    => 161 € (160,99999…)   → +16,1 % sur 1000 €

DÉRIVÉS (non écrits, directement calculables) :
Profit Factor = 226,4 / 65,4 = 3,46
Winrate       = 14 / 23 = 60,9 %
Espérance     = 161 / 23 ≈ 7 €/trade  (= 3,5 pips × 2 €/pip)
Risque/trade  = 12 pips × 2 € = 24 € = 2,4 % de 1000 €
```
**Les 23 trades (pips) :** 3 ; -3 ; 5,4 ; 21 ; -6 ; 9 ; -4,7 ; -2,4 ; 5,6 ; 1 ; -1,6 ; -2 ; 5,4 ; 31,5 ; 1 ; 13 ; -1 ; 1 ; 3 ; 11 ; -6 ; -6 ; 2,3. Meilleur **+31,5 pips (+63 €)** ; pire **-6 pips (-12 €)** ; cumul pips fin **F33 = 80,5** ; cumul € fin **H33 = 160,99 €**.

> **KPI absents du modèle mais que la structure appelle** (à ajouter côté OMNI) : max drawdown de l'equity €, plus longue série perdante, ratio meilleur/pire trade, écart-type des résultats.

---

## 8. Le Journal Émotionnel (Mental Gagnant / kit MPPEB) — auto-évaluation post-session

Outil **distinct** du journal P&L, centré sur l'état mental et la discipline, à remplir **après chaque session**.

**Deux notations quantitatives (échelle 1→10) :**
1. *« Comment s'est passé mon trading au niveau émotionnel ? (note de 1 à 10) »*
2. *« Étais-je dans de bonnes conditions pour trader ? (note de 1 à 10) »*

**Questions ouvertes de débriefing (verbatim) :**
- *« Ai-je agi conformément à mes règles, ou non ? OUI / NON »* → *« Si non, qu'ai-je fait ? / Dans quel but ? »*
- Résultats de chaque trade et **ressenti après le 1ᵉʳ / 2ᵉ…**
- À quel niveau ai-je été **bon** ? À quel niveau **mauvais** ?
- *« Cette session m'a-t-elle appris quelque chose, sur les marchés, sur mon système, sur moi-même ? »*
- Aurais-je pu/dû agir différemment ? Commentaires.

**Logique :** séparer l'évaluation du **process** et de l'**état mental** de l'évaluation du **résultat**.

---

## 9. Fixation d'objectifs de vie (Objectifs — Mental Gagnant)

Feuille de vision hors trading strict, **3 catégories** (FINANCE / LOISIRS / DIVERS), **4 colonnes** : *Désignation / Sous quel délai ? / Comment ? Étapes ? / Réalisé ?* (liste déroulante **Oui / Non / En cours**, définie dans la feuille « Options »).

**Objectifs chiffrés (verbatim) :** *« Être rentier (une rentrée de 2K€/mois qui tourne tout seul) »* ; *« Gagner au moins 10000€ net/mois en FULL passif »* ; *« Être indépendant financièrement dans deux ans »* ; *« Acheter un bien par an »* ; *« Investir dans l'immobilier en location »*.
**Maximes de posture :** *« Accepter la critique pour avancer »* ; *« Sortir de sa zone de confort ! »*.

---

## 10. La macro VBA (Calculatrice_BMP_VBA) — synchronisation de profil FXCM

Automatisation **sans lien avec le sizing**, mais illustrant *« versionner/synchroniser sa config de trading »*.

- **UserForm « FXCM »**, 2 boutons :
  - **Bouton 1 (restaurer)** : copie `C:\Users\admin\Dropbox\Divers\ALTI\FXCM\ALTI.fxp` → `C:\Program Files (x86)\Candleworks\FXTS2\Profiles\` (écrasement autorisé).
  - **Bouton 2 (sauvegarder)** : copie inverse (Profiles → Dropbox).
- Mécanisme : `Scripting.FileSystemObject.CopyFile(..., OverwriteExisting:=True)`.
- Module **`FXCMmodule`** expose `FXCMMacro()` qui fait `FXCM.Show`.

**Principe transposable à OMNI :** sauvegarde/restauration en 1 clic d'une config → **versionnage des `.set` EA** (snapshot daté + hash à chaque changement).

---

## 11. Récapitulatif — TOUTES les règles opérationnelles (consolidées, dédupliquées)

**Préparation**
1. Dérouler la checklist pré-session : **5 points** (v3 : spécialité → tendance → S/R → news → go/no-go) ou **3 points** (tendance → S/R → news).
2. Ne trader que les **actifs de spécialité** (périmètre restreint).
3. **Toujours dans le sens de la tendance de fond** — jamais contre-tendance.
4. Figer les paramètres **avant** : indicateur(s), marché(s), horaires, UT.
5. UT de travail **M15** (DTP) ; séance **3 h, 9h-12h**.

**Ouverture / fermeture**
6. Entrée **ACHAT** si un des 4 signaux Ichimoku haussiers ; **VENTE** si un des 4 miroirs.
7. **Prudence après 3 cassures** successives de la Tenkan (signal épuisé).
8. Sortie gagnante = **RR fixe** / **niveau technique** / **signal inverse** (au choix).
9. Sortie perdante **uniquement** quand le prix touche le **Stop Loss**.
10. Ne valider un trade que si le **RR projeté** est satisfaisant (exemple type 3:1).

**Risque / sizing**
11. **Stop Loss obligatoire à chaque position**, sans exception.
12. **Taille toujours calculée**, jamais au feeling : `ROUNDDOWN((Capital×Risque%)/(Valeur_point×Stop_points),0)`.
13. **Arrondir vers le bas** (ROUNDDOWN) → ne jamais dépasser le risque cible.
14. Risque/trade **0,5-2 %** (défaut **1 %**).
15. Actions : **plafonner** à `Capital/Entrée` (≤ 100 % investi, **pas de levier**).

**Coupe-circuits**
16. Arrêter la séance après **3 pertes consécutives** (paramétrable 3-10).
17. Arrêter la séance si la **perte du jour > 2 %** (ou X %) du capital.
18. Objectif journalier **1 % / ~20 points** — arrêter une fois atteint.

**Journalisation**
19. Journaliser chaque trade : actif, sens, dates, niveaux, lots, valeur point, écart pips, P&L, capital, stratégie, **type de clôture**, UT, **RESPECT DES RÈGLES (OUI / Pas vraiment / Non)**.
20. **P&L toujours NET de frais** (frais soustraits systématiquement).
21. Distinguer **jours tradés (D=1)** des jours flat (D=0) ; ne mesurer que les jours actifs.
22. Séparer **gross win / gross loss** (SUMIF), suivre **winrate**, **profit factor**, **ratio P/P**.
23. Objectif de **20 points/jour** + suivi **cumulé vs réalisé**.
24. Après séance : **Journal Émotionnel** (2 notes 1-10 + « Ai-je agi conformément à mes règles ? »).
25. Auto-évaluer : **niveau de confiance (BON/MOYEN/FAIBLE)** + **points d'amélioration** nommés ; **niveaux 1-5** pour winrate ET ratio.
26. Modéliser la croissance par **compounding** — mais avec un **taux réaliste**, pas 1 %/jour.
27. **Ne modifier que les cases d'entrée** (violet / jaune) — protéger les formules.

---

## 12. Récapitulatif — TOUS les chiffres verbatim (par fichier)

**DTP v3 :** objectif 1 % (E12=0.01) ≈ 20 pips ; risque 0,5-2 % (défaut 1 %) ; pertes consécutives 3 (3-10) ; stop journalier 2 % (E15=0.02) ; UT M15, trades loggés M1 ; pip 0,5 € ou 1 € ; séance 3 h 9h-12h ; calculatrice 10000 / stop 10 / risque 1 % / valeur 0,1 / objectif 30 → **100 lots** (PRT **10**) ; valeur point 10 € ; gain 300 € ; perte -100 € ; RR 3 ; % évol 3 % ; abaque 0,1 €/pt {15→66…1→1000}, PRT {15→6…1→100} ; journal départ 1000, EUR/USD 200 lots entrée 1.3294, écarts +19/-27/+32/+47/-31, final 1040 (4 %) ; PerfMensuel objectif 20/jour, 03/01 net +13, légende 11/1/12, 6 jours→5+/1-, mois +158 (-84/+242) ; TraderRentable départ 2000, TOTAL 17G/8P 68 % niv3, ratio 4,10 niv5, 2586 +29,3 % ; compounding 544 lignes/12 mois #REF!.

**v5 :** CFD 5000 / stop 10 / 0,1 → **50 lots** ; objectif 26,5 ; €/point 5 ; gain 132,5 ; Actions 930 / 15,96 / 14,62 → **6,94** ; objectif 20 ; % évol 3,01 % ; perte 9,3 ; gain 28,04 ; projection jour 1 %/j, 500, 250 j, 21 j = 616,196, final 6016,078, mensuelle 23,24 %, ×12,03 ; projection mensuelle 1 %/m, 1000, déc 1126,825, 12,68 % ; compounding daily J544=112149,50, J250=6016,08 ; monthly 1010→1126,83 ; journal CFD 20 slots, objectif 20/jour cumul 20→400, 19 jours janv, buckets ±15 ; journal ACTIONS 1000, 14,615 %, frais 2, cumul 146,15.

**v2 (deltas vs v5) :** CFD **1000** / stop **3,2** / 0,1 → **31 lots** ; objectif 26,5 ; €/point **3,1** ; gain **82,15** ; Actions **1000 / 13,55 / 12,85 → 19,357** (variante **/10**) ; objectif **16,26** ; % évol 5,25 % ; perte 10 ; gain 52,458 ; projections identiques (500, 250 j, 6016,08 ; 1000, 1126,825) ; compounding B1=505, B250=6016,08, B544=112149,50 ; journal ACTIONS Ubisoft +18, perf 146,15, rentab 14,615 %, 10 trades -9,95 à +43.

**Mental Gagnant (Journal) :** rentabilite 544/12 #REF! ; CFD objectif 20/jour, 19 jours, 04/01 net 33 (-9/+42), répartition 3/1/1 ; **AVANCÉ** S18-S21, PF défaut 2, RÉSULTAT 21 jours/184 trades/114G/70P, gains 1427,1/pertes -336,9/net 297,3, PF≈4,24, winrate≈62 %, Pts semaine 257,7 & 33,8 ; ACTIONS 1000, frais 2, 146,15, 14,615 %.

**BackTest Mental Gagnant :** stop 12 pips ; 2 €/pip ; 1000 € ; UT m1 ; EUR/USD ; risque 24 € = 2,4 % ; 23 trades (voir §7.4) ; Gains 226,4 ; Pertes -65,4 ; net 161 (+16,1 %) ; moyenne 3,5 pips ; PF 3,46 ; winrate 60,9 % ; espérance 7 €/trade ; meilleur +31,5 (+63 €) ; pire -6 (-12 €) ; F33=80,5 ; H33=160,99.

**Petits outils (MPPEB/BMP) :** risque 1 % ; Actions 850 / 7,53 / 7,10 (0,43 ≈ 5,71 %) → **19,767** ; objectif 10 ; % évol 5,74 % ; perte 8,50 ; gain 48,83 ; RR ≈ 5,7 ; Forex 1000 / stop 70 / 0,10 → **1 lot** (1,43 arrondi) ; €/point 0,10 ; journal 1000, frais 2, perf **181,65**, rentab **18,17 %** ; Journal Émotionnel 2 échelles 1-10 ; Objectifs 2K€/mois, 10000 €/mois passif, indépendance 2 ans, un bien/an.

---

## 13. Récapitulatif — TOUTES les formules & KPI (bloc prêt à câbler)

```text
# ---------- SIZING ----------
CFD/Forex (micro-lots) :
  Nb_lots = ROUNDDOWN( (Capital × Risque%) / (Valeur_point_par_lot × Stop_en_points) , 0 )
Actions (variante correcte + cap anti-levier) :
  Nb_actions = (Risque% × Capital) / (Entrée − Stop)
  SI  (Nb_actions × Entrée) > Capital  ALORS  Nb_actions = Capital / Entrée   (100% max, pas de levier)
  [variante v2 "/10" = (Risque%/((Entrée−Stop)/Entrée)×Capital)/10 → NE PAS répliquer]
Sizing €/pip (backtest) :  Résultat_€ = Pips × Valeur_du_pip   (ex. Pips × 2)

# ---------- GRANDEURS PRÉ-TRADE ----------
Valeur_du_point_position = Valeur_point_par_lot × Nb_lots
Gain_prévisionnel        = Objectif_points × Valeur_du_point_position
Perte_prévisionnelle     = -(Valeur_du_point_position × Stop_points)     [CFD]
                         =  (Entrée − Stop) × Nb_actions                 [Actions]
Risk_Rendement (RR)      = -(Gain_prév / Perte_prév)
Pct_évolution_capital    = Gain_prév / Capital
Risque_€_au_stop         = Stop_points × Valeur_du_point_position  (doit ≈ Risque% × Capital)

# ---------- JOURNAL (trade) ----------
Gain_trade_CFD   = Valeur_du_point × Écart_pips
Gain_trade_Act   = (-Entrée×Nb + Sortie×Nb) − Frais            # NET de frais
Capital_courant  = Capital_précédent + Résultat_trade
PnL_cumulé       = PnL_précédent + Résultat_trade
Rentabilité_%    = (Capital_courant − Capital_départ) / Capital_départ

# ---------- SUIVI MENSUEL (points) ----------
Journée_tradée   = IF(slot_vide, 0, 1)
Nb_perdants      = COUNTIF(trades, "<0")     Nb_gagnants = COUNTIF(trades, ">=0")
Gross_loss       = SUMIF(trades, "<0")       Gross_win   = SUMIF(trades, ">=0")
Net_jour         = Gross_loss + Gross_win    Cumul = Net_jour + Cumul_prev
Objectif_cumulé  = 20 + Objectif_cumulé_prev
Buckets          = COUNTIFS(">-15","<0") | COUNTIF(=0) | COUNTIFS("<1000"/"<15",">0")
Journées_+ / −   = COUNTIFS(Net,">0"/"<0", Journée,"1")   Jours_tradés = COUNTIF(Journée,"1")
Profit_factor_j  = IFERROR(Gross_win / -Gross_loss, 2)

# ---------- SCORING #TRADERRENTABLE ----------
Pct_gagnants = D/(D+E)
Niveau_WR    = <50→1, 50-60→2, 60-70→3, 70-80→4, ≥80→5
Ratio_PP     = IF(pertes=0, 100, -(gains/pertes))
Niveau_ratio = <1.5→1, 1.5-2→2, 2-3→3, 3-4→4, ≥4→5
PnL_jour = gains + pertes ;  Capital_après = PnL_jour + Capital_prev

# ---------- BACKTEST (double equity) ----------
Cumul_pips = pips + cumul_pips_prev
En_€       = pips × Valeur_du_pip
Cumul_€    = En_€ + cumul_€_prev
Gains      = SUMIF(€,">0")   Pertes = SUMIF(€,"<0")
Profit_Factor = Gains / |Pertes|   Net = SUM(€)   Pips_moyens = AVERAGE(pips)
Winrate = nb_gagnants / nb_total   Espérance = Net / nb_trades

# ---------- COMPOUNDING ----------
Solde(n) = Solde(n-1) × (1 + taux)     # brancher un taux RÉEL, pas 1%/jour
```

**KPI que la structure appelle mais qui manquent partout (à ajouter côté OMNI) :** max drawdown, plus longue série perdante (trades et jours), écart-type des résultats, ratio meilleur/pire trade, PF/winrate/R **glissants**.

---

## 14. Ce que cette formation apporte à OMNI (à tester en Zone 1)

> **Ancrage honnête (rappel mesuré du projet, à dire avant toute action) :** le PF plafonne à **~1,16** (Portefeuille B : EURUSD-OB + USDJPY + XAU, DD 18,3 %, +39,9 %/5 ans) ; **FIX 1R domine** (pas de runner) ; **le filtrage IA/ML/news ne marche pas** (AUC ≈ 0,50) ; **le grid ruine** ; le seul rôle IA défendable = **risque/sizing 1×/jour**. La charte autorise à **re-tester** ces éléments en **Zone 1** (démo/backtest = liberté totale) — *mesurer, sans présumer*. Le réel reste **sous décision explicite de l'utilisateur**.

Cette formation est **la plus opérationnelle** : elle fournit des **garde-fous de compte**, un **module sizing** et un **schéma de logger** directement câblables. Consolidation par sous-système d'OMNI (upgrades des 6 sources, dédupliqués).

### 14.1 Garde-fous de compte — **Phase 0 (NOW)**
| Upgrade | Où | Comment tester (Zone 1) |
|---------|----|--------------------------|
| **Daily loss limit -2 %** (règle E15) : bloquer toute nouvelle entrée dès que la perte cumulée du jour dépasse un seuil (GV `daily_loss_pct`, reset minuit broker). | garde-fou de compte + gate d'entrée | Shadow : logger `daily_loss_pct` et `would_block` ; rejouer l'historique costé avec seuils **2 %/3 %/5 %/10 %** ; mesurer Δ DD/PF et journées coupées vs gains amputés. |
| **Coupe-circuit N pertes consécutives = 3** (paramétrable 3-10) : suspendre les entrées après 3 SL d'affilée (compteur `losing_streak`). | gate d'entrée | Shadow : marquer les trades post-streak `skipped_by_streak` ; mesurer Δ PnL/DD s'ils étaient réellement coupés. |
| **Target gate +1 %/jour** : arrêter d'ouvrir une fois l'objectif journalier atteint (lisser la variance). | gate d'entrée | Backtest : simuler l'arrêt après +1 % intraday ; mesurer rendement/DD/écart-type des journées (arbitrage gains coupés vs variance). |
| **Cap notionnel / anti-levier** (IF de la calculatrice Actions) : plafonner l'exposition d'une position et **l'exposition agrégée EUR** (100 %/200 %/500 %). | garde-fou de compte | Demo : logger `notional/equity` par position et agrégé ; tester plusieurs plafonds ; mesurer l'effet sur DD (concentration EUR = risque identifié). |

### 14.2 Module sizing — **Phase 0 / seul rôle IA défendable**
| Upgrade | Comment tester |
|---------|----------------|
| **Sizing canonique** `lots = ROUNDDOWN((equity×risk%)/(valeur_point×stop_points),0)` comme fonction de référence, sur **equity live** (fixed-fractional), risque **dérivé** de la distance de stop réelle. | Shadow : logger `lot_cible` vs `lot_envoyé` + `risque_€_réalisé` ; vérifier que le risque au SL colle au `risk%` (écart d'arrondi seulement) ; passer en refus si écarts fréquents. |
| **ROUNDDOWN strict** (jamais round-half-up) : auditer la normalisation de volume. | Backtest : injecter des stops variés ; vérifier `risque_réalisé ≤ risque_cible` sur **100 %** des trades ; flag toute violation. |
| **Valeur du point DYNAMIQUE par symbole** (TICK_VALUE/TICK_SIZE) — ALTI la code en dur (0,10 €). Risque réel de dérive sur **USDJPY / XAU**. | Backtest par symbole : logger `risque_€_réalisé/equity` pour EURUSD, USDJPY, XAU ; vérifier = `risk%` (détecte erreurs de conversion JPY/or). |
| **Balayage risque% 0,5 → 10 %+** et **fixed-fractional Monte-Carlo** sur les R OOS. | Zone 1 : 1000 chemins de réinvestissement ; tracer **courbe de ruine** et **DD** à 1 %/2 %/5 %/10 % — *apprendre où ça casse*. |

### 14.3 Logger intra-trade — **plus haute valeur non-TC identifiée**
| Champ à ajouter (source ALTI) | Test |
|-------------------------------|------|
| **`rule_compliant` (OUI / Pas vraiment / Non)** : toutes les gates vraies à l'entrée ? + code de déviation. | Shadow : comparer PF/espérance des trades conformes vs non-conformes ; si écart net → gate dur (OMNI mécanique → tout Non = bug/hors-spec). |
| **Double equity : cumul en R/pips ET en devise** (colonnes F/H du backtest). | Rejouer Portefeuille B ; vérifier que la baisse pointe la bonne cause (edge vs sizing). |
| **`gross_win` / `gross_loss` séparés** (SUMIF) → **PF, R moyen, winrate** natifs, pas seulement le net. | Recalculer PF glissant ; alerter si divergence vs PF verrouillé ~1,16 (détection de dérive). |
| **Coûts explicites** `gross_pnl, spread, commission, swap, net_pnl` (frais toujours soustraits, comme colonne K). | Comparer coût réel/trade vs coût backtest ; si réel > modèle → réajuster les hypothèses (le coût « décide »). |
| **`rr_theorique` à l'entrée + `r_realise` + `tp_hit`** (objectif chiffré ex-ante). | Distribution RR théorique vs réalisé ; confirme/infirme FIX 1R. |
| **Histogramme de dispersion des R** (buckets ±15 → `<-1R, -1..-0.5, ~0, 0..0.5, 0.5..1, >1R`) ; flag **`loss_beyond_cap`** (perte > 1,2R = stop sauté/slippage). | Comparer l'histo R live à l'histo backtest ; queue gauche épaisse = coûts réels sous-estimés. |
| **`traded_today` (0/1) + `raison_no_trade`** (hors horaires / pas de setup / maintenance Exness). | Croiser jours flat avec fenêtres de maintenance/déconnexion (monitor VPS). |
| **Score de qualité d'exécution** (slippage pts, délai ms, fill vs requested) — équivalent « machine » du Journal Émotionnel. | Corréler score bas ↔ sous-performance ; alerter sous seuil. |

### 14.4 KPI & digest quotidien/hebdo — **Phase 0 observabilité**
- **Scoring niveaux 1-5** (winrate <50/50-60/60-70/70-80/≥80 ; ratio <1,5/1,5-2/2-3/3-4/≥4) branché sur les stats OMNI dans le digest.
- **Winrate au niveau JOUR** + **% de journées vertes** + **plus longue série de jours perdants** (proxy DD temporel).
- **PF & espérance brute glissants** (par jour/semaine/flux) + **agrégation hebdo** (échelon de revue entre trade et mois).
- **Objectif cumulé vs réalisé** (droite AG vs AE) comme **signal d'alerte précoce** (écart persistant ↔ DD à venir).
- **Alerte de dérive** si le PF glissant s'écarte du PF verrouillé ~1,16 au-delà d'un seuil (mesurer le taux de fausses alertes).

### 14.5 Gates d'entrée — **Phases 1 & 3**
- **Checklist pré-session en flags booléens** (tendance de fond H4, S/R, **news HIGH via ecocal déjà dispo**, go/no-go) loggés **avant d'armer OMNI** ; mesurer les trades « no-go » évités. *Rôle « LLM = contexte 1×/jour (sizing) ».*
- **Filtre `sens tendance`** (flag `trend_dir` à coût nul, déjà dans le pipeline) : comparer pro-tendance vs contre-tendance.
- **Filtre horaire de session** (fenêtre type 9h-12h) : espérance par tranche horaire (surtout XAU/EURUSD).
- **RR plancher à l'entrée** (0,8 / 1,0 / 1,2) contre FIX 1R.
- **Filtre « prudence après 3 cassures de la Tenkan »** : couper les entrées sur-étendues améliore-t-il l'espérance ?
- **Re-test filtre news HIGH** malgré le verdict « inutile » (charte permissive) : logger `flag_news`, mesurer le lift, ne brancher que si OOS positif.

### 14.6 Flux candidats — **Phase 2 (décorréler = LE levier)**
| Flux ALTI | Test |
|-----------|------|
| **Détecteur Ichimoku DTP (8 setups M15)** | Coder les 8 setups, backtest costé + OOS sur le panier ; mesurer PF/DD **et surtout la corrélation** avec CHoCH/AlphaGo/XAU (ne garder que si **décorrélé ET costé positif**). |
| **Scalping Ichimoku Tenkan/Kijun M1** | Rejouer tel quel sur EURUSD costé : survit-il au **spread réel du M1** (piège coût scalping) ? + tester la **sortie sur moyenne lente / structurelle** (Kijun) vs FIX 1R (asymétrie +31,5/+21). |
| **MM50/MM200 (suivi de tendance)** | Cartographier sa (non-)rentabilité costée — sans le retenir a priori. |

### 14.7 Reporting & projection
- **Compounding réaliste** `capital_n = capital_{n-1}×(1+r)` alimenté par le **rendement mensuel net réel** du Portefeuille B (remplacer 1 %/jour fantasmé) ; comparer à l'equity curve démo pour **calibrer les attentes sans surajuster**.
- **Monte-Carlo bootstrap des R OOS** (1000 chemins) → DD p95, prob. de ruine, à opposer à la projection naïve.

### 14.8 Config hygiene — **Phase 1 (démo = verrou)**
- **Versionnage des `.set`** (transposition de la macro VBA « sauvegarde/restauration de profil ») : snapshot daté + hash de l'EA à chaque déploiement → reconstituer la config exacte d'un trade passé par horodatage.
- **Séparation stricte inputs / calculés** (« cases en violet ») : liste blanche d'inputs modifiables + hash de `PORTFOLIO_B_LOCKED` ; logger/refuser tout `param_override_attempt` hors liste (anti-sur-ajustement).

### 14.9 Tableau consolidé « à tester en Zone 1 » (priorisé)
1. **Sizing canonique ROUNDDOWN** branché sur OMNI, comparé au sizing actuel ; balayage risque 0,5-10 %+.
2. **Daily loss limit** {2 %/3 %/5 %/10 %} : Δ DD/PF/journées coupées.
3. **Coupe-circuit 3 pertes consécutives** (+ variantes 4-10).
4. **Target gate +1 %/jour** : variance vs gains coupés.
5. **TP fixe** 1R (dominant) vs 2R vs **3R (ALTI)** sur CHoCH/AlphaGo/XAU ; + sortie structurelle Kijun (runner).
6. **Cap notionnel agrégé EUR** {100/200/500 %} : effet DD.
7. **Filtre horaire** (9h-12h et autres) : espérance par tranche.
8. **Détecteur Ichimoku DTP M15** + **Scalping Ichimoku M1** : PF/DD OOS **+ corrélation** aux flux existants.
9. **Filtre 3 cassures Tenkan** ; **filtre sens tendance** ; **RR plancher**.
10. **`rule_compliant`** : PF conformes vs non-conformes.
11. **Histogramme R + `loss_beyond_cap`** : détecter queue gauche / stops slippés.
12. **Winrate jour, journées vertes, PF glissant** : signaux d'alerte de régime.
13. **Checklist pré-session en flags** (news/tendance/S-R) : trades « no-go » évités.
14. **Monte-Carlo compounding** sur R OOS : courbe de ruine, DD p95.
15. **Scoring niveaux 1-5** dans le digest quotidien.

### 14.10 Verdict de synthèse
Cette formation n'apporte **aucun edge de marché nouveau validé** (les setups Ichimoku/MM restent à mesurer, sans a priori positif). Sa valeur pour OMNI est **structurelle et immédiate** : elle fournit **la formule de sizing de référence** (avec ROUNDDOWN conservateur et cap anti-levier), **les trois coupe-circuits** (daily loss -2 %, 3 pertes consécutives, target journalier), **le schéma exact du logger** (respect des règles, gross/net, coûts, double equity, buckets R, PF glissant, winrate jour) et **les KPI de dashboard** (niveaux 1-5, journées vertes, objectif cumulé vs réalisé). C'est précisément la matière des **Phase 0 (cap risque + observabilité NOW)** et **Phase 1 (démo = verrou)** de la roadmap — à câbler d'abord, mesurer en shadow/démo ensuite, et **ne rien basculer en réel sans décision explicite de l'utilisateur**.