# FORMATION COMPLÈTE SMC / ICT — Manuel exhaustif

> **Source.** Formation « FORMATION COMPLÈTE SMC ICT » par **Roland Trading**, 10 épisodes vidéo, 6.6 h d'audio, transcrites intégralement (10/10 vidéos, Whisper small, faster-whisper CPU int8, fr).
> **Fil conducteur de l'auteur.** Organiser les concepts épars du SMC/ICT dans **une méthodologie fluide et cohérente**, viser des **stratégies simples et efficaces** (pas la complexité), et bâtir un processus décisionnel qui va du **biais** (le plus important) jusqu'à l'**entrée** et la **gestion du trade**.
>
> *« La simplicité est très importante en trading. Ce n'est pas la complexité qui marche souvent… les stratégies simples marchent très souvent. »*
>
> *« Une stratégie de trading consiste à repérer une portion du graphique qui se répète… à chaque fois que cette portion est là, vous êtes là. »*

Ce manuel suit l'ordre pédagogique de la formation (Ep0 → Ep9), puis rassemble en fin de document **toutes les règles opérationnelles**, **tous les setups reproductibles**, **tous les chiffres verbatim**, les **citations clés**, et une section finale **« Ce que cette formation apporte à OMNI (à tester) »**.

---

## Table des matières

- **Partie 0** — Présentation, philosophie et programme
- **Partie 1** — Le SMC/ICT, c'est quoi (fondation)
- **Partie 2** — La structure du marché
- **Partie 3** — PD Arrays + Displacement (les zones d'attaque)
- **Partie 4** — Trader la liquidité
- **Partie 5** — Les 5 méthodes de biais daily (Draw on Liquidity)
- **Partie 6** — Power of 3 / AMD
- **Partie 7** — Multi-timeframe et réalignement
- **Partie 8** — Les confirmations et les méthodes d'entrée
- **Partie 9** — Kill zones, sessions et meilleures paires
- **Récapitulatif A** — Toutes les règles opérationnelles
- **Récapitulatif B** — Tous les setups reproductibles
- **Annexe C** — Tous les chiffres verbatim
- **Annexe D** — Citations clés (verbatim)
- **Partie finale** — Ce que cette formation apporte à OMNI (à tester)

---

## Partie 0 — Présentation, philosophie et programme (Ep0, 15 min)

### La philosophie : la simplicité d'abord

Le fil directeur de toute la formation est un parti pris méthodologique fort : **ce n'est pas la complexité qui rend rentable, ce sont les stratégies simples appliquées avec rigueur.** Le SMC/ICT est réputé pour son jargon foisonnant (des dizaines de concepts, d'acronymes, de « blocks »). Roland ne cherche pas à tout empiler : il cherche à **ordonner** ces concepts dans une méthodologie où chaque brique a sa place et son moment d'utilisation.

Cette philosophie a une conséquence pratique répétée tout au long de la formation : **quand un concept devient inutile ou redondant une fois qu'on a compris la logique de fond, on l'abandonne.** Roland dit lui-même ne « même plus » utiliser certaines notions (simple/complex pullback, internal/external) tant il a simplifié son propre trading.

### Le programme annoncé

La formation couvre, dans l'ordre :

1. **La définition du SMC/ICT** et sa fondation (qui bouge le prix, la liquidité, le biais).
2. **La structure du marché** (swing points, Dow, BOS, CHoCH, displacement, Judas swing, internal/external, pullbacks).
3. **Les PD arrays + le displacement** (premium/discount, et toutes les zones d'attaque).
4. **La liquidité** (contrepartie, manipulation, outils, confirmation).
5. **Les 5 setups de biais daily** (Draw on Liquidity).
6. **Le Power of 3 / AMD** (accumulation-manipulation-distribution).
7. **Le multi-timeframe** (réalignement).
8. **Les confirmations** (méthodes d'entrée).
9. **Les kill zones + meilleures paires** (sessions, corrélation, introduction à la SMT divergence).

Puis une **session « stratégies »** est annoncée (au-delà des épisodes transcrits) : **London Reversal, CTR, Market Maker Buy/Sell Model, TGIF, SMT divergence**, ainsi que **money management, journal de trading et backtest**.

Le terme **« macro »** est cité dans ce programme (en lien avec les kill zones : « on va parler de macro tout ça ») mais **n'est pas développé** dans les épisodes transcrits — à noter comme concept ICT annoncé mais non couvert ici.

> **Chiffres de contexte.** La formation gratuite « débutant » citée en référence comprend 26 vidéos (110 000 / 180 000 vues). La formation complète transcrite = 10 épisodes : Ep0=15 min, Ep1=20 min, Ep2=63 min, Ep3=105 min, Ep4=40 min, Ep5=53 min, Ep6=20 min, Ep7=19 min, Ep8=30 min, Ep9=29 min.

---

## Partie 1 — Le SMC/ICT, c'est quoi (Ep1, 20 min)

Cette partie pose la **fondation intellectuelle** de toute la méthode. Elle répond à trois questions enchaînées : *qui bouge le prix ?* → *quel est alors leur problème ?* → *quel est donc l'élément le plus important pour le trader ?*

### 1.1 — Qui fait bouger le prix (les 3 visions)

Il existe trois grandes visions du moteur des prix. Le choix de l'une d'elles **détermine entièrement** la façon d'analyser un graphique.

1. **L'offre et la demande.** Le prix résulte de la confrontation entre acheteurs et vendeurs. Demande forte → le prix monte ; offre forte → le prix baisse.
2. **L'analyse fondamentale.** Le prix résulte des décisions gouvernementales, des politiques monétaires, de l'inflation, des taux d'intérêt, etc.
3. **Les institutions.** Les grosses banques (BlackRock, JP Morgan…) déplacent le prix via des **algorithmes et des robots**.

Le **SMC/ICT se range totalement du côté des institutions.** Pour appliquer les stratégies de la formation, il faut « y croire » : c'est le postulat de départ.

Roland relativise toutefois le débat : ce qui compte n'est pas de trancher philosophiquement *qui* bouge le prix, mais d'**identifier un pattern répétable**, de connaître **ses conditions de réalisation**, de le **tester**, et — si ça marche — « le reste on s'en fout ».

> **Exemple.** Celui qui croit à l'offre/demande n'analysera pas le même graphique de la même façon que celui qui croit aux institutions. **Des stratégies différentes découlent de la croyance de départ.** Il faut donc assumer le cadre institutionnel pour que la suite ait un sens.

### 1.2 — Le problème de contrepartie des institutions → la liquidité

Une institution qui veut passer un ordre de **1 à 2 milliards** n'est pas dans la situation du particulier. Le particulier est exécuté **instantanément** parce que le marché est suffisamment liquide pour absorber son petit ordre. L'institution, elle, **doit réfléchir à sa contrepartie AVANT de se positionner** : y a-t-il assez de liquidité en face pour absorber un ordre aussi énorme ?

De là, la **liquidité** devient l'élément fondamental. Et cette réflexion se fait **dans les deux sens** :

- **Liquidité pour ouvrir** la position (entrer).
- **Liquidité pour fermer / clôturer** la position (sortir).

Le trader SMC cherche donc à **se placer et à sortir aux mêmes endroits que les institutions.**

> **Exemple.** Une institution veut acheter pour 2 milliards. Avant de le faire, elle se demande « y a-t-il assez de liquidité pour être exécutée » à l'entrée, puis « y aura-t-il assez de liquidité pour sortir » quand elle voudra prendre ses profits.

### 1.3 — Le BIAIS / la DIRECTION : l'élément #1 (plus important que la liquidité)

C'est **LA notion la plus fondamentale de toute la formation.**

La liquidité est **partout** — en haut du graphique comme en bas. Le trader ne peut donc pas savoir, en la regardant seule, **laquelle** les institutions vont utiliser. Sans la **direction (le biais)**, impossible de savoir quelle liquidité sert à l'entrée et laquelle sert à la sortie.

Le biais **conditionne le sens de la liquidité** :

- **Biais haussier** → liquidité du **BAS** pour **entrer** + liquidité du **HAUT** pour **sortir**.
- **Biais baissier** → liquidité du **HAUT** pour **entrer** + liquidité du **BAS** pour **sortir**.

> *« Cette notion de direction ou bien de biais est donc fondamentale. Elle est même plus importante que la liquidité. »*

> **Exemple.** Si le prix veut monter, il ira **d'abord prendre la liquidité du bas** (pour construire sa position d'entrée), **puis** celle du haut (pour la déboucler/sortir). Sans savoir qu'il veut monter, on ne peut pas interpréter ces deux prises de liquidité.

**Règle d'or.** *Toujours déterminer le biais AVANT tout.* C'est le point de départ non négociable de chaque analyse.

### 1.4 — Le trader cherche un pattern répétable

La conclusion opératoire de cet épisode : une stratégie n'est rien d'autre qu'**une portion de graphique qui se répète**, avec des **conditions de réalisation identifiables**. Le travail du trader est de repérer ce motif, de le tester, et d'être présent chaque fois qu'il se présente.

> *« Une stratégie de trading consiste à repérer une portion du graphique qui se répète… à chaque fois que cette portion est là, vous êtes là. »*

---

## Partie 2 — La structure du marché (Ep2, 63 min)

La structure du marché est la **grammaire** de tout le reste : tous les concepts avancés (order blocks, breakers, PD arrays…) en découlent.

> *« La casse de structures… la casse de niveaux clés sont les deux éléments qui sont vraiment la base, la fondation de la structure du marché. »*

### 2.1 — Swing points (pics et creux majeurs)

Les **swing points** sont les **pics** (highs) et **creux** (lows).

- **Définition classique (rejetée comme insuffisante).** Un pic = une bougie dont la mèche est plus haute que celle des 2 bougies adjacentes ; un creux = une mèche plus basse que les 2 voisines.
- **Approche de Roland.** Cette définition mécanique fait perdre du temps et sature le graphique de points mineurs. Il faut repérer les **changements de direction CLÉS / MAJEURS** — les **demi-tours brutaux** — et **ignorer les pics/creux mineurs**. Les swing majeurs sont les plus solides et provoquent des retournements ou des continuations clairs.

> **Exemple.** Le prix monte sérieusement puis chute brutalement : ce sommet est un **pic majeur**, point final. Un sommet « à peine marqué », mou, est **mineur** — on l'oublie, on ne compte pas les mèches.

**Règle.** *Ne tracer que les swing points majeurs (changement de direction évident/brutal).*

### 2.2 — La théorie de Dow / les phases de marché

Toute la structure découle de Dow. Trois phases :

- **Marché HAUSSIER** = pics **et** creux **de plus en plus hauts**.
- **Marché BAISSIER** = pics **et** creux **de plus en plus bas**.
- **CONSOLIDATION** = pics et creux **quasiment au même niveau** (le marché fait du surplace).

Deux exigences cruciales :

1. Il faut **au minimum 2 pics + 2 creux** pour définir une tendance.
2. Pour **confirmer** une tendance haussière, le **dernier creux doit casser le pic précédent** (et symétriquement en baissier). Sans cette casse, la tendance est **douteuse**.

> **Exemple.** Pic1 < Pic2 et Creux1 < Creux2, **avec le mouvement qui casse le pic précédent** → tendance haussière claire, « sans réfléchir ».

### 2.3 — BOS (Break of Structure / casse de structure)

Le **BOS** est l'impulsion qui vient **casser un pic** (en haussier) ou **casser un creux** (en baissier). C'est l'élément fondamental qui revient dans toute tendance et toute consolidation : **sans casse, pas de théorie de Dow, pas de continuation.**

- La casse doit être **évidente et non discutable** — jamais une casse « douteuse ».
- **Un BOS annonce une CONTINUATION** de la tendance.

> **Exemple.** Le prix est haussier, corrige, puis une impulsion **casse le pic précédent** = BOS → on peut **anticiper la continuation haussière**.

### 2.4 — Displacement (le concept qui rend la casse « indiscutable »)

Le **displacement** est ajouté pour **forcer la casse à être évidente, violente, brutale.**

- Image mnémotechnique : **un éléphant jeté dans l'eau** qui éclabousse d'un coup, brutalement.
- Il s'applique à **tout type de casse** — BOS **comme** CHoCH. On peut littéralement « remplacer BOS par displacement » et « CHoCH par displacement ».
- **Sans displacement, on ne sait pas si une casse est réelle ou un Judas swing** (fausse casse). Une casse molle **doit être rejetée**.

> *« Quand on parle de displacement, il faut entendre violence, brutal, violence, brutal, indiscutable. »*
>
> *« En temps normal on avait même pas besoin de créer le mot displacement, mais vous êtes tellement têtu… qu'on est obligé d'ajouter ce [mot]. »*

> **Exemple.** Un trait vertical net, une bougie longue qui casse le niveau **d'un seul coup** = displacement. À l'inverse, une petite casse molle « qui peut se discuter » n'en est pas un → on ne la prend pas.

**Règle.** *Une casse (BOS ou CHoCH) n'est valide QUE si c'est un displacement.* Rejeter toute casse douteuse/discutable/molle.

### 2.5 — CHoCH (Change of Character / casse de retournement)

Le **CHoCH** est la casse de **transition** entre une tendance haussière et baissière (et inversement).

Mécanique en fin de tendance haussière :

1. Le prix **échoue à casser le pic précédent** (1ère règle de Dow brisée — **pas grave** en soi).
2. Puis il **casse le dernier creux** (2ème règle brisée — **grave**) → **retournement POTENTIEL** annoncé.
3. Le CHoCH doit aussi comporter un **displacement**.

Attention : le retournement n'est **EFFECTIF** que lorsque la théorie de Dow s'affiche **entièrement** (un **pic plus bas** ET un **creux plus bas** confirmés). Le CHoCH n'est qu'un **signal d'alerte** de retournement potentiel, pas une preuve de retournement accompli.

> **Exemple.** Marché haussier : le prix ne casse pas le dernier high, revient, puis **casse le dernier low avec displacement** = **CHoCH baissier potentiel**. Ensuite, si on obtient un **pic plus bas + un creux plus bas**, la baisse est **effective**.

**Règles.** *BOS = continuation ; CHoCH = retournement potentiel.* *Retournement effectif seulement quand Dow s'affiche entièrement.*

### 2.6 — Judas Swing (la fausse casse)

Avant un retournement, le prix fait souvent une **petite fausse casse** : il dépasse **légèrement** le pic précédent pour **piéger** les traders (référence à Judas trahissant Jésus) — les pousser à acheter — puis se retourne et **casse à la baisse avec displacement**.

- C'est une **fausse casse validée par le displacement qui suit.**
- **Sans le displacement qui suit à contre-sens, impossible de savoir que c'était un Judas.**
- Fréquent quand le prix est **en tendance depuis longtemps** et arrive sur un **gros niveau de résistance**.

> **Exemple.** En fin de tendance haussière, sur résistance : petit dépassement du dernier high (**le Judas**), puis un **displacement baissier** casse le support → la fausse hausse n'était qu'un **piège**.

**Règle.** *Un Judas swing n'est identifiable QUE par le displacement qui suit à contre-sens.*

### 2.7 — Internal / External structure (et liquidités internes/externes)

Dans une structure complexe, on **simplifie** :

- Les **pics/creux MAJEURS** = **structure EXTERNE**.
- Tout ce qui se passe **ENTRE** ces niveaux (pics/creux mineurs) = **structure INTERNE**.

Pour **continuer la tendance de fond**, le prix doit casser le **niveau externe (majeur)**, pas un niveau interne. La casse du niveau externe doit être un **displacement**.

Deux façons d'appliquer la distinction :

- **Sur un seul graphique** : externe = majeurs, interne = mineurs.
- **En multi-TF** : structure H4 = externe, structure M15 = interne.

Le même principe s'applique aux **liquidités** (internes vs externes).

> **Exemple.** Structure embrouillée : on repère le **pic majeur** (celui à l'origine de l'impulsion). La continuation haussière n'est validée que si **CE pic externe** est cassé, pas un pic interne mineur.

### 2.8 — Simple / Complex pullback

- **Structure simple** = jolie, schématique (comme dessinée pour expliquer).
- **Structure complexe** = « pas jolie, bizarre » : le prix fait des « bêtises » avant d'aller quelque part.

Dans le complexe, on applique la même simplification qu'en 2.7 : on repère les **niveaux majeurs** et on ignore le bruit. C'est **quasiment identique** à internal/external. Roland précise qu'il n'utilise **« même plus »** ces notions tant il a simplifié son propre trading.

> **Exemple.** Structure complexe : ne pas réfléchir. Repérer le **pic majeur**. Si le prix le casse, on continue la hausse, on achète, point final.

### 2.9 — L'anticipation par niveaux clés + casses évidentes

La conclusion de l'épisode : on **anticipe** en combinant deux choses — des **niveaux clés** (swing majeurs) et des **casses évidentes** (displacement). C'est le socle sur lequel se greffent ensuite les PD arrays (Partie 3) et la liquidité (Partie 4).

---

## Partie 3 — PD Arrays + Displacement (Ep3, 105 min)

C'est le plus long épisode. Il répond à la question : **une fois que j'ai un biais (via une casse), OÙ exactement est-ce que j'entre ?**

### 3.1 — Qu'est-ce qu'un PD Array

> *« Les PD arrays… ce sont des zones d'attaque localisées dans un endroit précis. »*

Décomposition du terme :

- **« PD » (Premium / Discount)** = **l'ENDROIT** où chercher (en haut = premium, en bas = discount).
- **« array »** = les **zones d'attaque** elles-mêmes.

On ne choisit pas une zone d'attaque en désordre : il faut **d'abord savoir OÙ chercher** (premium ou discount), **puis** y localiser les arrays.

**Contexte préalable OBLIGATOIRE.** Il faut **déjà avoir une casse de niveau clé** (donc un biais). C'est **la casse de structure qui VALIDE tous les arrays** situés dans la bonne zone.

> *« C'est la casse de structures qui te dira que le prix veut continuer dans la direction… sans la casse de structure… les PD arrays ne sont pas validés. »*

**Règle.** *Ne jamais chercher un PD array sans avoir d'abord une casse de niveau clé.*

### 3.2 — Premium / Discount + l'outil Fibonacci (50 %)

On sépare **l'impulsion** en **2 parties égales** à l'aide de l'outil **Fibonacci**, dont le niveau pivot est **50 %** :

- Espace **au-dessus** de 50 % = **PREMIUM** (« cher ») → on cherche à **VENDRE**.
- Espace **en-dessous** de 50 % = **DISCOUNT** (« moins cher ») → on cherche à **ACHETER**.

> *« Premium ça veut dire cher… discount c'est l'espace moins cher… acheter moins cher pour vendre cher. »*

**Conséquence directe.** Sur une **opportunité d'achat**, on cherche les PD arrays **UNIQUEMENT dans le discount** (sinon on achète cher = peu de bénéfice). Sur une **opportunité de vente**, **uniquement dans le premium**.

**Procédure de traçage.**
1. **Laisser d'abord le prix corriger** (ne pas poser le Fibonacci trop tôt).
2. Poser le **Fibonacci sur l'impulsion** (mèches ou corps, **selon la significativité** de ce qui déborde).
3. Colorier **premium en rouge**, **discount en bleu**.

> **Exemple.** Impulsion baissière en H4 : on trace le Fibonacci **du pic au creux**, on colorie la zone premium (haut) en rouge. On ne cherche des arrays **QUE dans le premium** pour vendre ; **tout ce qui est en discount est ignoré**.

**Règles.** *Chercher les PD arrays uniquement dans le discount (achat) / le premium (vente).* *Laisser le prix corriger d'abord, puis poser le Fibonacci.*

### 3.3 — La liste complète des PD arrays

Les arrays à connaître : **mitigation block, breaker block, liquidity void, FVG, inverse FVG, order block (supply/demand), rejection block, propulsion block, volume imbalance, old high/low.** Détail de chacun ci-dessous.

#### a) Mitigation block

Le PD array **le plus facile / le plus banal**. Situation :

- Le prix était **haussier**, se retourne **SANS que le nouveau pic ne casse le pic précédent** (donc **pic plus BAS**),
- **ET** il **casse le dernier creux**.

Le **niveau d'entrée** = le **pic** (son corps ou sa mèche, selon la significativité de l'écart). C'est comme **un support devenu résistance**. En LTF, une mitigation/breaker block peut correspondre à un **simple order block** en HTF.

> **Exemple.** Sur l'or en H1 : un **pic plus bas** que le précédent + **casse du dernier creux** → mitigation block ; entrée à la bougie haussière (mèche ou clôture selon que l'écart est significatif).

#### b) Breaker block

Comme la mitigation **MAIS** le prix **PREND d'abord la liquidité** : le nouveau pic est **plus HAUT** que le précédent (**prise de liquidité**) **AVANT** de casser la structure.

- Casse **légère** sur résistance/supply → **casse évidente** derrière.
- C'est **une demande zone détruite qui change de polarité** (inversion support ↔ résistance).
- **Traçage** : clôture/corps **ou** mèche selon significativité, mais **l'extrémité (distal line) prend toujours ce qui déborde le plus**.

> **Exemple.** Pic **plus haut** que le précédent (liquidité prise), **puis** casse baissière évidente → **breaker block** ; on entre sur le niveau, **SL au-dessus**.

#### c) Liquidity void

Une **série de bougies alignées SANS zone d'attaque à l'intérieur** (une longue impulsion « vide »). Ça **attire** le prix et peut **réagir** quand le prix « termine de le bouffer ». Roland **recommande moins** de l'utiliser comme zone d'attaque directe. On le retrouve plus tard comme **type de DOL** (plusieurs FVG / grosses bougies alignées).

> **Exemple.** Un gros mouvement baissier **vertical sans pause** = liquidity void qui pourra attirer le prix plus tard.

#### d) FVG (Fair Value Gap / imbalance)

Construit sur une **série de 3 bougies** : on regarde les **mèches des 2 bougies extrêmes** qui encadrent la bougie du milieu.

- Si ces **2 mèches ne se touchent pas** → le vide au milieu = **FVG**.
- Si les mèches **se touchent** → **pas de FVG**.
- C'est **le PD array le plus facile à détecter.**
- Sur HTF (D1/H4), quand le prix **revient dedans**, on cherche une **confirmation**.
- **Traçage** : une ligne sur la mèche de la bougie basse + une ligne sur la mèche de la bougie haute ; l'espace entre les deux = la FVG.

> **Exemple.** 3 bougies haussières : la mèche de la 1ère (basse) et la mèche de la 3ème (haute) **ne se croisent pas** → **FVG** au milieu ; zone où le prix peut réagir en revenant la combler.

#### e) Inverse FVG (iFVG)

Une **FVG qui a échoué** : le prix revient dessus mais **ne réagit pas**, il **casse / clôture au-delà**. C'est une **inversion de polarité** (comme support → résistance) : l'ancienne FVG devient une **nouvelle zone de réaction à contre-sens**.

- **Le PREMIER retest est le meilleur.** Plus on y revient, plus la qualité baisse.
- Certains la tracent **très longue** (sujet de « grand débat »).

> **Exemple.** Une FVG haussière **traversée à la baisse et clôturée dessous** → devient une **zone de rejet baissier (iFVG)** au retour du prix.

#### f) Order block (supply / demand zone)

Le PD array **le plus populaire**. « Si tu sais repérer les pics/creux, tu sais repérer un order block. »

- Un **changement de direction net** crée une **supply zone** (au pic) ou une **demand zone** (au creux).
- **Traçage** : repérer **la DERNIÈRE bougie haussière avant la chute** (pour une supply), et l'utiliser pour tracer la zone. **L'extrémité (distal line) prend toujours la mèche qui déborde le plus** ; l'autre côté (**proximal line**) prend la mèche **ou** le corps selon la significativité.
- **Entrée** : milieu de zone, **proximal line**, ou **légèrement avant**.
- La **qualité dépend de nombreux facteurs** (contexte, confluences).

> **Exemple.** Le prix monte puis **chute violemment** : la **dernière bougie haussière avant la chute** = order block / **supply** ; on espère que le prix **revienne la tester** et chute à nouveau.

#### g) Rejection block

Comme un order block **MAIS** avec des **mèches évidentes qui débordent** : le prix a **tenté de casser, échoué**, et laissé de **longues mèches de rejet**.

- **Traçage** : **de la clôture jusqu'à la mèche extrême** (et non depuis le corps).
- C'est le niveau le plus « pointu » sur un graphique en ligne.
- Historique : Roland l'a utilisé sur **indices synthétiques (Crash/Boom) en 2019-2020**.
- **Risque** : le prix peut **réagir bien plus haut** avant de partir → on **rate des opportunités**.

> **Exemple.** Un pic avec de **longues mèches de rejet** en haut = rejection block ; entrée **légèrement avant** la zone ou au **milieu**, **SL complètement en haut**.

#### h) Propulsion block

**DEUX zones d'attaque collées / alignées** (comme un escalier) : par exemple une **supply zone + une demand zone (order block)** juste en-dessous.

- Quand le prix revient, il doit **traverser les 2 zones** → forte probabilité d'être **« propulsé ».**
- **Minimum 2 zones** (3 = mieux).
- En LTF, une **mitigation/breaker block combinée à une OB en HTF** forme un propulsion block.
- **Attention** : ne pas poser des ordres « bêtement » en pensant que c'est facile — **intégrer dans un processus** avec la **direction d'abord**.

> **Exemple.** Un **breaker block + une demande zone alignés** : le prix arrive violemment, réagit dessus et **remonte** (propulsé).

#### i) Volume imbalance

**Deux bougies dans la même direction** dont **l'OUVERTURE et la CLÔTURE ne se touchent pas** (écart/gap **entre les corps**), **MAIS** dont les **mèches PEUVENT se toucher** (contrairement à un vrai gap où **rien** ne se touche).

- **Différence avec la FVG** : **pas de bougie intermédiaire**, juste un **vide entre 2 corps**.
- **Rare sur le forex**, visible sur **indices (NASDAQ).**
- **Traçage** : du niveau de **clôture** d'une bougie à l'**ouverture** de l'autre.

> **Exemple.** Sur le NASDAQ : **deux bougies baissières** dont les **mèches se croisent** mais dont les **corps laissent un vide** = **volume imbalance**.

#### j) Old high / Old low

**L'extrémité (le high/low extrême) d'un mouvement** est aussi un PD array / une zone de liquidité potentielle. Dans une impulsion contenant plusieurs arrays (FVG, supply, volume imbalance…), le **niveau extrême** (ancien high) est **le dernier array à considérer**, souvent **liquidé avant le mouvement**.

> **Exemple.** Après une liste d'arrays dans une impulsion, l'**ancien high extrême** est un niveau que « le prix peut liquider avant de faire le mouvement ».

### 3.4 — La casse de structure valide TOUS les arrays

Point de synthèse essentiel : **aucun array n'a de valeur en soi.** C'est la **casse de structure (le biais)** qui **valide** les arrays situés dans la bonne zone (discount pour un achat, premium pour une vente). L'ordre logique est donc **toujours** : **casse/biais → premium/discount → array**.

### 3.5 — Démonstration « communauté privée » : entrées directes sans confirmation

Roland montre que, dans sa communauté privée, **2 setups précis** permettent d'entrer **directement en H4/D1 SANS confirmation** (probabilité très élevée). L'idée est développée en Partie 8, mais elle est **posée ici** : sur des **casses claires** enrichies de confluences, on peut se dispenser du retest/confirmation LTF. Exemples de paires montrées : **GBPCAD, GBPJPY, EURCAD, EURNZD**, etc.

---

## Partie 4 — Trader la liquidité (Ep4, 40 min)

### 4.1 — Liquidité = contrepartie (démystification)

La **liquidité N'EST PAS la manipulation**. La liquidité, c'est **la contrepartie**.

À **chaque ordre exécuté** — que tu **gagnes ou perdes**, que tu **achètes ou vendes** — tu **fournis ET reçois** de la liquidité. Donc la **liquidité est partout** ; même une **entrée gagnante** a servi de liquidité. « Tout le monde sert de liquidité, même les institutions. »

> *« La liquidité c'est la contrepartie… que tu sortes en gain ou en perte… tu fournis quand même une contrepartie à quelqu'un et c'est cette contrepartie qu'on appelle liquidité. »*

Point technique crucial : **sur les graphiques CFD, on ne voit PAS la vraie liquidité** (le flux d'ordres). On ne la voit qu'**APRÈS coup**. Par **abus de langage**, on appelle « liquidité » les **pics/creux** — mais en réalité ce n'est **que le pattern** qui nous sert à la repérer.

> **Exemple.** Tu vends à un niveau et prends un stop loss → tu as **servi de liquidité**. Tu vends au **même niveau** et tu **gagnes** → tu as **AUSSI** servi de liquidité (tu as fourni une contrepartie). Dans les deux cas, tu es de la liquidité.

### 4.2 — La manipulation (vs la liquidité)

La **manipulation** = une **FAUSSE casse** : le prix casse **légèrement** un niveau puis **fait demi-tour.** **C'est ce qu'on VEUT repérer** (les endroits de manipulation potentielle).

Sur un niveau de liquidité, il y a **3 possibilités** :

1. Le prix **casse et continue.**
2. **Fausse casse (manipulation)** et **repart dans l'autre sens** ← **ce qu'on veut.**
3. Le prix **réagit légèrement** et repart.

**On ne peut PAS anticiper laquelle des trois se produira** → il faut **LAISSER le marché manipuler d'abord.**

> *« La seule chose qui peut nous permettre de le savoir c'est d'attendre… de laisser le marché faire la manipulation. »*

> **Exemple.** Le prix vient sur un **equal high**, le **traverse légèrement**, puis **revient dessous** → **manipulation**.

### 4.3 — Les outils : CFD vs Bookmap / Heatmap

- Les **graphiques CFD** sont l'outil **le plus simple** mais **le moins efficace** pour la liquidité : on voit la liquidité **seulement APRÈS** qu'elle soit prise. Sur CFD, on ne voit **ni le flux d'ordres ni les ordres en attente** → un « equal high » peut n'avoir **aucune liquidité réelle** (juste des bougies).
- Sur les **marchés FUTURS**, les pros utilisent **bookmap / heatmap** :
  - Chaque **ligne** = un niveau de liquidité ; plus c'est **rouge/foncé**, plus il y a de **liquidité en attente** (ordres limites).
  - Les **boules/points** = **quantités d'ordres échangés** (grosses boules = gros ordres).
  - On voit ainsi la **liquidité AVANT qu'elle soit prise.**
- Ces outils sont **payants / compliqués d'accès.**

> **Exemple.** Sur une heatmap futures : une **zone rouge vif** = **grosse quantité de contrats limites en attente** = une **vraie poule de liquidité**, totalement **invisible sur CFD**.

### 4.4 — Equal highs / Equal lows (et « relative equal »)

- **Deux (ou plus) pics/creux au même niveau** = un niveau de **liquidité** (double top, triple top…).
- **Relative equal highs** = pas **parfaitement** alignés mais **proches** — « le type de liquidité qu'on **aime beaucoup** en ICT ».
- Ce sont des **liquidités potentielles** que le prix peut aller **chercher / manipuler**.

> **Exemple.** Sur CHFJPY en D1 : **deux highs presque égaux** (relative equal highs) → liquidité potentielle ; on **attend que le prix la manipule** pour ensuite viser le DOL en bas.

### 4.5 — Liquidité potentielle vs prise de liquidité (la confirmation)

**Tout** pic/creux, equal high/low, ligne de tendance, support/résistance, high/low de session… = **liquidité POTENTIELLE**. Mais on **ne sait pas** si le marché la manipulera.

**Confirmation minimale** en deux temps :

1. **Laisser le marché TRAVERSER le niveau**, puis
2. **REVENIR de l'autre côté du niveau cassé** — c'est-à-dire **réintégrer / clôturer AU-DELÀ** du niveau. **Très important : la clôture doit être AU-DELÀ du niveau, pas en-deçà.**

Ensuite, on **descend en LTF (M15/M5)** chercher une **casse de structure / un displacement au-delà du niveau** (la réintégration). Le **displacement en LTF « sent encore plus la manipulation ».**

> **Exemple.** En H4/H1 : le prix **traverse** le niveau de liquidité et **clôture au-delà** ; en M15 il fait un **V** (ou un **W / breaker**) et **casse** → **entrée**, **SL au pic**, **TP au niveau de liquidité suivant** ou à **1:1 / 1:2**.

**Règles.** *Pour valider une liquidité comme manipulation : laisser le prix (1) traverser le niveau, puis (2) clôturer au-delà.* *Chercher le displacement/CHoCH de réintégration en LTF, au-delà du niveau.*

---

## Partie 5 — Les 5 méthodes de biais daily : le Draw on Liquidity (Ep5, 53 min)

Cet épisode donne une **boîte à outils concrète pour définir le biais daily** — le prolongement direct de la Partie 1 (« le biais est l'élément #1 »).

### 5.1 — Draw on Liquidity (DOL) : la liquidité-cible / l'aimant

Le **DOL** est **la liquidité que le prix a beaucoup de chances d'aller chercher** — la **cible qui aimante** le prix. Il **sert à définir le biais.**

> *« Le draw on liquidity… c'est la liquidité que le prix a beaucoup de chance d'aller chercher, c'est la liquidité cible. »*

**Types de DOL :**

- **Previous Daily High / Low (PDH / PDL).**
- **FVG.**
- **Gap.**
- **Liquidité claire / évidente** (pic/creux **indiscutable**, pas léger).
- **Liquidity void.**
- **Equilibrium** (voir 5.6).

**Procédé général :**
1. Repérer le **DOL**.
2. Par rapport à ta position, repérer une **liquidité en sens INVERSE** que le prix ira **prendre d'abord** (la **manipulation**).
3. Attendre un **displacement** montrant que le prix est prêt à aller **vers le DOL**.

**Le DOL est à DOUBLE TRANCHANT.** C'est aussi un **obstacle / une zone de rejet** : le prix peut **rejeter sérieusement** en l'atteignant. → **Prendre les profits AVANT de l'atteindre.**

> *« Les niveaux de draw on liquidity sont à double tranchant : ça peut servir d'objectifs mais… ces niveaux peuvent rejeter sérieusement le prix. »*

> **Exemple.** Biais **baissier**, DOL = un **low** en bas. Le prix prend **d'abord** la liquidité **au-dessus** (manipulation), fait un **displacement baissier**, on **entre** pour aller vers le DOL, mais on **sort AVANT** car le DOL peut **rejeter**.

### 5.2 — IRL / ERL (internal ↔ external range liquidity)

Concept ICT qui structure le mouvement du prix : il **alterne** entre IRL et ERL.

- **ERL (External Range Liquidity)** = les **pics/creux** (swing highs/lows) que le prix va **retester / liquider**.
- **IRL (Internal Range Liquidity)** = tout ce qui est **à l'intérieur** de l'impulsion (**FVG, order blocks**).

Le prix bouge **d'IRL vers ERL** et **d'ERL vers IRL** en alternance. Après une **casse violente (displacement)**, quand le prix **corrige**, il teste les **IRL (FVG)** pour **repartir** et aller **liquider un ERL / DOL** derrière. **Base = la casse de structure.**

> **Exemple.** Casse violente + DOL derrière (FVG / gap / PDH) : le prix **corrige** tester une **FVG interne (IRL)** puis **repart** vers l'**ERL / DOL**.

### 5.3 — Méthode 1 : structure / Dow (IRL ↔ ERL)

1. **Casse de structure violente** (displacement).
2. La **correction teste les liquidités internes** (FVG).
3. **Continuation vers un DOL** (ERL).

> **Exemple (setup reproductible).** Repérer une casse de structure violente → attendre la correction sur une FVG interne → viser le DOL en continuation.

### 5.4 — Méthode 2 : la bougie daily précédente

- **Bougie D1 précédente HAUSSIÈRE** → le prix aura tendance à venir **tester le HIGH (la mèche / PDH)** de cette bougie.
- **Bougie D1 précédente BAISSIÈRE** → le prix aura tendance à venir **tester le LOW (la mèche / PDL)** de cette bougie.
- **Renforcé** si ce high/low **coïncide avec une zone** (FVG / demande / support / résistance).

> **Exemple.** La bougie D1 précédente est **baissière** → aujourd'hui, le prix a de **fortes chances de remonter tester le high (la mèche)** de cette bougie ; **renforcé** si ce high **coïncide avec une FVG**.

### 5.5 — Méthode 3 : l'échec de cassure / de clôture

La bougie anticipée **n'arrive pas à casser le DOL** et **clôture en-deçà** (avec une **mèche de rejet**) → **le DOL change de côté.** Le **nouveau DOL** devient le **niveau opposé**, et le prix ira le tester (**nouveau biais**).

> **Exemple (setup).** La bougie censée casser le DOL échoue et clôture sous lui → à la nouvelle bougie, on cherche une **confirmation dans le sens du nouveau biais** (sweep + CHoCH LTF).

### 5.6 — Méthode 4 : liquidité récente + FVG

Le prix **prend une liquidité proche récente**, et une **FVG créée** dans le mouvement devient le **nouveau DOL**.

> **Exemple.** Le prix balaie une petite liquidité récente au-dessus ; la **FVG** laissée par ce mouvement devient la **cible (DOL)** suivante.

### 5.7 — Méthode 5 : le gap

Un **gap clair devient immédiatement le DOL** — le prix a une **forte tendance à combler les gaps.**

> **Exemple (setup).** Repérer un **gap clair** (vide où **rien** ne se touche, mèches comprises) ; le gap devient le DOL ; laisser le prix **prendre une liquidité derrière** + faire des **CHoCH de réintégration en M15/M30** ; **entrer** pour aller **combler le gap** ; **sortir avant / au comble** (le gap rejette aussi).

### 5.8 — Le gap en détail (comble du gap)

Un **gap** (vide où **rien** ne se touche, **mèches comprises**, contrairement au **volume imbalance** où les mèches peuvent se toucher) **attire fortement** le prix : rapidement, le prix tend à aller le **combler**. Ça donne aussi une **idée de direction**. Mais le gap **rejette aussi sérieusement** le prix (**double tranchant**) → **prendre des profits avant.** (Les vieux livres de trading parlent de **breakaway gap**, etc.)

> **Exemple.** Le prix ouvre avec un **gros gap**, tente de le combler immédiatement, une **mitigation block** se forme, **entrée**, puis **comble entier** du gap.

### 5.9 — Bonus : Dealing range + Equilibrium

- **Dealing range** = un **high et un low** formés par **PRISE de liquidité de part et d'autre** (le prix liquide en haut **puis** en bas).
- **Equilibrium** = la **moitié (50 %) du dealing range**. C'est **à la fois** :
  - un **DOL** (niveau qui attire le prix, où prendre les profits), **et**
  - un **niveau de RÉACTION** (le prix réagit souvent sur la **moitié** d'une impulsion).

**Recommandation.** Viser le **DOL le plus PROCHE (l'equilibrium)** plutôt qu'un **DOL éloigné**, car les DOL éloignés sont des **obstacles** qui peuvent rejeter.

> **Exemple.** Un high et un low ayant **chacun pris de la liquidité** → dealing range ; l'**equilibrium (milieu)** = **cible de sortie** pour une confirmation de vente.

### 5.10 — Rappel : la confirmation réduit la qualité (serre le SL)

L'épisode réaffirme un principe transversal (développé en Partie 8) : **exiger une confirmation réduit la qualité du setup** car elle **serre le stop loss**. À garder à l'esprit dès la définition du biais daily.

---

## Partie 6 — Power of 3 / AMD (Ep6, 20 min)

### 6.1 — Accumulation – Manipulation – Distribution

Une fois le **biais / la bougie anticipée** connus, l'**AMD** décrit **COMMENT la bougie se forme en LTF**, en 3 phases :

1. **Accumulation** — une **consolidation** (ex. la **session asiatique**) : range / liquidité.
2. **Manipulation** — une **fausse casse** qui crée la **mèche à contre-sens**.
3. **Distribution** — le **vrai mouvement** + la **clôture**.

### 6.2 — Les séquences Open-Low-High-Close / Open-High-Low-Close

- **Bougie HAUSSIÈRE idéale** : **Open → Low** (manipulation baissière) **→ High → Close** = **O-L-H-C**.
- **Bougie BAISSIÈRE idéale** : **Open → High** (manipulation haussière) **→ Low → Close** = **O-H-L-C**.

**Fondement statistique.** **Plus de 80 % des bougies ont des mèches dans les deux sens** — ce qui rend la phase de manipulation quasi systématique.

### 6.3 — La zone / le PD array derrière

Le setup AMD est **renforcé par un PD array derrière** (la manipulation vient chercher une liquidité **sur** ou **au-delà** d'une zone connue).

### 6.4 — Les entrées

Trois façons d'entrer :

- **(a) Dans la manipulation** : **sweep + CHoCH** en **M5/M1**.
- **(b) Après la casse** : le prix part dans le sens du biais.
- **(c) Sur un pullback interne.**

**Recommandation clé.** **Préférer une manipulation LÉGÈRE** (pas un **vrai displacement à contre-sens** qui rendrait le setup **douteux**). Une manipulation trop violente contre le biais est un signal d'alarme.

> **Exemple.** Biais **baissier** : à l'ouverture de **London**, le prix va **chercher le high de la session asiatique** (manipulation), **réintègre**, fait un **CHoCH baissier en M5** (sweep + casse) → **entrée** pour le mouvement baissier (séquence **O-H-L-C**).

**Setup reproductible.** Biais/bougie anticipée connu + PD array derrière ; attendre **accumulation** (consolidation asiatique) ; attendre **manipulation légère** à contre-sens (sweep du high/low asiatique) à l'ouverture London/NY ; en M5/M1 : **sweep + CHoCH** terminée **à l'intérieur** du niveau ; entrer (**SL sous la zone**).

---

## Partie 7 — Multi-timeframe et réalignement (Ep7, 19 min)

### 7.1 — L'objectif : le RÉALIGNEMENT

L'analyse multi-timeframe (MTF) a un seul objectif : le **réalignement** — amener les **petites unités de temps** à aller **dans la direction du HTF**.

### 7.2 — Le HTF donne 2 choses : biais + DOL

Sur le **HTF (D1 / H4)**, on cherche **deux choses seulement** :

1. Le **BIAIS**.
2. Le **DOL**.

### 7.3 — La confirmation = la méthode de réalignement

La **confirmation** est **la méthode de réalignement** : elle **réaligne le LTF (M15 / M5 / M1) sur le HTF**. On **réaligne TOUJOURS le petit TF sur le gros** (jamais l'inverse).

### 7.4 — Pas de règle fixe d'unité de temps

Il n'y a **pas de couple d'unités figé**. On repère la TF qui donne les **« détails nécessaires »** (voir Partie 8). **Recommandation : minimum D1 pour le biais.**

> **Exemple.** **D1 haussier**, **M15 baissier** → on **attend une confirmation** (breaker + displacement) qui **réaligne le M15 dans le sens du D1**.

**Setup reproductible.** Biais + DOL en D1 (ou HTF) ; descendre chercher le **réalignement** du LTF : **breaker/mitigation block + displacement**, PLUS le **sweep** du niveau de liquidité au-delà du niveau ; **entrer avec SL large** ; **TP 1:1–1:2** (pas le DOL lointain).

### 7.5 — R:R recommandé et SL large

L'épisode recommande un **R:R de 1:1 ou 1:2** et un **SL large** (développé en Partie 9).

---

## Partie 8 — Les confirmations et les méthodes d'entrée (Ep8, 30 min)

### 8.1 — Les 3 pré-requis d'une confirmation

Avant de chercher une confirmation, il faut réunir **3 pré-requis** :

1. Un **BIAIS** (déjà défini).
2. Un **PD array PROCHE** (voir 8.5).
3. L'**unité de temps idéale** (celle qui donne les **« détails nécessaires »**, voir 8.2).

### 8.2 — Choisir l'unité de temps idéale (« les détails nécessaires »)

On **descend progressivement** les unités de temps (H4 → H1 → M30 → M15…) et on **s'arrête dès qu'on a les détails nécessaires** pour voir la structure / la casse.

- **Trop haut** = pas assez de détails.
- **Trop bas** = **trop** de détails, graphique « mélangé / complexe », **confirmations prématurées** et **stops**.

> *« Dès que vous trouvez l'unité de temps qui vous donne les détails nécessaires, vous vous arrêtez. »*

Précisions :

- Pour une **confirmation de bougie**, la **même TF suffit**.
- Pour une **confirmation de STRUCTURE**, il faut **descendre**.
- **Ne JAMAIS sauter directement du D1 au M1 / M5.**
- **Signal qu'il faut MONTER** : quand le graphique devient **bizarre / mélangé / trop détaillé**, on **monte d'un cran** pour clarifier.

> **Exemple.** Biais H4 : le H1 n'a **pas assez** de détails, le **M30** est idéal (détails **juste** nécessaires), le M15 commence à être **trop**. → On prend **M30**. Aller directement en M5 depuis D1 = **trop bizarre**, confirmations prématurées.

**Règles.** *Descendre les TF progressivement et s'arrêter aux « détails nécessaires ».* *Ne jamais sauter D1 → M1/M5.* *Si le graphique est bizarre/mélangé → monter d'une unité.*

### 8.3 — Ce qu'est une confirmation

Une **confirmation** est concrètement l'un de ces éléments (souvent combinés) :

- **Breaker block** (sweep + CHoCH + displacement), **OU**
- **Mitigation block** (échec de sweep + casse violente),
- accompagné d'un **displacement** et/ou d'un **sweep** de liquidité.

### 8.4 — Plus la TF de confirmation est PROCHE du HTF, plus elle est solide

> *« Plus l'unité de temps de la confirmation est proche de votre unité de temps supérieur, plus la confirmation sera solide. »*

Exemple d'échelle : biais **D1** → confirmation en **H4 = solide** ; confirmation en **M30 = moins solide**.

### 8.5 — La zone d'attaque PROCHE > éloignée

Pré-requis fondamental : le **PD array / la zone doit être PROCHE**. Une **zone proche est plus solide** qu'une zone éloignée.

- **Erreur fréquente** : forcer un trade en cherchant une zone **loin derrière**.
- Il faut des **zones IMMÉDIATES**, dans le sens de la structure, **si claires que tout le monde les voit** — pas de zones discutables / compliquées / éloignées.
- **Surtout sur les grosses TF (H4 / D1 / Weekly).**

> *« Plus la zone est proche plus elle a beaucoup de chances de réagir. »*

> **Exemple.** Après une casse, la **résistance-devenue-support immédiate** ou l'**OB immédiate** est **plus solide** qu'une zone qu'on va chercher « très très en arrière ».

### 8.6 — Point contre-intuitif MAJEUR : la confirmation réduit la qualité (elle serre le SL)

C'est l'une des idées les plus importantes de la formation. **La confirmation RÉDUIT la qualité du setup** parce qu'elle **SERRE le stop loss** par rapport à l'endroit logique. Conséquence : **on prend des stops même quand le prix va finalement dans notre sens.**

> *« La confirmation réduit aussi la qualité du setup… elle va serrer votre stop loss… vous avez beaucoup de chance de prendre des stop loss même si le prix va finalement dans votre sens. »*

D'où la **stratégie de Roland** : **entrer DIRECTEMENT sans confirmation** (le biais donne la confirmation en même temps), avec un **SL LARGE**.

### 8.7 — Les méthodes d'entrée (après casse / confirmation)

Options, à choisir **une seule** et s'y tenir :

1. **Entrée DIRECTE sur la casse** (SL sous le creux ; possible si l'impulsion n'est **pas trop éloignée** ; veiller au R:R).
2. **Sur FVG** (début, milieu, au choix).
3. **Sur breaker block** (sur le pic cassé ou son milieu).
4. **Sur OB / demande zone** (SL de préférence **au niveau**, **pas trop serré**).
5. **Sur les 50 %** (premium/discount) ou **légèrement en-dessous**.
6. **Sur OTE** (retracement ICT ; voir 8.8).
7. **Sur AVALEMENT de bougie** (attendre un **engulfing / swing point** sur **LA MÊME TF** que la figure — **pas plus bas** — SL **sous le niveau**).

**Recommandation.** Choisir **UNE méthode précise** et s'y tenir (pour la **journalisation** et le **backtest**).

> **Exemple.** Après une casse M30 : **entrée sur les 50 % du retracement**, **SL au-dessus**, **TP 1:1 ou 1:2 max**.

**Règle.** *Chercher l'avalement de bougie sur LA MÊME TF que la figure/confirmation (pas plus bas), sinon avalement prématuré.*

### 8.8 — OTE (Optimal Trade Entry)

Retracement ICT défini par les niveaux **0.62 et 0.819** (verbatim de la transcription), avec la **« moitié de l'OTE » à 0.705**. Zone d'entrée intéressante, **surtout en confluence** : une **FVG DANS l'OTE + DANS le discount + sur une OB**.

- **Inconvénient** : les entrées OTE **ratent beaucoup d'opportunités** (le prix ne retrace pas toujours jusque-là).

> **Exemple.** Une **FVG située dans l'OTE (0.62–0.819)** et **dans la zone discount** = **confluence d'entrée intéressante**.

**Setup reproductible (confirmation, unité de temps idéale).** Biais + PD array proche ; descendre jusqu'à la TF donnant les « détails nécessaires » ; attendre un **breaker block** (sweep + CHoCH + displacement) **OU** une **mitigation block** (échec de sweep + casse violente) ; entrer sur **FVG / breaker / OB / 50 % / OTE / avalement** (même TF que la figure) ; **SL large**.

---

## Partie 9 — Kill zones, sessions et meilleures paires (Ep9, 29 min)

### 9.1 — Les kill zones : définition

Une **kill zone** est un **intervalle horaire précis** dans une session où **chercher des opportunités** (fort volume, mouvements institutionnels). Les heures sont données en **EST / New York** (fuseau du formateur = **GMT-4**), convertibles en GMT/GMT+1 via Google/ChatGPT (« ajouter EST et demander la conversion »).

**Les kill zones sont séparées entre forex et indices.**

### 9.2 — Les sessions et la consolidation asiatique

La **session asiatique = phase de CONSOLIDATION.** Les actifs qui nous intéressent (EURUSD, GBPUSD, indices US) **ne bougent pas** car **London et les US sont fermés** → il est **normal** qu'elle consolide. **On ne trade pas** la session asiatique.

> *« La session asiatique consolide parce que les actifs qui nous intéressent ne bougent pas dans cette session-là. »*

À l'**ouverture de London**, on cherche la **manipulation du high/low de la session asiatique**, puis le **vrai mouvement** (donné par le biais). Le **high/low asiatique = liquidité de référence.**

> **Exemple.** L'asiatique consolide → London ouvre → le prix **manipule le low asiatique** (biais haussier) → puis **part à la hausse**.

### 9.3 — Les horaires des kill zones (verbatim)

- **Asiatique** : **20h – 01h** (EST). **Forex = indices** (mêmes horaires).
- **London** : la **killzone forex = indices**, avec une **pré-London** (**jusqu'à ~2h avant** l'ouverture) — des **mouvements dès avant l'ouverture** ; killzone jusqu'à **~5h**.
- **London close** : **~2h avant la clôture**, **FOREX seulement**.
- **New York — forex** : **7h – 10h** (EST).
- **New York — indices** : à partir de **8h30** (soit **30 min après l'ouverture 8h**), car **entre 8h et 8h30** il y a des **mouvements brusques / manipulations** qu'on évite.

### 9.4 — Le changement de direction à l'ouverture de NY

À l'**ouverture de New York**, il y a **souvent un CHANGEMENT de direction par rapport à London.** → Il faut **clôturer / protéger** ses positions **avant** l'autre killzone.

> *« À l'ouverture de New York, il y a beaucoup de chances qu'il y ait un changement de direction donc vous devez faire attention. »*

### 9.5 — La kill zone n'est PAS obligatoire en swing

> *« La kill zone n'est pas obligatoire… quand vous faites du swing trading… vous n'aurez pas besoin de kill zone. »*

Les kill zones sont **nécessaires** surtout pour les entrées **M1 / secondes** (que Roland **déconseille**). En **swing (D1 / H4 / H1)**, **pas besoin de kill zone.**

> **Exemple.** Biais **baissier** : dans la killzone **London**, on attend que le prix **manipule le HIGH de la session asiatique**, puis un **CHoCH en M3/M5** → **entrée** pour aller chercher le **low asiatique**.

**Setup reproductible (killzone London — manipulation asiatique).** Biais défini (ex. baissier) ; dans la killzone London, viser le **high de l'asiatique** (biais baissier) ou le **low** (biais haussier) ; laisser le prix **manipuler** ce niveau ; en M3/M5 : **sweep + CHoCH** ; entrer pour aller chercher le **low/high asiatique opposé** ; **sortir avant la killzone NY** (changement de direction probable).

### 9.6 — Les meilleures paires ICT

- **Forex** : **EURUSD** et **GBPUSD**.
- **Indices US** : **NASDAQ (CFD)** et **SP500**.
- **Métal** : le **GOLD** (« très intéressant »).

Ces actifs **bougent bien** dans les sessions **London et NY**.

### 9.7 — Corrélation + introduction à la SMT divergence

- **EURUSD et GBPUSD sont corrélés POSITIVEMENT** : ils **montent/chutent ensemble.** (De même **NASDAQ / SP500**.)
- Cette corrélation introduit la stratégie **SMT DIVERGENCE** (détaillée dans une vidéo ultérieure, non couverte ici) = une **forme de manipulation observable entre 2 actifs corrélés** : **l'un fait un plus haut, l'autre non.**

> **Exemple.** **EURUSD fait un nouveau high mais GBPUSD non** (divergence SMT) = **signal de manipulation / retournement potentiel.**

### 9.8 — R:R faible (1:1, 1:2 max) + stop loss large

Roland recommande **fortement** des **R:R faibles (1:1 ou 1:2 max)**, **PAS** de TP exagérés vers un **DOL lointain.**

**Argument :**

- **R:R faible → taux de réussite ÉLEVÉ**, psychologie tranquille, moins d'attaque émotionnelle, rentabilité plus facile.
- **R:R élevé → taux de réussite bas → difficile à gérer psychologiquement** (séries de pertes).
- **1:1 est rentable** (contrairement à la croyance).

Le **stop loss doit être LARGE** (jamais serré), placé **au-delà du swing/niveau avec de la marge.**

> *« Quand tu as un risk reward faible comme le 1 pour 1, ton taux de réussite sera très élevé, ta psychologie sera tranquille. »*
>
> *« Il faut jamais jamais serrer le stop loss… bien écarté. »*

> **Exemple.** Entrée H1, **SL large** au-delà du pic, **TP à 1:1** → sortie rapide, déstressé. Viser le **DOL lointain** = trop de variations à supporter avant le TP.

### 9.9 — Les indicateurs TradingView cités

- **« Sessions on Chart »** (Session en chat) : ~**8000 utilisateurs**.
- **« ICT Killzone + Pivot »** par **TraderForOpp** : ~**21 000 téléchargements** ; réglages d'exemple : **3 sessions en arrière** (ou 20), **unité de temps limite 30 minutes**.

---

## Récapitulatif A — Toutes les règles opérationnelles

1. **Toujours déterminer le BIAIS / la direction AVANT tout** : sans biais, on ne sait pas quelle liquidité sert d'entrée vs de sortie.
2. **Ne tracer que les swing points MAJEURS** (changement de direction évident/brutal) ; ignorer les pics/creux mineurs.
3. **Marché haussier/baissier = MINIMUM 2 pics + 2 creux** ; le **dernier creux doit casser le pic précédent** pour confirmer.
4. **Une casse (BOS ou CHoCH) n'est valide QUE si c'est un DISPLACEMENT** (violente, évidente, indiscutable) ; **rejeter** toute casse douteuse/discutable/molle.
5. **BOS = continuation ; CHoCH = retournement potentiel.** Retournement **effectif** seulement quand Dow s'affiche **entièrement** (pic plus bas + creux plus bas).
6. **Un Judas swing (fausse petite casse) n'est identifiable QUE par le displacement qui suit à contre-sens.**
7. **Ne JAMAIS chercher un PD array sans avoir d'abord une casse de niveau CLÉ** (la casse valide tous les arrays).
8. **Chercher les PD arrays UNIQUEMENT dans le DISCOUNT (achat) / le PREMIUM (vente)** (Fibonacci 50 %).
9. **Laisser le prix corriger d'abord, PUIS poser le Fibonacci** sur l'impulsion pour délimiter premium/discount.
10. **Pour valider une liquidité comme manipulation** : laisser le prix (1) **traverser** le niveau PUIS (2) **clôturer AU-DELÀ** du niveau (réintégration), **pas en-deçà**.
11. **Chercher le displacement / CHoCH de réintégration en LTF, AU-DELÀ du niveau** de liquidité (confirme la manipulation).
12. **Descendre les TF progressivement et s'arrêter dès les « détails nécessaires »** ; ne jamais sauter D1 → M1/M5.
13. **Si le graphique est bizarre / mélangé / trop de détails → MONTER d'une unité de temps.**
14. **La zone d'attaque / PD array doit être PROCHE et immédiate** ; ne pas forcer un trade en cherchant une zone éloignée.
15. **Plus la TF de confirmation est proche du HTF, plus la confirmation est solide** (D1 → H4 solide).
16. **Stop loss TOUJOURS large**, placé **au-delà du swing/niveau avec marge** ; ne jamais serrer (sauf stratégie backtestée agressive).
17. **Chercher l'avalement de bougie sur LA MÊME TF** que la figure/confirmation (pas plus bas), sinon avalement prématuré.
18. **Viser le DOL le plus PROCHE** ; **prendre des profits AVANT le DOL** (double tranchant : il rejette aussi le prix).
19. **R:R cible 1:1 ou 1:2 maximum** ; sortir rapidement ; ne pas viser des DOL lointains.
20. **Choisir UNE méthode d'entrée précise et s'y tenir** (pour journal/backtest), ne pas changer à chaque trade.
21. **Ne prendre AUCUN trade en cas de doute** sur le setup.
22. **Une fois le trade pris** (entrée/SL/TP posés) : **disparaître, ne pas surveiller** (éviter les setups contradictoires qui font douter).
23. **Session asiatique = consolidation, PAS de trading** ; London ouvre → chercher la manipulation du high/low asiatique.
24. **À l'ouverture de NY : anticiper un changement de direction vs London** ; clôturer/protéger avant la killzone suivante.
25. **Indices US : attendre 8h30 EST** (30 min après l'ouverture 8h) à cause des faux mouvements 8h-8h30.
26. **Kill zone non nécessaire en swing (D1/H4/H1)** ; nécessaire seulement pour entrées M1/secondes (déconseillées).
27. **Pour une bougie haussière anticipée, viser la séquence Open-Low-High-Close** ; baissière **Open-High-Low-Close**.
28. **Préférer une manipulation LÉGÈRE** (pas un displacement violent à contre-sens qui rend le setup douteux).

---

## Récapitulatif B — Tous les setups reproductibles

### B1 — Setup CHoCH/BOS + Displacement (structure pure, Ep2)
Repérer un **niveau CLÉ** (pic/creux majeur) ; attendre que le prix le casse avec un **DISPLACEMENT** (bougie violente indiscutable) ; le trajet casse → correction = **biais** ; entrer sur le **retest/pullback** du niveau (ou d'un PD array dans la bonne zone) ; **SL au-delà du swing** ; **TP 1:1–1:2**. **BOS = continuation, CHoCH = retournement.**

### B2 — Manipulation de liquidité + réintégration (Ep4)
Repérer un **niveau de liquidité** (equal high/low, pic/creux clair) sur **H4/H1** ; **LAISSER le prix le traverser puis CLÔTURER au-delà** (réintégration) ; descendre en **M15/M5** chercher une **casse de structure / displacement au-delà** du niveau (**V, W/breaker**) ; **entrer** ; **SL au pic/creux extrême** ; **TP au niveau de liquidité suivant** ou **1:1 / 1:2**.

### B3 — Biais daily Méthode 2 — bougie précédente (Ep5)
Identifier la **bougie D1 précédente** : si **haussière** → le prix tendra à venir **tester le HIGH (mèche / PDH)** ; si **baissière** → **tester le LOW (mèche / PDL)**. **Renforcé** si le high/low **coïncide avec une zone** (FVG / demande / support / résistance).

### B4 — Biais daily Méthode 3 — échec de cassure (Ep5)
La **bougie anticipée n'arrive pas à casser le DOL** et **CLÔTURE en-deçà** (mèche de rejet) → **le DOL change de côté** ; le nouveau DOL devient le **niveau opposé** ; à la nouvelle bougie, chercher une **confirmation dans le sens du nouveau biais** (sweep + CHoCH LTF).

### B5 — Biais daily Méthode 5 — gap (Ep5)
Repérer un **gap clair** (rien ne se touche, mèches comprises) ; le gap devient **immédiatement le DOL** ; laisser le prix **prendre une liquidité derrière** + faire des **CHoCH de réintégration en M15/M30** ; **entrer** pour **combler le gap** ; **sortir avant / au comble** (le gap rejette aussi).

### B6 — AMD / Power of 3 (Ep6)
**Biais / bougie anticipée** connu + **PD array derrière** ; attendre l'**accumulation** (consolidation asiatique) ; attendre une **manipulation LÉGÈRE à contre-sens** (sweep du high/low asiatique) à l'ouverture **London/NY** ; en **M5/M1** : **sweep de liquidité + CHoCH terminée à l'intérieur** du niveau ; **entrer** (SL sous la zone). Séquences : **bull = O-L-H-C**, **bear = O-H-L-C**.

### B7 — Réalignement multi-timeframe (Ep7)
**Biais + DOL en D1** (ou HTF) ; descendre chercher le **réalignement** du LTF : **breaker/mitigation block + displacement**, PLUS le **sweep** du niveau de liquidité **au-delà** du niveau ; **entrer avec SL large** ; **TP 1:1–1:2** (pas le DOL lointain).

### B8 — Confirmation avec unité de temps idéale (Ep8)
**Biais + PD array PROCHE** ; descendre progressivement jusqu'à la TF donnant les **« détails nécessaires »** (souvent la plus proche du HTF) ; attendre un **breaker block** (sweep + CHoCH + displacement) **OU** une **mitigation block** (échec de sweep + casse violente) ; entrer sur **FVG / breaker / OB / 50 % / OTE / avalement** (même TF que la figure) ; **SL large**.

### B9 — Killzone London — manipulation asiatique (Ep9)
**Biais défini** (ex. baissier) ; dans la **killzone London**, viser le **high de l'asiatique** (biais baissier) ou le **low** (biais haussier) ; laisser le prix **manipuler** ce niveau ; en **M3/M5** : **sweep + CHoCH** ; **entrer** pour aller chercher le **low/high asiatique opposé** ; **sortir avant la killzone NY** (changement de direction probable).

---

## Annexe C — Tous les chiffres verbatim

- **Transcription** : 10/10 vidéos, **6.6 h** d'audio (Whisper small, faster-whisper CPU int8, fr).
- **Durées** : Ep0 = **15 min**, Ep1 = **20 min**, Ep2 = **63 min**, Ep3 = **105 min**, Ep4 = **40 min**, Ep5 = **53 min**, Ep6 = **20 min**, Ep7 = **19 min**, Ep8 = **30 min**, Ep9 = **29 min**.
- **Formation gratuite débutant** : **26 vidéos**, vues **110 000 / 180 000**.
- **Fibonacci** : impulsion séparée en **2 parties égales = 50 %** (premium au-dessus, discount en-dessous).
- **Premium / Discount** : zone **au-dessus des 50 % = premium** (cher / vente) ; zone **en-dessous des 50 % = discount** (moins cher / achat).
- **Minimum 2 pics + 2 creux** pour définir une tendance.
- **> 80 % des bougies ont des mèches dans les deux sens** (base de l'AMD).
- **OTE (retracements ICT)** : **0.62 et 0.819** (verbatim) ; **moitié de l'OTE = 0.705**.
- **R:R recommandés** : **1:1** (1 pour 1) ou **1:2** (1 pour 2) **maximum**.
- **Kill zone asiatique** : **20h à 01h** (heures EST / New York) ; **forex = indices**.
- **Kill zone London** : **pré-London ~2h avant** + jusqu'à **~5h** ; **forex = indices** ; **London close ~2h avant clôture** (forex seulement).
- **Kill zone NY forex** : **7h à 10h** (EST).
- **Kill zone NY indices** : à partir de **8h30** (30 min après l'ouverture 8h) — **8h-8h30 = mouvements brusques / manipulations**.
- **Fuseau du formateur** : **GMT-4** (EST / New York).
- **Conversion des heures** : ajouter « EST » et demander à Google/ChatGPT (ex. vers GMT, GMT+1).
- **Indicateur « Sessions on Chart »** (Session en chat) : **~8000 utilisateurs**.
- **Indicateur « ICT Killzone + Pivot »** par TraderForOpp : **~21 000 téléchargements** ; réglages exemple : **3 sessions en arrière** (ou 20), **unité de temps limite 30 minutes**.
- **Rejection block / indices synthétiques (Crash/Boom)** : utilisé en **2019-2020**.
- **Challenge élève Akim** : challenge de **50k** (50 cas) grillé puis repris.
- **FVG** = série de **3 bougies** (2 extrêmes encadrant celle du milieu).
- **Volume imbalance** = **2 bougies** (corps qui ne se touchent pas, mèches peuvent se toucher).

---

## Annexe D — Citations clés (verbatim)

- *« La simplicité est très importante en trading. Ce n'est pas la complexité qui marche souvent… les stratégies simples marchent très souvent. »*
- *« Cette notion de direction ou bien de biais est donc fondamentale. Elle est même plus importante que la liquidité. »*
- *« Quand on parle de displacement, il faut entendre violence, brutal, violence, brutal, indiscutable. »*
- *« En temps normal on avait même pas besoin de créer le mot displacement, mais vous êtes tellement têtu… qu'on est obligé d'ajouter ce [mot]. »*
- *« La casse de structures… la casse de niveaux clés sont les deux éléments qui sont vraiment la base, la fondation de la structure du marché. »*
- *« La liquidité c'est la contrepartie… que tu sortes en gain ou en perte… tu fournis quand même une contrepartie à quelqu'un et c'est cette contrepartie qu'on appelle liquidité. »*
- *« Les PD arrays… ce sont des zones d'attaque localisées dans un endroit précis. »*
- *« Premium ça veut dire cher… discount c'est l'espace moins cher… acheter moins cher pour vendre cher. »*
- *« Personne ne sait le PD array… que le prix va choisir. Si vous connaissez quelqu'un qui sait dites-le moi je vais l'inviter puis on va causer. »*
- *« C'est la casse de structures qui te dira que le prix veut continuer dans la direction… sans la casse de structure… les PD arrays ne sont pas validés. »*
- *« La seule chose qui peut nous permettre de le savoir c'est d'attendre… de laisser le marché faire la manipulation. »*
- *« Le draw on liquidity… c'est la liquidité que le prix a beaucoup de chance d'aller chercher, c'est la liquidité cible. »*
- *« Les niveaux de draw on liquidity sont à double tranchant : ça peut servir d'objectifs mais… ces niveaux peuvent rejeter sérieusement le prix. »*
- *« La confirmation réduit aussi la qualité du setup… elle va serrer votre stop loss… vous avez beaucoup de chance de prendre des stop loss même si le prix va finalement dans votre sens. »*
- *« Quand tu as un risk reward faible comme le 1 pour 1, ton taux de réussite sera très élevé, ta psychologie sera tranquille. »*
- *« Il faut jamais jamais serrer le stop loss… bien écarté. »*
- *« Plus l'unité de temps de la confirmation est proche de votre unité de temps supérieur, plus la confirmation sera solide. »*
- *« Dès que vous trouvez l'unité de temps qui vous donne les détails nécessaires, vous vous arrêtez. »*
- *« Plus la zone est proche plus elle a beaucoup de chances de réagir. »*
- *« La session asiatique consolide parce que les actifs qui nous intéressent ne bougent pas dans cette session-là. »*
- *« À l'ouverture de New York, il y a beaucoup de chances qu'il y ait un changement de direction donc vous devez faire attention. »*
- *« La kill zone n'est pas obligatoire… quand vous faites du swing trading… vous n'aurez pas besoin de kill zone. »*
- *« Une stratégie de trading consiste à repérer une portion du graphique qui se répète… à chaque fois que cette portion est là, vous êtes là. »*

---

## Partie finale — Ce que cette formation apporte à OMNI (à tester)

> **Cadre.** Les upgrades ci-dessous sont des **hypothèses de recherche à mesurer en Zone 1 (backtest/démo, liberté totale)**, pas des vérités à activer d'office. Le ledger OMNI a déjà mesuré et clos plusieurs pistes (le **filtrage de signaux par IA/ML/news n'ajoute rien** ; le **grid ruine le compte** ; le **PF plafonne honnêtement à ~1.16** ; **FIX 1R domine les sorties**). Ces upgrades sont pour la plupart des **filtres price-action à coût de log nul** (comme l'OB EURUSD déjà validé) : on **logge d'abord en shadow**, on **mesure l'AUC/lift/PF-DD**, et on **n'active en gate que ce qui montre un edge OOS**. Ne rien présumer, tout mesurer.

### D.1 — Filtres et gates à shadow-logger puis mesurer (coût nul)

1. **GATE « displacement » sur la détection CHoCH/BOS.** N'accepter la casse que si la bougie de rupture dépasse un seuil de force (**range/ATR** ou **body/ATR**). La formation martèle que **toute casse sans displacement doit être rejetée**.
   - *Log* : nouveau champ `displacement_ratio = range_bougie_casse / ATR` sur chaque CHoCH.
   - *Test Zone1* : balayer les seuils **1.0 / 1.5 / 2.0 / …3.0 × ATR** ; comparer win-rate/PF **avec vs sans** gate sur EURUSD(OB) / USDJPY / XAU. Trouver le **point de bascule** où la casse devient « indiscutable ».

2. **Filtre « swing majeur uniquement ».** Ne déclencher le CHoCH que sur cassure d'un **swing MAJEUR** (amplitude minimale), pas d'un pic/creux léger.
   - *Log* : amplitude du swing cassé (en pips **et** en ATR).
   - *Test* : classer les CHoCH historiques **par quantile d'amplitude**, mesurer le win-rate par quantile, garder le seuil qui **maximise le PF sans trop réduire le nombre de trades**.

3. **Gate Premium/Discount (Fibonacci 50 %).** N'autoriser un **LONG que si l'entrée est en discount** (<50 % de l'impulse leg), un **SHORT que si en premium** (>50 %). Cadre exact de la formation.
   - *Log* : `fib_position` de chaque entrée sur l'impulse leg de référence.
   - *Test* : filtrer les entrées **hors discount/premium**, comparer PF/DD ; **mesurer combien de perdants étaient « côté cher ».**

4. **Confluences PD array élargies** (OMNI utilise déjà l'OB pour EURUSD). Tester **breaker block, mitigation block, FVG, propulsion block** (et **iFVG, rejection block, volume imbalance**) comme flags/confluences additionnels sur les 3 actifs.
   - *Log* : flags contextuels `has_breaker`, `has_fvg`, `has_mitigation`, `has_propulsion`… (à coût nul comme l'OB).
   - *Test* : mesurer l'**AUC/lift de chaque flag** sur le win-rate ; **n'activer en gate que ceux avec edge OOS** (comme l'OB EURUSD validé) ; **classer par lift OOS**.

5. **Gate d'alignement multi-timeframe.** Exiger que le **biais D1 (ou H4) soit aligné** avant l'entrée H4 (réalignement LTF sur HTF).
   - *Log* : `d1_bias` à chaque entrée H4.
   - *Test* : filtrer les entrées **contre-D1**, mesurer l'impact PF/DD (la formation dit que le contre-alignement génère les stops prématurés).

6. **Confluence PDH/PDL (Méthode 3 — échec de cassure).** Le prix vs PDH/PDL, et l'échec/réussite de cassure comme niveau de biais/DOL.
   - *Log* : `pdh`, `pdl`, `close_vs_level` au moment du signal.
   - *Test* : mesurer si un **CHoCH survenant après un échec de cassure du PDH/PDL** (clôture en-deçà) a un meilleur win-rate.

7. **Structure interne/externe (IRL/ERL).** Viser les FVG internes en correction, les swings externes comme DOL — aide au placement d'entrée et de TP.
   - *Log* : `nearest_internal_FVG`, `nearest_external_swing` à l'entrée.
   - *Test* : mesurer si l'entrée **sur FVG interne** (vs entrée directe) change le win-rate / R réalisé.

8. **Filtre « zone d'attaque PROCHE ».** Pénaliser/rejeter les entrées où le PD array de référence est **trop éloigné** (formation : proche = plus solide).
   - *Log* : `distance_to_array` (en ATR).
   - *Test* : win-rate par **bucket de distance** ; fixer un **plafond de distance** si edge confirmé.

### D.2 — Sorties, stops et R:R

9. **Renfort FIX 1R + variante 1:2.** La formation recommande explicitement **R:R 1:1–1:2 max** (win-rate élevé, psycho) — **cohérent avec le ledger** (FIX 1R domine).
   - *Test* : rejouer **FIX 1R vs FIX 1.5R vs FIX 2R** sur le portefeuille B costé ; confirmer/infirmer la supériorité 1R avec la variante 1:2.

10. **TP orienté DOL proche, mais SORTIE AVANT le DOL** (le DOL rejette — double tranchant).
    - *Log* : distance au prochain DOL (PDH/PDL/FVG/equilibrium).
    - *Test* : `TP = min(1R, distance_au_DOL − buffer)` **vs** FIX 1R pur sur les 3 actifs 2021-2026 costé. Ne rien rejeter d'avance, mesurer.

11. **SL large (jamais serré).** La formation insiste : les stops serrés sortent des trades qui **repartaient** dans notre sens.
    - *Log* : distance SL en ATR ; **MAE des trades stoppés puis repartis**.
    - *Test* : combien de trades stoppés seraient **repartis en profit** avec un SL **+X × ATR** ; balayer le buffer, comparer PF/DD ; croiser avec FIX 1R (SL plus large = R différent).

### D.3 — Timing, sessions et confirmation

12. **Confirmation par sweep + réintégration.** Exiger que le niveau de liquidité soit **TRAVERSÉ puis RÉINTÉGRÉ (clôture au-delà)** avant l'entrée — renforce le module **AlphaGo+sweep** (edge Or).
    - *Log* : `sweep_then_close_beyond` (booléen), timeframe de réintégration.
    - *Test* : comparer **sweep « simple mèche » vs sweep + clôture-au-delà** sur XAU (et EURUSD/GBPUSD) ; mesurer si la clôture au-delà **augmente le PF** de l'edge sweep.

13. **Filtre killzone / session (time-of-day gate).** N'autoriser les entrées que dans les killzones **London / NY** ; bloquer l'asiatique.
    - *Log* : heure d'entrée (EST) et session.
    - *Test* : **OMNI est en H4 (swing)** — la formation dit que la killzone n'est **PAS nécessaire en swing**, donc **tester en shadow si filtrer améliore ou DÉGRADE** (win-rate par heure d'entrée) **avant** d'activer. Ne rien présumer.

14. **Modèle AMD / Power-of-3 pour le timing intra-journalier.** N'entrer qu'après la phase de **manipulation** (sweep du range asiatique) à l'ouverture London/NY.
    - *Log* : `asian_range_high/low`, `sweep_detected`, phase AMD estimée.
    - *Test* : comparer **entrée H4 directe vs entrée post-manipulation** (surtout EURUSD/GBPUSD/XAU).

15. **Alerte « changement de direction ouverture NY ».** Logger le retournement fréquent NY vs London pour gérer les positions H4 ouvertes.
    - *Log* : `direction_change_at_NY_open` + module de gestion de position.
    - *Test* : fréquence de retournement à l'ouverture NY sur EURUSD/GBPUSD ; tester une **clôture / BE partielle avant NY** vs buy-and-hold du trade.

### D.4 — Flux additionnels et signaux price-action

16. **SMT divergence entre paires corrélées** (EURUSD/GBPUSD ; NASDAQ/SP500 ; possible EURUSD vs USDJPY/XAU) comme filtre/signal de manipulation. **C'est un filtre PRICE-ACTION, pas ML** — donc à tester malgré le verdict « IA/ML n'ajoute rien ».
    - *Log* : nouveau module `smt_divergence` (l'un fait un plus haut/bas, l'autre non) ; ajouter **GBPUSD en shadow (data)**.
    - *Test* : calculer la divergence EURUSD/GBPUSD aux swings ; mesurer si sa présence **améliore le win-rate des CHoCH** ; **prouver l'edge OOS avant embarquement** (comme exigé par le ledger AI/news).

17. **Indices (NASDAQ/SP500) + Gold multi-session** comme flux décorrélés supplémentaires au portefeuille B (la formation les cite comme meilleures paires ICT).
    - *Test* : ajouter en shadow, mesurer la **décorrélation** et l'apport PF/DD au portefeuille.

### D.5 — Méthode et journalisation

18. **UNE méthode d'entrée figée + comparaison A/B.** La formation insiste sur une **méthode d'entrée unique et journalisée**. OMNI a déjà des entrées mécaniques — ajouter des **variantes loggées** (breaker vs FVG vs 50 % vs OTE vs directe vs avalement).
    - *Log* : `entry_method_variant` + résultats.
    - *Test* : rejouer chaque variante **sur le même flux de signaux**, comparer PF/DD/win-rate pour **choisir la meilleure méthode par actif**.

19. **Super-gate « toutes confluences empilées ».** Empiler agressivement **displacement + swing majeur + P/D + OB/breaker/FVG + sweep-réintégration + MTF align + PDH/PDL + killzone** et **mesurer la courbe qualité vs fréquence** : où le win-rate plafonne et où le nombre de trades s'effondre.
    - *Cohérent avec le ledger* : le PF plafonne honnêtement — cet exercice **quantifie le plafond** et le coût en fréquence.

20. **Courbes de ruine vs croissance (Zone 1 uniquement).** Tester des **R:R faibles (1:1) avec compounding agressif** (risque 5-10 %+) sur démo/backtest pour **mesurer les courbes de ruine vs croissance**, comme **autorisé par la charte Zone 1** — but = apprendre où ça casse, pas protéger un capital inexistant.

21. **Thèse centrale à falsifier : « confirmation qui serre le SL » vs « entrée directe SL large ».** Backtester explicitement **combien de trades gagnants sont perdus par un SL trop serré** — c'est l'affirmation la plus forte et la plus testable de la formation.

22. **Entrée OTE vs 50 % vs directe.** Tester l'entrée **OTE (0.62 / 0.705 / 0.819)** vs entrée **50 %** vs **entrée directe sur la casse**, pour voir laquelle donne le **meilleur R réalisé par actif**.

---

*Fin du manuel. Ce document couvre l'intégralité des 10 épisodes transcrits de la formation SMC/ICT de Roland Trading : tous les concepts (avec exemples), toutes les règles opérationnelles, tous les setups reproductibles, tous les chiffres verbatim, les citations clés, et la traduction opérationnelle vers OMNI sous forme d'hypothèses mesurables en Zone 1.*