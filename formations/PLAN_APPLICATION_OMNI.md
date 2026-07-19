# PLAN D'APPLICATION — des formations vers OMNI (avant le réel)

> Règle d'or de ce document : **la donnée gagne sur le cours.** Chaque fois qu'une formation contredit une mesure OMNI, on écrit le chiffre et on tranche par le chiffre. Rien ne passe en réel (Zone 2) sans mesure shadow/démo préalable et sans seuil pré-enregistré. Le réel reste la décision consciente de l'utilisateur ; Claude dit toujours l'espérance mesurée avant toute action réelle.

---

## 0. Verdict honnête en 8 lignes : ce que les formations changent (ou pas) à notre plan

1. Les 28 formations **ne créent aucun edge nouveau par elles-mêmes** ; elles confirment surtout notre meilleure brique déjà codée : le **VETO biais H4** (TC ALIGNED PF 1.27, avg +0.13R vs CONTRA TC PF 0.705 ; double-contra PF 0.210, t=-4.59).
2. Le **seul « filtre » qui paie est structurel et antérieur** (biais H4) ; empiler des confirmations « intelligentes » au moment de l'entrée n'ajoute rien de mesuré (IA-filtre AUC 0.50, permutation p=0.86 ; XGBoost 2208 signaux AUC ~0.50).
3. Ce que les cours vendent le plus fort — **OTE seul, scalp M1/M5, gros R:R 1:30, runner/trailing/partiel, news-sizing, grid/martingale** — est mesuré **mort ou destructeur** chez nous. On ne le déploie pas.
4. Trois pistes SMC convergent avec nos chiffres et méritent un **test shadow** : FVG proche & fraîche (PF 1.65, re-mesure 2.04 mais **confondue SCALP**), qualité du **displacement du CHoCH H4**, combo **sweep + FVG**.
5. La **seule famille positive hors veto** est la **MEAN-REVERSION** (PF 1.23, n faible) — sous-enseignée par les cours et **la piste la plus sous-exploitée** à monter en mesure.
6. Le vrai apport transversal des formations = les **garde-fous de compte** (stop journalier, 3 pertes, cap cluster), **non câblés** dans OMNI et **indispensables AVANT le réel** (risque-cluster mesuré : 63.7 % de co-mouvement intra-heure vs 52.7 % attendu, jusqu'à 4 exécutables simultanés).
7. Notre **seul edge réellement prouvé** reste le **Portefeuille B** (EURUSD-OB + USDJPY + XAU) : PF 1.16, DD 18.3 %, +39.9 %/5 ans. La croissance = **compounding × risque dosé × flux décorrélés**, pas un PF rêvé (plafond honnête ~1.16).
8. Conséquence : **aucun déploiement sans mesure.** Chaque idée ci-dessous porte un **seuil binaire pré-enregistré** ; la décision réelle reste celle de l'utilisateur, jamais un basculement silencieux de Claude.

---

## 1. Ce que les formations CONFIRMENT de ce qu'on fait déjà (et pourquoi c'est rassurant)

Les cours (SMC/ICT, Ichimoku/DTP, indices, gestion du risque, psycho) valident, chiffres à l'appui, l'ossature d'OMNI. C'est rassurant : **nos meilleures briques ne sont pas des paris, elles sont le consensus pédagogique déjà mesuré positif chez nous.**

| Ce qu'OMNI fait déjà | Enseignement de formation confirmé | Notre chiffre qui le soutient |
|---|---|---|
| **VETO biais H4** (jamais exécuter contre le biais H4) | Consensus n°1 de TOUTES les formations : « jamais à contre-tendance » | TC ALIGNED PF **1.27** (+0.13R) ; CONTRA TC PF **0.705** ; contre biais H4 = **-36R/16j** ; double-contra PF **0.210**, t=-4.59 |
| **Biais par la STRUCTURE** (CHoCH/BOS + htf_bias), pas par « lecture » de liquidité | Accord exact avec Roland Trading (structure > intention supposée) | L'edge net vient d'un VETO structurel, pas d'une prédiction |
| **CHoCH tradé uniquement en H4** | Top-down « H4 → exécution » | EURUSD PF **1.36**, USDJPY PF **1.27** (costé) ; H1 neutre/négatif |
| **Logger SMC complet** (CHoCH, FVG, OB, sweep, OTE, htf_bias) | Concepts SMC/ICT captés | Permet de **falsifier** chaque concept en shadow sans le trader |
| **Filtre Order Block** (Portefeuille B, EURUSD) | Zone d'attaque valide = imbalance + cassure | L'OB **concentre** l'edge CHoCH H4 |
| **Ne pas chasser / entrer à la proximal line** | Martèlement Roland | Limite profonde **-0.70 ATR > -0.35 ATR > marché** ; entrer loin = perdant |
| **SL/TP structurel FIX 1R** (SL = 2×ATR) | SL au point d'invalidation, pas en pips arbitraires | **FIX 1R domine** en costé (TP moyens +1.33R / 44 % SL pleins -1R) |
| **Sizing dosé 1×/jour** | La gestion du risque = LE pilier | Seul rôle IA défendable mesuré (le reste de l'IA-filtre = inutile) |
| **Flux décorrélés / diversification** | 10-12 lignes, jamais un seul actif | Portefeuille B PF **1.16**, DD **18.3 %**, +39.9 %/5 ans — **notre seul edge prouvé** |
| **2 portes d'exécution alignées** (TC ou TV ≥0.5, jamais contre H4) | Confluence de plusieurs infos | Confluence **tracée** (mais voir §3 : elle n'ajoute pas d'edge en soi) |
| **Kill-switch news/macro** | Ne pas trader en news | MACRO_STALE = **0 gagnant/16**, ~13-15R sauvés |
| **Filtre spread** | Rejeter le coût broker excessif | Skip si spread >10 % de 2×ATR → PF net **0.746 → 0.799** |
| **Kill-switches horaires/session** | Killzones / trader au volume | Sydney 21-22h PF **0.39**, dimanche 3/3 perdant déjà proscrits |

---

## 2. Ce qui MANQUE dans OMNI et vaut le coup (quoi · pourquoi · comment tester · priorité)

### Priorité HAUTE

**A. FVG proche & fraîche (near=Y & mit≤1) comme PORTE d'exécution positive**
- **Quoi** : promouvoir la « pépite FVG » de simple log à filtre additif, sur les signaux déjà alignés au biais H4.
- **Pourquoi** : meilleur chiffre du projet après le veto H4 — PF **1.65** (anchor) ; re-mesure détaillée **+0.411R/trade, PF 2.04, win 55.6 % (n=54)**, avec **dégradation monotone par mitigation** (mit=0 PF **2.76** > mit=1 **1.60** > mit=2 **0.72**). Les cours confirment (« FVG fraîche = zone valide »), contrairement à l'OTE seul.
- **Comment tester (shadow)** : **RE-MESURER HORS FAMILLE SCALP** — aujourd'hui **82 % des near=Y sont des SCALP** (confound majeur). n ≥ 150 signaux résolus. **Seuil pré-enregistré : PF ≥ 1.5 ET t clusterisé-jour ≥ 2.** Vérifier que le chiffre ne repose pas sur 2-3 trades. Verdict binaire, pas de repêchage. Démo au lot mini seulement si le seuil tient.

**B. Filtre NÉGATIF : ne pas chasser une FVG lointaine (WITH & near=N)**
- **Quoi** : marquer « skip » les signaux dans le sens du biais mais loin de la FVG.
- **Pourquoi** : double convergence cours↔mesure (« jamais de FVG isolée dans le vide » + « entrer à la proximal line »). Mesuré **-0.210R/trade, PF 0.67 (n=248), qui EMPIRE en S2 (PF 0.46)** — poison massif du bloc SMC, symétrique à notre fait « chasser = perdant ».
- **Comment tester (shadow)** : logger la distance à la FVG au signal ; A/B de l'équité avec/sans ce malus sur ≥ 200 signaux. **Seuil : le flux filtré doit améliorer l'avg_r net sans réduire n de plus de 40 %.**

**C. Filtre de QUALITÉ du displacement / ERC sur le CHoCH H4**
- **Quoi** : n'accepter le CHoCH H4 que si le **corps clôture ≥ 50 % au-delà du niveau** (cassure au corps, pas mèche), idéalement ≥ 2 bougies ERC.
- **Pourquoi** : consensus formation le plus fort (corps vs mèche = fake-out / ramassage de liquidité). OMNI logge le CHoCH mais **ne mesure pas la force du displacement** — levier le plus plausible pour trier le bruit (rappel : ~127 000 setups H1 ≈ 49-50 % d'atteinte 1R, pile ou face).
- **Comment tester (shadow)** : ajouter au logger le ratio (corps au-delà du niveau / amplitude bougie) ; bucketiser fort/moyen/faible sur ≥ 200 CHoCH H4. **Seuil pré-enregistré : bucket « fort » avg_r net > bucket « faible », t-jour ≥ 2.** Démo seulement si le fort bat nettement le faible.

**D. Combo SWEEP + FVG proche peu mitigée**
- **Quoi** : empiler sweep=Y avec near=Y & mit≤1 comme setup unique (comme l'OB a concentré le CHoCH).
- **Pourquoi** : la FVG-near seule est déjà positive ; les cours placent le sweep/Judas avant le vrai mouvement.
- **Comment tester (shadow)** : **PRÉREQUIS — réparer le logger : `sweep` n'est jamais loggé aujourd'hui** (cf. item J). Une fois loggé, croiser sweep=Y × near=Y & mit≤1 ; comparer PF/avgR du combo vs FVG-near seule vs sweep seul. Démo si le combo domine avec n exploitable.

**E. Famille MEAN-REVERSION comme setup de première classe (pas seulement loggée)**
- **Quoi** : développer un jeu de setups mean-reversion (retour vers moyenne / bornes de range, dans le sens du biais H4) et le monter en flux costé.
- **Pourquoi** : **SEULE famille positive mesurée (PF 1.23, n faible)** quand TREND (**-22.26R/157**) et SCALP (**PF 0.789**) perdent. Sous-enseignée par les cours (qui rejettent Wyckoff) → piste la plus sous-exploitée, et notre plus gros levier prouvé est la **décorrélation** des flux.
- **Comment tester** : backtest costé + OOS (outils run_suite), n ≥ 200, robustesse **hors le jour chanceux 09/07**, **PF > 1.1 sur 2 sous-périodes** avant toute démo. Pour l'ajouter au portefeuille : **PF net ≥ 1.15 ET corrélation < 0.3** avec CHoCH-H4/XAU (critère Portefeuille B), sinon rejeter. Lucidité : n faible = ne pas conclure trop vite.

**F. Garde-fous de COMPTE (le garde-fou le moins cher du projet)**
- **Quoi** : stop journalier **-2 %**, arrêt après **3 pertes consécutives**, **cap d'exposition simultanée** (~2 positions / ~2R par heure-cluster), réduction du risque après série gagnante.
- **Pourquoi** : consensus **le plus unanime** des 28 formations, **non câblé** dans OMNI (qui n'a que des kill-switches spread/news). Nos mesures le réclament : risque réel par **CLUSTER** (63.7 % de co-mouvement intra-heure vs 52.7 % attendu, jusqu'à 4 exécutables simultanés) ⇒ **le DD réel sera PIRE que le bootstrap iid.** Ce sont des **caps, pas des paris.**
- **Comment tester** : rejeu backtest/shadow des 16 jours + fenêtre longue, maxDD et pire jour **AVEC vs SANS** les caps. **Aucun seuil à battre (protection, pas edge)** ; vérifier seulement qu'ils **n'amputent pas les rebonds gagnants**. Log-only, puis **actifs en démo AVANT tout passage réel.**

**G. Entrée en LIMITE PROFONDE (-0.70 ATR) comme mode d'exécution par défaut**
- **Quoi** : systématiser -0.70 ATR sous le prix sur les setups retenus.
- **Pourquoi** : mesure appairée **limite -0.70 ATR > -0.35 ATR > marché** ; version chiffrée du « discount » des cours. Gain quasi gratuit sur des trades déjà pris.
- **Comment tester (shadow)** : simuler les 3 modes avec **taux de non-fill**, comparer PF **net du fill manqué**. **Attention au biais de survie** (trades non remplis = signaux évités). Confirmer en démo que le **fill-rate réel tient**.

### Priorité MOYENNE

**H. Zonage premium/discount (0-25 % fort / 25-50 % acceptable / >50 % interdit) comme FILTRE de qualité — distinct de l'OTE seul (réfuté)**
- **Pourquoi** : règle chiffrée transversale, cousine de notre -0.70 ATR gagnant. Signal cousin `ote_dir` montre une piste (**+0.055R dans son sens vs -0.201R contre, t=2.20**) mais **entièrement confondue au régime récent**.
- **Comment tester** : logger la position dans le range/impulsion (% Fibo) au signal ; PF par bucket 0-25 / 25-50 / >50, **≥ 300 signaux par côté, hors SCALP**, sur **≥ 2 sous-périodes** (exiger la stabilité S1/S2). Comparer à -0.70 ATR.

**I. Filtre de RÉGIME de volatilité** (percentile ATR pour FX/XAU, VIX pour indices) — segmenter le PF des edges par régime calme/nerveux ; kill-switch de régime seulement si un régime est nettement perdant. Shadow avant démo.

**J. RÉPARER l'instrumentation OB/sweep, PUIS tester « zone valide = a cassé la zone opposée »**
- **Pourquoi** : aujourd'hui **NON mesurable** — `ob_ctx=Y` sur **99.1 %** des lignes, `ob_age` **figé à 2 (variance nulle)**, `sweep` **jamais loggé**. C'est un **défaut du logger, pas un verdict marché**.
- **Comment tester** : réparer (ob_age réel, clé sweep ajoutée), atteindre **100 % de couverture des clés sur ≥ 14 jours consécutifs**, PUIS tester le filtre. **Rien à décider avant re-mesure.** (Prérequis de l'item D.)

**K. Score d'alignement multi-UT (D1 + H4 + H1)** — PF par nombre d'UT alignées (1/2/3) ; ne retenir que si « 3 alignées » bat nettement « H4 seul » sans trop réduire n.

**L. Compounding + flux décorrélés au niveau portefeuille (rebalance)** — simuler le compounding à risque fixe sur Portefeuille B, mesurer la **sensibilité du DD 18.3 % au %-risque**, tester la réduction de risque post +10 % mensuel ; valider la **stabilité de la décorrélation EUR/JPY/XAU en OOS** avant réel.

### Priorité BASSE

**M. Filtre horaire / killzone** testé **comme variable, pas par foi** — hypothèse nulle probable (nos edges sont H4, peu sensibles à l'heure). Ne coder que si l'écart est net et tient hors 09/07. Éviter le sur-découpage (data mining).

**N. TP dynamique sur liquidité proche (equal highs/lows, PDH/PDL) vs FIX 1R** — challenger à faible espoir (FIX 1R domine), mais infra sweep/liquidité quasi gratuite. Ne remplacer 1R que s'il gagne franchement (échec probable).

**O. Éviter le 1er signal après un range, privilégier le 2e-3e (effet élastique)** — **tension à trancher** : le SMC dit l'INVERSE (vouloir la 1re impulsion). Test one-shot, seuil écrit avant, verdict binaire.

**P. Kill-switch phase de manipulation (amd=MANIP, Power of 3)** — mesure prometteuse mais non concluante : **PF 0.15, win 8.7 % (n=23), mais 11/23 le même jour (confound)**. Re-mesurer sur ≥ 30 jours, exiger **n ≥ 50 ET PF < 0.5 hors le cluster du 08/07** avant d'en faire un veto.

**Q. Journal d'écart d'exécution (Zone 2)** — comparer fills réels vs signal théorique (slippage, latence, interventions), loggé en R. Utile au moment du basculement réel (voir §5).

---

## 3. Ce que les formations enseignent mais que NOS MESURES CONTREDISENT (tableau de l'ancrage honnête)

| Concept enseigné (formation) | Notre mesure (OMNI) | Verdict |
|---|---|---|
| **OTE / golden pocket / premium-discount comme SIGNAL** (retracements 0.618-0.819) | `ote=Y` avg **-0.085R** vs `ote=N` **-0.092R**, t=**0.03** (n=26, indiscernable) ; sur ~127 000 setups H1 toutes familles ≈ **49-50 %** d'atteinte 1R | **CONTREDIT** en tant que signal autonome. C'est ce qui a tué V1→V7. Garder l'OTE comme co-facteur/zonage, **jamais comme déclencheur** ; ce qui trie, c'est la FVG fraîche + le biais H4. |
| **Scalping M1/M5, killzones sniper** (Ichimoku « gourmand », SMC sniper) | SCALP PF **0.789** ; hors 09/07 **-31.29R/153, PF 0.682** ; CHoCH neutre/négatif en H1 | **CONTREDIT.** L'edge est en **H4/swing**, pas en intraday rapide. La seule exception (SCALP TC-ALIGNED PF 2.13) prouve que c'est **l'alignement au biais** qui paie, pas le scalp. |
| **Gros R:R 1:5 à 1:100, stops 1-2 pips** | WR universel ~**35 %**, ~50 % d'atteinte 1R ; **FIX 1R domine** ; PF plafonne honnêtement ~**1.16** | **CONTREDIT.** Un R:R 1:30 sur du pile-ou-face = ruine par les mèches. Le R:R modeste FIX survit ; les stops serrés se font sortir (nos entrées **profondes** le confirment). |
| **Trailing par paliers / break-even / sortie partielle 70-30, « laisser courir »** | Trailing, partiel, BE, runner **tous rejetés** ; FIX 1R domine en tests appairés | **CONTREDIT.** Confort psychologique, pas un edge. Détail honnête : une formation (divergence RSI H4) **interdit** le BE — l'exception qui nous rejoint. |
| **Exploiter la news** (straddle, entrer 2-3 min après, sizer selon la news) | News-sizing = **mirage, ruine au slippage** (spreads news jusqu'à 15 pts) ; filtre news/IA AUC ~**0.50** | **CONTREDIT** pour l'exécution. La news est un **KILL-SWITCH** (rester dehors), jamais un edge. |
| **Pyramidalisation (jusqu'à 5 positions) / grid / martingale / moyenner** | Grid/martingale **ruine le compte** ; risque-cluster **63.7 %** de co-mouvement, jusqu'à 4 simultanés | **CONTREDIT sans appel.** Empiler **amplifie** le vrai danger mesuré (le cluster). Il faut **CAPER** l'exposition, l'inverse exact. À garder **uniquement en Zone 1** pour filmer la courbe de ruine. |
| **Confirmation LTF obligatoire** (H4 → M15 → M1, CHoCH LTF avant d'entrer) | CHoCH **valide qu'en H4** ; H1 neutre/négatif ; entrée limite profonde > marché ; chasing = perdant | **NON acquis / plutôt CONTREDIT.** La cascade LTF n'est pas prouvée et resserre le stop pour rien. Ce qui paie = une **limite profonde au niveau**, pas une confirmation qui fait courir après le prix. |
| **Entrée serrée à la proximal line, stop minuscule** (maximiser le R:R affiché) | Limite **-0.70 ATR > -0.35 ATR > marché** (appairé) | **CONTREDIT.** Entrer plus **PROFOND** (meilleur fill), pas plus serré. Le R:R gonflé ne survit pas aux coûts/mèches. |
| **« Trader comme les institutions » / lire l'order flow / anticiper la manipulation** | Toutes familles ≈ 49-50 % brut ; l'edge net = un **VETO** (ne pas jouer contre H4), pas une prédiction | **CONTREDIT** (rejoint la critique interne de Roland). Aucune capacité prédictive « institutionnelle » mesurée ; on mesure seulement qu'aller contre la structure coûte (**-36R/16j**). |
| **Confluence / empiler des confirmations « intelligentes »** (et tout filtre additionnel malin) | IA-filtre oui/non **AUC 0.50, p=0.86** ; IA qui coupe les perdants **-188 $/11 trades** ; XGBoost 2208 signaux AUC ~0.50 | **CONTREDIT partiellement.** Empiler des filtres à l'entrée n'ajoute rien de mesurable. Le seul « filtre » payant est **structurel et antérieur** : le veto biais H4. |
| **Moduler le risque à la HAUSSE selon la conviction** (« meilleur setup = plus gros lot ») | TC STRONG (conf 80-100) PF **0.435**, t=**-2.78** ; ALIGNED conf 70-79 PF **2.01** vs conf 80-100 PF **0.65** | **CONTREDIT frontalement.** Chez nous la **confiance maximale est un drapeau de PRUDENCE**, pas de sur-risque. Le sizing reste dosé, jamais gonflé sur conviction. |

---

## 4. Les 5 tests prioritaires à lancer (par ordre de valeur, chacun mesurable AVANT le réel)

**Test 1 — FVG near=Y & mit≤1, RE-MESURÉE HORS SCALP** *(candidat n°1 SMC : seule cellule où formation et mesure convergent fort)*
- Porté par : PF **1.65** (anchor) / +0.411R, PF 2.04, win 55.6 %, n=54 (re-mesure) ; gradient mit 2.76/1.60/0.72.
- Protocole : dé-confondre (82 % des near=Y sont des SCALP), ≥ 150 signaux résolus hors SCALP, sur signaux déjà alignés H4.
- **Seuil pré-enregistré : PF ≥ 1.5 ET t-jour ≥ 2**, non porté par 2-3 trades. **Verdict binaire, pas de repêchage.**

**Test 2 — Garde-fous de compte câblés AVANT le réel** *(protection, pas edge — le moins cher du projet)*
- Porté par : risque-cluster **63.7 % vs 52.7 %**, jusqu'à 4 exécutables simultanés ⇒ DD réel > bootstrap iid.
- Protocole : stop journalier **-2 %**, arrêt **3 pertes consécutives**, cap **2 positions / 2R par heure-cluster** ; rejeu 16 jours + fenêtre longue, maxDD/pire jour AVEC vs SANS.
- **Seuil : aucun à battre** ; contrainte = **ne pas amputer les rebonds gagnants.** Actif en démo avant tout basculement Zone 2.

**Test 3 — Famille MEAN-REVERSION falsifiée/validée** *(seule famille positive hors veto)*
- Porté par : PF **1.23** (n faible) vs TREND -22.26R/157 et SCALP 0.789.
- Protocole : backtest costé + OOS (run_suite), accumuler **n ≥ 200**, robustesse **hors 09/07**.
- **Seuil : PF > 1.1 sur 2 sous-périodes** ; pour l'ajouter au portefeuille, **PF net ≥ 1.15 ET corrélation < 0.3.** Sinon rejeter.

**Test 4 — Qualité du displacement du CHoCH H4** *(après réparation du logger)*
- Porté par : CHoCH H4 déjà à 1.27-1.36, mais force du displacement non triée ; ~127 000 setups H1 = pile ou face.
- Protocole : **d'abord réparer ob_age/sweep + 100 % de couverture sur ≥ 14 jours**, puis logger le ratio corps/amplitude, bucketiser fort/moyen/faible sur **≥ 200 CHoCH H4**.
- **Seuil pré-enregistré : bucket « fort » avg_r net > bucket « faible », t-jour ≥ 2.**

**Test 5 — Entrée -0.70 ATR confirmée + malus « chasser FVG lointaine »** *(gain quasi gratuit, A/B/C/D déjà en logging simultané v2.14)*
- Porté par : -0.70 ATR > -0.35 > marché (appairé) ; WITH & near=N **-0.210R, PF 0.67 (n=248), S2 0.46**.
- Protocole : A/B shadow sur **≥ 200 signaux**, simuler les 3 modes avec taux de non-fill, appliquer le malus « chasser ».
- **Seuil : le plan retenu améliore l'avg_r NET (fill manqué + biais de survie inclus) sans réduire n de plus de 40 %** ; confirmer le fill-rate réel en démo.

---

## 5. Ce qui doit rester une DISCIPLINE (pas automatisable) : routine, journal, mental

Certaines choses ne se codent pas — elles tiennent à la rigueur de l'utilisateur et à l'ancrage honnête de Claude. **C'est la moitié « psycho / survie » des 28 formations, et c'est non délégable.**

- **La décision réelle est un acte conscient de l'utilisateur (Zone 2).** Claude ne bascule **jamais** le réel de lui-même ni en silence ; il **dit toujours l'espérance mesurée avant l'action** (« cette config est mesurée perdante / au hasard »). Il informe, il n'empêche pas.
- **La donnée gagne sur le cours — toujours dit à voix haute.** Ne jamais édulcorer un PF ou une espérance parce qu'une formation (ou l'espoir) dit l'inverse. Le PF plafonne honnêtement ~1.16 ; le forcer = surajustement.
- **Discipline anti-surajustement (le mental du chercheur, pas du trader)** : seuil **écrit AVANT** de voir les données, **un seul test one-shot**, **pas de repêchage**, **pas de sur-découpage** (data mining). Chaque idée de §2/§4 a un verdict binaire — on le respecte même quand il déçoit.
- **Ne pas conclure sur n faible.** Mean-reversion (PF 1.23) et FVG (n=54) sont **des promesses, pas des preuves.** Attendre le n avant toute démo, la démo avant tout réel.
- **Respecter les garde-fous quand ils déclenchent.** Ne pas débrayer le stop journalier / l'arrêt 3-pertes en pleine série noire — c'est exactement là qu'ils protègent le compounding.
- **Anti-excès de confiance : la conviction maximale = prudence.** Rappel mesuré : TC STRONG PF 0.435 (t=-2.78). Ne jamais gonfler le lot « parce que le setup est beau ». Réduire le risque après une série gagnante.
- **Rester dehors en news** (comportement, pas exploitation) ; ne jamais sizer sur la news.
- **Journal d'écart en R (Zone 2)** : consigner fills réels vs plan théorique (slippage, latence, interventions manuelles) — c'est ce qui alimente l'ancrage honnête au moment du réel.
- **Zone 1 (démo/backtest) = liberté totale pour apprendre où ça casse** : filmer les courbes de ruine (grid, martingale, gros R:R) est utile — à condition de **ne jamais les porter en réel.** La discipline, c'est de garder la frontière Zone 1 / Zone 2 étanche.