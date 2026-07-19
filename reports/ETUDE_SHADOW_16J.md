# ÉTUDE COMPLÈTE — 16 jours de shadow OMNI (2026.06.28 → 2026.07.14)

> Demande utilisateur : « je veux une vraie étude de ces 16 jours de test » / « Shadow doit me faire
> passer à un autre level » — avec SMC/FVG/imbalance, Fibonacci/nombre d'or (OTE), et tout le reste.
>
> **Méthode** : 789 signaux (749 résolus) exportés de `shadow_outcomes` (scratchpad `etude16j.csv`,
> 69 colonnes). 10 analystes indépendants (une dimension chacun) + 1 vérificateur adverse par dimension
> (recalcul intégral, mission : réfuter) + synthèse. 23 agents, ~1.29 M tokens. Chaque affirmation porte
> un statut : **CONFIRMÉ** (recalculé identique), **AJUSTÉ** (vrai mais corrigé), **RÉFUTÉ** (tombé).
> Tout est en R (1R = distance SL = 2×ATR ; TP = 1.5R). Cadre : 16 jours, un seul régime, aucun OOS —
> **c'est une photographie, pas une preuve.**

---

## 0. Le résumé en 6 lignes

1. **Le flux brut est perdant, sans ambiguïté** : −76.97R/749, PF 0.825 brut, **0.746 net de spread**. Trader tout = ruine probable (82 % de proba d'équité négative à 100 trades).
2. **Le meilleur actif mesuré est un VETO, pas un boost** : TC CONTRA (PF 0.417, t=−3.66) et surtout le double-contra TC+H4 (PF 0.210, t=−4.59) perdent partout, tout le temps.
3. **La porte v2.13 (ce qu'on exécute en démo) trie bien** : +0.200R/trade, PF 1.448 sur 79 passes — mais l'IC95 contient zéro. Positif **plausible**, pas prouvé.
4. **Le vrai risque est en rafales** : les signaux de la même heure gagnent/perdent ensemble (63.7 % vs 52.7 % attendu), jusqu'à 4 exécutables simultanés → le drawdown réel sera pire que le bootstrap.
5. **La meilleure trouvaille SMC** : FVG proche + peu mitigée (near=Y & mit≤1) = +0.411R/trade, PF 2.04, stable sur les 2 sous-périodes (n=54, à confirmer). **Le golden pocket (ote=Y) seul : zéro valeur** (t=0.03).
6. **Le 09/07 est LE confondeur** : ce seul jour fabrique le faux « fix SCALP », la fausse guérison du contre-biais H4 et l'essentiel du signal ote_dir. Toute lecture non testée hors de ce jour est suspecte.

---

## 1. Hiérarchie des faits (du plus solide au plus fragile)

### F1 — Le flux brut OMNI est mesuré perdant, et pire net de coûts [CONFIRMÉ, confiance forte]
−76.97R sur 749 résolus (avg −0.103R, PF 0.825, win 38.3 %). Le spread n'est **pas** dans les R : le
retrancher coûte ~0.056R/trade → PF net **0.746**. Bootstrap 100 trades : P(équité négative) = **82 %**.

### F2 — La jambe structurelle du signal TC est le VETO CONTRA [CONFIRMÉ, forte]
- CONTRA n=75 : −31.02R, PF 0.417, win 22.7 %, t=−3.66 ; négatif 7/9 jours, aucune paire ne porte
  l'effet (leave-one-symbol-out PF≤0.531), toxique dans les 5 familles sans exception.
- CONTRA **frais <2h** = pire segment mesuré : n=36, PF 0.204, win 11 %, t=−4.90.
- **Double contra** (TC ET H4 opposés au trade) = poison maximal : n=33, avg −0.630R, PF 0.210,
  t=−4.59, stable sur les deux sous-périodes. EURUSD 0/6, USDCHF 0/3, NZD 0/2 gagnants.

### F3 — La jambe ALIGNED existe mais elle est fragile et concentrée [confiance forte sur l'existence, moyenne sur l'amplitude]
- ALIGNED n=115 : +24.83R, PF 1.491, t=1.99 — seul segment dont l'IC95 de l'avg exclut zéro
  ([+0.004 ; +0.428]).
- MAIS : t clusterisé par jour = 1.30–2.00 selon la méthode ; le **09/07 porte 59 % du gain** (un
  unique pari macro anti-USD, 16/19 gagnants) ; sans ce jour PF 1.212, t=0.87 ; 87 % de la somme
  vient de 3 paires (**AUD/CHF/JPY**, n=32).
- Le cœur qui résiste le mieux : **GOOD+ALIGNED** (n=90, PF 1.917, t jour 2.27 ; sans 09/07 PF 1.653)
  et **GOOD+ALIGNED+frais<2h** (n=43, PF 2.705 ; sans 09/07 PF 2.413) — segments choisis a
  posteriori, sans correction de multiplicité.

### F4 — La porte v2.13 rejouée trie exactement — espérance non prouvée [confiance moyenne]
79/749 passent (10.5 %) : **+15.80R, avg +0.200R, PF 1.448, win 51.9 %** (rejetés : −0.139R/670).
Tient sur les deux sous-périodes ; net de coûts ALIGNED garde PF 1.316. MAIS IC95 de l'avg
[−0.06 ; +0.45] contient zéro (P(avg≤0)≈6 %) ; dédupliqué par timestamp il ne reste que n=50,
avg +0.093, PF 1.20. **« Positif plausible », pas une espérance établie.**

### F5 — Le risque réel est par CLUSTER, pas par trade [CONFIRMÉ, forte]
63.7 % des paires de signaux intra-heure ont le même signe (vs 52.7 % attendu, 1371 paires), y
compris entre symboles différents. Jusqu'à 15 signaux/heure, 4 exécutables simultanés ; 79 passes
= 50 timestamps. Le bootstrap iid (DD médian 7.3R, p95 13.9R/100 trades à 1 %) est une **borne
basse** du vrai DD.

### F6 — La confiance TC maximale est un drapeau de PRUDENCE [CONFIRMÉ, moyenne]
STRONG (conf 80-100) : n=47, −19.61R, PF 0.435, t=−2.78 ; même aligné, négatif (n=25<30, PF 0.651).
ALIGNED conf 70-79 : PF 2.01 vs conf 80-100 : PF 0.65. Aucun boost de risque sur conf élevée n'est
défendable.

### F7 — Trois kill-switches quasi gratuits sont mesurés [moyenne à forte]
1. **Pipeline dégradé** : MACRO_STALE = 0 gagnant/16, −15.15R (100 % week-end : BTC 11-12/07 + rollover dimanche).
2. **Spread anormal** (cost_r>0.10, soit spread >10 % de 2×ATR) : n=67, avg −0.370R brut, t=−2.86
   (NZD/CHF/CAD, dimanche→mardi) — ce cap remonte le PF net de 0.746 à 0.799.
3. **Sydney 21-22h** : n=45, PF 0.389, toxique aussi hors dimanche (−11.10R/31). Le dimanche entier
   est perdant sur les 3 dimanches observés (−18.45R/35).

### F8 — Le 09/07 est LE confondeur de l'étude [CONFIRMÉ, forte]
Ce seul jour fabrique : le faux « fix SCALP » (hors 09/07, SCALP = −31.29R/153, PF 0.682), la fausse
« guérison » du contre-biais H4 (hors 09/07 le contra perd ~−0.46R/trade des DEUX côtés de la date),
la fausse « concentration métaux », et l'essentiel du signal ote_dir.

---

## 2. SMC / FVG / imbalance — la réponse à ta question

*(clés loggées seulement depuis le 06/07 → ~8 jours, 425 résolus — tout ce bloc est à re-mesurer)*

| Facteur | Mesure | Verdict |
|---|---|---|
| **fvg_near=Y** (FVG proche) | +0.255R/trade, PF 1.56 (n=74) vs near=N −0.164R, PF 0.73 (n=351) ; stable S1/S2 ; positif aligné ET non-aligné | **Candidat n°1 du bloc SMC** (mais 82 % SCALP, partiellement confondu à la famille) |
| **near=Y & mit≤1** (proche ET fraîche) | **+0.411R, PF 2.04, win 55.6 %** (n=54) ; dégradation monotone par mitigation (mit=0 PF 2.76 > mit=1 1.60 > mit=2 0.72) | **La meilleure cellule SMC** — la fraîcheur ne compte que près de la FVG |
| **fvg WITH & near=N** (chasser une FVG lointaine dans son sens) | −0.210R/trade, PF 0.67 (n=248), empire en S2 (PF 0.46) | **Le poison massif du bloc** — candidat filtre négatif |
| fvg AGAINST (entrer en retracement vers une FVG opposée) | Positif UNIQUEMENT si near=Y (+19.17R/56, PF 1.82) ; near=N reste négatif (PF 0.91) | Le headline « AGAINST = bon » est trompeur : c'est near=Y qui paie |
| **fvg_mit=1** (prior « poison » du banc) | **PRIOR RENVERSÉ** : gradient brut monotone dans l'AUTRE sens (mit=0 −0.136 < mit=1 −0.075 < mit=2 −0.026) ; l'effet était un confound whiplash/famille | Retirer des priors comme filtre global |
| **amd=MANIP** (phase manipulation) | n=23 : −16.96R, avg −0.738R, PF 0.15, win 8.7 % ; 23/23 London ; même ALIGNED = 5/5 perdants | Candidat kill-switch, mais n<30 et 11/23 le même jour |
| ALIGNED & amd=DIST | +0.428R, PF 2.25 (n=49, 7 paires toutes positives) | Meilleure phase × TC |
| **asia_break=DOWN** | −0.294R, PF 0.53 (n=97), non-directionnel, et reste négatif MÊME sous TC ALIGNED (PF 0.73) | Rare facteur qui casse TC — candidat malus |
| **ob_ctx / ob_age / sweep** | ob_ctx=Y sur 99.1 % des lignes, ob_age figé à 2 (variance nulle), sweep jamais loggé | **NON MESURABLES — défaut du logger, pas verdict marché** |
| liq_up/dn (aimants de liquidité) | Aucune info au-delà de TC (l'effet s'inverse sous ALIGNED) | Rien à exploiter |
| Score de confluence SMC additif | Résultat dépend entièrement de la définition du score (178/181 définitions donnent l'inverse) | Ne pas retenir — ce sont des **cellules précises** qui portent l'info, pas un score |

**Lecture honnête** : la SMC n'est ni magique ni vide. Deux cellules payent (near=Y&mit≤1, et le veto
WITH&near=N), une phase tue (MANIP), et un tiers des clés est illisible parce que le logger est en
panne dessus. 8 jours de données : rien n'est embarquable avant re-mesure.

## 3. Fibonacci / nombre d'or (OTE) — la réponse à ta question

- **ote=Y (prix dans le golden pocket 0.618–0.79) : AUCUNE valeur prédictive détectée.** avg −0.085R
  vs −0.092R pour ote=N — t=0.03, indiscernable (n=26, donc « aucune valeur détectée », pas « prouvée
  nulle »). Même dans sa famille dominante (SCALP post-09/07), Y fait légèrement moins bien que N (bruit).
- **Le flag ne se déclenche quasiment qu'en SCALP** (28/30) — impossible de tester hors SCALP (n=0), et
  la clé n'existe que depuis le 06/07.
- **LE signal intéressant est ote_dir** (direction de la zone OTE) : trader DANS son sens = +0.055R
  (n=163) vs CONTRE = −0.201R (n=242), t=2.20 ; indépendant du biais H4 (accord 47 %), tient dans TC
  NEUTRAL. **MAIS garde-fou majeur : l'écart était NUL du 06 au 09/07** — tout vient des 5 derniers
  jours, indissociable du régime. Ne rien embarquer avant n≥300 par côté.
- Curiosité cohérente : l'EA trade CONTRE ote_dir dans 88 % des cas ote=Y ; les 3 seuls trades
  cohérents ont fait 3/3 TP (anecdote, n=3 — mais auditer la sémantique de ote_dir dans le code EA).
- ote=Y + TC CONTRA = 5/5 perdants ; ote=Y + TC ALIGNED = positif (n=5) → **TC domine, OTE n'ajoute
  rien de mesurable à ces n.**

**Verdict nombre d'or : le retracement doré, seul, ne paie pas ici. La direction de la zone est une
piste réelle mais entièrement confondue au régime récent.**

---

## 4. Les autres dimensions en bref

**Familles.** Aucune positive en brut (TREND la pire : −22.26R/157). Le « SCALP réparé après le
09/07 » est un artefact de ce seul jour. En revanche **SCALP TC-ALIGNED est le sous-ensemble le plus
robuste de l'étude** : +18.36R/44, PF 2.13, et **hors 09/07** encore PF 1.89 (5 jours positifs/6).
TREND ALIGNED hors 09/07 = PF 0.45 → un multiplicateur TC unique serait faux. Le contre-biais H4 ne
mord pas sur SCALP (famille momentum) mais tue MEANREV (−0.575R/23) et TREND (−0.300R/49).

**Temps.** Seule session positive : Asia (PF 1.09, n=241). Toxiques et structurels : Sydney 21-22h
(PF 0.39), le bloc pré-Londres 07-09h (−28.85R/104, PF 0.59, négatif 9 jours/13), le dimanche (3/3
perdants). ALIGNED vit à New York 16-20h (PF 2.40, n=44, tient sans 09/07) et meurt à London (n=18<30).
zone_retest/sig_gap : loggés 3 jours seulement → illisibles.

**Plans d'entrée (A marché / B-C limites / D stop-cassure).** PRIOR RENVERSÉ : à périmètre constant
(mêmes 204 signaux), **C > B > A** — A est le pire (−0.284R/signal). La sélection adverse des limites
est prouvée (les limites ratent les meilleurs signaux) mais le rabais de prix surcompense. Le proxy D
rétro bat A dans le scénario central mais perd contre B/C sur la fenêtre commune ; seul le **logging
simultané A/B/C/D en shadow (v2.14, en cours) tranchera**. Pépite exploitable : *si D ne remplit pas
(pas de MFE +0.175R en 6h), A est quasi condamné* (89 % SL, PF 0.08, n=154) → règle candidate
« couper A si pas de progrès en 6h ». Aucun plan ne rend le flux global positif.

**Symboles & coûts.** Coûts très inégaux : XAU/BTC quasi gratuits (0.7-1.2 % de R) vs **NZD/CHF/CAD
à 8-9 % de R par trade**. Aucun symbole positif net (USDJPY seul à l'équilibre, PF net 1.007 = bruit ;
EURUSD-OMNI-H1 significativement négatif, net t≈−2.5). **BTC/XAG n'ont JAMAIS de donnée TC (100 %
MISSING)** → le seul filtre qui marche leur est inapplicable — à brancher. pair_fit : non-monotone,
inutilisable.

**IA (DeepSeek).** Toujours rien : ACCEPTE/ATTENDRE/REFUSE = même espérance (p=0.864) ; ai_note
AUC **0.5014**. Quand l'IA est réellement live, ACCEPTE est même le pire bucket (n=23<30). Le
pipeline verdict/news est **mort depuis le 08/07** (à réparer). news_flag=NEWS positif mais ≈4
événements corrélés → pas de règle, juste accumuler du n.

**Équité du segment exécutable (ce qu'on trade en démo).** n=80 résolus : **+14.80R, avg +0.185R,
PF 1.408, win 51.25 %** ; IC95 [−0.069 ; +0.439] — croise zéro. MaxDD réalisé 6.0-7.5R ; pire journée
−3.7R ; bootstrap 100 trades : DD médian 7.3R, p95 13.9R, P(négatif)=5.6 % (borne basse, clusters !).
Distribution quasi binaire : 44 % SL pleins −1R / TP moyens +1.33R → **seuil de rentabilité ≈ 40-43 %
de wins** : le winrate glissant 50 trades est l'indicateur avancé à surveiller. Projection honnête à
1 %/trade : point central +31 %/mois mais **IC95 mensuel [−12 % ; +74 %]** — ne rien planifier sur +31 %.

---

## 5. Tensions non tranchées (à arbitrer par la mesure, pas en prod)

1. **Le veto H4 dans ALIGNED coûte-t-il ?** Les 35 signaux TC-alignés bloqués font +10.03R (PF 1.704)
   — paradoxe de Simpson réel. Mais ce positif vient entièrement du 09/07 (hors : −1.82R/20, neutre)
   et 70 % est porté par NZDUSD… la pire paire du segment exécutable. **Indice, pas fait → A/B shadow.**
2. **Significativité méthode-dépendante** : ALIGNED t=1.99 (signal) / 1.30 (jour) / 2.00 (CR0). Le n
   effectif est bien plus petit que le n nominal partout (rafales corrélées).
3. **Le boost TC n'est pas uniforme par famille** (SCALP oui, TREND non).
4. **ote_dir et whiplash=Y** : portés par les 5 derniers jours — indissociables du régime.
5. **Fenêtrage session** : « ALIGNED vit à NY » et « ALIGNED vit 16-20h » sont le même échantillon,
   pas deux confirmations.

---

## 6. PLAN DE PASSAGE DE NIVEAU (seuils pré-enregistrés, figés AVANT les données)

**Étape 1 — Réparer l'instrumentation (cette semaine).**
TCbias+TCage loggés même en STALE/MISSING ; ob_age réellement calculé ; clé `sweep=` ajoutée ;
pipeline news_flag/verdict relancé ; flux TC branché sur BTC/XAG ; champ tf vérifié ; spread capturé
au fill. **Seuil : couverture 100 % des clés sur ≥14 jours consécutifs** ; tant que non atteint,
aucune décision sur SMC/OTE/news/plans.

**Étape 2 — Blinder le réel courant sans toucher à la porte (immédiat).**
Trois caps non contestés : (a) blocage si news_status ET macro_status STALE (~13-15R sauvés/16j,
0 gagnant sur 16) ; (b) garde spread : skip si spread >10 % de 2×ATR (n=67 à −0.370R/trade évitables) ;
(c) **cap d'exposition simultanée : max 2 positions / ~2R par heure-cluster** (4 simultanés et 63.7 %
de co-mouvement mesurés). Seuil : aucun — ce sont des caps, pas des paris.

**Étape 3 — A/B shadow des portes (6-8 semaines).**
En parallèle, loggées à l'identique : (1) v2.13 actuelle ; (2) ALIGNED-only (sans veto H4) ;
(3) GOOD+ALIGNED+TCage<2h. **Décision pré-enregistrée : adopter une variante uniquement si, à n≥250
résolus, avg_r net >0 avec t clusterisé-jour ≥2 ET PF net ≥1.25.** Si aucune ne passe : la porte TC
n'était pas un edge — on le dit, et on revient en Zone 1.

**Étape 4 — Escalade du réel par paliers chiffrés.**
Rester au risque actuel jusqu'à **100 trades réels résolus** (~18 jours à 5.6/j). Monter d'un cran si :
avg_r réel ≥ +0.10R **ET** maxDD ≤ 14R **ET** winrate glissant 50 trades ≥ 40-43 %. Descendre/stopper
si DD >14R ou winrate <35 %/50. (6 signaux exécutables encore PENDING, mark −1.84R, à intégrer à la
comptabilité finale.)

**Étape 5 — File de re-mesure one-shot (un test chacun, pas de fouille).**
À la prochaine fenêtre ≥30 jours : veto amd=MANIP (exiger n≥50 et PF<0.5 hors cluster 08/07) ;
asia_break=DOWN comme malus (confirmer hors S1) ; composite fvg near=Y&mit≤1 (n≥150, PF≥1.5 hors
SCALP) ; ote_dir OPPOSITE comme malus hors SCALP (après audit sémantique dans le code EA) ; exclusion
NZDUSD (si toujours négative à n≥30 dans la porte). **Chaque candidat : seuil écrit avant la mesure,
verdict binaire, pas de repêchage.**

---

## Ancrage final

Ce shadow a produit trois choses de valeur : un **veto robuste** (CONTRA / double-contra), une **porte
plausible mais non prouvée** (79 trades, IC contenant zéro), et la démonstration chiffrée que le flux
brut, l'IA d'entrée et la moitié des flags SMC ne paient pas. Le « niveau supérieur » n'est pas un PF
plus gros : **c'est la discipline des seuils pré-enregistrés ci-dessus, appliquée à n suffisant.**

---

*Annexe : dossier intégral par dimension (findings + recalculs du vérificateur adverse + caveats) :
`reports/ETUDE_SHADOW_16J_ANNEXE.md`. Données : scratchpad `etude16j.csv` (789×69). Workflow :
wf_4991650b-105 (23 agents). Étude consignée dans PATCH_PLAN.md le 2026-07-14.*
