# SMART MONEY CONCEPTS — Manuel complet de la formation

> **Source.** Formation « SMART MONEY CONCEPTS » de Roland Trading (chaîne / mentorat francophone SMC-ICT + price action, rolandtradin.net). Corpus complet : **64 vidéos, 33,6 h d'audio**, transcrites intégralement par Whisper puis extraites en profondeur en 5 parties (part01 → part05 of 05, ~258 KB d'extractions consolidées). Ce document fusionne les 5 parties : chaque concept est expliqué **avec son exemple**, chaque règle opérationnelle est reprise, chaque setup est décrit avec ses conditions exactes, et **tous les chiffres verbatim** (Fibonacci 0/25/50/75/100, R:R, %, horaires de session, seuils de cassure, etc.) sont conservés. Les redites entre parties ont été fusionnées, aucun contenu n'a été perdu. La dernière section traduit tout cela en items à mesurer pour le système OMNI (Zone 1).

> **Avertissement de lecture.** Le formateur adopte une posture critique : il enseigne les concepts SMC/ICT **puis en démonte une grande partie** (liquidité surcotée, lignes de tendance ≠ liquidité, breaker block inutile, order flow inaccessible, « pas de vraie structure »). Le manuel restitue **les deux faces** : le concept tel qu'enseigné ET la critique qu'il en fait. Sa doctrine se résume à quatre piliers robustes qu'il ne renie jamais : **le biais d'abord, une bonne zone d'attaque, une confirmation, une gestion du risque défensive.**

---

## Table des matières

1. Philosophie générale et posture (SMC vs ICT, « le prix fait ce qu'il veut »)
2. Structure de marché : BOS, CHoCH/MSS, displacement, casse idéale
3. Le biais (concept #1) et le draw on liquidity
4. La liquidité : formes, manipulation, mitigation, inducement, et sa critique
5. Order Blocks & zones supply/demand
6. Imbalance / FVG (fair value gap)
7. Range, Premium/Discount, Fibonacci, OTE, PD Arrays, HRLR/LRLR
8. Raffinement & sniper entry
9. Confirmation & modèles d'entrée (mitigation/breaker, Quasimodo, Wyckoff, AMD, MMXM, Silver Bullet, ICT 2022)
10. Sessions, killzones et timing
11. Corrélations & SMT Divergence
12. Trading des news
13. Plan de trading & gestion du risque
14. Journal de trading & backtest
15. Psychologie, apprentissage et méta-concepts
16. Récapitulatif des setups reproductibles (conditions exactes)
17. Ce que cette formation apporte à OMNI (à tester en Zone 1)

---

## 1. Philosophie générale et posture

### 1.1 SMC vs ICT — la vraie différence

- **ICT = la stratégie source**, créée par Michael J. Huddleston (formation historique vendue **20 000 $**). **SMC = les stratégies dérivées** : les élèves d'ICT ont popularisé (YouTube) et fait du **branding**, renommant/modifiant les concepts (coche, BOS, CHoCH, banker block… — noms qu'ICT lui-même n'emploie pas).
- Trois marqueurs pour reconnaître l'un de l'autre :
  1. **ICT commence TOUJOURS par le biais Daily/Weekly** (anticipation de bougie) ; le SMC néglige souvent le biais HTF et attaque directement en M15/M1 en cherchant la liquidité d'abord.
  2. **ICT est réaliste sur les R:R et fait des clôtures partielles** (parfois à 1:1, 1:2, 3-4 partiels sur une position) ; le SMC vise des R:R méga-élevés (**10, 100, 200**) sans plan.
  3. **ICT utilise des stops logiques** ; le SMC met parfois des stops absurdes (**1-2 pips**), qu'ICT ne recommande pas. ICT considère Wyckoff comme sans rapport avec ses concepts.
- Le formateur estime n'avoir appris qu'**« 1 % à 2 % »** de connaissances réellement nouvelles avec le SMC/ICT — le reste, il le connaissait déjà sous d'autres noms (chartisme, théorie de Dow).
- *Exemple :* une analyse SMC typique démarre en H4/M15 sans regarder le daily et cherche la liquidité partout ; une analyse ICT anticipe la bougie daily puis en déduit quelle liquidité/OB privilégier.

### 1.2 Le prix fait ce qu'il veut

- **« Le prix fait ce qu'il veut. Nous définissons ce que nous voulons que le prix fasse. »** On ne prédit pas ; on formule un scénario conditionnel et on attend qu'il se confirme.
- Corollaire absolu répété dans toute la formation : **on n'anticipe JAMAIS une cassure de niveau.** Deux façons légitimes de trader : (1) avoir une confirmation pour aller vers une « zone dorée », ou (2) attendre la cassure d'un niveau **puis** une confirmation APRÈS cassure (pour ceux qui tradent les breakouts).
- **« 90 % des mouvements du prix sont inexplicables »** : on ne définit une stratégie que sur les phénomènes **répétables** (creux/pics alignés, réactions de zones, manipulations constatées), pas sur le bruit.

---

## 2. Structure de marché : BOS, CHoCH/MSS, displacement, casse idéale

### 2.1 La structure donne le biais (théorie de Dow)

- La **structure** = séquence de pics/creux de plus en plus hauts (haussier) ou de plus en plus bas (baissier). C'est **l'outil le plus puissant** pour comprendre le mouvement du prix ; elle donne le biais (« Est-ce qu'on veut aller en achat ou en vente ? C'est la structure qui le dit »).
- **Pic/creux VALIDE :** un pic n'est valide que s'il a lui-même créé un plus-bas (cassé un niveau) ; un creux n'est valide que s'il a créé un plus-haut. **Seule la cassure d'un pic/creux VALIDE** constitue un signal exploitable. Une cassure d'un pic non-valide ne compte pas.
- On n'observe BOS/CHoCH **nulle part au hasard** : seuls comptent le **dernier vrai pic** et le **dernier vrai creux**. Tout ce qui se passe **à l'intérieur** de ces deux niveaux (petits pics/creux, pullback complexe, manipulations, equal highs, inducement) est de la **structure interne à ignorer**.

### 2.2 BOS (Break of Structure) vs CHoCH (Change of Character)

- **BOS = casse de CONTINUATION** : forte probabilité que la tendance en cours continue.
- **CHoCH = casse de RETOURNEMENT** (potentiel) : première info d'un possible retournement. En tendance haussière, c'est la casse du **dernier creux** ; en baissière, la casse du **dernier pic**.
- **Règle clé du CHoCH :** il exige la casse de la **dernière zone VALIDE** — une zone qui a elle-même déjà fait un BOS (cassé le pic/creux précédent). Casser une zone qui n'a **pas** fait ses preuves n'est PAS un CHoCH. Formule : le niveau à casser est **le dernier creux (haussier) / dernier pic (baissier) qui a causé un BOS**.
- Après le CHoCH, les casses dans le nouveau sens **redeviennent des BOS**.
- **CHoCH / MSS / coche / retournement = la même chose** (Market Structure Shift). C'est la **confirmation finale d'entrée** : le prix entre dans la zone HTF, crée un range/manipulation, puis casse la structure interne dans le sens voulu. Le displacement doit se terminer **de l'autre côté du niveau de liquidité manipulé** (sinon = simple pullback).
- *Exemple :* en tendance haussière, plusieurs creux ; le CHoCH baissier valide est la casse du **dernier creux qui avait lui-même causé un BOS**, pas d'un creux antérieur.

### 2.3 Casse avec le corps vs casse avec la mèche (fakeout)

- Le niveau de référence d'une zone = la **mèche extrême** (point extrême de la zone), **pas** le corps. Il y a casse quand une bougie **CLÔTURE (corps) au-delà de cette mèche extrême**. Pas de clôture au-delà = pas de casse, quelle que soit la longueur de la mèche qui déborde.
- Une casse faite par une **mèche** est le plus souvent une **manipulation / ramassage de liquidité** (fakeout) : la zone responsable de cette casse a de fortes chances d'être détruite ensuite. Les casses **avec le corps** sont statistiquement de bien meilleure qualité.
- **Piège :** une casse « avec le corps » mais dont la bougie suivante **réintègre immédiatement** (avalant presque la bougie précédente) équivaut à une casse-mèche vue en timeframe supérieur → à éviter aussi.
- *Exemple :* casse haussière avec une longue mèche puis chute sérieuse = la mèche était un ramassage de liquidité, la zone responsable est détruite. Autre cas : casse, puis réintégration avalant 1-2-3-4 bougies d'un coup = fakie, pas un BOS.

### 2.4 Casse de structure IDÉALE (filtre de qualité)

- Casse **acceptable** : clôture du corps au-delà du niveau.
- Casse **IDÉALE** : (a) la bougie de casse a un **corps plein** (le corps occupe une grande part de l'amplitude) ; (b) **au moins 50 % du corps** clôture au-delà du niveau ; (c) idéalement une **2e bougie entière** (plus haut/plus bas/ouverture/clôture) se situe aussi au-delà du niveau.
- Justification = **statistique de backtest** : quand le prix ne fait pas la casse-corps demandée, la zone ne réagit pas. « Ce n'est pas parce que ça a marché une fois que c'est bon. »
- *Exemple :* en M1 EURUSD, grosse bougie qui clôture avec >50 % du corps au-delà du niveau, suivie d'une 2e grosse bougie qui clôture aussi au-delà = casse idéale. À l'inverse, une bougie dont la mèche déborde mais dont le corps clôture au niveau = pas de casse.

### 2.5 Displacement (ICT)

- Le **displacement** = un CHoCH/cassure de retournement, mais **VIOLENT, énergique, indiscutable, réalisé avec le CORPS**. Il tranche l'ambiguïté récurrente « mèche ou corps ? » : seul un corps qui casse sérieusement compte.
- Rôle : c'est le **PREMIER signal** annonçant une **haute probabilité de retournement** ; il est **obligatoire dans toute confirmation SMC/ICT**. Une casse à la mèche peut être une fausse casse / rejet du niveau (risque de réintégration).
- TF d'observation : descendre progressivement jusqu'au TF qui donne une structure claire (assez de détails, ni trop ni trop peu) — souvent H1, mais ça peut être n'importe quel TF.

### 2.6 « Il n'y a pas de vraie structure » (méta-concept anti-surajustement)

- Chaque YouTuber présente une « vraie structure » différente, et la même personne en change tous les 2-3 mois → **preuve qu'aucune structure unique n'est LA vérité.** Toutes les structures (simples ou complexes) sont visibles sur les marchés.
- Ce qui fait la différence = les **conditions d'apparition** : timeframe (gros TF = structures simples plus fréquentes ; M1/M5/secondes = structures complexes bruitées), heure, session, actif précis. Une même structure simple en HTF devient un zigzag complexe en LTF.
- Une structure ne s'affiche que **rarement** (sinon tout le monde serait millionnaire) ; les rares fois où elle apparaît dans ses conditions = **l'opportunité**. **Une seule structure ne peut pas expliquer tous les mouvements.**

---

## 3. Le biais (concept #1) et le draw on liquidity

### 3.1 Le biais est LE concept le plus important

- Classé **#1 sans second**. « Le biais, c'est analyser le prix et savoir où le marché a le plus de chances d'aller (haut/bas/range). » Sans biais on ne sait pas quelle zone choisir ni dans quel sens se positionner.
- Sondage Telegram (~**300 votes**) : la structure de marché n'avait d'abord recueilli que **41 %** — signe que la plupart des traders sous-estiment le biais.
- Sans biais, **tout le reste échoue** : les zones d'attaque sont facilement détruites si elles ne sont pas dans le sens du biais ; n'importe quoi peut être « de la liquidité ». **Le biais dit QUELLE est la vraie liquidité et où sera la manipulation.**
- Le biais s'analyse **essentiellement sur gros TF (Weekly/Daily)**, jamais en partant des petits TF. C'est un **savoir-faire d'expérience/observation, pas une formule a+b=c**.
- **Ne jamais définir le biais avec la liquidité** : le biais = la **structure** HTF (ICT privilégie weekly/daily d'abord).

### 3.2 Le biais = anticiper un MOUVEMENT, pas une clôture

- Nuance fondamentale : on ne veut pas anticiper que la bougie daily **CLÔTURE** haussière, mais qu'elle fasse un **MOUVEMENT** haussier exploitable. Une bougie qui monte puis clôture baissière (longue mèche haute) a quand même offert un mouvement haussier tradable.
- On peut anticiper le biais daily, weekly (**5-6 bougies daily selon le broker**). Attention : anticiper une bougie weekly haussière ne veut pas dire que toutes les bougies daily composantes seront haussières (1-2 baissières s'infiltreront) ; idem daily → H4.

### 3.3 Draw on liquidity (méthode ICT du biais)

- La liquidité est **« l'essence du mouvement du prix »** : pour monter OU chuter, il faut de la liquidité. **Draw on liquidity** = quelle liquidité le prix va utiliser pour faire le mouvement anticipé.
- On identifie les niveaux de liquidité (equal high/low, previous daily/weekly high/low, low/high de session, FVG/imbalances) et on se demande : **quelle liquidité pour ENTRER, quelle liquidité pour SORTIR.** L'intervalle entre les deux = le biais. Biais haussier si le prix manipule (fausse cassure) le niveau du bas.
- *Exemple :* un equal high en haut + un low en bas. Hypothèse : les institutions rentrent en ramassant la liquidité du bas (manipulation), sortent sur la liquidité du haut → biais haussier **conditionné à la manipulation du niveau bas**.

### 3.4 Les deux problèmes du biais ICT (et leurs solutions)

- **Problème 1 — liquidité partout :** puisque la liquidité est partout (equal highs, lows, FVG, imbalances comblées…), on ne peut PAS savoir d'avance laquelle le prix ira chercher en premier. **Solution :** formuler des hypothèses PUIS attendre une **CONFIRMATION** = laisser le prix venir ramasser un niveau, réintégrer, faire un displacement dans l'autre sens sur le TF inférieur. La confirmation = simplement un retournement de tendance dans le TF inférieur.
- **Problème 2 — le prix ne revient pas forcément :** « Tu n'es pas les institutions, tu n'as pas besoin de liquidité pour rentrer/sortir. » Un niveau visé est un **OBSTACLE** (le prix peut casser ou pas). **Solution : sortir vite**, ne jamais chercher à sortir pile sur la liquidité opposée — sortir avant, sur des niveaux intermédiaires.

### 3.5 Élément supplémentaire au biais : le swing récent

- Liquidité + imbalance **ne suffisent pas** à orienter le biais : il faut un élément supplémentaire, typiquement la formation d'un **swing high/low récent** qui oriente vers **quelle liquidité sera prise**.
- Autres méthodes de biais citées : théorie de Dow (pics/creux), anticipation de bougie daily/weekly, **méthode de Larry Williams** (intermediate / short term / long term points high/low).

### 3.6 Trader SANS biais (2 techniques)

Quand on n'arrive pas à déterminer la direction, on renonce à la prédire et on se rabat sur une chose fiable : une zone qui peut faire réagir le prix. Utile aussi pour les comptes FTMO/prop en fin de challenge.

- **Technique 1 — confirmation sur une zone intéressante :** identifier une zone/obstacle solide (supply, demand, support, résistance — peu importe qu'elle ait de l'imbalance ou pas), attendre le prix dessus, chercher **une confirmation** (CHoCH LTF, figure, rejection). Plus la zone est sur un gros TF (weekly/daily/H4), plus la réaction est probable. Le biais devient secondaire : **« obstacle + confirmation »**.
- **Technique 2 — manipulation / cassure de la zone :** si le prix arrive sur la zone sans confirmation directe, il peut **casser la zone, manipuler** (chercher la liquidité au-delà), puis **réintégrer** et donner la confirmation. On accepte donc deux scénarios sur la même zone : (a) réaction immédiate → on entre ; (b) fausse cassure + réintégration + confirmation → on entre. **Ne jamais supposer que la zone DOIT tenir parce qu'elle est « institutionnelle ».**
- *Exception :* en **scalping**, pas besoin de biais — juste une zone sérieuse pour une petite variation.

---

## 4. La liquidité : formes, manipulation, mitigation, inducement, et sa critique

### 4.1 Tout est liquidité

- **« La liquidité est partout : tout niveau où l'on peut entrer et poser des stops = liquidité. »** Corollaire : **« La liquidité, c'est toutes les stratégies des traders débutants »** — pullbacks, moyennes mobiles, cassures de trend line, equal highs/lows, ranges FOURNISSENT de la liquidité aux institutions.
- **Formes de liquidité** listées :
  1. **Daily High/Low** et **Previous Daily High/Low** (délimités par les séparateurs de période verticaux).
  2. Pics/creux, supply/demand zones, order blocks, points of interest (les stops autour sont de la liquidité).
  3. **Equal Highs / Equal Lows** — issus du « mode expert » des figures double top/bottom (livre de François Baron) : entrée anticipée au 2e sommet, SL au-delà, TP à la ligne de cou → les institutions connaissent ces stops et viennent les ramasser.
  4. **Ranges** = la liquidité **PARFAITE** pour les institutions (aller-retour : pour entrer ET pour sortir/mitiger).
  5. **Lignes de tendance** (1er/2e/3e touch, stops prévisibles) — *mais voir la critique en 4.8*.
  6. **Imbalances / FVG**.
- **Un niveau plus TESTÉ devient plus FAIBLE** (contre-intuitif) : « c'est comme une porte qu'on veut casser — premier coup, deuxième coup, troisième coup, puis explosion. »
- Les zones **du sens contraire à la tendance** (supply en tendance haussière) sont les plus susceptibles d'être manipulées ; les zones **du sens de la tendance** sont protégées par la mitigation.

### 4.2 Pourquoi les institutions ont besoin de liquidité (manipulation)

- Trading = commerce : pour encaisser un achat il faut une **contrepartie vendeuse** au même prix. Les particuliers n'ont pas de problème de contrepartie (petits montants). Les institutions, avec des montants colossaux (ex. **100 000 $, 2 milliards**), n'ont souvent **pas assez de contrepartie** à un niveau donné → problème d'exécution d'ordre.
- **Solution = MANIPULATION :** pour acheter, elles **sacrifient une partie** de leur montant en vendant d'abord pour traîner le prix jusqu'aux **stop-loss des retail** (des ordres de vente = contrepartie acheteuse), ramasser la liquidité, puis injecter le vrai montant à la hausse.
- Même problème pour **SORTIR** (il faut une contrepartie pour clôturer) → nouvelle manipulation si pas de liquidité disponible.

### 4.3 Mitigation

- Processus par lequel les grosses institutions (**JP Morgan, Goldman, BlackRock**) **clôturent leurs ordres en perte**. Référence : rapport JP Morgan 2018 (~**300 pages**), citation **« Shareholders may be surprised to find out that fundamentally we are not a risk taking but rather a risk mitigation institution. »**
- Mécanique : pour ramasser la liquidité au-dessus d'une résistance, elles **achètent légèrement SOUS la résistance** (sacrifice temporaire) → cela crée des ordres en perte → après le vrai mouvement baissier, le prix **REVIENT** clôturer ces ordres en **break-even ou léger profit**, puis repart.
- **La mitigation n'est PAS un simple retest** : c'est le retour pour clôturer des ordres, seulement s'il y a eu ce processus. **L'imbalance dans la zone = mitigation PAS ENCORE faite** (ordres non clôturés). Pas d'imbalance = déjà mitigé (souvent en M1 où opèrent les algos) → **ne pas entrer**.
- C'est pourquoi en tendance haussière le prix revient sur les demand zones (mitigation) → **demand zones protégées** ; en baissière, **supply zones protégées**.
- Pour tracer la zone de mitigation : détecter la **bougie institutionnelle** qui a débuté le ramassage (légèrement sous la ligne de liquidité), en descendant H4→H1→M15→M1.

### 4.4 Deep pullback & zone de mitigation

- Un **deep pullback** = retracement profond (au-delà de 50 %, vers le bas de la zone). C'est là que se produit souvent la mitigation. Se positionner dans cette zone = être protégé, dans le sens de la tendance ET sur un niveau que les institutions doivent défendre.
- **Éviter complètement les pullbacks peu profonds (retracement 38 %)** ; ne pas se positionner **au-delà (au-dessus) de 50 %** ; privilégier les deep pullbacks.
- *Exemple :* le prix fait un equal high, casse, monte. Pour créer cette manipulation, les institutions ont acheté sur la résistance (ce qu'aucun livre retail ne conseille) → ordres en perte → elles reviennent clôturer en BE avant la vraie chute. On se positionne AVEC elles dans cette zone.

### 4.5 Éviter d'être la liquidité (entrée post-manipulation)

- Séquence : (1) equal high/low + fausse cassure (manipulation) ; (2) BOS/CHoCH dans l'autre sens ; (3) entrée dans la zone protégée. Si le HTF (H4) ne montre pas de manipulation dans la zone, **descendre en TF inférieur** (H1/M15/M5) pour trouver la **manipulation locale** avant le retournement.
- **Ne jamais entrer sur un niveau portant une figure de liquidité évidente** (equal high/low, double top/bottom) : attendre que le prix la ramasse d'abord, puis viser la vraie zone. Même une zone propre (imbalance, cassure du niveau précédent) est piégée si un equal low/double bottom clair est dessus.

### 4.6 Inducement

- L'inducement = une **incitation à faire des erreurs** : le marché crée de la liquidité (manipulation) **légèrement au-dessus** (pour un achat) ou en-dessous (pour une vente) de la zone d'attaque valide, pour pousser à des entrées prématurées. Ces stops/ordres piégés fournissent la **contrepartie** dont les institutions ont besoin.
- **Règle :** quand le prix n'est **PAS encore DANS** la zone d'attaque, **on ne fait RIEN**, même si un joli CHoCH/coche apparaît au-dessus/dessous. On attend que le prix **pénètre bien** la zone avant d'aller chercher une confirmation en TF inférieur.
- Voir de la liquidité se former près de la zone est un **BON signe** (le prix viendra la ramasser). Piège supplémentaire : un **double bottom/equal low trop propre À L'INTÉRIEUR de la zone** peut aussi être de l'inducement (le prix peut casser la zone pour aller plus bas).
- *Exemple :* demand zone validée. Au-dessus, le prix fait un equal high + coche comme s'il repartait à la hausse → inducement, on ignore ; on attend que le prix revienne dans la vraie zone. **R:R de 10 obtenu** en évitant l'inducement.

### 4.7 On ne peut pas anticiper une manipulation (on la constate)

- Erreur majeure des traders SMC : croire qu'on peut savoir à l'avance quel niveau est « protégé ». **Impossible**, même dans le carnet d'ordres. **« On ne peut pas anticiper une manipulation. Mais on peut constater la fin d'une manipulation et prendre des mesures ensuite. »**
- Une zone n'est qu'une zone **POTENTIELLE** ; seule la **CONFIRMATION** (réaction du prix dans la zone) indique si elle va tenir — **et même confirmée, elle peut céder.**
- Ne pas exagérer le TP en supposant que le prix traversera un niveau de liquidité (double top, equal, zone opposée) : respecter le placement classique du TP, **voir les niveaux comme des obstacles**.

### 4.8 Critique de la liquidité et « la ligne de tendance n'est pas une liquidité »

- **Critique 1 — les stops n'existent pas comme on le dit :** quand on dit « les institutions vont chercher les stops », **de quels stops parle-t-on ?** Les retail ne gardent pas leur SL immobile pendant tout le trajet gagnant : ils font des clôtures partielles, des BE, ils sortent en profit. La « liquidité de stops » est **largement surestimée**. Le graphique est « sec » = juste le résultat du passé.
- **Critique 2 — la liquidité ne s'observe pas sur un graphe nu :** il faut le carnet d'ordres. Sur un CFD nu, impossible de voir la vraie liquidité.
- **Critique 3 — la ligne de tendance N'EST PAS de la liquidité :** une trendline est **trop subjective** (1000 tracés possibles sur un même graphe). Quand le prix casse une trendline pour repartir, c'est juste un **retournement (Dow)**, pas une chasse de liquidité. **Seuls les niveaux HORIZONTAUX (equal high/low, single high/low de session) sont de la vraie liquidité.**
- **Solution générale :** traiter chaque niveau de liquidité comme un **OBSTACLE** (peut casser OU réagir), constater la manipulation après coup, **toujours attendre une confirmation**. « Il n'y a pas de high protégé, il n'y a pas de low protégé. »
- Le formateur classe donc la liquidité **basse** dans son classement d'importance (surcotée), tout en reconnaissant que **les manipulations existent bien** (les fake breakouts sont des manipulations).

### 4.9 Liquidité interne vs externe

- Le **range HTF** définit la frontière : tout ce qui est **DANS** le range = liquidité **interne** (imbalances, equal highs/lows, petits pics/creux, previous day high/low internes) ; les **bornes** du range et au-delà = liquidité **externe**.
- **Seule la casse d'une liquidité EXTERNE** produit un vrai BOS (continuation) ou un vrai CHoCH (retournement) ; les casses internes n'avancent pas la tendance.
- **Problème :** le concept devient récursif/contradictoire (le H4 est interne au Daily, le Daily interne au Weekly…) et embrouille au point de ne rien trader. **Recommandation : abandonner l'obsession interne/externe** et se concentrer sur le **range HTF** — définir le range, viser la demand zone basse (achat) / supply haute (vente), mettre à jour le range à chaque mouvement majeur, aller en LTF chercher une confirmation **seulement quand le prix atteint la zone d'attaque**.

### 4.10 Liquidity Run vs Liquidity Sweep

- **Liquidity SWEEP = fausse casse** : le prix crée une fausse casse (casse le niveau où on comptait entrer), puis entame un **retournement** (récupération de liquidité).
- **Liquidity RUN = vraie casse de continuation = un BOS.**
- **Deux filtres pour distinguer** (avant toute entrée LTF sur une casse) :
  1. le **BIAIS HTF** (idéal daily) dans le sens de la casse → forte proba de run/continuation ;
  2. la présence d'une **ZONE HTF** dans le sens du biais (demand daily → run probable ; si en réalité on est sur une grosse supply avec biais baissier → la zone d'achat LTF est exposée = **sweep**).
- « Les deux éléments simples pour éviter de se faire piéger : **le biais et les zones.** »

---

## 5. Order Blocks & zones supply/demand

### 5.1 Définition de base

- **Demand zone = un creux** ; **supply zone = un pic**. Chaque pic/creux marque un changement de direction = un niveau important.
- **Règle structurelle (« constitution ») :** dans une tendance haussière on ne trade **QUE les demand zones** (le prix casse les supply) ; en tendance baissière, **QUE les supply zones**. On ne trade **jamais une zone à contre-tendance** (sauf conditions strictes, cf. §9.9).

### 5.2 Validation intrinsèque de la zone (ERC candles)

- **Deux niveaux de validation : (A) la zone intrinsèque, (B) la zone dans la structure.**
- **Zone intrinsèque :** (1) elle doit être **PETITE/serrée** — raffiner en descendant d'un TF si trop large ; plus la zone est petite, plus elle réduit le risque. (2) Le **départ** de la zone doit se faire avec **au moins DEUX bougies ERC** (Expansion/Extended Range Candle = grosse bougie à corps imposant qui englobe la bougie de base). Les 2 ERC ne sont pas forcément consécutives ; elles prouvent de vraies interventions institutionnelles.
- *Exemple :* demand zone en D1 : bougie de base noire, puis grosse ERC verte qui avale entièrement la base, petite bougie, puis 2e ERC → critère des 2 ERC respecté.

### 5.3 Base candle vs ERC candle

- **BASE CANDLE :** corps **< 50 %** de l'amplitude totale (bougie d'indécision ; en TF inférieur = souvent un range).
- **ERC CANDLE :** corps **> 50 %** de l'amplitude (bougie de force/momentum).
- **La couleur n'a aucune importance** — seul compte le **ratio corps/amplitude**. Un **Marobozu** (corps plein sans mèche) forme une zone très forte.

### 5.4 Formation des zones : Drop-Base-Rally / Rally-Base-Drop / CP

- **Demand zone = Drop-Base-Rally** (chute, base = creux, montée).
- **Supply zone = Rally-Base-Drop** (montée, base = pic, chute).
- **CP zones (Continuation Pattern)** — sans changement de direction, dans le sens de la tendance : **CP demand = Rally-Base-Rally**, **CP supply = Drop-Base-Drop**. Servent de point d'appui pour continuer la tendance.
- Une zone peut aussi se former par une ERC candle **avalée entièrement (ou au moins 50 % du corps)** par la bougie suivante — souvent plus forte qu'avec une simple base candle.

### 5.5 La règle « constitution » (validation dans la structure)

- Présentée comme une **LOI** : une zone n'est tradable que si elle a **ÉLIMINÉ (cassé) la zone opposée précédente**. Une demand zone valide doit avoir cassé la supply/résistance précédente (fait un plus-haut) ; symétrique pour une supply. **Sans ça, la zone n'est PAS valide même si elle remplit les critères ERC.**
- **Après un retournement (CHoCH), TOUTES les zones du sens précédent deviennent INVALIDES d'un coup** (le prix les cassera naturellement). Les anciennes zones du sens opposé peuvent servir d'**OBJECTIFS (TP)**, pas de zones d'entrée (il y a de la liquidité dedans).
- *Exemple :* tendance haussière → demande zone qui fait de grosses impulsions et casse la supply précédente = valide → on cherche des achats. Une demande zone qui n'arrive pas à casser le pic précédent = non tradable. Après retournement, les anciennes demand zones servent de TP pour les ventes.

### 5.6 Tracer la zone : Distal line & Proximal line

- **DISTAL line** = la **mèche la plus éloignée** de la zone (le plus bas pour une demand, le plus haut pour une supply) → sert à placer le **STOP LOSS** (légèrement au-delà).
- **PROXIMAL line** = le **corps de clôture** de la base candle (côté intérieur) → sert à placer l'**ENTRÉE**.
- Si plusieurs base candles : proximal = le corps de la base **la plus à l'extrême**. Si la bougie est trop petite, prendre la **mèche** pour la proximal. Pour un Marobozu, les deux lignes sont les extrémités du corps.
- **Zone trop large :** entrer au **MILIEU** de la zone (le prix tend à tester au moins le milieu avant de repartir), ou **descendre de 1-2 TF (H4→H1→M30)** pour affiner la proximal et resserrer le SL (**risk 7 à 10** obtenu).

### 5.7 Hidden Base (Order Block invisible)

- Zone supply/demand cachée. Deux types :
  1. **ÉVIDENTE** — une **mèche déborde et traverse la mèche de la bougie précédente** : la bougie a fait une hausse (créant la mèche) puis un gros avalement ; on trace la zone en prenant en compte **uniquement la mèche** (le dernier ordre caché).
  2. **NON-ÉVIDENTE** — **deux bougies de MÊME couleur collées** avec des mèches de part et d'autre (contraire de l'imbalance) : forte proba d'une bougie de base cachée à l'intérieur ; pour la voir, il faut **ZOOMER** (descendre de TF).
- **Règle de poids :** une hidden base n'a de valeur que sur **GROS TF (Daily/H4)** — en descendant assez bas (M1) il y a **TOUJOURS** une hidden base, donc **sans valeur**. Une zone évidente est plus solide qu'une hidden base sur le même TF.

### 5.8 Institutional Candle (bougie institutionnelle)

- La bougie qui **ramasse la liquidité** (equal high, single top, double top, imbalance…). Signes de puissance : **rapidité/violence** du ramassage+réintégration, et surtout si elle **AVALE la bougie précédente** (engulfing).
- Tracé : encadrer la bougie ; **conservateur = corps seul** (peut rater des signaux), **agressif = inclure la mèche**. Après elle se forme une supply/demand zone qui devient valide en éliminant la zone opposée. **Imbalance OBLIGATOIRE** dans la zone.
- **Deux méthodes de trade :**
  - **Méthode 1 (classique) :** attendre le **RETOUR** du prix dans la zone (mitigation) + confirmation.
  - **Méthode 2 (avancée) :** **anticiper le 1er mouvement** en se positionnant lors de la formation de la bougie qui va réintégrer. Détecter le ramassage sur HTF (M15/H1 à l'ouverture de session), descendre **M5→M4→M3→M2→M1** jusqu'à une figure claire (CHoCH + imbalance), s'arrêter à ce TF, attendre le retour du prix. **Conditions obligatoires : cassure de structure + imbalance.** Multi-écrans recommandés.

### 5.9 Prix institutionnels / chiffres ronds

- Les institutions se positionnent sur des niveaux **faciles à retenir / à communiquer / intéressants en comptabilité** : terminaisons **00 (ronds), 20, 50, 80** (et en QML aussi **25, 75**).
- Ce sont des **hypothèses backtestées, pas des certitudes** — le prix ne réagit pas toujours. Usage : **comme CONFLUENCE** pour raffiner une zone large en se concentrant sur un prix spécifique. Pas obligatoire.
- *Exemple :* zone EURUSD H1 → seul le niveau se terminant par 20 (ex. **1.3220**) est dans la zone → on porte l'attention dessus. Contre-exemple : niveaux 00 et 50 présents mais le prix les casse sans réagir → **d'où l'obligation d'attendre une confirmation**.

### 5.10 Order Blocks « qui marchent » — le rôle du timeframe

- Le problème n°1 du choix d'un OB = le **TIMEFRAME**. En bas TF (M1/M5) il y a des dizaines de petites zones sans valeur.
- **Méthode :** partir d'un bas TF et **MONTER progressivement** (M5→M15→M30→H1→H4) jusqu'à ce que la structure devienne **CLAIRE et SIMPLE** (ni trop de détails, ni trop résumée) — c'est là qu'on voit la **VRAIE zone**. Les petites zones internes à une grosse impulsion ne sont pas signifiantes.
- Se méfier des « schémas » Instagram trop longs/compliqués dessinés a posteriori sur du LTF : ils ne marchent que s'ils **coïncident avec une zone du HTF**. Si le H1 ressemble encore à du M1, monter encore ; à H4 sans structure, **lire les bougies une à une** (price action).

---

## 6. Imbalance / FVG (fair value gap)

### 6.1 Définition

- L'**imbalance** (aussi « inefficiencies », FVG = Fair Value Gap) = l'**écart/vide** entre la **mèche du HAUT de la 1ère bougie** et la **mèche du BAS de la 3e bougie** autour d'une bougie centrale (1 bougie derrière + les bougies devant du même côté).
- C'est un **vide non testé = zone fraîche = LIQUIDITÉ** qui attire le prix. Le prix a tendance à revenir combler ce vide (partiellement ou totalement) puis fait ce qu'il veut. L'imbalance **se rétrécit** à mesure que des bougies la comblent ; comblée entièrement → plus d'imbalance.

### 6.2 Règles d'usage de l'imbalance

- **On ne trade JAMAIS l'imbalance seule** (« c'est comme des trous ») — toujours en complément d'une supply/demand zone.
- **Imbalance OBLIGATOIRE** juste au-dessus d'une demand zone (ou juste en-dessous d'une supply zone) pour qu'elle soit de qualité. **L'entrée se fait dans la ZONE, pas au-dessus de l'imbalance.**
- **Une imbalance/liquidité SOUS une demand zone = zone fragile** (le prix ira ramasser cette liquidité plus bas avant de repartir) → attention.
- **Imbalance INTERNE :** en zoomant (M1/M5/H4) dans une grosse zone, on trouve des imbalances internes qui donnent le **niveau PRÉCIS** où le prix ira toucher → permet de **raffiner** (entrée sniper, SL serré, R:R 1:10/1:50/1:100).
- **Imbalance obligatoire sur la zone LTF de confirmation**, même si le HTF n'en a pas.
- **C'est le filtre de fraîcheur** : imbalance présente = zone fraîche/non mitigée = forte proba de réaction ; imbalance absente = déjà testée = fragile = **on ne fait rien**. Répété dans presque toutes les vidéos.

### 6.3 Entrer par rapport à la ZONE, jamais par rapport à l'imbalance

- Le prix réagit souvent **DANS** l'imbalance sans atteindre la zone. **Erreur :** entrer en bas de l'imbalance → le SL doit alors se placer en haut de la **zone** (car l'imbalance est faite pour être comblée) → **très mauvais ratios** (souvent 1:2 au mieux).
- **Règle : TOUJOURS entrer par rapport à la ZONE d'attaque** — **1 à 2 pips** en bas de la zone. Si le prix ne vient pas → tant mieux, on n'a rien perdu. **SL placé par rapport au high/low (extrémité de zone/bloc), JAMAIS en haut de la FVG.** **R:R minimum 1:2** avant le premier obstacle ; si la zone est très large : entrer au **MILIEU**.

### 6.4 Implied FVG (Implied Fair Value Gap)

- Inverse du FVG classique : les mèches des deux bougies adjacentes **se CROISENT/traversent** (pas de gap). **Tracé :** prendre le **MILIEU de la mèche de gauche + le milieu de la mèche de droite** → la zone entre ces deux milieux = l'implied FVG.
- Ça se trouve **PARTOUT** → à n'utiliser **que comme zone/obstacle** dans une analyse complète, jamais en isolation. Assimilé au **hidden base** : ne le considérer que si, en descendant sur le HTF (H4), il **contient une vraie zone** dedans. Le prix respecte souvent plus la zone intérieure que l'implied lui-même.

### 6.5 Unfilled Imbalance — le comblement n'est PAS obligatoire

- Question centrale : le prix doit-il **toujours** revenir combler l'imbalance ? **Réponse : NON.**
- Explication par Dow : dans une tendance haussière, dès que le prix fait un creux plus haut et casse le dernier pic, **il n'a plus de raison** de revenir combler une imbalance laissée derrière — la tendance est définie, le prix s'en va. **Les imbalances qui comptent sont celles de la NOUVELLE impulsion en cours.** Le prix ne comblera d'anciennes imbalances qu'en cas de **RETOURNEMENT**.
- Vouloir que chaque imbalance soit comblée rend le marché imprévisible. *Le prix doit respecter le bas du dernier creux pour maintenir la tendance ; s'il le casse = retournement probable, pas simple test d'imbalance.*

### 6.6 La seule FVG à forte probabilité — 3 secrets

1. **CONFLUENCE :** une FVG ne doit jamais être « dans le vide » — la soutenir par une **vraie zone** (demand/supply) et/ou un **vrai niveau** (support/résistance, inversion de polarité). Idéalement plusieurs supports. Une FVG dans le vide donne aussi un mauvais SL (obligé de le mettre très loin).
2. **SENS DU BIAIS/tendance :** une FVG dans le sens du biais et de la tendance a bien plus de chances de réagir.
3. **ÉVITER les FVG TROP LARGES :** elles poussent à des entrées irrationnelles (on entre haut pour ne pas rater alors que le prix va tester le niveau plus bas) ; préférer les vrais niveaux visibles à l'intérieur.

---

## 7. Range, Premium/Discount, Fibonacci, OTE, PD Arrays, HRLR/LRLR

### 7.1 Définir et utiliser le range (Fibonacci discount/premium)

- Le range se définit **TOUJOURS sur le TF supérieur**, entre la demand zone (bas) et la supply zone (haut). On le divise : **0 % (extrémité demande) / 25 % / 50 % (milieu) / 75 % / 100 % (extrémité supply).**
- Pour des **ACHATS** : **0-25 % = très intéressant** (surtout **0-10 %**, le « discount ») ; **25-50 % = acceptable mais moins fort** ; **>50 % = à éviter et commencer à SÉCURISER/prévoir une sortie** ; **75-100 % (zone rouge)** = **ne jamais acheter** même avec les meilleures confirmations. Symétrique pour les ventes (ne pas vendre sous 50 %).
- Le range **ÉVOLUE** : dès que le prix casse une borne (mouvement majeur), on **MET À JOUR** le range sur le HTF.
- **Ce n'est pas forcément une histoire de Fibonacci** : le range indique où entrer, où ne plus entrer, où sécuriser. Mais il **coïncide** avec Fibonacci (niveaux intéressants sous 50 %, voire sous 61,8 %).
- *Exemple :* une demand zone visible en H1 mais **située à l'intérieur du range H4** n'est pas tradable — la zone d'attaque se définit sur le HTF. On attend le prix à la borne basse du range avant d'aller en M15 chercher la confirmation.

### 7.2 Premium / Discount

- Tracer le **50 % Fibonacci** d'une jambe : **au-dessus = premium (zone de vente)**, **en-dessous = discount (zone d'achat)**.
- Jugé **peu utile / source de confusion** par le formateur : quand la configuration change, on se perd sur où est le premium/discount. Dépend des stratégies.

### 7.3 Fibonacci / OTE (Optimal Trade Entry)

- Le Fibonacci mesure la **profondeur de correction** (0 % = pic, 100 % = base). Statistiquement, les corrections vont **au moins à 50 %**, souvent plus profond.
- **RÈGLE de sélection de zone :** ne considérer QUE les zones situées **sous 50 % (mode agressif)** ou **sous 61,8 % (mode conservateur/sélectif — zones entre 61,8 % et 100 %)**. **Éliminer toute zone au-dessus de 50/61,8 % MÊME si elle a de l'imbalance.**
- **OTE = attendre un retracement profond (~62 %, au moins 62 %)** avant d'entrer. En tendance forte, le retracement est faible → le prix ne fait pas toujours de si gros retracements.
- **Combiner Fibo + imbalance :** garder uniquement les zones fraîches (imbalance) **DANS** la meilleure zone d'intervention. Ne PAS traiter un niveau Fibo précis comme entrée — c'est une **ZONE statistique**.
- **Répéter le Fibo** sur l'impulsion du **timeframe inférieur** (on peut y tolérer **50 %** car on est déjà dans la bonne zone HTF).
- Tracer avec **corps préféré** (clôtures respectées par tous les brokers) mais **mèche OK sur brokers régulés**.
- Niveaux Fibo cités : **23 % (le plus faible, critiqué), 38 % / 38,20 %, 50 %, 61,8 % / 62 %, 71,8 %, 100 %** ; extensions **70, 80, 118**.

### 7.4 PD Arrays (Premium/Discount Arrays — ICT)

- **P = Premium, D = Discount, Arrays = classement d'éléments importants.** Étapes :
  1. **biais clair** (daily minimum, aussi weekly/monthly) ;
  2. identifier le **RANGE HTF** (un pic + un creux), tracer le **50 % au Fibonacci** → au-dessus = **Premium (vendre)**, en-dessous = **Discount (acheter)** ;
  3. mettre en évidence les PD Arrays **par ordre de PROXIMITÉ** dans la correction.
- **Ordre (pour une vente, du plus proche au plus loin/haut) :** mitigation block **OU** breaker block (le plus proche) → liquidity void → FVG → Order Block (supply/demand) → Rejection Block → ancien High/Low.
- **Mitigation block = niveau qui n'a PAS ramassé de liquidité ; Breaker block = niveau qui A ramassé de la liquidité.**
- Idéalement, ces niveaux doivent tomber dans la zone **Premium (vente)** ou **Discount (achat)** — sinon ils perdent de l'importance. On ne sait pas d'avance sur quel PD Array le prix réagira : on **attend une confirmation** sur celui qu'il choisit.
- Verdict du formateur : concept **« pas important »** — c'est juste attendre une réaction **sous les 50 %** du retracement Fibonacci.

### 7.5 High/Low Resistance Liquidity Run (HRLR / LRLR)

- **Deux définitions :**
  - **(A) Par les OBSTACLES :** un TP à trajet « sale » (beaucoup d'obstacles : pics, OB, CP, supply/demand en chemin) = **High Resistance Liquidity Run** ; un TP à trajet « clean » = **Low Resistance Liquidity Run** (le formateur parlait de « trafic » clean/sale avant ICT).
  - **(B) Par la STRUCTURE :** en tendance haussière les pics sont faibles/faciles à casser (**LRLR**) et les creux sont solides (**HRLR**) ; quand la tendance bascule, un pic devient HRLR et les anciens creux deviennent LRLR.
- **Utilité :** ne pas se fixer des TP démesurés ; voir les niveaux comme des **OBSTACLES**, pas des liquidités à atteindre coûte que coûte ; le prix va **d'obstacle en obstacle**.
- **Multi-TF :** un niveau LRLR en daily peut être HRLR en H4 (obstacles intermédiaires) ; si le HTF est aligné et la confirmation solide, le prix atteint quand même au moins le niveau daily avant de casser ou pas.
- *Exemple Gold :* réaction sur une demand zone daily → prochain obstacle daily = LRLR daily mais HRLR en H4. HTF aligné → le prix atteint le niveau daily (**19 520** mentionné), le teste, ne peut pas le casser (niveau daily fort, souvent testé **2-3 fois** avant cassure).

---

## 8. Raffinement & sniper entry

### 8.1 Le raffinement (sniper entry des Order Blocks)

- **Zoomer DANS la zone d'attaque HTF** (descendre de TF) pour trouver les sous-zones internes. **Règle : pour raffiner, il faut de l'IMBALANCE à l'intérieur en LTF** ; s'il n'y en a nulle part sauf sur la zone HTF, on ne peut pas raffiner.
- On garde uniquement les **sous-zones NON TESTÉES (avec imbalance)**. Une **« zone extrême »** avec imbalance = forte proba que le prix aille jusque-là avant de repartir. Cela **serre le SL** et améliore drastiquement le R:R (ex. de **~4 à ~9-10**).
- **Règle SL importante :** sur entrée **directe sans confirmation**, placer le SL par rapport à la **zone HTF** (pas la sous-zone). Sur entrée **APRÈS confirmation** (nouvelle sous-zone valide créée), placer le SL sur **cette nouvelle sous-zone**.

### 8.2 Descente multi-TF pour raffiner (H4→M15→M1)

- Zone en H4 (trop large pour entrée directe) → attendre le prix dans la zone en M15 → attendre une **1ère cassure (CHoCH) M15** créant une nouvelle zone M15 → la zone M15 devient une « zone d'attaque du TF supérieur » → descendre encore en M1, attendre un autre CHoCH, entrer en M1 avec un stop **très serré**.
- On raffine par rapport à la **zone M15** (SL en haut de la zone M15), **PAS** par rapport à la zone H4. Potentiel **1:10 très facilement** quand le prix n'a pas fait de correction.

### 8.3 Technique mèche + pic (graphique en ligne)

- Pour raffiner en entrée directe : mettre le graphique en mode **LIGNE** pour ne voir que les clôtures/ouvertures (le « pic »), puis prendre en compte la **mèche** à l'extrémité de la zone **ET** le niveau de clôture/ouverture. Ces deux bornes définissent une **petite zone d'entrée très raffinée**. Risque : rater facilement des entrées, mais très bon R:R.

### 8.4 Split de risque sur 2 sous-zones (double entrée)

- Quand une zone HTF large contient **DEUX sous-zones valides** (chacune avec imbalance), placer **DEUX ordres limites**, un au bas de chaque sous-zone, avec le **MÊME SL** à l'extrémité de la zone HTF. On **répartit le 1 % total** : plus de risque sur l'ordre le plus à l'extrémité (le plus sûr, meilleur R:R).
- Répartition citée : **20-25 % du 1 %** sur la 1ère (la moins extrême), **75-80 %** sur la 2e (l'extrême) ; total = **1 % = 100 $** (ex. 20-25 $ + 75-80 $). Autre formulation : **20 % / 80 %**.
- **Si 3 zones ou plus :** ne prendre que **l'extrémité**, ou attendre une configuration/confirmation.

### 8.5 Traiter une zone sans imbalance interne

Quand la zone a de l'imbalance en bas (donc intéressante) mais **pas de sous-imbalance** pour raffiner : (1) attendre une confirmation qui crée une nouvelle petite zone à imbalance ; ou (2) entrer au niveau des **50 % (milieu)** de la zone (en acceptant de rater si le prix ne descend pas) ; ou (3) cibler un **prix institutionnel (00/20/50/80)** à l'intérieur.

### 8.6 Sniper entry — le vrai sens (processus, pas pixel)

- **Contre-intuitif :** le formateur montre des entrées ultra-précises mais dit que le « sniper » n'est **PAS** l'entrée au pixel. Le sniper = **(1) maîtrise totale de son arme/stratégie/plan**, **(2) PATIENCE extrême** (chaque « balle » = chaque trade coûte cher, on ne gaspille pas), **(3) respect du processus**.
- Ses entrées sniper sont prises **SANS confirmation** parce que la direction est déjà très claire via la stratégie principale (zone à très forte proba, mouvement trop rapide pour confirmer).
- **Le plus important n'est pas de toucher « l'œil »** (entrée parfaite) mais **d'atteindre/éliminer la cible (TP)** : entrée pixel-perfect ou prix qui frôle le SL avant de partir → **le profit réalisé est le même** (ex. **1000 $ risqué → 2000 $ TP identique**). Il peut rester **2 semaines** sans prendre position faute de SON setup. **Pas de FOMO** — les bonnes opportunités sont rares.

---

## 9. Confirmation & modèles d'entrée

### 9.1 La confirmation = retournement de tendance (le cœur)

- **La seule confirmation utilisée : un RETOURNEMENT DE TENDANCE (CHoCH / MSS).** En tendance haussière, le 1er signe de baisse = **casse du dernier creux** par une **grosse bougie (displacement)**, pas un « semblant ».
- Les deux premières conditions (structure + bonne zone) **ne suffisent PAS**. On attend que le prix **REVIENNE dans la zone HTF, y pénètre BIEN** (ce qu'il fait avant d'entrer = inducement à ignorer), puis crée une **nouvelle sous-zone qui casse sa propre structure interne (CHoCH)**.
- **On ne cherche jamais le retournement sur le MÊME TF que la zone :** descendre de quelques TF jusqu'au « juste équilibre de détails ». Correspondances **indicatives (pas règle d'or)** : zone **Daily → confirmation H1** ; **H4 → M15** ; **M15 → M1**.
- Après le CHoCH, **attendre un RETRACEMENT** pour entrer (50 %, 61,8 %/OTE). **SL à l'endroit qui INVALIDE le scénario.** Plus le retracement est profond, meilleurs sont l'entrée ET le SL.
- **Ne chercher la confirmation que pendant la session** (sinon range sans mouvement → fausses confirmations).
- **Règle anti SMC-Trap : ne JAMAIS entrer sans confirmation.**

### 9.2 Analyse multi-timeframe : séquences et rôles

- **Séquence = combinaison de TF.** Trois types : **HTF** (biais + direction + zones + range), **ITF** (intermediate, non obligatoire, raffinement + confirmation intermédiaire), **LTF** (confirmation finale + exécution + trailing + gestion). L'ITF sert quand l'écart HTF↔LTF est trop large (ex. H4→M1 : passer par M15).
- **HTF minimum = H4 + D1 (Daily)** — très observés, et « les timeframes supérieurs ont toujours raison » (surtout le Daily). On peut définir un HTF plus bas (M15/H1) mais il faut être expérimenté et **toujours jeter un coup d'œil au-dessus**.
- **Le LTF se choisit par les DÉTAILS** (assez de pics/creux pour analyser la correction), pas un TF standard fixe. On descend progressivement : ex. USDJPY, H2 = rien, H1 = pas clair, M30 = pas encore clair, **M15 = enfin clair** → on s'arrête. Puis M1 pour la double confirmation.
- **Choix du TF de confirmation (règles pratiques) :** H1→M5 (parfois M3/M1) ; H4→H1 puis M5/M1 ; M15→M1. **Ne pas quitter H1 directement pour M15** (trop proche). **Entrée jamais en M15** (préférence M1/M2/M3, max M5).

### 9.3 Fractalité & réalignement

- Le marché est **fractal** : structures dans les structures ; les TF peuvent être **désalignés** (H4 haussier, M15 baissier, M1 range).
- **Réalignement** = quand un TF inférieur se repositionne dans le sens du TF supérieur (M1 se réaligne sur M15 → H4 → D1).
- **Réalignement PRÉMATURÉ = après le CHoCH** (première casse de retournement). **Réalignement TOTAL = CHoCH + BOS** (le TF a recréé les propriétés complètes d'une tendance : pic plus haut + creux plus haut).
- On entre souvent **après le CHoCH seul** (prématuré, plus risqué mais **plus proche de la zone**) ; le réalignement total arrive trop tard (loin de la zone). **Setup favori : entrer en M1, sortir en H4 → R:R immense.**

### 9.4 Règle d'or du CHoCH : être dans un obstacle/zone HTF

- Pour qu'un CHoCH provoque vraiment le retournement, la hausse/baisse doit **ARRIVER dans un OBSTACLE HTF** : grosse supply zone (retournement baissier) ou grosse demand zone (haussier), idéalement un order block. **Bonus** si l'order block est aussi dans le sens de la tendance HTF. **Le CHoCH seul dans le vide a peu de valeur.**

### 9.5 Mitigation block vs Breaker block

- **Mitigation block :** tendance baissière → le prix fait un creux qui **N'arrive PAS à casser le creux précédent** (échec = creux plus haut), puis casse le **dernier high avec le corps** (BOS de retournement) → on se positionne sur le niveau de résistance cassé pour un achat. Élément fondamental = **l'ÉCHEC** du prix à traverser le low précédent. Correspond à la **ligne de cou d'un double bottom**.
- **Breaker block :** le prix **RÉUSSIT** à casser le dernier low (nouveau plus-bas) **PUIS** revient casser le high et retester le niveau cassé pour continuer. **La seule différence = la présence ou non d'une manipulation.**
- Dans les deux cas, l'entrée se fait sur le **niveau cassé** (résistance→support ou support→résistance).
- **Critique :** mitigation block ET breaker block = **rien d'autre que la POLARITÉ classique** (support devenu résistance / résistance devenu support). Le **bearish/bullish breaker** est même « la preuve que c'est du support/résistance flip » — que le SMC prétend ne pas trader. Contradiction supplémentaire : le breaker accepte des retracements de **23 %** (le plus faible Fibo) alors que l'OTE exige ~62 %. **Verdict : concept rejeté comme inutile.**
- **Augmenter la probabilité (si on l'utilise) :** (1) attendre le prix dans une **grosse zone HTF** (H4/Daily/H1) ; (2) chercher la casse/confirmation sur un **TF inférieur** (jamais le même) ; (3) après la casse, le prix a **plusieurs choix de pullback** — marquer tous les niveaux possibles et **attendre une confirmation** sur celui que le prix choisit. SL classique en haut/bas du high/low.

### 9.6 Quasimodo Level (QML)

- **Setup de confirmation puissant basé sur la chasse au stop.** Schéma : en fin de tendance haussière, le prix casse **LÉGÈREMENT et violemment** le dernier plus-haut (ramasse stops vendeurs + buy stops), puis revient casser directement le dernier plus-bas → **chute violente**.
- Détecter la **bougie institutionnelle** qui crée l'avalement, tracer du **corps (ouverture) au pic** de la zone, mettre le sell/buy limit **légèrement sous/sur la zone** (ou milieu si trop large), **SL à 100 % de la zone**. Pas besoin de confirmation de bougie supplémentaire.
- **Rendre puissant :** chercher le QML **dans le sens de la tendance** sur une supply/demand forte ; exiger **cassure du pic (ramassage) + bougie institutionnelle + cassure de structure**. **Setup-dans-setup (HTF→M1)** pour R:R **1:10 à 1:20**. Confluences : niveaux **20/25/75/80**, ouvertures de session. **L'écart du ramassage doit être PETIT** (manipulation claire), pas un grand gap.
- *Exemple :* GBPUSD H1 → plusieurs tops → bougie ramasse la liquidité → BOS → sell limit dans la zone au niveau **1.3220** → entrée sniper, max atteint **~1:4**.

### 9.7 Wyckoff simplifié = confirmation uniquement

- On n'utilise Wyckoff **QUE comme méthode de confirmation** sur une zone d'attaque **déjà détectée** par la structure/SND classique.
- On ne retient que **2 éléments** : le **ramassage de liquidité** (**UTAD** en distribution / **Spring** en accumulation ≈ bougie institutionnelle) + la **cassure de structure** qui suit. **Le ramassage seul ne suffit pas** : c'est la cassure de structure qui confirme rétroactivement qu'il y a EU ramassage.
- On cherche ce schéma dans le TF inférieur, **DANS la zone d'attaque HTF**, et le prix doit bien **PÉNÉTRER** la zone (sinon = inducement). Le « composite man » = les institutions. Le reste de Wyckoff (phases, spring détaillé) est jugé **inutile à bûcher**.

### 9.8 AMD (Accumulation-Manipulation-Distribution) & Judas Swing

- **AMD** explique COMMENT une bougie d'un gros TF (daily/weekly) se forme dans les TF inférieurs. **Pré-requis absolu : avoir anticipé le BIAIS** (sans biais, AMD inutilisable).
- Pour une bougie daily **baissière** anticipée : après l'ouverture (**Midnight Open**), (1) **accumulation** (souvent un range en session asiatique), (2) **manipulation** = faux mouvement créant la mèche (ramassage de liquidité dans le sens opposé au biais), (3) **distribution** = le vrai mouvement.
- **Judas Swing** = le nom ICT du **faux mouvement initial** (la mèche), dans les deux sens, qui piège les traders avant le vrai mouvement.
- **Signal d'entrée obligatoire :** le prix doit **ramasser la liquidité PUIS casser la structure** (dernier creux/pic) **avec le corps** → confirmation que la manipulation est finie. On entre ensuite sur une **correction dans une zone (supply avec imbalance)**, SL au-dessus de la mèche, TP plus bas.
- **Rappel : 80-90 % des bougies ont des mèches des deux côtés** → ne pas se précipiter à vendre une grosse bougie baissière anticipée ; se positionner dans la formation de la mèche. **Nuance :** la mèche n'est pas TOUJOURS une manipulation (peut être un simple range LTF cassé) ; le price action explique aussi bien.
- **Timing :** setup à chercher **3-4 h après l'ouverture de session** (killzone). Ex. **SP500 : dans les ~4 h suivant l'ouverture de New York.**

### 9.9 Contre-tendance (autorisée sous conditions)

- On peut trader à contre-tendance **SI** la zone de contre-tendance est une **BONNE zone** ET qu'il y a une **très bonne confirmation** qui suit. Deux opportunités peuvent coexister (un achat contre-tendance ET une vente dans le sens du retournement).

### 9.10 MMXM (ICT Market Maker X Model)

- Modèle composé : **original consolidation + PDRA HTF + sweep + smart money reversal (breaker/mitigation) + FVG.**
- **C'est en réalité une analyse multi-TF déguisée :** il faut **TOUJOURS commencer par le biais HTF**, sinon on rate le côté « sell curve » / « buy curve » et on se perd en LTF.
- Reconstruit : (1) sur HTF (Daily/Weekly) identifier un **PDRA** (zone importante) et une **original consolidation** (peut être un simple pic) ; (2) attendre que le prix touche la zone et fasse une **manipulation/sweep** ; (3) **CHoCH / smart money reversal** ; (4) repère d'une **FVG** pour l'entrée ; (5) entrée après sweep+CHoCH, SL sous le low de manipulation, **TP vers la liquidité/pool (sortie conseillée ~1:2, ne pas exagérer)**.

### 9.11 ICT Silver Bullet

- **Killzones :** **London 3h-4h** (heure de New York, une seule killzone) ; **New York AM 10h-11h** + **New York PM 14h-15h**. Régler TradingView sur **New York = UTC-4** (heure affichée dans l'exemple : **2h51**). **Ne jamais déborder de la killzone.**
- Étapes : (1) session/killzone ; (2) **analyse de la DIRECTION** (la plus importante) → détermine le prochain **draw on liquidity** (baissier → previous daily/weekly low, low de session ; haussier → previous high) ; (3) **confirmation dans la killzone** : breaker/mitigation block en confluence (FVG, supply/demand) + **displacement** ; (4) **entrée sur FVG** (limite) en confluence avec l'**OTE** (retracement).
- **SL** au-delà du high/low invalidant, **JAMAIS en haut de la FVG.** **TP au prochain draw on liquidity (HTF), jamais au-delà** (c'est un obstacle).
- **Minimum Trade Framework (best price delivery ICT) : minimum 10 points pour les indices, 15 pips pour le forex** = potentiel de profit minimum entre entrée et TP. 15 pips pile = risqué ; **30-40 pips = confortable**.

### 9.12 Modèle complet ICT Mentorship 2022 (Stop Hunt + MSS + FVG)

Condensé de **40+ vidéos**. Séquence :
1. **Anticiper la prochaine bougie Daily (ou Weekly)** — on cherche un MOUVEMENT, pas la clôture exacte ; **liquidité + imbalance NE SUFFISENT PAS**, il faut un élément supplémentaire (ex. **swing high récent** orientant vers quelle liquidité sera prise).
2. Comprendre l'**AMD** (mèche/faux mouvement avant le vrai).
3. Être dans la **Killzone**.
4. Repérer une **liquidité en H1/M15** que le prix va manipuler ; **ATTENDRE que le prix dise que c'était une liquidité** (aller-retour à travers le niveau, clôture de l'autre côté).
5. Descendre en **M5/M1** pour la confirmation **MSS/CHoCH** — le **displacement doit se terminer DE L'AUTRE CÔTÉ** du niveau manipulé (sinon = simple pullback).
6. **Entrée sur FVG (OBLIGATOIRE dans ce modèle) : « s'il n'y a pas de FVG, il n'y a pas d'entrée. »**
- Tout = **Stop Hunt + Market Structure Shift.** **Quand le biais n'est pas clair :** repérer un bon niveau/FVG HTF et attendre une réaction/confirmation LTF **de l'autre côté** du niveau cassé.

---

## 10. Sessions, killzones et timing

### 10.1 La session de l'actif

- Chaque actif ne bouge vraiment que pendant **SA session de référence** : **SP500/Nasdaq = New York** ; **EURUSD = Londres + New York** (surtout le **chevauchement Londres/NY**). Le formateur utilise l'indicateur TradingView **« Session D »** (n'active que les sessions utiles).
- **Trader hors session = fort risque de trap/inducement/faux signaux** (les vrais mouvements institutionnels se font en session). Une zone/BOS parfaitement valide mais dont le **retest arrive HORS session** ne doit PAS être tradée. Non applicable au long/très long terme.
- **Nuance EURUSD scalp :** à la **clôture de Londres** il y a souvent changement de direction/consolidation → se concentrer surtout sur le **DÉBUT de Londres** (qui chevauche NY).
- *Exemple :* Nasdaq → trader uniquement **~13h à 22h UTC+1** (NY). Un BOS haussier EURUSD ignoré car le retest arrivait quelques minutes avant l'ouverture de Londres (et le biais HTF était baissier).

### 10.2 Killzones et volume par actif

- **Killzone** = tranche horaire de forte volatilité / gros mouvements, surtout en intraday/scalping. Le formateur **rejette** l'interprétation « heures où les algos interviennent » : pour lui = simplement les heures de **volume**, typiquement **~1h (parfois 2h) avant l'ouverture d'une session** (London, NY) jusque dans la session. Si une position « traîne », c'est souvent qu'on n'est pas dans une killzone.
- Il préfère parler de **« volume/périodes de mouvement »** plutôt que de killzone (jugée trop restreinte). En observant les bougies H4/H1, on remarque qu'**à quasiment la même heure chaque jour**, certaines bougies sont toujours grosses.
- *Exemples :* **GBPJPY (et EURJPY) : ~2h avant l'ouverture de Londres jusqu'à l'ouverture** = mouvements sérieux. **Gold : bouge dans les 3 sessions** mais pas dans toutes les tranches. Outils : **Forex Factory** / TradingView (régler le fuseau).

### 10.3 Horaires détaillés des sessions (fuseau réglé à GMT+00)

- **Sydney : 21h → 6h ; Tokyo : 0h → 9h ; Londres : 7h → 16h (parfois 17h) ; New York : 12h → 21h.**
- Chevauchement **Sydney-Tokyo : 0h → 6h** ; chevauchement **Londres-NY : midi → 16h**.
- Londres en **GMT+1 = 8h → 16h/17h** ; **ouverture Londres à 7h GMT**.
- **MEILLEURE zone d'intervention = chevauchement Londres-NY (midi-16h GMT)** : toutes les grandes institutions actives, mitigations et ramassages s'y produisent. En pratique : **trader du DÉBUT à la FIN de la session de Londres (7h-17h GMT).**
- **Heure limite de recherche d'opportunités : 17h GMT.** Le **spread devient problématique vers 21h-22h**.
- **RÈGLE STRICTE : l'entrée se fait UNIQUEMENT dans la session.** « Mon entrée, je la fais uniquement dans la section de Londres. Si la section de Londres ferme, même si j'ai une confirmation, je ne rentre plus. » Session fermée = marché en range, pas de volume, **fausses confirmations sans mouvement derrière**.
- **Spread par paire :** les paires **USD ont les spreads les plus faibles** ; **EURUSD = le spread le plus faible.** Paires de session asiatique citées : **AUDJPY, NZDJPY.**

### 10.4 Limite du SL en pips vs range de l'actif

- **Erreur grave :** prendre **SL 30 pips + R:R 3 = TP 90 pips** sans se demander si l'actif PEUT donner 90 pips à cet instant. Certains actifs **dépassent rarement 100 pips/jour** ; si l'actif a déjà fait **50 pips** dans la journée, viser encore 90 est irréaliste.
- En day trading, les objectifs en pips ne doivent pas être énormes : **SL 10 pips → 20 pips de profit** est bien plus atteignable que **SL 40 → 80 pips**.

### 10.5 Amplitude de la bougie daily déjà consommée

- Les bougies daily ont des amplitudes **assez régulières**. Si en cours de journée le prix a déjà fait une grande partie du mouvement, on est proche du **max d'amplitude** → **abandonner l'opportunité** même belle, ou passer en **BE** si déjà en position (la bougie suivante peut retracer ~la moitié de la précédente avec une longue mèche et prendre le SL). Les gros mouvements de A à B sans news sont rares.

---

## 11. Corrélations & SMT Divergence

### 11.1 Corrélation (positive / négative / nulle)

- **Relation entre 2 actifs sur la MÊME période.** Positive : A↑→B↑. Négative : A↑→B↓. Nulle : aucun lien.
- **Coefficient de corrélation : de -1 à 1 (ou -100 % à +100 %), pivot à 0.** Proche de +100 = positive forte (graphiques très ressemblants) ; proche de -100 = négative forte ; 0 = nulle. **On ne cherche PAS le POURQUOI, juste le FAIT** pour l'utiliser. Ici : corrélation d'**ACTIFS** (pas de devises isolées).
- Outil : **MATAF** (tableau coloré vert/rouge par timeframe). Exemples : **SP500/NASDAQ/US30** très fortement corrélés ; **GBPJPY/EURJPY = 90 %** en daily ; un exemple **~97 %** (EURCHF/EURJPY) ; **AUDUSD/NZDUSD = 18 %**. (En SMT, **SP500/NASDAQ ~98 %**.)

### 11.2 Utilité des corrélations (décorrélation & biais croisé)

1. **Choix d'actifs :** trader **SP500 + NASDAQ** simultanément = **doubler la même position** (1 % + 1 % ≈ 2 % sur le même flux) ; un achat sur l'un + une vente sur l'autre (positivement corrélés) = **signal d'erreur d'analyse**.
2. **Préférer des positions simultanées sur actifs à corrélation NULLE** → une news affecte l'un sans l'autre, résultats indépendants.
3. **Construire des stratégies sur actifs fortement corrélés mais ne trader qu'UN** des deux.
4. **Biais croisé :** 2 actifs corrélés **négativement** — signal fort de vente sur l'un + signal fort d'achat sur l'autre = **mini-biais rassurant**.

### 11.3 SMT Divergence (Smart Money Technique)

- Observer **2 actifs fortement corrélés positivement** (ex. SP500/NASDAQ ~98 %). Normalement ils bougent ensemble ; détecter une **irrégularité** où l'un ne suit pas = **divergence exploitable**.
- Jugé **très intéressant, supérieur à l'AMD**, car basé sur une corrélation réelle. On peut construire une stratégie entière dessus.
- *Exemple :* SP500 monte mais NASDAQ ne suit pas → divergence SMT signalant un retournement probable.

---

## 12. Trading des news

### 12.1 Méthode « déviation » (forecast vs actual)

- Sur **ForexFactory** : régler le fuseau, filtrer l'impact **rouge (fort) / orange (moyen)** (jaune = faible ; l'auteur **ne coche que rouge + orange**).
- Ce qui fait bouger = **l'ÉCART SIGNIFICATIF (déviation) entre ACTUAL et FORECAST**, pas juste « positif/négatif ». **Actual > Forecast = bon pour la devise, MAIS il faut un écart minimum significatif.** Les prévisionnistes sont très bons (souvent forecast = actual) → pas de mouvement.
- **Difficulté :** il faut collecter l'historique (Excel, **investing.com sur 5+ ans / depuis 2018 / max**) pour connaître l'écart minimum significatif de **chaque** news. **L'auteur a abandonné** (trop laborieux). Exemples historiques cités : **0.1/0.1 ; 4.7 ; 4.9/5.0 ; 5.4/5.4 ; 0.8/0.7 ; 3.0/3.0**.

### 12.2 Méthode straddle (buy-stop / sell-stop)

- Poser un **BUY STOP au-dessus d'un pic** + un **SELL STOP sous un creux**, chacun avec SL. À la publication, le côté qui déclenche violemment survit → **supprimer l'ordre opposé** et manager. **Danger :** le prix déclenche les **DEUX** et stagne au milieu. Conseil : **trailing stop automatique** (réglable sur MT5, décale le SL de ~10 pips).

### 12.3 Spread & Slippage

- **SPREAD :** augmente fortement lors des publications → sort les positions / empêche de scalper.
- **SLIPPAGE :** décalage entre l'envoi de l'ordre et son exécution serveur. Exemple : **ordre buy à 7.00 exécuté à 7.02** ; **SL touché à 8h00 mais exécuté à 8h01** → si le broker n'exécute pas à temps, il clôture bien plus bas → **sortie en perte alors qu'on était en profit** (vécu par l'auteur sur un compte financé). Ce n'est pas forcément la faute du broker : les mouvements news sont trop rapides.
- **Ne jamais trader la news sur son capital principal** → ouvrir un **sous-compte financé dédié (500-1000 $)** qu'on accepte de risquer totalement.

### 12.4 Méthode maison = ne pas trader la news

- **Rester HORS marché, aucune position pendant une news HIGH.** La news « faufile » le graphique (accélère les mouvements, souvent gros ramassage/manipulation). On **laisse la news avoir son effet PUIS** on interprète : si confirmation sur une zone d'attaque intéressante → on entre, sinon on passe. Analyse technique normale ensuite (structure, biais, zones, TF sup).

---

## 13. Plan de trading & gestion du risque

### 13.1 Le plan de trading (4 piliers)

Le plan est **bien plus large que la stratégie** (qui n'est PAS le plus important). Quatre éléments :

1. **SYSTÈME DE GESTION DU RISQUE (le plus important).** Être « super protecteur/défensif » d'un capital qui **ne doit jamais cramer**. « Protection du capital tout le temps. »
2. **STRATÉGIE (le plus facile) :** session, actifs, biais HTF (structure), zones d'attaque HTF, méthode de confirmation (CHoCH LTF → réalignement LTF sur HTF), entrée sur nouvelle zone LTF avec **imbalance obligatoire**.
3. **GESTION DES ÉMOTIONS :** s'étudier soi-même, identifier ses « démons » (peur, FOMO) ; une bonne gestion du risque en résout déjà une grande partie.
4. **DISCIPLINE :** système personnel pour respecter le plan (l'auteur cite méditation/prière). « Le plus difficile en trading, c'est la psychologie ; la stratégie est beaucoup plus simple. »

### 13.2 Système de gestion du risque (chiffres)

- **Risque par trade : 0,5 % à 1 % max** (**0,5 % si capital ≥ 2000 $** ; **1 %** recommandé pour un petit compte réel perso).
- **0,5 %/trade = 200 tentatives** avant de cramer ; **1 %/trade = 100 tentatives.**
- **Risque journalier : 1 % (voire 2 % max).**
- **Risque mensuel : 5 % à 10 % max** (à **réduire pour gros capitaux** : 10 % de 50k/100k = trop).
- **Contre-exemples de sur-risque :** 10 positions × 1 % = **10 %/jour** (mauvais) ; **5 %/semaine → 20 %/mois** (non acceptable).
- **R:R minimum visé : 1:3** ; chercher des setups à R:R élevé pour récupérer plusieurs pertes d'un coup (**sur 10 positions, 1 trade RR 1:10 récupère 10 pertes**).
- Autres formulations de risque : **0,85 % ou 1 %** pour tenter une contre-tendance ; capital **1000 $ → 1 % = 10 $** ; risque **10 $ → gain ~100-150 $** (RR 1:10 / 1:15).

### 13.3 Savoir s'arrêter

- **En perte :** streak de pertes / problèmes perso → **pause même sans atteindre la limite**. Les événements de la vie affectent la lucidité.
- **En gain :** ex. **+25 %/mois → stop, ou diviser le risque par 2 ou 4.** Ne pas laisser filer **25-30 %** de profit acquis.

### 13.4 Placement du SL et gestion active

- **SL placé EXACTEMENT à l'endroit qui invalide le scénario** (extrémité de zone/distal, au-delà du pic/creux swept), **jamais arbitraire, jamais sur l'imbalance/FVG, jamais 1-2 pips absurdes.**
- **Gestion active (trailing structurel) — LE levier de rentabilité :** ne jamais laisser le TP fixe. **Ramener le SL en BE après la 1ère cassure de niveau** (pour couvrir commissions/spread), puis **progressivement derrière chaque nouveau creux/pic VALIDE ou nouvelle zone OB** formée en chemin.
- **Ne considérer que les pics/creux VALIDES et les zones supply/demand** (pas chaque imbalance, sinon le SL ne serait jamais déplacé).
- **Sécuriser au franchissement de 50 % du range.**
- **Philosophie « boxe » :** les bonnes opportunités sont rares → quand ça passe, **profiter au max** (déplacer le SL intelligemment, ne pas couper trop vite) ; **perdre très peu quand ça rate.** « Le plan qui vous fait **perdre moins quand vous perdez** et **gagner beaucoup quand vous gagnez**. » R:R final observé jusqu'à **1:13** ; des trades sortis en **BE (0/0)** valent mieux qu'un stop.

### 13.5 Gestion des émotions & clôtures partielles

- Même avec tous les éléments (zone + displacement + entrée), on prend parfois un SL — c'est normal.
- Psychologiquement difficile de supporter un retour de **RR 1:2/1:3 → 1:1/BE** sans couper émotionnellement → prévoir une **formule (partiels / BE / entrée agressive)** adaptée à sa personnalité. **Mieux vaut sortir avec un petit profit qu'un SL.**
- **Approche ICT : clôtures partielles** (sécuriser dès **1:1, 1:2**, parfois 3-4 partiels sur une position) plutôt que viser un RR méga-élevé sans plan.

### 13.6 Deux positions (récupération rapide + runner)

- **Astuce 2 positions (50 %/50 % du risque) :** position 1 avec **petit TP (R:R 1:2)** pour récupérer vite le risque ; position 2 avec **TP lointain (runner)**. Si TP1 touché puis SL2 touché → on sort avec le gain de la position 1 (**break-even global, pas de perte**).
- Particulièrement utile sur **actifs très volatils** (indices synthétiques) où **stops plus larges** sont nécessaires.

### 13.7 Gestion de la position dans le range

- **Ne plus chercher d'entrée si le prix dépasse le MILIEU du range HTF** (signal dégradé au-delà) → passer à l'opportunité suivante, protéger, espérer la cassure.

### 13.8 Faisabilité du TP & obstacles

- **TP le plus intéressant = zone opposée du range / dernier creux-pic** (souvent zone de liquidité → augmente la proba d'exécution). Mais **ne jamais mettre le TP au-delà d'un obstacle** (double top, zone opposée, equal) en supposant que le prix le traversera. **Voir les niveaux comme des obstacles**, viser le **prochain obstacle atteignable**.

### 13.9 Divers

- **Diviser le risque sur 2 zones d'attaque** quand il y en a plusieurs (ex. 0,5R + 0,5R), en considérant surtout les zones **aux extrémités**, pas celles du milieu.
- **Crypto :** n'utiliser le SMC que sur les actifs à **intérêt institutionnel : #1 Bitcoin, #2 Ethereum.**
- **Ne pas évaluer une stratégie sur un seul trade.** Il suffit de **~5 bons setups par mois** pour des performances extraordinaires ; une stratégie reste rentable **à 40 % de winrate si R:R 1:3** (et l'exemple type est à **60 %** de réussite).

---

## 14. Journal de trading & backtest

### 14.1 Journal de trading (obligatoire)

- **Obligatoire, quel que soit le compte.** Outil recommandé : **Notion (ou Evernote)** — **PAS Excel local** (risque de tout perdre si le PC lâche, vécu).
- **Colonnes :** Date, Paire/actif, **capture HTF**, **capture setup LTF**, **capture d'exécution** (entrée/sortie glissée-déposée depuis MT4), Signal (buy/sell), Statut (**BE/Win/SL**), **PNL** (-1 = -1 % ; -0,5 = -0,5 % ; 0 = BE ; 0,6 = profit < 1R), **FOMO** (oui/non, ex. noté 8), **Why Win**, **Why Loss + Solutions**.
- On **ne met PAS** prix d'entrée/sortie/SL/TP (déjà dans MT4). But : **comprendre pourquoi on a gagné (répéter) / perdu (ne jamais répéter l'erreur)**. **Honnêteté indispensable.**
- *Exemples de journal :* USDJPY sorti BE (raison : zone large → solution : entrer au milieu si zone large). EURUSD SL Hit (raison : pas concentré, montage vidéo + WhatsApp → solution : être concentré, diviser le risque sur 2 zones). USDJPY gain **RR3** (entrée directe limite agressive dans zone raffinée M1). R:R du journal : **RR 10 (sorti BE), 2,6, 30 (SL Hit), 3 (gain), 2/3.**

### 14.2 Backtest — définition, utilité, limites

- **Backtest = expérience pour tester une hypothèse sur l'HISTORIQUE**, sans risquer son capital. **Obligatoire** pour : (1) vérifier soi-même qu'une stratégie marche (une stat annoncée reste une hypothèse) ; (2) **comprendre/maîtriser** la stratégie et découvrir ses variantes (une figure a plusieurs formes selon tendance/range/heure/actif/news) ; (3) trouver les **meilleures conditions** (actif, session, heures) ; (4) gagner en expérience/confiance.
- **LIMITE majeure :** le backtest **n'a PAS d'émotion/psychologie** (comme un robot). On peut être **rentable en backtest et pas en réel** → le problème = **les émotions, pas la stratégie**. C'est justement l'intérêt du démo : **zéro émotion** → si rentable en démo, la stratégie marche ; si échec en réel, le problème = psychologie.
- **Règle absolue : JAMAIS de backtest sans JOURNAL** (« un backtest sans journal n'est pas un backtest »). Noter toutes les observations pour bâtir des statistiques.
- Après backtest, **ne pas sauter sur un gros compte réel** : commencer petit (mais pas trop) pour gérer l'émotion.

### 14.3 Outils de backtest (Soft4FX & alternatives)

- **Logiciel principal : SOFT4FX** (Forex Simulator), s'intègre **uniquement dans MT4** (pas MT5). Version gratuite limitée + **version payante À VIE (~99 $ en 2020)**.
- Fonctions : **Data Center** (historique par actif/période, source **Dukascopy**), **annonces économiques intégrées** (filtrables par impact fort/moyen/faible et par paire), **New Simulation** (instrument, date de départ avec **~200 bougies daily d'historique derrière**, capital, GMT ou **New York Close**, **spread réel ou FIXE en points** [**100 pts = 1 pip, 150 = 1,5**], commission/lot, levier). Charts multi-TF (standard, seconde, range bar, Renko, tick), risque en % ou en $, ordres market/pending (buy/sell stop), SL/TP visuels avec **R:R en temps réel**, **clôtures partielles** (en gain ET en perte), BE, historique exportable, **indicateur de session active** (Tokyo/Sydney/London/NY), sauvegarde/reprise.
- **Recommandation :** utiliser un **spread FIXE** en backtest (éviter le bruit du spread réel) ; démarrer **quelques mois après** le début des données pour avoir de l'historique derrière.
- **Alternatives :** TradingView (replay limité au daily sans abonnement), FX Blue (gratuit, moins complet), cTrader (avancé). **BabyPips** cité (**~2,5 M visites/mois**) pour les bases.
- TF disponibles cités : Monthly, Weekly, Daily, H4, H1, M30, M15, M5, M3, M1, **secondes (10s/15s/30s), range bar (10/20 pips)**. Une bougie qui avale doit avaler **≥ 50 % du corps précédent** pour valider la zone. Exemple de risque backtest : **250 $** (SL à 249 $, TP à 600 $ ou 286 $) ; RR affiché en live **2,87 puis 1,x** ; date d'exemple : **4 janvier 2021 12h53**, MAJ données Gold **27/29 janvier**.

---

## 15. Psychologie, apprentissage et méta-concepts

### 15.1 Phase d'apprentissage & compte démo/cent obligatoire

- Tout trader passe par une **phase d'apprentissage** où il fera **beaucoup d'erreurs/pertes**, **même avec une stratégie qui marche** (temps d'adaptation). **Erreur fatale : appliquer les erreurs d'apprentissage directement en réel** (compte challenge acheté).
- **Il faut tout déverser en démo/cent d'abord.** Avantage clé du démo : **ZÉRO émotion** → si rentable en démo, la stratégie marche ; si ensuite échec en réel, le problème = **psychologie/émotions**, pas la stratégie. Cela évite de **changer sans cesse de stratégie**.
- **Une stratégie ne se maîtrise pas en 1 mois, ni forcément en 3 mois.** **90 % des traders sautent des étapes.** **Compte cent :** déposer **10 $** et se retrouver avec **1000 $** (réel mais faible enjeu) pour ceux qui n'aiment pas le pur démo. Passer en réel seulement après de bons résultats démo.
- **Choisir UNE stratégie fixe adaptée à SA personnalité et la conserver assez longtemps** pour la maîtriser, au lieu d'en changer à chaque stop.

### 15.2 SMC vs Retail — le faux débat

- Le SMC/ICT qualifie de **« retail » (inférieur)** toute stratégie classique (indicateurs, figures, trendlines, canaux, double top, ETE, S/R, breakouts). Or **« retail trader » = simplement un trader qui trade son argent propre** (quasi tout le monde) — abus de langage.
- **Argument central : TOUTES les stratégies peuvent être rentables.** Une stratégie = l'observation d'un scénario qui se **répète statistiquement** dans des conditions données ; aucune ne marche à 100 %. **Erreur des détracteurs :** ne montrer que les cas d'échec.
- **Les manipulations EXISTENT** (les fake breakouts sont des manipulations) → l'argument retail « les manipulations n'existent pas car le forex est très liquide » est faux ; **mais** la présence d'institutions n'EMPÊCHE PAS de profiter des mouvements avec une stratégie classique.
- **Ce qui fait un trader : la discipline et le choix d'une stratégie adaptée à SA personnalité — pas la stratégie elle-même.** L'order flow réel (Bookmap, Sierra Chart, NinjaTrader, Jigsaw, Atlas, footprint, carnet d'ordres) considère d'ailleurs le SMC/ICT lui-même comme du « retail » → **débat sans fin et inutile.**

### 15.3 On ne peut jamais trader comme les institutions (order flow)

- **Erreur grave :** analyser comme si on connaissait l'**INTENTION** des institutions. **Impossible** : juste en regardant des bougies, personne ne peut connaître l'**order flow institutionnel** ni les market maker programs. **ICT lui-même dit n'avoir jamais travaillé en institution.**
- Preuve par l'exemple : un **POI** censé être « là où les institutions se positionnent » fait souvent lui-même partie d'une autre ligne de tendance/liquidité → **raisonnement circulaire**.
- L'order flow institutionnel **existe** mais est **inaccessible** sur simple graphique (il se lit avec carnet d'ordres/footprint). **Bonne nouvelle :** savoir qu'on **ne peut pas savoir** pousse à se concentrer sur ce qui est **LISIBLE** — zones, order blocks, supply/demand — qui marchaient déjà bien avant.

### 15.4 Institutional Order Flow = structure du marché (critique)

- Le formateur **rejette l'institutional order flow d'ICT** comme une complication inutile : pour lui, l'order flow ne se distingue pas de la **structure via la théorie de Dow**. La notion de **« creux protégé » / « high protégé » est rejetée** : si un creux était vraiment protégé, pourquoi le prix le casse-t-il parfois ? C'est un creux comme les autres.
- La théorie de Dow (pics + creux de plus en plus hauts = haussier) est **« l'outil le plus puissant »**. « C'est ce trajet-là notre trading » (revenir tester au moins le dernier pic) ; la suite est inconnue → **on n'anticipe JAMAIS une cassure.**

### 15.5 Chartisme = SMC renommé

- Les patterns SMC sont du **chartisme classique renommé** : **double top = mitigation block** (2 tops, cassure de ligne de cou, retest, départ) ; **épaule-tête-épaule = variante** ; **breaker block = double top d'une autre forme** ; **support devenu résistance = la vraie explication derrière une « entrée FVG »**. Le « lavage de cerveau » du renommage fait qu'on ne voit plus le pattern classique.
- **Méthode maison :** lister TOUTES les possibilités price-action HTF pour un retournement, et à quoi elles correspondent en LTF ; garder celles qui **MATCHENT HTF+LTF** = ses méthodes de confirmation figées (backtestées).

### 15.6 SMC sur indices synthétiques (Deriv/Binary)

- **Ce qui marche :** structure/Dow (universelle), zones SND/CP, **confirmations/CHoCH obligatoire**.
- **Ce qui NE marche PAS :** liquidité, manipulation institutionnelle, mitigation, news, sessions — car **c'est le broker qui décide, pas les institutions**. (Binary = **24h/24, 7j/7**, pas de session/news/horaires ; low minimum **0,01 en 2018-19 → 0,001** aujourd'hui.)
- **Recommandations synthétiques :** retracements profonds **> 61,8 %**, gros timeframes, **stops larges**, **2 positions** (TP proche 1:2 + runner). Si un système est étendu à ces actifs : désactiver les modules liquidité/mitigation/news/session et basculer sur **structure + gros TF + stops larges**.

---

## 16. Récapitulatif des setups reproductibles (conditions exactes)

**S1 — Entrée multi-TF avec confirmation (setup de base du plan).**
1) Biais HTF (H4/Daily) par la structure. 2) Zone d'attaque HTF valide : ≥2 ERC + a éliminé la zone opposée précédente + imbalance au-dessus/dessous. 3) Prix atteint la borne du range HTF (**0-25 %** pour achat). 4) Descendre en LTF (M15/M1), attendre un **CHoCH** de retournement dans la zone (réalignement LTF sur HTF). 5) Entrée sur la nouvelle zone LTF **avec imbalance**, SL serré juste hors zone. 6) TP vers le pic/prochain obstacle, R:R **≥1:3 (souvent 1:7-1:10)**. 7) Trailing : déplacer le SL à chaque creux plus haut.

**S2 — Sniper entry sans confirmation (stratégie principale de l'auteur).**
1) Direction/biais très clairs. 2) Zone raffinée au maximum via l'**imbalance interne la plus extrême** (zoom M1/M5). 3) Entrée directe (bail limit) sur cette imbalance, **sans confirmation** (mouvement trop rapide). 4) SL au-delà de la zone raffinée (le prix peut le frôler). 5) TP fixe ; R:R **1:10 / 1:50 / 1:100** possibles. Patience : rester sans trader tant que le setup exact n'apparaît pas.

**S3 — Setup cœur « Structure + Zone + Confirmation » (M15→M1).**
1) BOS M15 (biais). 2) Zone M15 valide (a cassé la zone opposée + imbalance). 3) Prix pénètre bien la zone. 4) En M1 : nouvelle sous-zone qui casse sa vraie zone précédente (**CHoCH, corps**) + imbalance. 5) Entrée limite au bord de la sous-zone M1, SL selon sous-zone M1, TP près du haut/bas du range HTF. R:R fréquent **1:10 à 1:20**.

**S4 — Entrée post-manipulation / mitigation.**
(1) Figure de liquidité (equal high/low) ramassée = fausse cassure. (2) BOS/CHoCH opposé. (3) Entrée dans la zone de mitigation protégée (sens du biais HTF), SL au-delà du high/low de manipulation. Vérifier **imbalance** (= non encore mitigé) ; raffiner la bougie institutionnelle H4→H1→M15→M1 ; skip si pas d'imbalance.

**S5 — Pullback profond dans le sens de la tendance (Dow).**
Tendance confirmée ; le prix casse le pic précédent puis corrige ; **retracement ≥ 50 % (idéal deep pullback ~61,8 %)** ; confirmation sur zone/polarité ; objectif = retour tester au moins le dernier pic.

**S6 — CHoCH validé haute probabilité.**
Le mouvement arrive dans une **grosse supply/demand HTF (order block)**, idéalement dans le sens de la tendance HTF ; **CHoCH violent avec CORPS (displacement)** sur le TF de confirmation ; entrée sur retest ; SL au-delà du high/low invalidant ; gestion agressive (partiels/BE) avant l'obstacle.

**S7 — Range sur grosse zone HTF (accumulation/distribution avec sweep).**
1) Prix HTF sur zone solide. 2) LTF : range (base candles). 3) Attendre une **manipulation/sweep** (signal plus fort). 4) CHoCH de retournement. 5) Entrée dans le sens de la zone, SL au-delà du sweep, TP vers l'extrémité opposée du range.

**S8 — MMXM reconstruit en multi-TF.** (cf. §9.10.)

**S9 — ICT Silver Bullet.** (cf. §9.11.) Killzone → direction/draw on liquidity → confluence breaker/mitigation + displacement → entrée FVG en OTE → SL au-delà du high/low (jamais en haut de la FVG) → TP au draw on liquidity → **profit margin min 10 pts indices / 15 pips forex**.

**S10 — Modèle ICT 2022 (Stop Hunt + MSS + FVG).** (cf. §9.12.)

**S11 — Breaker / Mitigation block (polarité) confirmé.** Grosse zone HTF atteinte ; mitigation = échec à casser le low/high précédent + casse (corps) opposée ; breaker = nouveau plus-bas/haut PUIS casse opposée + retest. Confirmation sur TF inférieur ; marquer tous les pullbacks possibles ; entrer sur confirmation au niveau choisi ; SL en haut/bas du high/low.

**S12 — Quasimodo Level (QML).** (cf. §9.6.) Contexte : tendance forte + zone forte dans le sens de la tendance ; sweep léger et violent du dernier extrême ; bougie institutionnelle ; cassure de structure opposée ; sell/buy limit sous/sur la zone (confluence 20/25/75/80 ou open session) ; SL à 100 % de la zone ; setup-dans-setup HTF→M1 pour **1:10-1:20**.

**S13 — Wyckoff-confirmation (Spring/UTAD).** Structure + zone HTF détectées ; prix pénètre bien ; TF inférieur : ramassage (Spring/UTAD = bougie institutionnelle) + cassure de structure ; nouvelle zone validée avec imbalance ; entrée.

**S14 — AMD (daily baissier).** Biais daily baissier → Midnight Open → range/accumulation asiatique → **Judas Swing (mèche)** → ramassage → cassure du dernier creux avec le corps (M15/M5/M1) **3-4 h après l'ouverture** → correction sur supply avec imbalance → Sell Limit, SL au-dessus de la mèche, TP1 + TP2 plus bas.

**S15 — Order Block valide (demand, tendance haussière).** Tendance haussière → demand qui a cassé le pic précédent + imbalance + départ violent (grosses ERC) → **monter en TF** jusqu'à structure claire → prix revient → confirmation LTF (CHoCH) → entrée proximal, SL sous distal.

**S16 — Inducement évité (achat sur zone d'attaque).** Demand validée → **ignorer toute liquidité/coche AU-DESSUS (inducement)** → attendre que le prix pénètre bien la zone → il crée puis ramasse la liquidité DANS la zone + CHoCH → entrée sur la nouvelle demand, SL sous la zone, R:R possible **~10**.

**S17 — PD Array (vente HTF).** Biais daily/weekly baissier → range HTF tracé au Fibonacci → prix en zone **Premium (>50 %)** → touche un PD Array (mitigation/breaker → liquidity void → FVG → OB → rejection block → ancien high) → confirmation LTF → vente, TP en **Discount**.

**S18 — Displacement (breaker/mitigation).** Prix dans supply/demand → **cassure violente avec le corps** en TF clair (souvent H1) → entrée soit sur confirmation de bougie au niveau choisi, soit directe au niveau haut avec SL beaucoup plus bas + TP obstacle proche (ou retracement **61,8 %** pour entrée serrée).

**S19 — CHoCH-confirmation multi-TF (setup principal SMC/ICT).** Zone HTF valide avec imbalance, **< 50 % ou < 61,8 % Fibo** → prix pénètre la zone **pendant la session** → descendre de quelques TF → CHoCH (grosse bougie displacement) → retracement **50-61,8 %** → entrée sur nouvelle zone à imbalance → SL à l'invalidation → TP structure.

**S20 — Bougie institutionnelle, anticipation du 1er mouvement.** À l'ouverture de session, marquer le creux/pic significatif avant l'ouverture ; HTF (M15/H1) ramasse ; descendre **M5→M4→M3→M2→M1** jusqu'à figure claire (CHoCH + imbalance) ; s'arrêter ; entrée légèrement au-dessus de la zone (dans l'imbalance) ; TP niveau intéressant, manager.

**S21 — FVG haute probabilité.** FVG **dans le sens du biais** + soutenue par une **vraie zone** ET/OU un **vrai niveau** (S/R, inversion de polarité) + **pas trop large** → entrée sur la FVG en confluence, SL sous le niveau réel.

**S22 — Zone + confirmation (sans biais) / manipulation de zone.** Zone solide gros TF → prix arrive → confirmation → entrée (SL au-delà de la zone, TP obstacle suivant). Variante manipulation : fausse cassure + réintégration + displacement → entrée à la réintégration.

**S23 — Filtre Liquidity Run vs Sweep.** Avant toute entrée LTF sur une casse : biais HTF clair + zone HTF dans le sens du biais → **RUN** (prendre) ; biais/zone opposés → **SWEEP** probable (ne pas prendre).

**S24 — Filtre « casse idéale ».** Bougie de casse à corps plein + **≥50 % du corps au-delà** de la mèche extrême + idéalement **2e bougie entière** au-delà. Rejeter : casse par mèche seule, ou casse-corps réintégrée par la bougie suivante.

**S25 — Deux positions (Binary/volatil).** 50 %/50 % ; position 1 TP **1:2** (récupère le risque), position 2 runner. TP1 puis SL2 = break-even global.

**S26 — Scalping gros TF (buy/sell limit sans SL, ancienne méthode).** Niveau H4/Daily fort et serré ; buy/sell limit dans la zone (parfois milieu) ; **pas de SL**, **TP très faible 2-3-5 pips** ; à éviter pendant les news ; nécessite gros lots + expérience.

**S27 — News straddle (buy-stop/sell-stop).** Buy stop au-dessus d'un pic + sell stop sous un creux, SL chacun ; le côté qui déclenche violemment survit (annuler l'opposé) ; **trailing auto ~10 pips** conseillé.

**S28 — Hidden base évidente.** Repérer une mèche qui déborde/traverse la mèche précédente (Daily/H4) ; tracer la zone en gardant **uniquement la mèche** = supply/demand cachée, traitée comme une zone normale.

---

## Ce que cette formation apporte à OMNI (à tester en Zone 1)

> **Cadre (CLAUDE.md).** Zone 1 (backtest + démo) = liberté totale, on ne rejette rien par principe : chaque idée ci-dessous devient un **item à MESURER**, jamais une vérité imposée. On garde l'ancrage honnête du ledger — PF plafonne ~1,16, le filtrage IA/news mesuré inutile, le grid ruine, FIX 1R domine mesuré — mais **la charte autorise explicitement à re-tester** ces conclusions. Beaucoup de ces filtres sont **loggables à coût nul** via les flags ctx déjà présents (cf. mémoire `choch-ob-confluence`, `omni-config-hygiene`). Chaque item : **quoi**, **où ça touche dans OMNI**, **comment le tester en shadow/démo**.

### A. Biais & structure (le concept #1 de la formation)

- **A1 — Gate « biais HTF aligné » (H4 + D1, voire Weekly).** *Où :* règle/gate d'entrée en amont du signal CHoCH H4 ; module de biais (verrouiller la source = **structure Dow**, jamais la liquidité). *Test shadow/démo :* logger `bias_H4`, `bias_D1`, `bias_weekly`, `bias_aligned` sur les **2208 signaux** existants **sans filtrer**, puis comparer PF/winrate alignés vs non-alignés (2021-2026 costé), gate ON/OFF. Prévoir un mode « sans biais » pour périodes indéterminées.
- **A2 — Filtre « displacement / casse idéale » sur BOS/CHoCH.** *Où :* détecteur de structure / validation CHoCH. *Test :* logger `break_type` (wick|body|ideal), `% corps au-delà`, `break_body_atr` (corps/ATR), `reintegration_next_bar` ; backtester PF des casses `ideal` vs `body` vs `wick` sur EURUSD/USDJPY/XAU. Vérifie l'affirmation « les casses-mèche ne réagissent pas ».
- **A3 — Règle « pic/creux valide ».** *Où :* validation du swing point avant de compter un CHoCH. *Test :* compter les CHoCH actuels reposant sur un pic non-valide, mesurer leur taux de réussite ; activer `swing_valid` si nettement plus faible.
- **A4 — Feature « swing récent » comme orienteur du draw on liquidity.** *Où :* module biais/sizing IA 1×/jour (offline, pas de LLM live). *Test :* logger `recent_swing_direction`, corréler avec la direction gagnante.
- **A5 — Classer casses INTERNES vs EXTERNES (range HTF) et n'agir que sur les externes.** *Où :* détecteur de structure + définition du range HTF courant. *Test :* logger `break_internal_vs_external`, mesurer le winrate des CHoCH internes vs externes.
- **A6 — Méta-garde-fou anti-surajustement (« pas de vraie structure »).** *Où :* principe de conception du moteur de règles. *Test :* tout nouveau pattern complexe doit prouver un **gain OOS costé net** vs la structure simple avant embarquement ; sinon rejet (aligné avec « forcer le PF = surajustement »).

### B. Zones, Order Blocks & imbalance/FVG

- **B1 — Règle « constitution » (OB doit avoir éliminé la zone opposée précédente).** *Où :* règle d'entrée / qualité de zone ; c'est exactement la confluence CHoCH/OB du ledger. *Test :* logger `zone_eliminated_prev_opposite` ; comparer PF des OB qui cassent vs ceux qui ne cassent pas (déjà mesurable).
- **B2 — Gate imbalance/FVG fraîche sur l'OB d'entrée (LE filtre le plus répété).** *Où :* gate d'entrée + flags OB déjà loggés → vrai FVG detector. *Test :* logger `ob_has_imbalance`, `imbalance_position` (above/inside), `imbalance_size`, `zone_touched_before` ; segmenter les trades par présence/absence (**coût nul**), mesurer le gain de PF. Forte plausibilité (proche de l'edge OB validé).
- **B3 — Détection « déjà mitigé » (skip si pas d'imbalance résiduelle).** *Où :* gate anti-mitigation. *Test :* logger `zone_mitigated`, comparer l'espérance zones mitigées vs fraîches ; vérifier que le skip ne coupe pas trop de bons trades.
- **B4 — Gate « imbalance/liquidité SOUS la zone = fragile » (baisser le sizing ou skip).** *Où :* scoring de zone + gate/sizing. *Test :* logger `liquidity_below_zone`, comparer le taux de stop-out par extension basse ; mesurer l'impact DD.
- **B5 — Compteur d'ERC + largeur de zone + engulfing comme score de qualité d'OB (module le sizing).** *Où :* scoring OB, sizing pondéré. *Test :* logger `n_erc`, `zone_width_pips`, `engulfing_pct`, `body_ratio`, `departure_strength` ; corréler qualité de réaction (MFE/winrate) avec ces features. Distinguer base candle (<50 % amplitude) vs ERC (>50 %).
- **B6 — Anti-inducement : exiger pénétration réelle de la zone avant de valider.** *Où :* gate d'entrée. *Test :* logger `zone_penetration_pct`, `inducement_above/below` (equal high/low à X pips hors zone) ; corréler avec l'issue, tester un seuil minimal.
- **B7 — Confluence FVG/niveau + rejet FVG « dans le vide » et FVG trop larges.** *Où :* gate de confluence + sizing. *Test :* logger `fvg_supported_by_zone`, `fvg_width_atr`, `fvg_in_void` ; buckets supportée vs isolée, largeur < / > seuil ATR ; PF/DD par bucket.
- **B8 — Filtre « imbalance non comblée » (théorie de Dow).** *Où :* règle d'entrée. *Test :* logger `fvg_from_current_impulse vs old`, `structure_broken_since_fvg` ; comparer FVG de l'impulsion courante vs anciennes (éviter les entrées à contre-tendance).
- **B9 — Détecteur de HIDDEN BASE (H4/Daily uniquement) comme nouvelle source de zones.** *Où :* détecteur de pattern HTF-only + flag ctx. *Test :* logger les hidden base (mèche qui traverse / 2 bougies même couleur collées) ; mesurer si elles produisent des réactions exploitables ; **valider OOS avant embarquement**.
- **B10 — Implied FVG / hidden base activés seulement s'ils contiennent une vraie zone H4.** *Où :* détecteur + gate. *Test :* logger `implied_fvg_has_inner_zone`, backtester le taux de réaction vs implied « vides ».

### C. Range, Fibonacci, OTE, PD Arrays, obstacles

- **C1 — Filtre discount/premium (OTE) : achats seulement en 0-50 % du range (idéal 0-25 %, sous Fib 61,8 %), interdire 75-100 %.** *Où :* gate d'entrée basé sur `range_pct` / `fib_level`. *Test :* logger `range_pct`, `fib_depth`, `position_in_range_pct` ; comparer PF par tranche (0-25 / 25-50 / 50-75 / 75-100) et (<50 / 50-61,8 / 61,8-100 / >100). Recoupe la doctrine OTE du ledger.
- **C2 — Gate « milieu de range » (bloquer les entrées au-delà de 50 %).** *Où :* gate simple mécanique. *Test :* logger `entry_position_in_range_pct`, comparer PF avant vs après le milieu.
- **C3 — Définir et logger le RANGE HTF (`range_low`, `range_high`) ; protection/sortie près du haut.** *Où :* gate de zone d'intervention. *Test :* rejeter les entrées au-dessus de 50 %, mesurer l'effet DD/PF.
- **C4 — Module « obstacles/trafic » (HRLR/LRLR) pour le TP : viser le prochain obstacle atteignable.** *Où :* logique de TP. *Test :* logger `n_obstacles_to_tp`, `nearest_obstacle_dist`, `tp_is_beyond_obstacle` ; comparer « TP au 1er obstacle » vs « pool lointain » vs FIX 1R. Recoupe « FIX 1R domine ».
- **C5 — Classement PD Array par proximité comme grille de TP/points de réaction.** *Où :* module TP/obstacles. *Test :* mapper mitigation/breaker → liquidity void → FVG → OB → rejection block → ancien high/low ; mesurer combien de fois chaque niveau agit comme réaction/TP effectif ; calibrer un TP dynamique.
- **C6 — Daily High/Low & Previous Daily High/Low comme niveaux de liquidité / cibles TP.** *Où :* logger niveaux journaliers (bon marché). *Test :* logger `dist_to_PDH/PDL/DH/DL` ; mesurer si les sweeps s'y produisent souvent et si viser PDH/PDL améliore le taux d'atteinte vs TP fixe.
- **C7 — Confluence « round numbers » (00/20/50/80 ; QML 25/75).** *Où :* feature de scoring facultative. *Test :* logger `dist_round_level` sur tous les signaux ; tester si la proximité (<X pips) améliore l'espérance (probablement marginal, coût nul).

### D. Raffinement, sizing & entrées multiples

- **D1 — Raffinement LTF de la zone HTF (H4→M15→M1) pour serrer le SL (viser R:R 9-10).** *Où :* module d'entrée/sizing `refine_zone_ltf()`. *Test :* backtester **entrée brute H4 vs entrée raffinée LTF** sur XAU/EURUSD ; comparer R:R moyen, DD, PF **ET le taux d'opportunités ratées** (le raffinement fait rater des entrées).
- **D2 — Détecteur de bougie institutionnelle (engulfing + sweep) pour raffiner l'entrée.** *Où :* module de raffinement. *Test :* logger `inst_candle_found`, `refined_sl` ; mesurer si le R:R gagné compense les entrées ratées.
- **D3 — Double entrée à risque partagé (2 sous-zones, ex. 20/80 ou 25/75 du 1 %).** *Où :* module sizing multi-ordre. *Test :* logger `zone_width` + taux de fill de chaque sous-ordre ; comparer split vs entrée unique (RR moyen, fill rate, espérance, opportunités capturées).
- **D4 — Deux modes d'entrée A/B : « avec confirmation CHoCH LTF » vs « sans confirmation (limite imbalance interne) ».** *Où :* paramètre `entry_mode`. *Test :* backtest parallèle sur EURUSD/USDJPY/XAU ; comparer PF, DD, R:R moyen, **taux de fill réel** (l'intuition dit fill rare, mais la charte demande de mesurer).
- **D5 — Réalignement prématuré (CHoCH seul) vs total (CHoCH+BOS).** *Où :* `realignment_type`, `entry_mode ∈ {premature, total}`. *Test :* deux runs A/B ; comparer winrate, R:R moyen, DD (quel timing maximise l'espérance).
- **D6 — Entrée « robuste » (SL large + TP obstacle) vs entrée serrée au 61,8 %.** *Où :* module d'entrée (deux modes). *Test :* logger `fill_rate`, `RR_realise` ; arbitrer taux de fill vs qualité de R:R, par actif.

### E. Sorties, SL, trailing & runners

- **E1 — Trailing STRUCTUREL (BE après 1ère cassure, puis derrière chaque pic/creux valide / nouvelle zone).** *Où :* module de sortie (distinct d'un trailing ATR). *Test :* re-ouvrir la mesure **malgré « FIX 1R domine »** (charte l'autorise) ; backtester vs FIX 1R 2021-2026 costé, en particulier **sur XAU**. Logger MFE/MAE, `be_moved`, `be_trigger_level`.
- **E2 — TP plafonné au draw on liquidity / zone opposée du range (jamais au-delà d'un obstacle).** *Où :* logique de TP. *Test :* logger `next_draw_on_liquidity_level`, `tp_beyond_obstacle` ; A/B TP=obstacle HTF vs FIX 1R (taux de touche, PF ; peut baisser le winrate mais monter le R:R).
- **E3 — SL « à l'invalidation du scénario » (au-delà du pic/creux swept / distal) vs SL fixe.** *Où :* module SL. *Test :* logger `sl_invalidation_price` vs `sl_current`, `sl_beyond_swing` ; mesurer PF/DD/winrate (tradeoff winrate/R:R).
- **E4 — SL basé sur la volatilité (k×ATR), surtout XAU ; interdire les SL absurdes (1-2 pips).** *Où :* sizing/SL. *Test :* logger `atr`, `sl_atr_mult`, `sl_pips` ; comparer SL fixe vs k×ATR sur XAU/USDJPY, balayer k, minimiser le DD (**18,3 % actuel**).
- **E5 — Clôtures partielles à la ICT (sécuriser 1:1 / 1:2, plusieurs partiels) + runner (2e position TP lointain).** *Où :* module de sortie (partials). *Test :* d'abord **logger le MFE** de chaque trade gagnant pour mesurer combien de R était disponible ; puis simuler split 50/50 (TP1=1R + runner) et schémas de partiels vs FIX 1R (espérance, DD, variance) sur le portefeuille B.
- **E6 — Filtre « amplitude daily consommée » : cap du TP / passage BE si le range daily moyen (ATR) est déjà consommé.** *Où :* gate de sortie/sizing. *Test :* logger `daily_range_consumed_pct`, `atr_daily` ; corréler avec l'atteinte du TP ; caper le TP au range restant.
- **E7 — Filtre « faisabilité du TP » vs range journalier (profit margin min type 15 pips forex / 10 pts indices).** *Où :* gate R:R vs volatilité. *Test :* logger `tp_distance_pips`, `feasible_tp` ; rejeter les trades dont `tp_distance > k×ATR`, balayer k.

### F. Sessions, timing & exécution

- **F1 — Gate de session horaire par actif (Londres 07-17h GMT ; scorer l'overlap Londres-NY 12-16h ; EURUSD=overlap, XAU=multi-sessions, indices=NY).** *Où :* gate temporel + pondération. *Test :* logger `session`, `hour_bucket`, `in_session`, `is_london_open`, `is_london_close`, `in_killzone`, `hours_since_session_open` sur **tous** les signaux **sans filtrer** ; comparer PF/DD/winrate par bucket (toutes heures vs Londres vs overlap ; début-Londres vs clôture-Londres ; killzone vs hors). Activer le gate **seulement si l'écart est mesuré et OOS-confirmé**.
- **F2 — Gate NEWS renforcée (blackout ± X min autour des news HIGH).** *Où :* gate temporelle (ecocal HIGH 2023-26 déjà présent). *Test :* backtester avec/sans blackout **sur XAU** (très sensible), mesurer l'impact sur DD et les trades perdants extrêmes. **Re-tester même si « news inutile »** a été mesuré (charte l'autorise) ; l'intégrer aussi comme simple **feature de contexte** `news_high_within_X_min`.
- **F3 — Logger SPREAD & SLIPPAGE à chaque entrée/sortie réelle (démo VPS).** *Où :* logger d'exécution (observabilité Postgres/Telegram en place). *Test :* accumuler `spread_entry/exit`, `slippage_entry/exit` par heure et par paire ; identifier les fenêtres à éviter, alimenter F1/F2.
- **F4 — Filtre anti-range / displacement (skip si volatilité < seuil, session fermée).** *Où :* gate d'entrée. *Test :* logger `range_state` (ATR récent / volatilité relative), corréler avec les trades perdants « sans suite ».

### G. Corrélation, flux décorrélés & nouveaux setups

- **G1 — Gate de décorrélation portefeuille (interdire l'ouverture simultanée de positions >~80 % MATAF dans le même sens ; alerter achat+vente sur paire positivement corrélée).** *Où :* gate portefeuille/risk (prolonge le portefeuille B décorrélé). *Test :* logger `pairwise_corr` (matrice glissante), `corr_conflict`, `effective_exposure` ; simuler avec/sans gate, mesurer DD et corrélation des flux.
- **G2 — Confirmation croisée par corrélation négative (mini-biais).** *Où :* score de confirmation. *Test :* logger `neg_corr_pair_signal`, `cross_confirm` ; comparer l'issue cross_confirm=true vs false.
- **G3 — Flux SMT Divergence (paires fortement corrélées : XAU vs autre métal, indices) comme 4e flux décorrélé.** *Où :* nouveau détecteur SMT offline. *Test :* backtest costé + **OOS**, vérifier la décorrélation vs CHoCH H4 et AlphaGo **avant tout embarquement** (mémoire : prouver OOS d'abord).
- **G4 — Setup Quasimodo Level (sweep léger + CHoCH opposé + bougie institutionnelle, dans le sens de la tendance) comme flux additionnel.** *Où :* nouveau détecteur de signaux (shadow-only). *Test :* logger chaque QML sur les 12 paires ; PF/OOS costé ; vérifier décorrélation avant embarquement.
- **G5 — Exiger un SWEEP/manipulation avant l'entrée sur zone HTF (aligne l'edge « AlphaGo+sweep sur XAU »).** *Où :* gate d'entrée + `pre_entry_sweep`. *Test :* comparer PF entrées précédées d'un sweep vs sans, **étendre le filtre sweep de XAU vers EURUSD/USDJPY** pour voir s'il généralise.
- **G6 — Filtre Liquidity Run vs Sweep (biais HTF + zone HTF dans le sens de la casse sinon skip).** *Où :* gate d'entrée. *Test :* logger `run_vs_sweep_class`, `htf_zone_present`, `htf_bias_aligned` ; mesurer le taux de fausses casses évitées et l'impact winrate.
- **G7 — Détection des pièges de liquidité classiques (equal highs/lows, double top/bottom, trendlines) — n'entrer qu'après sweep+réintégration.** *Où :* détecteurs de patterns + `liquidity_trap_nearby`, `equal_hl_at_zone`, `swept_before_entry`. *Test :* mesurer si les entrées près de ces niveaux ont un DD/stop-out supérieur → justifier un gate d'attente de sweep.
- **G8 — Garde-fou de conception : détection de liquidité/sweep uniquement sur niveaux HORIZONTAUX (jamais trendlines).** *Où :* règle de conception du détecteur (AlphaGo+sweep déjà horizontal — à auditer). *Test :* audit du code pour confirmer qu'aucune logique n'utilise de pente ; si variante trendline existe, la comparer défavorablement.
- **G9 — Add-on de continuation directionnel (pyramiding sur ranges LTF alignés au biais Daily = re-distribution/re-accumulation prévisibles).** *Où :* règle multi-position. *Test :* backtester l'ajout de positions de continuation vs single-entry — **variante contrôlée, distincte du grid contre-tendance** (« le grid ruine » reste vrai).
- **G10 — Compteur de touches de niveau (plus testé = plus faible) comme modulateur de confiance.** *Où :* scoring de niveau. *Test :* logger `n_touches`, corréler avec la proba de cassure ; ajuster la confiance de réaction d'une zone.
- **G11 — Restreindre l'univers crypto à BTC puis ETH (si OMNI aborde la crypto).** *Où :* whitelist d'actifs. *Test :* backtester SMC sur BTC/ETH vs altcoins.

### H. Risque, compounding & circuit-breakers (Zone 1 = cartographier où ça casse)

- **H1 — Caps de risque hiérarchiques configurables (GV) : 0,5-1 %/trade, 1-2 %/jour, 5-10 %/mois + réduction auto (/2, /4) après objectif mensuel (+25 %).** *Où :* couche sizing/risque (Phase 0 roadmap). *Test :* simuler différents jeux de caps + règle de réduction ; mesurer DD, temps de récupération, %/an vs Portefeuille B (**PF 1,16, DD 18,3 %, +39,9 %/5 ans**).
- **H2 — Circuit-breaker comportemental (pause après N pertes consécutives ou DD intrajournalier).** *Où :* couche risque/gate journalier (GV : `max_consec_losses`, `daily_dd_stop`). *Test :* rejouer l'historique avec différents N, comparer courbe d'équité/DD max avec vs sans.
- **H3 — Sizing 0,5-1 %/trade AVEC compounding + réduction auto, courbe de croissance vs risque fixe.** *Test :* rejouer le portefeuille B avec réinvestissement des gains et risque dosé ; mesurer la courbe composée (viser les rares gros R:R 1:15 à x30).
- **H4 — Sizing agressif 5-10 %/trade pour cartographier la courbe de ruine (Zone 1 = apprendre où ça casse).** *Test :* comparer à 1 %, tracer DD/drawdown ; setup cœur à R:R élevé.
- **H5 — Modèle de qualité de setup (score de confluence) → sizing pondéré (rôle IA/risque 1×/jour défendu par la charte).** *Où :* sizing 1×/jour + `confluence_score` additif (zone validée + displacement + FVG/niveau + biais HTF + killzone + départ violent). *Test :* corréler score et résultat ; sizing croissant avec le score **sans toucher aux entrées mécaniques** ; mesurer PF/DD/compounding.
- **H6 — Sizing SL réaliste day-trading (plafonner le SL relatif à l'ATR ; ni trop large ni 1-2 pips).** *Où :* sizing/gate SL. *Test :* balayer une borne max de SL relative à l'ATR, mesurer l'expectancy vs SL structurels actuels.

### I. Observabilité, journal & backtest (méthode)

- **I1 — Logger intra-trade enrichi « style journal Notion / Soft4FX ».** *Où :* extension des flags ctx (plus haute valeur non-TC identifiée). *Champs :* `session`, `news_impact`, `spread`, `RR_planned/realise`, `MFE`, `MAE`, `holding_time`, `zone_large`, `choch_wick_break`, `distracted/context`, `exit_reason`, `why_win/why_loss` catégorisés. *Test :* agréger sur N trades démo, identifier les **catégories de pertes récurrentes** (comme le journal du formateur) et les buckets à espérance positive/négative, **sans changer les entrées mécaniques**.
- **I2 — Backtest replay « manuel » style Soft4FX (spread FIXE, New York Close, news intégrées) pour cross-valider le moteur automatique OMNI.** *Test :* comparer les stats du replay manuel vs moteur auto sur XAU/EURUSD (garde-fou de cohérence).
- **I3 — Marquer les actifs « broker-driven » (synthétiques Deriv/Binary) comme NON éligibles à la logique liquidité/mitigation/news/session.** *Où :* config par actif (`asset_class`) + branchement conditionnel. *Test :* si test sur synthétiques, comparer « structure pure gros TF » vs « liquidité/mitigation » (attendu : le second n'ajoute rien).

### J. Items « agressifs » à mesurer en démo (ne rien rejeter par principe)

- **J1 — Sniper sans confirmation** (limite sur imbalance interne raffinée, R:R 1:10/1:50/1:100 visé) : mesurer le **taux de fill réel** et l'expectancy.
- **J2 — Multi-positions / scalping de réaction** dans la zone (5-10 pips à chaque micro-réaction avant la cassure) : mesurer la courbe de risque.
- **J3 — Scalping XAU sur niveaux H4/Daily** (TP 2-3-5 pips, buy/sell limit, gestion active) : mesurer si un edge existe malgré le spread.
- **J4 — Contre-tendance** sur zone HTF opposée après CHoCH (risque 0,85-1 %+) : mesurer la courbe de ruine.
- **J5 — R:R méga-élevés (1:10, 1:100) AVEC plan de partiels** : mesurer si l'espérance survit aux coûts et au faible winrate.
- **J6 — Setup manipulation/inducement complet** (fausse cassure + réintégration + displacement) comme variante d'entrée agressive sur EURUSD/XAU.
- **J7 — Anticipation de bougie daily/weekly** (biais par mouvement, pas clôture) comme filtre directionnel supplémentaire, shadow vs biais structurel Dow.
- **J8 — News straddle buy-stop/sell-stop** avec trailing auto 10 pips sur XAU pendant news HIGH (isolé sur sous-compte démo) : mesurer le vrai comportement spread/slippage.

> **Principe de mesure.** Chaque item est d'abord **shadow-loggé sans filtrer** (coût nul quand les flags existent déjà), puis évalué en **backtest costé 2021-2026 + OOS** avant tout passage en démo/live. Aucune conclusion du ledger n'est un tabou : on la re-mesure, on garde ce qui bat honnêtement le Portefeuille B (PF 1,16 / DD 18,3 %), on jette le reste — **la mesure décide, pas la doctrine SMC.**
