# LA MÉTHODE — tout ce que les formations enseignent, expliqué clairement

> Document de référence consolidant les 28 formations suivies (série SMC/ICT de Roland Trading, Ichimoku/DayTrader Pro d'Alti Trading, modules Indices, Gestion du risque, Mental Gagnant, modules Investissement). Objectif : **comprendre** chaque élément, pas le réciter. Quand les formations se contredisent, la contradiction est dite franchement (section 8).

---

## 0. En 10 lignes : la philosophie commune à toutes ces formations

1. **Le marché n'est pas prévisible.** Personne (banques comprises) n'a 100 % de trades gagnants. On ne prédit pas, on **réagit à des conditions** définies à l'avance.
2. **On lit le prix, pas les nouvelles.** La direction (le « biais ») vient de la **structure du marché** (théorie de Dow : suite de pics et de creux), jamais d'une intuition.
3. **On ne trade que dans le sens de la tendance de fond.** Jamais à contre-courant.
4. **On n'entre jamais sur un seul signal.** Il faut la **convergence** de plusieurs informations indépendantes (structure + zone + confirmation, ou plusieurs unités de temps alignées).
5. **On travaille du plus grand vers le plus petit** (analyse multi-timeframe top-down) : direction sur le gros horizon, exécution sur le petit.
6. **Une cassure ne compte que si le corps de bougie clôture au-delà du niveau** — une mèche ne suffit pas (c'est un piège).
7. **Le stop-loss est obligatoire**, placé sur un niveau qui **invalide le scénario**, jamais à un nombre de pips arbitraire.
8. **La gestion du risque prime sur la stratégie** (formule répétée : 80 % psychologie/discipline, 20 % stratégie). On risque peu (0,5–2 % par trade), on protège le capital « comme un outil de travail ».
9. **On vise la régularité** (≈ 1 %/jour composé), pas le gros coup. « Plutôt 1 % par jour que +50 % un jour et −75 % le lendemain. »
10. **On exécute comme un robot.** Une fois les conditions réunies : entrée mécanique, sans émotion, toujours la même méthode.

---

## 1. SMC / ICT : lire la structure

Le SMC (*Smart Money Concepts*) et l'ICT (*Inner Circle Trader*) proposent une lecture dite « institutionnelle » du prix. Voici chaque brique, expliquée et illustrée.

### 1.1 Le postulat de départ : la liquidité
**Idée.** Ce sont les grosses banques et algorithmes qui déplacent réellement le marché. Leur problème : pour exécuter des ordres énormes, il leur faut une **contrepartie** — quelqu'un pour prendre l'autre côté du trade, à l'entrée **comme** à la sortie. Cette contrepartie disponible, c'est la **liquidité**. On la trouve là où beaucoup de traders ont placé leurs ordres stop : sous les creux, au-dessus des pics, sur les « equal highs/lows », les lignes de tendance.

**Exemple.** Cent traders particuliers achètent l'EURUSD et placent leur stop-loss juste sous 1,0800. Ces 100 stops sont, en pratique, 100 ordres de vente en attente sous 1,0800. Une institution qui veut acheter gros a intérêt à faire **descendre** le prix jusqu'à 1,0798 pour déclencher ces ventes : elle achète leur panique, remplit son gros ordre, puis laisse le prix repartir à la hausse. Le trader SMC cherche à se positionner **avec** l'institution, pas à se faire ramasser.

### 1.2 Le socle : la théorie de Dow (structure de marché)
**Idée.** La tendance se lit sur la forme des pics et des creux.
- **Haussière** = pics ET creux de plus en plus hauts (minimum **2 pics + 2 creux**, soit 4 points, pour valider).
- **Baissière** = pics ET creux de plus en plus bas.
- **Range** = pics et creux au même niveau.

**Exemple.** Le prix fait un creux à 100, monte à 110 (pic 1), redescend à 105 (creux 2 > creux 1), remonte à 118 (pic 2 > pic 1). Deux pics montants + deux creux montants → tendance haussière confirmée. On ne cherchera **que** des achats tant que cette structure tient.

### 1.3 BOS — Break of Structure (cassure de continuation)
**Idée.** Le prix casse le dernier pic (en haussier) ou le dernier creux (en baissier), **dans le sens de la tendance**. C'est la tendance qui **continue**. Le BOS confirme que le mouvement est toujours vivant.

**Exemple.** En tendance haussière, dernier pic à 118. Le prix monte et **clôture à 121** (corps au-dessus de 118) : c'est un BOS haussier, la hausse se poursuit, on reste acheteur.

### 1.4 CHoCH — Change of Character (cassure de retournement)
**Idée.** Prononcé « coche ». C'est le **premier signe d'un retournement**. En tendance haussière, le prix casse le **dernier creux valide** (celui qui avait lui-même produit un BOS) au lieu de casser un pic. Le « caractère » du marché change : la structure haussière est brisée.

**Exemple.** Tendance haussière, dernier creux valide à 105. Le prix retombe et **clôture à 103** (corps sous 105) : CHoCH baissier. Ce n'est plus le moment d'acheter ; on prépare éventuellement des ventes.

> **Règle universelle (toutes les formations) : BOS = continuation, CHoCH = retournement.** Le biais se détermine par la **structure**, jamais par la liquidité.

### 1.5 Displacement (la cassure « violente »)
**Idée.** Une cassure ne vaut que si elle est **franche** : le **corps** de la bougie clôture au-delà du niveau, idéalement avec **≥ 50 % du corps** passé de l'autre côté (mieux : une bougie entière, ou deux bougies de même sens). Une simple **mèche** qui dépasse ne compte pas — c'est justement le piège à liquidité.

**Exemple.** Niveau à 118. Bougie A : mèche à 119 mais clôture à 117,5 → **pas** de cassure (mèche). Bougie B : ouvre à 117, clôture à 121, grand corps → **displacement** valide.

> Pourquoi c'est crucial : **plus de 80 % des bougies ont des mèches des deux côtés.** Se fier aux mèches, c'est se faire piéger en permanence.

### 1.6 Order block / zone de supply-demand (la zone d'attaque)
**Idée.** C'est la zone d'où l'on prépare l'entrée, **toujours dans le sens du biais** : zone de **demande** (achat) en tendance haussière, zone d'**offre** (vente) en baissière. Concrètement, c'est la dernière zone d'accumulation avant un mouvement puissant.

**Deux conditions de validité (consensus) :**
1. La zone a **cassé/éliminé la zone opposée précédente** (elle a produit un BOS).
2. Elle contient de l'**imbalance / FVG** (voir 1.7), preuve qu'elle est **fraîche** (jamais retestée).

**Construction d'une zone valide :** au moins **2 bougies ERC** (*Extended Range Candle* : corps > 50 % de l'amplitude) au départ du mouvement, idéalement une bougie englobante. La *base candle* (corps < 50 % de l'amplitude) marque l'origine.
- **Proximal line** = bord de la zone côté prix (corps de clôture de la base candle) → c'est là qu'on **entre**.
- **Distal line** = bord extrême de la zone → c'est **au-delà** qu'on met le **stop**.

**Exemple.** Le prix stagne autour de 108–109 (base), puis explose vers 118 avec deux grandes bougies vertes en laissant un trou (FVG). La zone 108–109 devient un order block de demande. Si le prix y revient, on cherche à acheter à 109 (proximal), stop sous 108 (distal).

### 1.7 FVG / Imbalance (Fair Value Gap)
**Idée.** Un **vide de prix** laissé par un mouvement trop rapide : entre la mèche de la 1ʳᵉ bougie et la mèche de la 3ᵉ d'une séquence de 3, il reste un « trou » que le prix n'a pas traité. Ce déséquilibre **prouve la fraîcheur** de la zone (le marché a bougé si vite qu'il n'a pas pu équilibrer offre et demande). Une zone déjà touchée, même par une simple mèche, **perd** sa validité (elle est « mitigée »).

**FVG à haute probabilité (règle) :** la FVG doit (1) être **adossée à une vraie zone/niveau**, (2) aller **dans le sens du biais**, (3) ne pas être **trop large**. Jamais de FVG isolée « dans le vide ».

**Exemple.** Bougie 1 : haut de mèche à 110. Bougie 2 : énorme corps vert. Bougie 3 : bas de mèche à 114. L'espace **110–114** n'a jamais été « rempli » → c'est la FVG. Elle sert de zone d'entrée si le prix y revient. **On ne met jamais le stop sur/dans la FVG** (voir 3).

### 1.8 Breaker block & Mitigation block (inversions de polarité)
**Idée.** Ce ne sont que des **support ↔ résistance inversés**.
- **Breaker block** : le prix casse une structure **après** avoir ramassé de la liquidité ; l'ancienne zone de demande devient une zone d'offre (et inversement).
- **Mitigation block** : le prix **échoue** à casser, puis se retourne ; la zone de l'échec devient une zone d'entrée.

**Exemple.** Un creux à 105 est brièvement enfoncé (sweep à 104,5) puis le prix repart fort à la hausse et casse 118. Le petit sommet formé juste avant le sweep devient un **breaker** : s'il est retesté, on y achète.

### 1.9 Sweep de liquidité, manipulation, Judas swing
**Idée.** Le **sweep** (« balayage ») est la fausse cassure destinée à déclencher les stops = la **manipulation**. Le **Judas swing** est ce faux mouvement initial (souvent en début de session) qui trompe tout le monde avant le vrai mouvement inverse. Après le sweep, les institutions reviennent **mitiger** (clôturer les positions ouvertes en perte lors de la manip).

**Exemple.** Ouverture de New York : le prix pousse d'abord vers le haut (Judas), casse un « equal high » à 120 d'une mèche (sweep des stops vendeurs), puis s'effondre vers 112. Le vrai mouvement était **baissier** ; la première poussée n'était qu'un piège.

### 1.10 Inducement (l'appât)
**Idée.** C'est le **piège tendu juste avant la vraie zone** pour faire entrer les traders trop tôt. Le marché crée un petit creux/pic « évident » qui aspire les ordres, les balaie, **puis** va chercher la vraie zone.

**Exemple.** Sous une belle zone de demande à 105, il y a un mini-creux « appétissant » à 106. Beaucoup achètent à 106 (inducement). Le prix descend, ramasse leurs stops sous 106, **atteint** enfin 105 (vraie zone) et repart. Le patient qui attendait 105 gagne ; l'impatient s'est fait sortir.

### 1.11 Draw on Liquidity (DOL)
**Idée.** La **liquidité-cible** qui « aimante » le prix. Elle sert à la fois de **biais** (le prix veut y aller) et de **take-profit** (on vise cette liquidité).

**Exemple.** Au-dessus du marché, un « equal highs » évident à 130 : c'est un réservoir de liquidité. Tant que la structure le permet, le DOL est 130 → biais haussier, objectif 130.

> **Divergence majeure ici** : l'ICT fait du DOL le **cœur** de la méthode (il définit biais **et** TP). Roland Trading (SMC, parties 2 à 5) **rejette** cet usage : « tout est liquidité » est une contradiction, la manipulation est **invisible** sur un graphique CFD et **ne peut pas s'anticiper**, seulement se constater a posteriori. Sa recommandation : voir ces niveaux comme de **simples obstacles**, pas comme un oracle du biais (le biais vient de la **structure seule**).

### 1.12 Premium / Discount (cher / pas cher)
**Idée.** On découpe la dernière impulsion avec un Fibonacci ; le seuil est **50 %**.
- Sous 50 % = **Discount** (pas cher) → on **achète**.
- Au-dessus de 50 % = **Premium** (cher) → on **vend**.

**Exemple.** Impulsion de 100 (bas) à 120 (haut). Milieu = 110. On n'achète que si le prix est retracé **sous 110** (discount) ; acheter à 116 (premium) est interdit — trop cher, mauvais rapport risque/rendement.

### 1.13 OTE — Optimal Trade Entry
**Idée.** Affine le discount : on vise les retracements profonds **0,62 et 0,819** du Fibonacci. Retracements courants utilisés : **38,2 % / 50 % / 61,8 % / 78,6 %**.

**Exemple.** Sur l'impulsion 100→120, la zone OTE se situe vers **112,4** (62 %) à **116,4** en profondeur inverse ; concrètement on attend que le prix retombe autour de **112–113** (retracement 0,62) pour acheter, plutôt que d'entrer trop haut.

### 1.14 AMD / Power of 3 (comment naît une bougie)
**Idée.** Toute grande bougie/journée se forme en 3 temps :
- **A**ccumulation : un range où les positions se construisent (souvent session asiatique).
- **M**anipulation : une mèche / faux mouvement qui piège (le sweep).
- **D**istribution : le vrai mouvement, dans le sens opposé à la manipulation.

**Exemple.** La nuit, le prix range entre 108 et 110 (Accumulation). À l'ouverture de Londres, il plonge à 107 d'une mèche (Manipulation, ramassage des stops), puis monte franchement à 115 (Distribution). C'est le schéma d'une bougie journalière haussière classique.

### 1.15 La méthode opérationnelle : multi-timeframe top-down
**Idée (le cœur pratique de tout le SMC).**
1. **Biais + zone** sur le gros TF (H4 ou D1) via la structure.
2. On **descend** en TF inférieur (M15 → M1) une fois le prix **entré dans la zone**.
3. On attend une **confirmation** : un **CHoCH avec displacement** à l'intérieur de la zone, qui crée une **sous-zone imbriquée**.
4. On entre sur cette sous-zone avec un **stop très serré** → gros rapport risque/rendement.

**Correspondances de timeframes :** structure M15 → entrée M1 ; H4 → M15 (ou H4→H1→M5/M1) ; D1 → H1. **Ne jamais sauter H1→M15** (trop proche, pas assez de détails).

**Règle transversale absolue :** on **n'anticipe jamais** une cassure. On attend que le prix **pénètre bien** la zone et donne sa confirmation. Le take-profit vise l'**obstacle le plus proche**, sans exagérer.

**Exemple complet.** H4 : structure haussière, order block de demande à 1,0800–1,0810. Le prix redescend et **touche** 1,0810. On passe en M15 : on voit une petite structure baissière en train de mourir. Un **CHoCH haussier M15 avec displacement** apparaît à 1,0808 → on entre en M1 sur la sous-zone à 1,0806, stop à 1,0798 (sous la distal H4), objectif = premier obstacle à 1,0850.

---

## 2. Comment ENTRER — setups précis, alignement multi-timeframe, confirmations

**Conviction centrale des 28 formations : une entrée n'est valide que si plusieurs informations indépendantes pointent dans le même sens.** L'ordre d'analyse est **immuable** : direction (gros TF) → zone/niveau → déclencheur/confirmation (petit TF).

### 2.1 Les deux grandes écoles, même squelette

**École Ichimoku / DayTrader Pro (Alti) — la méthode « des 3 UT ».**
- **UT0** = l'unité de **trading** (la seule où on ouvre/ferme).
- **UT+1** = **visibilité** (supports/résistances).
- **UT+2** = **tendance de fond**.
On classe la force du signal selon le nombre d'UT alignées : **faiblement / moyennement / fortement marquée**. Le meilleur setup = les **3 UT convergentes** (« trade de l'espace »).

Trois configurations chiffrées :
| Config | UT0 / UT+1 / UT+2 | Pour qui |
|---|---|---|
| Intraday rapide | **M15 / H1 / H4** | Débutant (moins de faux signaux) |
| Scalping | **M5 / M15 / H1** | Intermédiaire |
| Scalping gourmand | **M1 / M5 / M15** | Le plus technique/stressant |

**École SMC/ICT (Roland) — les « 3 piliers ».**
1. **Structure** (donne le biais : BOS/CHoCH).
2. **Zone** d'attaque (order block, cherchée sur le même TF que la structure).
3. **Confirmation** (obligatoire, en TF inférieur).

### 2.2 Le déclencheur mécanique, précisément

**Ichimoku (paramètres 9/26/52, JAMAIS modifiés) — entrée LONG :**
- clôture **au-dessus du sommet du nuage** (prix hors du nuage) ET
- **nuage haussier** (SSA > SSB) ET
- la clôture **franchit la Kijun** à la hausse **à la clôture** de bougie ET
- **Tenkan déjà cassée** (ou cassée en même temps), pente Tenkan ≥ 0.
- **Signal renforcé** si **une seule bougie** casse Kijun **ET** Tenkan.
- SHORT = miroir strict.

**SMC — entrée :** le prix pénètre bien la zone HTF → on descend d'UT → **CHoCH avec le corps de bougie (displacement)** → entrée sur la sous-zone imbriquée, stop serré.

### 2.3 Le consensus le plus fort (toutes écoles, y compris chartisme classique et moyennes mobiles)
1. **Top-down obligatoire** : commencer par les grandes UT, descendre ensuite. « Le M1 seul ne veut rien dire. »
2. **Toujours dans le sens de la tendance de fond.**
3. **Convergence/confluence** exigée (chandeliers + chartisme + S/R + indicateur pour Alti ; structure + zone + confirmation pour SMC).
4. **Attendre la clôture de bougie** — ne jamais anticiper sur bougie active.
5. **Cassure avec le corps**, pas la mèche.
6. Une figure/cassure ne compte **que sur un niveau technique** (support, résistance, pivot, droite de tendance), **jamais en plein milieu**.
7. Le **meilleur setup** naît quand **toutes les UT s'alignent** (« trade de l'espace » / « réalignement total »).
8. **Confirmation/entrée sur l'UT la plus courte** (stop serré, gros R:R).
9. **Se donner le droit de NE PAS trader** : « ne pas trader, c'est trader encore mieux. »
10. Le **premier** signal après un range/écart est peu fiable → privilégier le **2ᵉ ou 3ᵉ** (effet élastique Ichimoku).

### 2.4 Les confirmations concrètes (au choix, selon l'école)
- **Chandeliers de retournement** (marteau, pendu, étoile filante, avalement, doji) — **uniquement sur** un support/résistance/pivot/droite de tendance, **jamais en plein milieu** ; SL sous la mèche du marteau.
- **Cassure Kijun/Tenkan** (Ichimoku).
- **CHoCH avec displacement** (SMC).
- **Croisement MM50/MM200 filtré par la MM200** (Alti 1) : ACHAT si clôture > MM50 **et** prix > MM200 ; VENTE si clôture < MM50 **et** prix < MM200 ; **ignorer tout croisement MM50 contraire à la MM200**.
- **Divergence RSI** (21 périodes, calcul **OHLC4**, en **H4**) validée par une casse de structure.
- **Breakout + throwback** (retour tester le niveau cassé).

**Règle sur toutes les confirmations : elles doivent être PROCHES de la zone**, sinon le stop devient trop large et le R:R est détruit.

### 2.5 Setups nommés utiles
- **Setup « trois méthodes » (continuation)** : une grande bougie de tendance + **3 petites bougies** de correction + une **4ᵉ bougie** qui clôture au-dessus des 3 petites **ET** du 1ᵉʳ chandelier ; valide avec volume / pullback sur droite de tendance.
- **Stratégie retournement (day trading rentable)** : **divergence RSI 21/OHLC4 en H4** → validée par **cassure du dernier creux/pic** → tracer les zones → **éliminer par Fibonacci toutes les zones sous 50 %** → confirmation proche de la zone → **R:R fixe 1:3, PAS de break-even**.

### 2.6 Entrée autour des news
Ne rien faire avant. **Attendre** après la publication : 2-3 min (Alti bootcamp), 5-15 min (Ichimoku), 30 min après l'open pour les indices US. Regarder **M5/M15** (pas M1), puis entrer **seulement** si un signal clair suit la tendance en place.

### 2.7 Filtre horaire
Fenêtres dynamiques **9h-12h et 14h-18h** (Ichimoku) ; **killzones ICT** en heure de New York : **London 3h-4h**, **NY AM 10h-11h**, **NY PM 14h-15h** ; le **chevauchement Londres/NY** donne les plus gros mouvements.

---

## 3. Comment SORTIR & gérer le trade

**Principe fondateur : la sortie se décide AVANT d'entrer, jamais sous le coup de l'émotion.**

### 3.1 Le stop-loss (SL) — obligatoire, structurel
- **Sur chaque trade, sans exception.**
- Placé sur un **niveau technique d'invalidation**, **jamais** un nombre de pips fixe, **jamais** collé à l'entrée.
- Haussier : **sous le dernier creux**. Baissier : **au-dessus du dernier pic**.
- **Alti (achat)** : SL sous la bougie de cassure, sous la Tenkan, ou sous le dernier creux (« placement idéal »).
- **SMC** : SL **juste au-delà de la distal line** de la zone d'attaque. **Jamais sur la ligne exacte cassée** (Kijun ou niveau) : le pullback la reteste dans **80-90 %** des cas et te sortirait pour rien.
- **Piège** : SL trop serré = sorti par une mèche sur un bon trade ; SL trop large = perte excessive. Solution SMC : **affiner la zone** (descendre de TF) pour la rendre petite → resserrer le SL **sans** le coller au prix, et gonfler le R:R.

### 3.2 Le take-profit (TP) — sur un obstacle, jamais au hasard
- Toujours sur un **niveau technique** : pivots (S1/S2/S3, R1/R2/R3), derniers plus-hauts, chiffres ronds, zones de liquidité, bornes de range, objectifs de figures.
- **Consensus SMC/ICT** : les niveaux visés sont des **obstacles** où le prix rebondit → prendre le profit **avant** le niveau, **jamais anticiper sa cassure**, jamais viser la liquidité opposée la plus lointaine.
- **Objectifs de figures** : triangle = **hauteur de la base reportée** depuis la cassure ; ETE (épaule-tête-épaule) = **hauteur tête→ligne de cou reportée** (exemple US30 : **SL 16 pts, gain 72 pts**).

### 3.3 Le break-even (BE) — sécuriser sans étouffer
- Technique : **remonter le SL au prix d'entrée** (légèrement au-delà pour couvrir spread/frais) une fois le trade avancé.
- **Déclenchement** : quand le gain latent ≥ distance (entrée ↔ SL initial) = **1R**.
- **Erreur à éviter, martelée** : ne **PAS** le faire trop tôt (pas à +5-6 points) — le prix revient souvent tester l'entrée avant de repartir.
- **Exception range** : plusieurs formations **interdisent** le BE en range (le prix revient sur la moitié et sort).
- **Divergence** : la stratégie retournement/divergence RSI (Alti, vidéo 2) **interdit tout BE** (« laisser SL ou TP être touché »).

### 3.4 Le trailing stop — suivre sans jamais reculer
- **Uniquement dans le sens du profit**, **jamais élargir** le SL.
- **Validation stricte du swing** : ne déplacer le SL sous un nouveau creux **que lorsque ce creux a cassé le pic précédent** (sinon on ne bouge pas, sous peine d'être sorti sur un simple retournement).
- Trailer sur les **creux/pics valides et zones**, **PAS sur les imbalances** (trop serré).

### 3.5 La sortie partielle — deux temps
- **70 % au 1ᵉʳ objectif / 30 % laissé courir**, ou **50 %/50 %**.
- Bénéfice psychologique explicite : sécuriser 70 % rend le trade **non-perdant**, ce qui permet de laisser courir sereinement.
- **ICT** : clôtures partielles **dès 1:1 et 1:2** (plusieurs partiels par trade).
- Non obligatoire : si on estime être en **fin de tendance** dès le 1ᵉʳ signal, tout sortir.

### 3.6 Sortie sur signal / structure (« laisser courir »)
Deux logiques :
1. **Cassure inverse de la droite d'entrée** : entré sur cassure Kijun → sortie sur **cassure inverse de la Kijun** (à la clôture) ; **jamais** sur une simple cassure Tenkan (= correction). Taux de réussite annoncé de l'astuce ≈ **70 %**.
2. **Invalidation de structure** : sortie du biseau, cassure de l'oblique porteuse — **même en gain**.

### 3.7 Techniques chiffrées de sortie
- **Pivots comme paliers** : à l'atteinte de S1, attendre la clôture ; clôture sous S1 → viser S2 ; sous S2 → viser S3 (symétrique à l'achat).
- **Scalping M1 Ichimoku** : objectif **15-20 points/trade**, stop **≈ 10 points** sur DAX.
- **Astuce clôture sur résistance** : si la bougie clôture **en dessous** de la résistance → sortir ; si **au-delà** → remonter le SL au dernier plus-bas et attendre la bougie suivante.
- **Range (Alti)** : TP juste **sous** la borne haute (achat) / **au-dessus** de la borne basse (vente), ou à la **moitié** du range ; SL juste sous/au-dessus de la borne ; **pas de break-even**.

### 3.8 Le garde-fou anti-catastrophe
**Ne JAMAIS déplacer le SL pour « rattraper » une perte.** L'éloigner pour laisser une chance à un trade perdant est la **cause n°1** des grosses pertes (−35/−40 points dans les exemples). C'est le garde-fou anti-martingale.

---

## 4. La GESTION DU RISQUE — le cœur

**Pourquoi c'est LE pilier :** personne n'a 100 % de trades gagnants. Le rôle du money management n'est pas d'éviter les pertes (impossible) mais de les **maîtriser** via des règles fixées **à l'avance**. Le capital est **l'outil de travail** : sans capital, pas de gain.

### 4.1 Le risque par trade
- **0,5 % à 2 % du capital**, **1 % recommandé** pour débuter.
- **Ne jamais dépasser 3 %** (5 % = zone rouge, hors money management).
- **Au-delà de ~2000 $** de capital : descendre à **0,5 % max** ; réduire encore sur 50k-100k.
- **Se raisonne en % du capital**, jamais en montant absolu.

### 4.2 Le concept de « munitions » (SMC) — le calcul de survie
- **0,5 %/position = ~200 tentatives** avant de cramer le compte.
- **1 %/position = ~100 tentatives.**
- À **2 %/jour**, il faut **plus de 100 sessions perdantes d'affilée** pour perdre 90 % du capital. Une « série noire » réaliste de **4-5 pertes** ne coûte que **8-10 %** → la ruine par malchance est quasi impossible si le risque est plafonné.

### 4.3 La taille de position (sizing) — la formule
Elle dérive **mécaniquement** de 3 facteurs : **capital**, **% de risque**, **distance du stop**.

```
Nombre d'unités = (Capital × % risque) / |Prix d'entrée − Prix stop|

ou (forex)

Lot = Montant à risquer / SL en pips / Valeur d'un pip
```

**Table standard :** 1 lot = **100 000 unités** ; mini = **10 000** ; micro = **1000**. **1 pip = 10 unités** de la devise de contrepartie — **exception JPY : 1000**.

**Exemple 1.** Capital **2000 $**, risque **2 % = 40 $**, SL **19 pips** → 40 / 19 / 10 = **0,21 lot**.
**Exemple 2.** Capital **1000 $**, risque **1 % = 10 $**, SL **10 points** → 1 point = 1 $ → **1 mini-lot**.

### 4.4 Le rapport rendement/risque (R:R)
- **Minimum 1,5:1**, **idéal 2:1 à 3:1** (école classique Alti/Indices).
- **SMC/ICT** : visent **1:5 à 1:100** via entrées serrées multi-TF **mais** avec **clôtures partielles dès 1:1 / 1:2**.
- **Roland** : minimum recommandé **1:3** ; setups sniper M1 jusqu'à **1:10–1:30**.

### 4.5 Les garde-fous de session et de mois
- **Perte journalière max** : arrêt de session à **−2 %** (limite haute **−3 %**).
- **Arrêt après 3 trades perdants consécutifs** (paramétrable 3 à 8 selon la confiance du jour).
- **Exposition mensuelle plafonnée à 5-10 % max** (10 % déjà trop sur gros capital). Ex : 10 %/mois à 0,5 %/position = **20 positions/mois**.
- **Après +10 % ou +20 % dans le mois** : arrêter ou **réduire** le risque (0,5 % → 0,25 %).

### 4.6 Le contre-intuitif à retenir
**Après une série de gains, on RÉDUIT le risque, on ne l'augmente pas.** L'excès de confiance est un piège mortel. (Divergence : les modules compounding disent au contraire de réinvestir 100 % — arbitrage protection vs croissance, voir §8.)

### 4.7 Drawdown et compounding
- Le **drawdown** se mesure sur le **flottant** (positions en cours), pas seulement sur le réalisé. Une position **sans stop** autorise implicitement un DD jusqu'à **−100 %**.
- **Compounding** (réinvestir 100 % des gains) : **1 %/mois = 12,68 %/an** (1000 € → ~1126 €, vs Livret A 2016 = 0,75 %). **1 %/jour composé ≈ ×12/an** — mais **avertissement honnête** : calcul théorique, pas la réalité. Les projections > 1000 %/an sont irréalistes.

### 4.8 Transition démo → réel
Commencer au **lot minimum** (10 cts/point) puis **20, 30, 50 cts** jusqu'à **1 €/point**. **Régler la démo au VRAI capital futur** (ex. 1000 €, **pas** 50 000) pour ressentir la vraie pression.

---

## 5. PSYCHOLOGIE, routine & plan de trading

**Thèse unique et martelée : le mental prime sur la stratégie.** Formule Alti verbatim : **« 80 % des résultats viennent de la psychologie, 20 % de la stratégie / money management / trade management. »** Preuve avancée partout : la **même** stratégie confiée à des dizaines de traders donne des résultats **totalement** différents. Mental Gagnant : **99 % des traders** négligent le pilier psychologique — « le vrai problème du trader, c'est lui-même ». Roland (SMC) dit la même chose autrement : « ce qui fait un trader n'est pas la stratégie mais la **discipline**. »

### 5.1 Les 3 outils indispensables
1. **Le plan de trading** — une trame **écrite**, suivie **avant** d'ouvrir/fermer, qui agit comme un « policier » et élimine l'impulsivité. Structuré (DTP) en **5 parties** : routine pré-séance / money management / stratégie / règles d'ouverture / règles de clôture.
2. **Le journal de trading** — **obligatoire quel que soit le compte**. Sert à comprendre **pourquoi** on gagne (répéter) et **pourquoi** on perd (corriger). Version avancée : comparer deux lignes, **résultat réel** vs **résultat si le plan avait été respecté** — l'écart **mesure le coût des émotions**.
3. **La routine pré-session** — tendance de fond + supports/résistances + calendrier économique + **son propre état** (sommeil, fatigue) + décider si c'est un bon moment (« ne pas trader, c'est trader aussi »).

### 5.2 Le mantra : « trader comme un robot »
Une fois les conditions réunies : exécuter **mécaniquement**, sans hésitation ni émotion, **toujours** la même stratégie de la même façon.

### 5.3 Le socle théorique (Mental Gagnant)
- **Finance comportementale** : Kahneman & Tversky **1979**, aversion aux pertes (une perte fait ~2× plus mal qu'un gain équivalent ne fait plaisir), **Nobel 2002**.
- **Modèle des 4 cerveaux** : reptilien / paléo-limbique / néo-limbique / **préfrontal**. Il faut faire travailler le **préfrontal rationnel** contre le **reptilien émotionnel**.

### 5.4 Les biais dangereux (identifiés partout)
Excès de confiance (après une série gagnante → augmenter l'exposition → autodestruction), impatience, peur/stress, euphorie/cupidité, colère (vouloir « se refaire »), biais du gain fixe (couper les gains trop tôt), biais de récence (le trade précédent influence le suivant).

### 5.5 La discipline en règles concrètes
- **Session : 1h30 grand maximum** recommandé (**3h absolu**) ; certaines journées **10-15-20 min** suffisent.
- **Arrêt après 3 trades perdants** consécutifs (fourchette 3 à 8 selon confiance).
- **Arrêt dès l'objectif journalier atteint** (ex. 20 points / 1 %) — anti over-trading.
- **Spécialisation sur 2-3 actifs maximum** — ne pas s'éparpiller « sur 36 000 actifs ».
- **Accepter les pertes** comme normales ; « on ne juge jamais une stratégie sur un seul trade » (analogie de la boxe).
- **Patience (« mode sniper ») et humilité** (« on ne peut pas prédire le marché ») = clés de la longévité.

### 5.6 Les outils anti-stress (Mental Gagnant)
- **Respiration 4-7-8** : inspirer **4s** par le nez, bloquer **7s**, expirer **8s** par la bouche, répéter 3-4 fois.
- **Technique des 5 secondes** : se donner 5 secondes pour trancher une décision bloquée (après vérif que le trade est dans le plan).
- **Méditation 10 min/jour** (Petit Bambou, Namatata) ; couper téléphone/Facebook pendant la session.

### 5.7 Le journal, en pratique
Jusqu'à **20 trades/jour** répertoriés, remplir en **< 10 min/séance**, ne remplir que les cellules blanches ; noter **FOMO oui/non**, **Why Win**, **Why Loss + Solution**.

### 5.8 L'« étoile du trader rentable »
Modèle à **3 dimensions** notées de **niveau 1 à 5** : (1) **% de trades gagnants**, (2) **ratio profit/perte**, (3) **régularité**. DTP vise **niveau 3** ; cibles **niveau 4-5 = ≥ 70 % de trades gagnants et ratio 2,3:1**.

### 5.9 Cadre temporel démo → réel
- Rester rentable en démo **3 à 6 mois** idéalement (Mental Gagnant : ne pas dépasser 6 mois ; DTP étape 5 : 2 semaines à 2 mois).
- Passer au réel **seulement à > 60 % de trades gagnants** (DTP étape 5).
- **Réviser le plan** 1×/semaine ou toutes les 2 semaines ; sinon **ne pas y toucher** une fois la bonne config trouvée.
- **Écrire ses objectifs** sur papier (3 à 6 mois) : « ce qui est clair et noté se réalise plus facilement ».

---

## 6. Spécificités INDICES / sessions / macro

### 6.1 Qu'est-ce qu'un indice, et comment on le trade
Un indice = un actif calculé à partir d'un **panier d'actions** représentant un marché/secteur. **On ne l'achète jamais en direct** ; on passe par des **produits dérivés** :
- **Futures** : **10 $/point**, contrat **indivisible**, gros capital (**~10 000 €**).
- **Options** : bon marché mais complexes.
- **CFD** : fractionnables **dès 0,1 €/point**, compte ouvrable **dès 50-100 €** → **idéal débutant**.

> Point-clé : le **mode de calcul** (capitalisation vs cours) n'a **aucun** impact sur la façon de trader. Les indices se travaillent très bien en analyse technique.

### 6.2 Les indices majeurs
| Indice | Code | Zone | Repère |
|---|---|---|---|
| CAC 40 | FRA40 / K40 | France | ~5000 pts |
| DAX | GER30 | Allemagne | ~12000 pts |
| Dow Jones | US30 | USA | 30 sociétés |
| S&P 500 | — | USA | 500 sociétés (indice US phare) |
| Nasdaq 100 | — | USA | 100 tech |
| EuroStoxx 50 | — | Zone euro | 50 sociétés, ~3500 pts |
| FTSE | UK100 | UK | — |
| Nikkei 225 | — | Japon | — |

### 6.3 Volatilité & corrélation
- **Volatilité journalière typique : 1 à 2 %.**
- **CAC 40 = « l'escargot »** : peu volatil (~**15-20 pts/mouvement**), **gaps importants** → **déconseillé par Alti** pour le day trading.
- **DAX = ~2× plus volatil** (**30-35 voire 40 pts/mouvement**), « propre » sur les niveaux → **préféré des scalpeurs**.
- **EuroStoxx 50** = calme → swing/long terme.
- **Tous les indices sont fortement corrélés.** Les **indices US (S&P 500 + Dow Jones) sont les leaders mondiaux** qui « donnent le ton ».
- **Mesures de volatilité citées** : S&P500 **388 pts**, Dow Jones **325 pts**, Nasdaq **131 pts**, CAC40 **50 pts**.

### 6.4 Le VIX (« indice de la peur »)
Volatilité implicite du S&P 500, **inversement corrélé** aux indices actions :
- **10-20 = calme** ; **20-30 = nerveux/tensions** ; **> 30 = crise/krach** (rare).
- Pics historiques : **96 (2008)**, **~40 (dette grecque 2010)**, **50 (krach chinois 2015)**.

### 6.5 Sessions — trader quand il y a du volume
- **Alti** : plage **9h-18h**, plus dynamique sur le **chevauchement bourses européennes/Londres + ouverture New York** ; zones creuses = **midi** et **après 18h**.
- **Killzones SMC/ICT (heure NY)** : Asiatique **20h-01h**, London **3h-4h**, NY forex **7h-10h**, **NY AM 10h-11h**, **NY PM 14h-15h** ; indices US **à partir de 8h30** (attendre 30 min après l'open de 8h).
- **Sessions en GMT** : Sydney **21h-6h**, Tokyo **0h-9h**, Londres **7h-16h**, New York **12h-21h** ; **meilleur créneau = overlap Londres/NY (12h-16h GMT)**.
- **Session par actif** : indices US (Nasdaq/S&P500) = session **New York 13h-22h UTC+1** ; EURUSD = **Londres + overlap NY**.
- **Euronext** : préouverture **7h15-9h**, première exécution **9h01**, séance continue **9h01-17h30**, **fixing de clôture 17h35**, lundi→vendredi.
- **La session n'est cruciale qu'en intraday/scalping**, pas en swing.

### 6.6 News & macro
- Un indice reflète l'économie de sa zone → il **réagit fortement** aux news (PIB, IPC, chômage, taux Fed/BCE, PMI).
- **PMI : < 50 = contraction/baisse, > 50 = expansion/hausse.**
- **Règle quasi unanime : NE PAS trader juste avant une news importante** (c'est du 50/50).
- **Calendrier** : investing.com ou ForexFactory ; **filtrer par pays de l'indice** et ne garder que les news à **fort impact (3 étoiles / rouge**, éventuellement orange).
- **Ne pas garder de position en news** sur un capital important (slippage, spreads observés jusqu'à **15 points**) ; utiliser éventuellement un **sous-compte de 500-1000 $**.

### 6.7 Coûts (spreads)
CAC40 **~1 point**, DAX **~1 point**, Dow Jones **~2 points** ; **rejeter un broker au-delà** (ex. 4 points = trop cher).

### 6.8 Fuseau horaire — piège classique
Graphiques par défaut en **UTC** ; **France = UTC+1** (ajouter 1h) ; **SMC/ICT règlent TradingView en heure de New York (UTC-4)**. Vérifier toujours le fuseau avant de lire un horaire de killzone.

---

## 7. Investissement long-terme (modules ALTI)

Les modules opposent le **day trading** (court terme, Ichimoku) au **swing / investissement long terme** : faire croître un **patrimoine sur des années** plutôt que grappiller des points par jour. **Unité de temps : le JOURNALIER** (jugé « la seule vraie valable » en swing). Deux approches cohabitent.

### 7.1 Approche 1 — Fondamentale + allocation couverte (BONUS BOOT CAMP)
**Postulat** : on **ne peut pas prédire** les marchés (exemple : décembre 2018 annoncé comme crise, or le T1 2019 fut le meilleur depuis 21 ans). On met l'ego de côté et on construit une stratégie **intemporelle** :

- **Allocation fixe : 50 % actions US** (potentiel haussier, marchés les plus rentables historiquement) / **50 % obligations d'État US long terme** (couverture), **rééquilibrée une seule fois/an au 1ᵉʳ janvier**.
- **Justification centrale (statistique INSEE)** : retirer les **40 meilleures journées sur 20 ans** (soit **2 jours/an**) fait chuter le CAC 40 de **10,01 %/an à 1,6 %/an**. Donc **~90 % de la performance se fait sur ~2 jours imprévisibles** → obligation d'être **investi en permanence** ET **couvert en permanence** (les obligations montent quand les actions chutent).
- **Sélection value** — un « entonnoir » de **9 filtres** (2 détaillés) : (1) appartenance au **S&P 500** (liste datée de **moins d'un mois**) ; (2) ratio **Book/Market = (Actifs − Dettes) / (Nb actions × cours)**. Un **B/M élevé = action sous-évaluée**. On garde les B/M les plus élevés → **10-12 entreprises**, **~1 rotation/mois** pour minimiser les frais. **Aucune analyse graphique.**
- **Dividendes** : **pas** un critère (les GAFA n'en versent pas malgré d'énormes bénéfices).
- **Crypto** : déconseillée (spéculation pure), tout en concédant « une petite partie pour ne pas rater ».
- **Rendement revendiqué** : **> 20 %/an en moyenne depuis 2006** (value).

**Preuves de robustesse du 50/50 :**
- **2008** : S&P **−38 %** / obligations **+34 %** → 50/50 **≈ −4 %**.
- **2013** : S&P **+29,6 %** / obligations **−13 %** → 50/50 **≈ +15 %**.
- **Déc. 2018** : portefeuille couvert **+8 %** sur l'année.

### 7.2 Approche 2 — Technique pure (BOOSTER MON PATRIMOINE, ALTI 3)
Même horizon (swing, **journalier**), mais on ne trade **que la tendance haussière** :
- Acheter quand **MM50 > MM200** + **pente MM50 haussière** + **prix au-dessus de la MM200**.
- **Astuce visuelle** : remplissage **vert/rouge** sous la MM200 pour lire la tendance d'un coup d'œil.
- **Sortie** à la **cassure de la MM50**.
- **Pas d'obligations** (100 % actions haussières).
- **Accélérateur : la pyramidalisation** — empiler jusqu'à **~5 positions** sur le même titre, **uniquement** si la précédente est déjà **sécurisée au break-even**, en remontant les stops des positions antérieures.

### 7.3 Le pilier commun (les deux approches + presque toutes les formations)
- **Compounding** : réinvestir 100 % des gains. **1 %/mois = ~12,68 %/an** (1000 € → ~1126 €).
- **Toujours dans le sens de la tendance de fond haussière** ; jamais à contre-tendance.
- **Diversification** : jamais une seule action, **~10-12** en portefeuille.
- **Minimiser les frais** : banque physique **~10 €/ordre** (20 € l'aller-retour) vs banque en ligne type **Boursorama 1,99 €/ordre → réduction ~80 %**.
- **Enveloppes fiscales** : **PEA** d'abord (plafond **150 000 €**, **1 seul par personne**, exonération conditionnée à **aucun retrait pendant 5 ans** — retrait avant 5 ans = clôture automatique), puis **CTO** pour la flexibilité.
- **Money management identique au day trading** : stop-loss systématique, **1-2 %** de risque par position, break-even dès que le prix a parcouru la distance entrée-stop.
- **Comparer sa performance au marché (S&P 500)**, raisonner en **bilan annuel**.
- **Sortir 2/3** de la position à l'objectif (dernier plus-haut / chiffre rond) et **laisser courir 1/3**.
- **Rester investi en permanence** : sortir totalement = risquer de rater les **~2 journées annuelles** qui font ~90 % de la performance.

---

## 8. Le consensus fort (ce que TOUTES répètent) vs les divergences

### 8.1 Le consensus — le socle non négociable
1. **Le marché est imprévisible** → stratégies mécaniques, pas de prédiction.
2. **Le biais vient de la STRUCTURE** (Dow : pics/creux, BOS, CHoCH), jamais d'une intuition ni (pour Roland) de la liquidité.
3. **BOS = continuation, CHoCH = retournement** (universel).
4. **Toujours dans le sens de la tendance de fond**, jamais à contre-tendance.
5. **Analyse top-down** : gros TF puis petit TF, jamais l'inverse.
6. **Convergence/confluence** obligatoire avant toute entrée — jamais un seul signal.
7. **Cassure avec le CORPS** (displacement), pas la mèche — car **> 80 %** des bougies ont des mèches des deux côtés.
8. **Attendre la clôture** de bougie ; ne jamais anticiper.
9. Une figure/cassure ne compte **que sur un niveau technique**, jamais en plein milieu.
10. **Stop-loss obligatoire**, sur un niveau d'**invalidation**, jamais collé au prix ni arbitraire.
11. **Ne jamais éloigner un stop** pour rattraper une perte (garde-fou anti-martingale).
12. **Risque 0,5-2 % par trade**, cible **1 %** ; le sizing dérive de capital + % + distance du stop.
13. **La gestion du risque / le mental priment sur la stratégie** (**80/20**).
14. **Viser la régularité** (1 %/jour), pas le gros coup.
15. **Journal + plan de trading écrits** = indispensables.
16. **Se donner le droit de ne pas trader.**
17. **Ne pas trader juste avant une news** importante ; consulter un calendrier (investing.com / ForexFactory).
18. **TP sur un obstacle/niveau technique**, jamais au hasard ; **partiels** (70/30 ou 50/50) largement enseignés.

### 8.2 Les divergences — là où les formations se contredisent (à trancher soi-même)

| Sujet | Camp A | Camp B |
|---|---|---|
| **Rôle de la liquidité pour le biais** | **ICT** : le *Draw on Liquidity* définit le biais ET le TP (base de la méthode) | **Roland (SMC p2-5)** : la liquidité est **partout**, invisible sur CFD, **non anticipable** → biais par la **structure seule**, liquidité = simple **obstacle** |
| **R:R cible** | **Alti/Indices** : plafonner à **1:2 (max 1:3)** pour un haut taux de réussite et une psychologie tranquille | **SMC/ICT** : viser **1:5 à 1:100** via entrées serrées multi-TF |
| **Gros R:R vs partiels** | Setups **sniper M1** : stops **1-2 pips** pour afficher **1:10–1:30** | Une formation SMC **critique** cette course comme **non viable**, préfère la méthode **ICT** (sécuriser dès 1:1 / 1:2) |
| **Stop-loss** | Setups sniper : **stop très serré** | **Gestion du risque + Formation complète** : **« ne jamais serrer le stop »** (stop **large et structurel**) |
| **Break-even** | La plupart le **recommandent** (sécurisation psychologique) + trailing | **Stratégie divergence RSI H4** : **interdit tout BE** (« laisser SL ou TP être touché ») |
| **Break-even en range** | Recommandé **en tendance** | **Interdit en range** (le prix revient sur la moitié et sort) |
| **Confirmation avant entrée** | SMC « grand public » : **toujours** une confirmation LTF | **Roland** : ses **meilleures entrées sniper** ont été prises **SANS** confirmation quand le biais est très clair — la confirmation **serre le stop** et fait prendre des SL même quand le prix va dans le bon sens → parfois **entrée directe** |
| **Moyennes mobiles vs Ichimoku** | **Alti 1** : MM50/MM200 (croisement filtré) | **DTP** : **rejette** les MM au profit de la **Kijun** (paliers vs pas de paliers) |
| **Nombre d'UT** | **DTP** : **3 UT fixes** | **SMC** : « détails nécessaires », TF **variable** selon le cas, non standardisable |
| **1ᵉʳ signal** | **Ichimoku** : le 1ᵉʳ est souvent faux (effet élastique) → prendre le **2ᵉ ou 3ᵉ** | **SMC** : on veut la **1ʳᵉ impulsion** après la casse de structure (les retests suivants sont moins probables) |
| **Wyckoff / accumulation-distribution** | Utilisés par certains | **Roland** : rejette/simplifie en un simple **« RANGE »** (imprévisible avant cassure) ; inutile d'apprendre spring/UTAD |
| **Liquidité interne/externe (IRL/ERL)** | Enseignée par **ICT** | **Roland** : **l'abandonner** (récursive, on finit par tout voir comme interne) au profit de la seule définition du **RANGE** |
| **SMC vs ICT** | Le SMC se présente comme une méthode à part | **Roland (p5)** : le SMC n'est qu'un **« rebranding »** de l'ICT (lui-même du chartisme renommé) ; l'ICT part **toujours** du biais daily/weekly, le SMC va directement chercher des zones en M15/M1 |
| **Mèche vs corps (tracer zones/Fibonacci)** | **Corps/clôture** : conservateur, respecté par tous les brokers | **Mèche** : ne pas rater le signal — **débat non tranché** |
| **Order flow institutionnel** | **SMC** : fondement (« trader comme les institutions ») | **Roland** : **non observable** sur graphique bougie → se concentrer sur ce qu'on peut lire (zones, structure) |
| **Laisser courir vs prendre vite** | **Ichimoku** : laisser courir jusqu'à la cassure inverse de la Kijun | **ICT / Gestion du risque** : « ramasser et dégager rapidement » (petit R:R = haut taux de réussite) |
| **Modulation du risque selon la confiance** | Certaines : **1-1,5 %** en tendance forte, **0,3-0,5 %** en range/divergence | **SMC** : **même risque pour tous** les setups (« il n'y a pas de meilleur setup ») |
| **Après une série de gains** | Modules **compounding** : réinvestir **100 %** | **Gestion du risque + SMC** : **RÉDUIRE** le risque (protection vs croissance) |
| **Sélection long terme** | **BONUS** : **fondamentale pure** (B/M, S&P 500, aucun graphique) + couverture 50/50 obligations | **BOOSTER** : **technique pure** (MM50/MM200 journalier), **100 % actions**, pyramidalisation |
| **Exploiter les news** | **Alti** : entrer 2-3 min après si un signal suit la tendance | **Indices** : très difficile (bonne nouvelle ≠ hausse), rester dehors — **SMC** : straddle **seulement** sur un sous-compte « à perdre » |
| **Durée en démo** | Alti formateur : 6 mois vécus, recommande **1-3 mois** ; Mental Gagnant : **3-6 mois max** | **DTP étape 5** : **2 semaines à 2 mois** — fourchettes non alignées |
| **Premium/Discount** | Central pour l'entrée (seuil 50 %) | Le **breaker block ICT** accepte un retracement de **23 %** (contradiction relevée par Roland) ; certains jugent premium/discount **« peu utile et embrouillant »** |

### 8.3 Comment lire ces divergences
Elles ne s'annulent pas : elles délimitent des **styles cohérents**. Schématiquement :
- **Style « haute fréquence / gros R:R »** (sniper M1, stops serrés, viser 1:10+) : maximise le gain par trade mais exige une exécution parfaite et une psychologie de fer.
- **Style « haut taux de réussite »** (ICT partiels, R:R 1:1–1:2, stop large) : plus de trades gagnants, psychologie tranquille, gain par trade plus modeste.
- **Style « swing/patrimoine »** (journalier, MM50/200 ou value + couverture) : peu d'actions, horizon années, compounding.

**Le vrai consensus derrière les contradictions** : peu importe le curseur choisi, **on ne déroge jamais** au socle (§8.1) — structure pour le biais, confluence, stop d'invalidation obligatoire, risque plafonné, discipline écrite. Le reste (R:R, BE, confirmation, serrer ou non le stop) est un **réglage** à fixer **une fois pour toutes** dans son plan, puis à **tester en démo** avant de juger.