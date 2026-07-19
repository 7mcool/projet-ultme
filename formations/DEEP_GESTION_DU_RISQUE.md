# LA GESTION DU RISQUE RENTABLE — Manuel complet et approfondi

> Formation en 3 vidéos (≈ 1,6 h au total) formant un triptyque cohérent sur le *money management* « rentable », du plus mécanique au plus philosophique :
> 1. **Comment Bien Calculer le Lot** — 23 min
> 2. **L'art du positionnement du Stop Loss en trading** — 35 min
> 3. **risk management strategy in trading** — 41 min
>
> Fil rouge : transformer le risque, d'une **fatalité subie**, en une **variable entièrement décidée par le trader**. La vidéo 1 donne l'outil de mesure (le lot exact), la vidéo 2 donne le placement intelligent (le stop structurel), la vidéo 3 donne le système global (la guerre et ses munitions).

---

## Table des matières

1. [Vue d'ensemble et philosophie du triptyque](#0)
2. [PARTIE 1 — Comment Bien Calculer le Lot](#p1)
3. [PARTIE 2 — L'art du positionnement du Stop Loss](#p2)
4. [PARTIE 3 — Risk management strategy (la guerre)](#p3)
5. [Récapitulatif : toutes les règles opérationnelles](#regles)
6. [Récapitulatif : tous les setups reproductibles](#setups)
7. [Récapitulatif : tous les chiffres verbatim](#chiffres)
8. [Citations clés de la formation](#citations)
9. [Ce que cette formation apporte à OMNI (à tester)](#omni)

---

<a id="0"></a>

## 1. Vue d'ensemble et philosophie du triptyque

Les trois vidéos ne sont pas indépendantes : elles répondent chacune à une question qui prépare la suivante.

| Vidéo | Durée | Question centrale | Réponse apportée |
|---|---|---|---|
| **1. Calculer le lot** | 23 min | *Combien de lots pour perdre un montant exact ?* | La formule `Lot = risque ÷ SL_pips ÷ valeur_pip` |
| **2. Positionner le SL** | 35 min | *Où placer le stop pour qu'il ait un sens ?* | Le SL se place sur la **structure** (creux/pic qui invalide le scénario), jamais en pips fixes |
| **3. Système de risque** | 41 min | *Comment survivre et rester rentable dans la durée ?* | Un **système écrit** : munitions (tentatives), plafond mensuel, gestion des séries, drawdown latent |

**L'idée-force qui traverse tout** : *« Ça veut dire que nous pouvons finalement décider de combien nous voulons perdre. »* Le marché est imprévisible, mais le risque, lui, est **prévisible et contrôlable**. C'est le seul paramètre que le trader maîtrise réellement — donc c'est là qu'il faut mettre toute son intelligence.

Une remarque logique importante liant vidéo 1 et vidéo 2 : le **nombre de pips du stop n'est jamais choisi arbitrairement**. Il *découle* du placement structurel du SL (vidéo 2). On place d'abord le stop là où il a un sens sur le graphique, on *lit* la distance en pips qui en résulte, puis on injecte ce nombre dans la formule du lot (vidéo 1). L'ordre est : **structure → pips → lot**, jamais l'inverse.

---

<a id="p1"></a>

## 2. PARTIE 1 — Comment Bien Calculer le Lot (23 min)

> **Objectif de la vidéo** : être capable de calculer en **moins de 5 secondes** le lot exact qui fait perdre un **montant précis** si le stop loss saute. Promesse répétée tout au long de la vidéo : « calcul en moins de 5 secondes ».

### 2.1 — Concept : les 3 éléments nécessaires au calcul du lot

Pour dimensionner une position afin de risquer un montant **exact**, il faut **exactement trois données**, ni plus ni moins :

1. **Le montant à risquer** — la somme précise, dans la devise du compte, qu'on accepte de perdre si le SL est touché.
2. **Le stop loss en pips** — la distance, en pips, entre le prix d'entrée et le niveau du stop.
3. **La valeur d'un pip** — combien vaut 1 pip pour la paire et le type de compte considérés.

Avec ces trois éléments et une seule formule, on obtient le lot qui **garantit** que si le stop est touché, la perte est *exactement* le montant voulu. C'est précisément ce qui fait dire à l'auteur : *« ça veut dire que nous pouvons finalement décider de combien nous voulons perdre »*. Le risque cesse d'être une conséquence hasardeuse du marché ; il devient une **variable d'entrée** choisie.

> **Exemple fil rouge de la vidéo** : capital 2000 $, risque 2 % → montant à risquer = **40 $** ; entrée EURUSD 1.1092, stop → **19 pips** ; compte standard EURUSD → valeur pip = **10 USD**.

---

### 2.2 — Concept : le montant à risquer (en % du capital, converti en devise)

Le montant à risquer est le **point de départ** et une **décision consciente** du trader : *« nous pouvons décider de combien nous voulons perdre »*. On l'exprime d'abord en **pourcentage du capital**, puis on le convertit en **montant absolu** dans la devise du compte.

Point crucial : ce montant est **indépendant de la largeur du stop**. On peut garder 40 $ de risque que le SL fasse 19 pips ou 100 pips — c'est le **lot qui s'ajuste** pour absorber la différence, pas le risque.

> **Exemple** : 2 % de 2000 $ = **40 $**.
> **Variante** : on décide de risquer **60 $** à la place → le lot augmente mécaniquement (voir 2.6).

---

### 2.3 — Concept : le stop loss en pips (distance mesurée, pas fixée)

Le SL en pips est la distance entre le prix d'entrée et le niveau du stop, obtenue par **simple soustraction des deux prix**.

**Astuce pratique MT5** : au lieu de sortir la calculatrice, faire un **appui long + clic droit** sur le graphique et **tirer** d'un point à l'autre (de l'entrée jusqu'au stop) : MT5 affiche directement la distance en pips.

> **Note d'honnêteté sur les chiffres de la vidéo** : l'auteur annonce **19 pips** pour l'entrée 1.1092. Or, l'app *Forex Calculator* qu'il utilise ensuite montre un stop à **1.10727** (donc 1.1092 − 1.10727 ≈ **19,3 pips ≈ 19 pips**, ce qui est cohérent). Le « 1.1012 » lu ailleurs dans la transcription donnerait 80 pips et est très probablement une **erreur de transcription** ; la valeur cohérente et à retenir est bien **≈ 19 pips**.

Lien fondamental avec la Partie 2 : ce nombre de pips **découle du placement structurel** du stop. On ne le fixe jamais arbitrairement — c'est tout l'objet de la vidéo 2.

> **Exemple** : 1.1092 (entrée) → ≈ 1.1073 (SL) = **19 pips**. Autre cas travaillé : SL élargi à **30 pips** pour le même risque de 40 $.

---

### 2.4 — Concept : la valeur d'un pip selon le type de compte

La valeur d'un pip dépend du **type de compte**, car celui-ci définit la **taille d'un lot** :

| Type de compte | 1 lot = | Valeur d'1 pip (règle standard) |
|---|---|---|
| **Standard** | 100 000 unités | 10 unités de la devise **de contrepartie** |
| **Mini** | 10 000 unités | ~1 unité (÷10 par rapport au standard) |
| **Micro** | 1 000 unités | ~0,1 unité (÷100 par rapport au standard) |

**Règle pour un compte standard** : *1 pip = 10 unités de la devise **de contrepartie*** (la 2ᵉ devise de la paire).

- EURUSD → contrepartie = USD → 1 pip = **10 USD**
- USDCHF → contrepartie = CHF → 1 pip = **10 CHF**

**Exception JPY** : les paires dont la **contrepartie est le yen** (XXXJPY) ne respectent pas la règle des 10 unités, à cause des **2 décimales** de cotation → *1 pip = **1000 unités de JPY***.

> Citation : *« Pour un compte standard, un lot correspond à 100 000 unités… un pip est égal à 10 unités de la devise de contrepartie… il y a seulement les devises de contrepartie JPY qui ne respecte pas la règle. »*
>
> L'auteur précise que **la plupart des traders utilisent le compte standard**.

> **Exemples** : EURUSD standard → **10 USD/pip** ; USDCHF → **10 CHF/pip** ; toute paire XXXJPY → **1000 JPY/pip**.

---

### 2.5 — Concept : LA formule de calcul du lot

C'est le cœur de la vidéo. La formule maîtresse :

```
                    montant à risquer
  Lot  =  ───────────────────────────────────────
              SL_en_pips   ×   valeur_d'un_pip
```

Formulé comme dans la vidéo : **« le lot qu'il nous faut prendre est égal à 1, divisé par 2, divisé par 3 »** — c'est-à-dire on prend le **montant à risquer (élément 1)**, on le **divise par le SL en pips (élément 2)**, puis on **divise le résultat par la valeur d'un pip (élément 3)**.

Le résultat est le **lot standard** à saisir pour que la perte au stop soit *exactement* le montant voulu.

**Comportements vérifiés par les exemples** :
- Si on **augmente le risque** → le lot **monte**.
- Si on **élargit le SL** → le lot **baisse**.

> **Les 3 exemples chiffrés de la vidéo** :
>
> | Montant risqué | SL (pips) | Valeur pip | Calcul | Lot |
> |---|---|---|---|---|
> | 40 $ | 19 | 10 | 40 ÷ 19 ÷ 10 | **0,21** |
> | 60 $ | 19 | 10 | 60 ÷ 19 ÷ 10 | **0,31** (0,32 dans l'app) |
> | 40 $ | 30 | 10 | 40 ÷ 30 ÷ 10 | **0,13** |
>
> L'auteur insiste : c'est **« aussi simple que ça »** et réalisable en **moins de 5 secondes**.

---

### 2.6 — Concept : la cohérence des devises (conversion obligatoire)

**LA seule vraie subtilité** du calcul, et un piège classique : le **montant à risquer** et la **valeur du pip** doivent impérativement être exprimés dans **la même devise** — celle du compte.

Si le compte est en **euros** mais que la valeur du pip ressort en **dollars** (cas EURUSD → 10 USD/pip), il faut **convertir les 10 USD en euros AVANT** d'appliquer la formule. Sinon, dit l'auteur, *« vous allez forcer les choses »* et le lot sera faux. Même logique si la contrepartie est le CAD (convertir en CAD), etc.

> Citation : *« Il faut que les deux devises là soient les mêmes… vous devez convertir les 10 dollars là en euros avant d'appliquer la formule. »*

> **Exemple** : compte en EUR, trade EURUSD → valeur pip native = 10 USD → **convertir 10 USD en EUR** d'abord ; ensuite risque (40 EUR) et valeur pip (en EUR) sont homogènes → la formule est valide.

---

### 2.7 — Outil pratique : l'application « Forex Calculator »

Pour tenir la promesse des 5 secondes, l'auteur recommande l'app **Forex Calculator** (disponible sur le **Google Play Store**).

**Réglages initiaux (à faire une fois)** :
- Paramètres → **langue** (ex. français)
- **Devise du compte** (ex. dollar)
- **Taille de position** → choisir **« lot standard »**
- **Levier** (ex. **1:100**)

**Menu de l'app** : taille de position, calcul SL/TP, valeur de pip, niveaux Fibonacci, points pivots.

**Pour la taille de position, saisir** : devise du compte, paire, balance, % risqué, prix d'ouverture (= entrée), stop loss.

**Astuce vitesse** : basculer sur les modes
- **« montant fixe du risque »** → on saisit directement **40 $** (au lieu de retaper balance + %),
- **« stop loss en pip »** → on saisit directement **19** (au lieu de retaper les prix).

Cela évite de re-remplir balance et prix à chaque trade.

> **Exemple de saisie complète** : devise USD, paire EURUSD, balance 2000, risque 2, entrée 1.1092, SL 1.10727 → résultat : **lot standard 0,21**, taille de position **20 000**, valeur pip **10 USD**. L'app affiche aussi l'équivalent **mini = 2,1** et **micro = 21**.

---

<a id="p2"></a>

## 3. PARTIE 2 — L'art du positionnement du Stop Loss (35 min)

> **Objectif de la vidéo** : placer le stop loss **intelligemment par rapport à la STRUCTURE du marché**, et non à un nombre de pips fixe. Le SL doit se situer *précisément au niveau qui invalide le scénario*, ni avant, ni au hasard.

### 3.1 — Fondement : le trading est basé sur des hypothèses

Concept philosophique clé : **« Tout est hypothèse en trading. »** Chaque décision de trading est une **hypothèse** qui peut se révéler **vraie OU fausse**. On ne contrôle **jamais** le marché.

Le stop loss est **l'outil qui nous protège quand l'hypothèse n'est pas vérifiée**. Ne pas mettre de SL revient à traiter le trading comme une **science exacte** où le prix *devrait* forcément monter — ce qui est faux.

**Conséquence opérationnelle** : avant chaque entrée, il faut connaître **les DEUX scénarios** :
- où l'hypothèse est **validée** (le prix va dans notre sens),
- où l'hypothèse est **invalidée** (= précisément là où se place le SL).

> Citation : *« Tout est hypothèse en trading… le stop loss nous permet de nous protéger au cas où notre hypothèse n'est pas vérifiée. »*
>
> **Exemple** : achat sur retest d'un niveau cassé → hypothèse validée = le prix continue à la hausse ; hypothèse invalidée = le prix casse sous le dernier creux → **le SL se place là**.

---

### 3.2 — SL classique en tendance haussière : sous le dernier creux valide

Dans une tendance haussière **saine** (pics de plus en plus hauts, creux de plus en plus hauts — *HH/HL*), on anticipe la formation du **prochain creux** via les **« zones d'attaque »**.

Logique d'invalidation : pour que la tendance **reste** haussière, le nouveau creux **ne doit pas descendre sous le dernier creux**. Donc le **seul** niveau qui invalide un achat = **la cassure du dernier creux**.

**Placement classique** (le plus répandu) : **SL juste sous le dernier creux valide**.

> Citation : *« Dans une tendance haussière nous allons privilégier les creux pour le positionnement du stop loss. »*
>
> **Exemple** : achat après confirmation dans la zone d'attaque ; SL sous le dernier creux ; le prix peut osciller, mais **tant qu'il ne casse pas ce creux**, le scénario haussier tient.

---

### 3.3 — Le problème du H4 et les 2 solutions pour resserrer

En **grand timeframe (H4)**, placer le SL sous le dernier creux donne un stop **énorme en pips** — l'auteur le juge **« pas rationnel »** (le risque en pips devient démesuré, ce qui écrase le lot et le R:R).

**Deux solutions pour resserrer** :

1. **SL sous la zone d'attaque après confirmation de bougie (en H4)** : au lieu d'aller jusqu'au creux lointain, on attend une **bougie de confirmation** dans la zone d'attaque et on place le SL **juste sous cette zone**.

2. **Descendre en M5 / M15** pour affiner : en zoomant sur la correction, on observe une **tendance baissière interne** puis un **retournement** sur la zone. On entre **après confirmation** et on place le SL **sous le dernier plus bas M5** — beaucoup plus serré que le creux H4.

**Exception importante** : si on prend un **retournement complet de tendance en H4 dès son début**, on **peut** légitimement mettre le SL **sous le dernier plus bas** pour **capter toute la tendance** naissante (le stop large est ici justifié par l'ampleur du mouvement visé).

> **Exemple** : H4 → entrée en zone d'attaque, SL sous la zone après confirmation de bougie ; **OU** descente M5 → SL sous le dernier plus bas de la structure M5.

---

### 3.4 — SL agressif : sous la bougie de confirmation

Variante **agressive** : après une **confirmation de bougie** (en M5 ou sur la zone d'attaque), placer le SL **directement sous la bougie de confirmation**.

L'auteur prévient : *« ça passe, sauf que c'est très agressif et le prix peut facilement taper ce stop »*.

**Point crucial** : si ce SL agressif saute, **cela NE signifie PAS que le scénario est invalidé** — car l'invalidation *réelle* est bien plus bas (sous le creux / la zone). C'est un **arbitrage** conscient entre un **stop serré** (meilleur R:R) et une **probabilité accrue de se faire sortir prématurément**.

> **Exemple** : confirmation M5 sur zone d'attaque → SL juste sous la bougie de confirmation, en sachant que l'invalidation réelle est plus bas.

---

### 3.5 — Le stop suiveur / trailing stop (la règle de validation du creux)

Le trailing stop consiste à **déplacer progressivement le SL** quand on est en profit, pour **protéger le gain** et **maximiser** le mouvement.

**RÈGLE FONDAMENTALE** : *un creux n'est **VALIDE** que lorsqu'il **casse le pic précédent**.* On ne déplace **jamais** le SL sous un nouveau creux tant que le prix n'a pas **cassé le pic précédent** (= confirmation).

**Procédure complète (tendance haussière)** :
1. Entrée → SL sous le **creux initial**.
2. Le prix monte, forme un creux, puis **casse le pic précédent** → le creux devient **valide** → on **remonte le SL sous ce creux validé**.
3. On attend le **creux suivant** + **cassure du pic** → on remonte encore le SL.
4. Répétition jusqu'à ce qu'un creux **NE casse PAS** le pic précédent → on **ne bouge pas** le SL → on se fait **sortir naturellement** (c'est souvent le signe d'un retournement).

Cette règle **empêche de déplacer le SL de façon précipitée** (erreur fréquente : remonter le stop sous un creux non confirmé et se faire sortir sur un simple pullback).

> Citations : *« À chaque fois qu'un creux casse le pic précédent, nous déplaçons notre stop-loss en bas de ce creux en question. »* — *« Le creux qui est ici… il devient un vrai creux lorsqu'il casse ce niveau-là. »*
>
> **Exemple** : le prix casse le pic → SL remonté sous le dernier creux ; répété jusqu'à ce qu'un creux ne casse plus le pic → sortie ; on a ainsi **capté toute l'impulsion**.

---

### 3.6 — Trailing en tendance baissière (l'inverse : les pics)

Symétrie parfaite du cas haussier :
- En **vente**, le scénario s'invalide quand le prix **casse au-dessus** → SL **au-dessus du dernier pic**.
- **Règle de validation** : un **pic** n'est valide que lorsqu'il **casse le pic précédent vers le bas** (la structure baisse).
- À chaque **nouveau pic validé**, on **descend le SL au-dessus de ce pic**.
- Mêmes **2 méthodes de resserrage** qu'en haussier (descendre de timeframe, ou confirmation de bougie sur zone d'attaque), et même **variante agressive**.

> **Exemple** : vente H4 → SL au-dessus du dernier pic ; ou descente en TF inférieur → SL au-dessus du dernier plus haut ; trailing en **descendant** le SL au-dessus de chaque pic validé.

---

### 3.7 — Sortie anticipée par divergence

**Alternative au trailing** pour sortir **plus tôt** : observer une **divergence** (par ex. entre deux pics du prix et l'oscillateur). Cela permet de **clôturer avant** que le trailing ne se déclenche, capturant ainsi le **sommet du mouvement** au lieu d'attendre la sortie mécanique (qui laisse toujours un peu de gain sur la table).

> **Exemple** : deux pics en fin de tendance haussière avec **divergence** de l'oscillateur → sortie anticipée près du sommet, plutôt que d'attendre le déclenchement du SL suiveur.

---

### 3.8 — Technique bonus : SL sous un DEUXIÈME obstacle (double obstacle)

Technique bonus que l'auteur dit utiliser **« très très souvent »** : au lieu de placer le SL sous le **premier** support, on le place sous un **DEUXIÈME obstacle / support** situé plus bas.

**Avantage** : le trade dispose alors de **deux barrières** (le 2ᵉ support + éventuellement un autre obstacle), ce qui **augmente ses chances de survie**. Le SL reste agressif mais devient **plus « intelligent »**.

**Recommandé surtout en timeframes inférieurs (M5, M1)**, où les obstacles s'enchaînent finement.

> Citation : *« Le principe consiste à mettre le stop loss en bas d'un deuxième obstacle… ça augmente encore plus nos chances. »*
>
> **Exemple** : zone d'attaque avec support 1 + support 2 plus bas → SL **sous le support 2** (le 2ᵉ obstacle), pas sous le support 1.

---

### 3.9 — Les erreurs de stop loss à éviter

**Erreur 1 — SL en nombre de pips FIXE.** Erreur grave et très fréquente chez les débutants : fixer un SL constant (toujours 15, 20, 40 ou 50 pips) quelle que soit la configuration. Problème : ce nombre fixe peut placer le SL à un niveau qui **n'invalide pas** le scénario (trop court) → on se fait **sortir alors que la thèse tient encore**. Le SL doit **toujours** être défini par rapport au **graphique / à la structure**, jamais standardisé.

> Citation : *« Ce n'est pas du tout bien de fixer des nombres de pips pour le stop loss… il ne faut jamais avoir un type de stop loss standard. »*
>
> **Exemple d'erreur** : mettre systématiquement 20 pips → le SL s'arrête **avant** le vrai niveau d'invalidation → sortie prématurée injustifiée.

**Erreur 2 — absence de SL / attendre la clôture opposée.** Ne pas mettre de SL et attendre que le prix casse *vraiment* la zone **et** qu'une bougie **clôture dans le sens opposé** avant de fermer manuellement. Dangereux car **« les choses peuvent aller très vite »** : la perte peut **déborder largement** avant que la bougie ne clôture. À relier directement au concept de **drawdown latent** (Partie 3, §4.10).

> **Exemple d'erreur** : position sans SL, on attend la clôture H4 opposée → un mouvement rapide creuse la perte **bien au-delà** du niveau prévu.

**Erreur 3 (transversale) — un SL qui n'invalide pas le scénario.** Que le stop soit trop court (erreur 1) ou inexistant (erreur 2), le vrai principe est qu'un stop **doit se trouver exactement au niveau qui rend le scénario faux**. S'il est ailleurs, il ne joue pas son rôle.

---

<a id="p3"></a>

## 4. PARTIE 3 — Risk management strategy in trading (41 min)

> **Objectif de la vidéo** : construire un **SYSTÈME** complet de gestion du risque, à travers l'**analogie de la guerre**. On passe du geste (calcul, placement) à la **doctrine**.

### 4.1 — Le trading, c'est la guerre (analogie centrale)

Analogie structurante : **le trading est une guerre**, et l'**adversaire est le marché**. Cet adversaire est **« fort, puissant, coriace »** ; il **« ne paie jamais la guerre »**, il **« gagne toujours »**, **« le marché a toujours raison »**. Il est **imprévisible** et libre de faire ce qu'il veut, **indépendamment de nos confirmations**.

**Conséquence** : il faut se préparer **très sérieusement**, et la meilleure préparation possible est une **bonne gestion du risque** (couplée à la discipline, la psychologie, la maîtrise des émotions).

> Citation : *« Le trading c'est la guerre, et l'adversaire est puissant… l'adversaire ne paie jamais la guerre, l'adversaire gagne toujours. »*
>
> **Exemple** : même avec une confirmation parfaite (cassure + retest), *« ça ne veut en aucun cas dire que le marché va forcément faire cela »*.

---

### 4.2 — Tout est probabilité / le meilleur setup peut perdre

Tout en trading est **probabilité** : il y a **au moins 2 issues** (gagner / perdre). Même une probabilité de gain élevée **n'exclut jamais** la perte ; même **1 %** de probabilité de perte est **réel** et peut **tout emporter** en l'absence de gestion du risque.

**Corollaire directement opérationnel** : **le MEILLEUR setup de votre système peut perdre**, car la probabilité de perte est toujours présente. Donc **aucun setup ne mérite un risque supérieur**.

> Citation : *« Votre meilleur setup peut perdre, votre meilleur système de trading peut perdre. »*
>
> **Exemple** : le setup préféré, qui se répète souvent, reste **soumis à la probabilité de perte** → il ne faut **pas** le surpondérer.

---

### 4.3 — La gestion du risque = la seule chose contrôlable

La bonne nouvelle : contrairement au marché (imprévisible), la gestion du risque est **prévisible** et **la SEULE chose réellement contrôlable**. *« Vous pouvez décider combien vous voulez perdre »* — 0,5 % par position, 5 % par mois, etc.

C'est ce qui rend l'imprévisibilité du marché **« pas trop grave »** : on ne contrôle pas le **résultat**, mais on contrôle l'**exposition**. L'auteur y voit **« ce qui fait la beauté du trading »**.

> Citation : *« La gestion du risque est la seule chose que vous êtes capable de contrôler véritablement. »*
>
> **Exemple** : décider — *« je veux perdre au maximum 0,5 % de mon capital sur cette position »* / *« 5 % par mois »* → paramètre **entièrement maîtrisé**.

---

### 4.4 — Se préparer à la guerre (3 temps)

Préparation en **3 temps** :
1. **Reconnaître qu'on peut avoir tort** à tout moment.
2. Viser une **protection MAXIMALE du capital**.
3. Être **AGRESSIF en matière de gestion du risque** — c'est-à-dire réfléchir à chaque trade à la **meilleure façon de protéger le capital**.

L'auteur pointe un paradoxe : les traders cherchent sans cesse **« la meilleure stratégie »** mais **jamais « le meilleur système de gestion du risque »** — alors que c'est ce **dernier** qui distingue les grands. Référence à **Larry Williams** : ce qui l'a fait, c'est **la gestion du risque et le contrôle de soi**, pas seulement le système d'entrée.

> Citation : *« Vous devez être agressif en matière de gestion du risque. »*
>
> **Exemple** : Larry Williams — performance due à la gestion du risque + maîtrise de soi, pas au seul système d'entrée.

---

### 4.5 — Les munitions : minimum 100 tentatives, idéal 200

Métaphore militaire : aller à la guerre avec **beaucoup de munitions** = disposer de **beaucoup de TENTATIVES** sur le marché. On **divise le capital par le nombre de tentatives** pour obtenir le **risque par position**.

| Munitions (tentatives) | Risque / position | Logique |
|---|---|---|
| **Minimum 100** | **1 %** | Seuil plancher de survie |
| **Idéal 200** | **0,5 %** | Confortable, absorbe de longues séries perdantes |

**Règle d'échelle** : plus le **capital est gros**, plus le **% doit être faible** (0,5 % sur 200 000 $ est **déjà trop** en montant absolu).

Tirer **un seul coup** en sachant l'adversaire puissant = **perdre d'avance** ; il faut de quoi **encaisser des séries perdantes** sans être éliminé.

> Citation : *« Je recommande d'avoir au minimum 100 munitions… les munitions ici c'est les tentatives que vous aurez sur les marchés. »*
>
> **Exemple** : capital 1000 $ ÷ 100 = **10 $/position** (1 %) ; ÷ 200 = **5 $/position** (0,5 %). Sur 200 000 $, 0,5 % = 1000 $ → **à revoir à la baisse**.

---

### 4.6 — Limiter l'exposition mensuelle (5–10 % max/mois)

Fixer le risque par position **ne suffit pas** : il faut **PLAFONNER l'exposition mensuelle**, sinon le trader multiplie les positions (10, 20, 100…) et **« ça gâte tout »**.

**Plafond recommandé : 5 à 10 % de risque maximum par mois** (10 % étant déjà trop pour un gros capital).

Ce plafond, **combiné au risque/position**, **borne mécaniquement le nombre de positions** et **force la sélectivité** (anti-*overtrading*). Devise de l'auteur : **« trader peu mais bien »**. Une fois le budget mensuel épuisé → **on arrête** et on travaille son **journal**.

| Plafond mensuel | Risque/position | Nb max de positions/mois |
|---|---|---|
| 10 % | 0,5 % | **20 positions** |
| 10 % | 1 % | **10 positions** |

> Citations : *« Limite également votre exposition par mois et je donne 5 à 10 % maximum de risques par mois. »* — *« Trader peu… trader très peu, mais bien. »*
>
> L'auteur note : *« 20 positions, c'est beaucoup »* — c'est amplement suffisant pour rester sélectif.

---

### 4.7 — Tout prévoir dans un système écrit (le « canvas »)

Le money management doit être un **système écrit et complet**, préparé **AVANT** d'ouvrir la moindre position (jamais improvisé en cours de trade). Il doit couvrir **au minimum** :
- **perte max par position**,
- perte max **par jour**,
- perte max **par semaine**,
- perte max **par mois**,
- **nombre max de positions**,
- **gestion de position** (comment on gère un trade ouvert),
- **méthode de calcul du lot**,
- tout ce qui touche à la **protection du capital**.

À traiter comme un **« canvas »** (un cadre) à **respecter** et à **adapter** à sa propre stratégie.

> **Exemple** : rédiger un document — risque/position 0,5 %, plafond 10 %/mois, max 20 trades/mois, SL structurel obligatoire, lot calculé **avant** entrée, etc. (l'auteur invite même à le lui envoyer sur Instagram).

---

### 4.8 — Les erreurs de money management à éviter

**Erreur A — l'erreur du meilleur setup.** Augmenter le risque quand on croit tenir « le meilleur setup ». Grave, car le meilleur setup **peut perdre** (probabilité). Il faut mettre **tous les setups sur un pied d'égalité**, avec le **même risque/position**.

> Citation : *« Il n'y a pas de meilleur setup. Il y a des setups qui ont tous les mêmes chances de perdre comme de gagner. »*
>
> **Exemple** : setup A jugé excellent → **NE PAS** passer de 0,5 % à 1–2 % ; garder le **même** risque que les autres.

**Erreur B — l'excès de confiance (baisser la garde).** Après un gros gain (ex. un **RR de 10**), le trader se sent **« tout puissant »**, baisse la garde, **« jette son arme »** — et se fait éliminer. Gagner un trade = **remporter une bataille**, pas la guerre.

> Citations : *« Gagner en trading c'est remporter une bataille. Ce n'est pas remporter la guerre. »* — *« On ne remporte jamais la guerre. »*
>
> **Exemple** : un RR 10 encaissé → euphorie → on augmente le risque / on relâche les règles → **élimination**.

**Erreur C — augmenter le risque après une série gagnante (au contraire : RÉDUIRE).** Corollaire opérationnel de l'excès de confiance : après plusieurs gains d'affilée, **NE PAS augmenter** le risque — au contraire, **RÉDUIRE l'exposition** pour **verrouiller un mois positif**. Si, en début de mois, on est déjà à **~20 % de performance** : soit on **ARRÊTE**, soit on **réduit sérieusement** le risque (ex. de **0,85 % → 0,5 %, voire 0,25 %**, selon la taille du capital). Objectif : **finir le mois positif**, pas tout rendre.

> Citation : *« Lorsque vous faites des gains d'affilée… il faut réfléchir à protéger votre capital… plutôt à réduire votre exposition. »*
>
> **Exemple** : départ 0,85 %/pos, déjà +10 à +20 % dans le mois → descendre à 0,5 % puis 0,25 %, ou **stopper**.

---

### 4.9 — Le Drawdown (DD) : la variation négative LATENTE

Définition centrale et souvent mal comprise : le **drawdown = la variation négative (latente, flottante) du capital**, c'est-à-dire la perte des **positions EN COURS**, pas seulement des positions **clôturées**.

**Erreur mortelle** : croire que **seules les positions fermées** comptent. Prendre une position **SANS SL** = s'autoriser un DD jusqu'à **−100 % du capital** (aucun mécanisme de contrôle).

**La bonne méthode** — contrôler le DD **EN AMONT** :
1. **Position sizing** (calcul du lot — Partie 1) → borne la perte potentielle.
2. **Poser le SL EN MÊME TEMPS que l'entrée** → jamais « après », jamais « plus tard ».

Ainsi, le DD est **borné par le risque prédéfini**.

> Citations : *« Le drawdown c'est la variation en négatif, la variation latente sur votre capital. »* — *« Prendre une position sans mettre un stop loss, ça veut dire que d'emblée vous vous autorisez à perdre tout votre capital. »* — *« Ce n'est pas les positions clôturées qu'on regarde pour le drawdown. Non, le drawdown c'est les positions en cours. »*
>
> **Exemples** : capital 1000 $, SL à −100 $ → DD max/pos = **−10 %** ; sans SL → DD potentiel **−1000 $ (−100 %)**. Une position qui descend à **−50 $** avant de revenir = **DD réalisé de −50** sur ce trade (même si elle se clôture à zéro).

---

### 4.10 — Le piège du DD chez les prop firms (FTMO)

Beaucoup échouent chez les fournisseurs de capital (**FTMO**, MyForexFunds…) car ils **confondent** le DD sur positions **clôturées** et le DD sur positions **en cours**.

Mécanisme du piège : une règle **« 5 %/jour »** sur un compte de **10 000 $** = **500 $**. Si on laisse une position **sans SL** descendre à **−600 $** (dépassant les 500 $ **en cours**) puis revenir clôturer à **−100 $**, on est **quand même ÉLIMINÉ** — car le **DD en cours** (le flottant) a **dépassé la limite**, indépendamment du résultat final. **Le DD se mesure sur le flottant.**

> **Exemple** : compte 10 000 $, limite 5 %/jour = 500 $ ; position en cours à **−600 $** → **éliminé**, même si elle clôture ensuite à −100 $.

---

### 4.11 — Les prop firms = source de « capital de survie »

Les FTMO / prop firms servent à **obtenir du CAPITAL**, **pas** à trader indéfiniment.

Raison : un **petit capital** (1000 $) ne permet **pas** de risquer confortablement 0,5 %/position → on cherche du capital via les fournisseurs pour atteindre un **« capital de survie »** (celui qui génère un **revenu mensuel** réel).

**Mais** on ne peut **PAS** vivre d'un compte prop **sur le long terme** : on peut respecter **toutes** les règles et être **quand même « out »** faute d'atteindre les objectifs (or une bonne performance mensuelle n'est **jamais garantie**). Donc le **but réel** : utiliser le compte prop pour **gonfler son capital PERSONNEL à côté**.

> Citation : *« C'est à ça que ça sert les FTMO… pouvoir gonfler votre capital personnel à côté. »*
>
> **Exemple** : acheter un compte FTMO → l'utiliser pour **financer / gonfler** son capital personnel, **pas** comme revenu pérenne.

---

### 4.12 — « Satisfaire ses démons ailleurs » : le compte casino séparé

Concept à la frontière de la **psychologie** et du **money management** : pour **tenir la discipline** sur le capital sérieux, se doter d'un **compte SÉPARÉ** dédié au **« défoulement »** (satisfaire ses démons).

Sur ce compte spécial — **petit**, qu'on est **prêt à perdre** (ex. **500–1000 $**) — on peut prendre des **risques violents** : doser, scalper agressif, **risquer 10 %/position**, tout miser sur une zone offre/demande raffinée, martingale. Si ça passe, tant mieux ; **sinon « c'est fini »** et on passe à autre chose, **en pleine conscience**.

**Règle absolue** : **NE JAMAIS mélanger** avec le **capital de survie** (où l'on respecte **toutes** les règles). Variante moins violente : diviser le compte « démons » en **5 ou 10 tentatives**. L'auteur l'assume : sa **1ʳᵉ vidéo** montre justement cette stratégie de *dosing* sur zone.

> Citation : *« Vous pouvez avoir un capital spécial où vous allez satisfaire vos démons… prendre des risques beaucoup plus violents. »*
>
> **Exemple** : capital sérieux protégé (0,5 %/pos) **+** compte « démons » de 500 $ où l'on dose tout sur une belle zone offre/demande, quitte à tout cramer.

---

<a id="regles"></a>

## 5. Récapitulatif : toutes les règles opérationnelles

**Calcul du lot (Partie 1)**
1. **`Lot = (montant à risquer) ÷ (SL en pips) ÷ (valeur d'un pip)`** — diviser l'élément 1 par le 2, puis par le 3.
2. **Toujours convertir la valeur du pip dans la devise du compte AVANT** d'appliquer la formule (cohérence des devises).
3. Tailles de lot : **standard = 100 000 unités ; mini = 10 000 ; micro = 1 000**.
4. Valeur pip (compte standard) = **10 unités de la devise de contrepartie** ; **exception JPY = 1 000 unités**.
5. **`SL en pips = |prix d'entrée − prix du stop|`** (astuce MT5 : appui long + clic droit et tirer pour lire les pips).
6. **Calculer le lot AVANT de prendre la position** (le sizing d'abord, jamais « lot d'abord puis SL ensuite »).

**Placement du stop loss (Partie 2)**
7. **Ne JAMAIS fixer un SL en nombre de pips constant** : le SL se place **toujours par rapport à la structure**.
8. Le SL doit se situer au niveau qui **INVALIDE réellement le scénario** (au-delà du dernier creux/pic ou de la zone), **pas avant**.
9. **Poser le SL EN MÊME TEMPS que l'ouverture** de la position (jamais « après », jamais « plus tard »).
10. **Tendance haussière** : SL **sous le dernier creux valide**. **Tendance baissière** : SL **au-dessus du dernier pic valide**.
11. **En H4 (SL trop large)** : soit SL **sous la zone d'attaque après confirmation de bougie**, soit **descendre en M5/M15** pour resserrer sous le dernier plus bas/haut.
12. **Trailing** : ne déplacer le SL sous un nouveau creux (haussier) / au-dessus d'un nouveau pic (baissier) **QUE** lorsque le prix a **cassé le pic/creux précédent** (creux/pic **validé**).
13. Si le nouveau creux/pic **ne casse pas** le pic/creux précédent → **NE PAS déplacer** le SL (laisser sortir naturellement).
14. **Technique double obstacle** : placer le SL **au-delà d'un DEUXIÈME support/résistance**, surtout en M5/M1.

**Système de risque (Partie 3)**
15. **Risque par position** : **1 %** (= 100 tentatives min) ou idéalement **0,5 %** (= 200 tentatives) ; **% plus faible si capital plus gros**.
16. **Plafond d'exposition mensuel : 5 à 10 % max** de risque par mois (viser le bas si gros capital).
17. **Nombre de trades borné** par le plafond mensuel : ex. 0,5 %/pos & 10 %/mois → **20 trades/mois maximum**.
18. **Même risque par position pour TOUS les setups** (pas de sur-risque sur un « meilleur setup »).
19. Après une **série gagnante** ou **~20 % de perf mensuelle** : **réduire** le risque (0,85 % → 0,5 % → 0,25 %) ou **arrêter** le mois.
20. **Ne jamais augmenter** le risque après un gros gain / RR élevé (excès de confiance = élimination).
21. **Mesurer le drawdown sur les positions EN COURS (flottant)**, pas seulement sur les positions clôturées.
22. **Rédiger un système de gestion du risque écrit AVANT de trader** (perte max /position, /jour, /semaine, /mois ; nb max positions ; méthode lot ; gestion de position).
23. **Isoler tout comportement agressif** (dosing, martingale, 10 %/pos) sur un **compte « démons » séparé**, jamais sur le capital de survie.

---

<a id="setups"></a>

## 6. Récapitulatif : tous les setups reproductibles

**Setup 1 — Position sizing exact (calcul du lot).**
Choisir le montant à risquer (ex. 40 $) → mesurer le SL en pips par rapport à la structure (ex. 19) → déterminer la valeur pip selon compte/paire (ex. 10 USD, converti en devise du compte) → **Lot = 40 ÷ 19 ÷ 10 = 0,21**. Si le SL est touché, perte = **exactement 40 $**.

**Setup 2 — Achat tendance haussière, SL classique.**
Tendance haussière saine (HH/HL) ; le prix revient en retest d'un niveau cassé / zone d'attaque ; **confirmation de bougie** ; entrée dans la zone ; **SL juste sous le dernier creux valide** (creux qui a cassé le pic précédent) ; invalidation = cassure de ce creux.

**Setup 3 — Achat H4 resserré via M5/M15.**
Signal en zone d'attaque H4 ; **descendre en M5/M15** ; y observer une tendance baissière interne + un retournement sur la zone ; confirmation de bougie ; entrée ; **SL sous le dernier plus bas de la structure M5** (bien plus serré que le creux H4).

**Setup 4 — Entrée agressive, SL sous la bougie de confirmation.**
Confirmation de bougie sur la zone d'attaque (M5 ou H4) ; entrée immédiate ; **SL directement sous la bougie de confirmation** ; conscient que le SL peut sauter **sans** invalider le vrai scénario (invalidation réelle plus bas).

**Setup 5 — Trailing stop haussier.**
Position acheteuse ouverte, SL sous le creux initial ; attendre que le prix **forme un creux ET casse le pic précédent** → remonter le SL sous ce creux validé ; répéter à chaque nouveau creux validé ; si un creux **ne casse pas** le pic précédent → **ne pas bouger**, sortie naturelle.

**Setup 6 — Trailing stop baissier (inverse).**
Position vendeuse ouverte, SL au-dessus du pic initial ; attendre qu'un **pic se forme ET casse le pic précédent** → descendre le SL au-dessus de ce pic validé ; répéter ; si pas de cassure → **ne pas bouger**.

**Setup 7 — SL double obstacle (bonus).**
Zone d'attaque avec **deux supports/résistances superposés** ; entrée après confirmation ; **SL placé au-delà du DEUXIÈME obstacle** (pas du premier) ; privilégier M5/M1.

**Setup 8 — Système d'exposition (money management).**
Risque/position **0,5 %** (200 tentatives) ; plafond mensuel **10 %** → **20 trades/mois max** ; **même risque tous setups** ; à **+20 %** de perf → réduire à **0,25 %** ou stopper ; **SL structurel + lot calculé avant entrée**.

**Setup 9 — Compte « démons » (agressif, isolé).**
Compte séparé (ex. **500–1000 $**) qu'on est prêt à perdre ; dosing/scalping agressif jusqu'à **10 %/pos** ou tout miser sur une zone offre/demande raffinée ; **aucune contamination** du capital de survie ; option : **diviser en 5–10 tentatives**.

---

<a id="chiffres"></a>

## 7. Récapitulatif : tous les chiffres verbatim

**Vidéo 1 — Calcul du lot**
- Calcul en **< 5 secondes** (promesse répétée)
- Capital exemple : **2000 $**
- Risque **2 %** → **40 $**
- Prix d'entrée EURUSD : **1.1092**
- Stop loss : **1.1012** (transcription) / **1.1072 / 1.10727** (cités dans l'app — valeurs cohérentes avec 19 pips)
- SL = **19 pips**
- Valeur pip standard EURUSD = **10 USD**
- **Lot = 40 ÷ 19 ÷ 10 = 0,21**
- Taille de position affichée : **20 000**
- **Mini lot = 2,1** ; **micro lot = 21**
- Variante risque **60 $** → 60 ÷ 19 ÷ 10 = **0,31** (0,32 dans l'app)
- Variante SL **30 pips** → 40 ÷ 30 ÷ 10 = **0,13**
- Compte standard = **100 000 unités**
- Compte mini = **10 000 unités**
- Compte micro = **1 000 unités**
- 1 pip = **10 unités** de la devise de contrepartie (compte standard)
- Exception JPY : 1 pip = **1 000 unités** de JPY
- Levier exemple = **1:100**

**Vidéo 2 — Placement du stop loss**
- SL fixes cités **comme erreurs** : **15, 20, 40, 50 pips**

**Vidéo 3 — Système de risque**
- **RR de 10** (exemple d'excès de confiance)
- Munitions **minimum = 100 tentatives** ; **idéal = 200 tentatives**
- **100 tentatives → 1 %** par position
- **200 tentatives → 0,5 %** par position
- Exposition mensuelle : **5 à 10 % max** par mois
- **10 %/mois ÷ 0,5 %/pos = 20 positions/mois**
- **10 %/mois ÷ 1 %/pos = 10 positions/mois**
- Gros capital cité : **200 000 $** (où 0,5 % est déjà trop)
- Risque de départ exemple : **0,85 %** par position
- Seuil de réduction : **+20 % de performance** → réduire ou stopper
- Réductions : **0,85 % → 0,5 % → 0,25 %**
- Capital 1000 $, 0,5 % = **5 $** par position
- Compte prop 10 000 $, 5 %/jour = **500 $**
- DD exemple : position à **−600** puis clôture **−100** → **éliminé** (dépassement en cours)
- SL à **−100 $**, prix à **−50** → DD réalisé **−50**
- Position sans SL sur 1000 $ → DD autorisé jusqu'à **−1000 (−100 %)**
- Perte **−100** sur 1000 $ = **−10 %** de DD
- Compte « démons » exemple : **500 $ à 1000 $**, risque jusqu'à **10 %** par position

**Métadonnées**
- Durées des vidéos : **23 min / 35 min / 41 min** (total **1,6 h**)

---

<a id="citations"></a>

## 8. Citations clés de la formation

> **Sur le calcul du lot**
> - *« Donc le lot qu'il nous faut prendre est égal à 1, divisé par 2, divisé par 3… le montant à risquer, divisé par le stop loss en PIP, divisé par la valeur d'un PIP. »*
> - *« Ça veut dire que nous pouvons finalement décider de combien nous voulons perdre. »*
> - *« Il faut que les deux devises là soient les mêmes… vous devez convertir les 10 dollars là en euros avant d'appliquer la formule. »*
> - *« Pour un compte standard, un lot correspond à 100 000 unités… un pip est égal à 10 unités de la devise de contrepartie… il y a seulement les devises de contrepartie JPY qui ne respecte pas la règle. »*
> - *« Calculer le lot avant de prendre des positions. »*

> **Sur le placement du stop loss**
> - *« Tout est hypothèse en trading… le stop loss nous permet de nous protéger au cas où notre hypothèse n'est pas vérifiée. »*
> - *« À chaque fois qu'un creux casse le pic précédent, nous déplaçons notre stop-loss en bas de ce creux en question. »*
> - *« Le creux qui est ici… il devient un vrai creux lorsqu'il casse ce niveau-là. »*
> - *« Ce n'est pas du tout bien de fixer des nombres de pips pour le stop loss… il ne faut jamais avoir un type de stop loss standard. »*
> - *« Le principe consiste à mettre le stop loss en bas d'un deuxième obstacle… ça augmente encore plus nos chances. »*

> **Sur le système de risque (la guerre)**
> - *« Le trading c'est la guerre, et l'adversaire est puissant… l'adversaire ne paie jamais la guerre, l'adversaire gagne toujours. »*
> - *« La gestion du risque est la seule chose que vous êtes capable de contrôler véritablement. »*
> - *« Votre meilleur setup peut perdre, votre meilleur système de trading peut perdre. »*
> - *« Je recommande d'avoir au minimum 100 munitions… les munitions ici c'est les tentatives que vous aurez sur les marchés. »*
> - *« Limite également votre exposition par mois et je donne 5 à 10 % maximum de risques par mois. »*
> - *« Trader peu… trader très peu, mais bien. »*
> - *« Il n'y a pas de meilleur setup. Il y a des setups qui ont tous les mêmes chances de perdre comme de gagner. »*
> - *« Gagner en trading c'est remporter une bataille. Ce n'est pas remporter la guerre. »*
> - *« Lorsque vous faites des gains d'affilée… il faut réfléchir à protéger votre capital… plutôt à réduire votre exposition. »*
> - *« Le drawdown c'est la variation en négatif, la variation latente sur votre capital. »*
> - *« Prendre une position sans mettre un stop loss, ça veut dire que d'emblée vous vous autorisez à perdre tout votre capital. »*
> - *« Ce n'est pas les positions clôturées qu'on regarde pour le drawdown. Non, le drawdown c'est les positions en cours. »*
> - *« C'est à ça que ça sert les FTMO… pouvoir gonfler votre capital personnel à côté. »*
> - *« Vous pouvez avoir un capital spécial où vous allez satisfaire vos démons… prendre des risques beaucoup plus violents. »*
> - *« Vous devez être agressif en matière de gestion du risque. »*

---

<a id="omni"></a>

## 9. Ce que cette formation apporte à OMNI (à tester)

> Cette section traduit la formation en **upgrades concrets** pour le système OMNI et le **Portefeuille B verrouillé** (EURUSD-OB + USDJPY + XAU ; 2021-2026 costé = **PF 1,16, DD 18,3 %, +39,9 %/5 ans**). Conformément à la charte **2 ZONES**, **tout est testable librement en Zone 1 (backtest + démo)** — y compris risque 5-10 %+, martingale, levier — le but étant de **mesurer où ça casse**, pas de se protéger d'un capital inexistant. Chaque item indique **quoi coder/logger** et **comment le tester en Zone 1**.
>
> **Ancrage honnête (rappel du ledger)** : le filtrage IA/ML/news de signaux est **mesuré inutile** (AUC ≈ 0,50) et le grid **ruine le compte** ; le PF plafonne honnêtement à ~1,16. Le rôle défendable de l'IA reste **risque/sizing 1×/jour**. La formation ci-dessus est **exactement dans ce couloir** : elle parle de **sizing et de gestion du risque**, pas de génération de signal. C'est donc son apport le plus directement exploitable.

### 9.1 — Sizing et cohérence des devises

- **Position sizing par montant-risque exact** — `Lot = risque ÷ SL_pips ÷ valeur_pip`, au lieu d'un lot fixe / risque approximatif, pour garantir une **perte identique par trade** quelle que soit la largeur du SL.
  - *Code/logger* : module sizing d'OMNI (calcul du lot avant envoi d'ordre) ; **ajouter la conversion devise pip → devise compte**.
  - *Test Zone 1* : sur le backtest costé du Portefeuille B, recalculer chaque lot avec la formule et **logger `perte_realisee_vs_risque_cible` par trade** ; vérifier que **l'écart-type de la perte/trade chute** et comparer **PF/DD avant/après**.

- **Vérification de cohérence des devises** dans le sizing (convertir la valeur du pip dans la devise du compte) — source classique d'erreur de lot sur les cross et les paires JPY.
  - *Code/logger* : module sizing (conversion pip value) ; logger `devise_compte`, `devise_contrepartie`, `taux_conversion`.
  - *Test Zone 1* : tester le sizing sur **EURUSD, USDJPY (règle 1000 unités)** et un **cross non-USD** ; vérifier que la **perte réalisée = risque cible à ±1 % près**.

- **Cap « nombre de tentatives »** : risque/position **dérivé de N tentatives cibles** (0,5 % = 200) plutôt qu'un % en dur, avec **réduction automatique** quand le capital grossit.
  - *Code/logger* : `risque% = 1 / N_tentatives` ; logger `N_tentatives_restantes`.
  - *Test Zone 1* : backtester **0,5 % vs 1 % vs 0,25 %** et tracer la **courbe de ruine/croissance** (compounding) ; inclure des **variantes agressives 5-10 %** pour cartographier où ça casse.

### 9.2 — Stop loss structurel

- **SL structurel obligatoire** (sous le dernier creux/pic **validé**) plutôt qu'un SL fixe en pips ou un ATR arbitraire — un creux/pic n'est valide que s'il **casse le pic/creux précédent**.
  - *Code/logger* : règle d'entrée + calcul SL ; logger le **type de SL** (fixe vs structurel) et la **distance au niveau d'invalidation réel**.
  - *Test Zone 1* : dupliquer CHoCH/AlphaGo en **shadow** avec « SL structurel validé » vs SL actuel ; mesurer le **taux de sorties prématurées** (SL touché puis reprise dans le sens) et le **R:R réalisé**.

- **Détecteur « le SL invalide-t-il vraiment le scénario ? »** : gate qui **refuse** un trade si le SL structurel est plus loin que le SL max autorisé par le sizing (**au lieu de tronquer** le SL).
  - *Code/logger* : nouveau **gate d'entrée** ; logger les rejets « SL structurel > SL max risque ».
  - *Test Zone 1* : compter combien de trades du backtest seraient **rejetés** et mesurer l'impact sur **PF/DD/nombre de trades** (skip vs prise avec SL tronqué).

- **Pose du SL AU MOMENT de l'entrée (atomique)** : refuser toute ouverture d'ordre **sans SL attaché** (empêche la position « sans SL » = DD −100 %).
  - *Code/logger* : logique d'`order send` ; `assert SL != 0` ; logger toute tentative d'ordre sans SL.
  - *Test Zone 1/démo* : injecter un scénario d'ordre sans SL → vérifier le **rejet** ; auditer les logs live du VPS pour confirmer que **100 % des ordres ont un SL**.

- **Technique « double obstacle »** (SL au-delà d'un 2ᵉ support/résistance) comme variante de placement testable.
  - *Code/logger* : calcul SL (détection du 2ᵉ niveau) ; logger `distance SL_1er_obstacle` vs `SL_2e_obstacle`.
  - *Test Zone 1* : comparer en shadow le **taux de survie** et le **R:R** des trades SL-1er vs SL-2e sur M5/M15.

- **Timeframe-drill pour resserrer le SL** (descendre en M5/M15 pour trouver le dernier plus bas/haut) au lieu d'un SL H4 large.
  - *Code/logger* : calcul SL multi-timeframe ; logger `SL_H4` vs `SL_LTF` et le R:R résultant.
  - *Test Zone 1* : rejouer les signaux H4 en calculant aussi un SL LTF ; mesurer si le **meilleur R:R compense** le risque accru de sortie prématurée (comparer PF).

### 9.3 — Sorties / trailing

- **Trailing stop « creux/pic validé »** (déplacer le SL seulement après cassure du pic/creux précédent) comme **option de sortie**, en complément du **FIX 1R** actuel.
  - *Code/logger* : module exits d'OMNI (ajouter un mode trailing structurel à côté de FIX 1R).
  - *Test Zone 1* : rejouer les trades gagnants historiques avec ce trailing, comparer l'espérance vs FIX 1R. **Le ledger dit FIX 1R domine — le re-tester quand même**, sans a priori (la charte l'autorise).

- **Sortie anticipée sur divergence** (RSI/MACD) pour clôturer avant le trailing en fin d'impulsion.
  - *Code/logger* : module exits + flag `divergence détectée` à chaque bougie de sortie potentielle.
  - *Test Zone 1* : logger en shadow les divergences aux sorties et mesurer le **gain/perte de R** vs la sortie réelle.

### 9.4 — Système d'exposition et budget

- **Plafond d'exposition mensuel dur (5-10 %)** qui bloque les nouvelles entrées une fois atteint.
  - *Code/logger* : nouveau **gate risque global** (compteur mensuel de risque engagé) ; `GlobalVariable` de cap mensuel.
  - *Test Zone 1* : simuler le cap sur 2021-2026 ; mesurer combien de mois auraient été plafonnés et l'effet sur **DD max (18,3 %)** et sur **+39,9 %/5 ans**.

- **Réduction dynamique du risque après performance (de-risking)** : baisser le risque/position quand la perf mensuelle dépasse un seuil (ex. +20 % → 0,5 % → 0,25 %) ou après une série gagnante.
  - *Code/logger* : `risque = f(perf_mois, streak)` ; logger `risque appliqué` vs `risque base`.
  - *Test Zone 1* : comparer la courbe d'equity **avec vs sans** de-risking ; mesurer si le **DD baisse sans trop couper** le +39,9 %/5 ans.

- **Contrainte « même risque pour tous les setups »** : vérifier qu'OMNI n'applique **aucun sur-sizing par type de signal** (anti « erreur du meilleur setup »).
  - *Code/logger* : audit des multiplicateurs par setup ; logger le **risque effectif par famille de signal**.
  - *Test Zone 1* : auditer le sizing par flux (**EURUSD-OB / USDJPY / XAU**) ; si un flux est sur-pondéré, **tester l'égalisation** et mesurer l'effet sur PF/DD du portefeuille.

- **Plafonnement du nombre de positions** simultanées et par jour (anti-overtrading), dérivé du budget mensuel.
  - *Code/logger* : gate d'entrée (compteur positions/jour et concurrentes) ; `GlobalVariable`.
  - *Test Zone 1* : mesurer la **distribution des positions/jour** et la **corrélation jours-surchargés / pertes**.

### 9.5 — Drawdown latent et observabilité

- **Détection du drawdown LATENT (flottant)** en plus du DD réalisé, avec **kill-switch** si le flottant dépasse un seuil intraday (utile pour des règles type FTMO).
  - *Code/logger* : logger l'**equity flottante par tick/barre** + gate kill-switch.
  - *Test Zone 1* : rejouer le backtest en enregistrant l'**equity flottante minute par minute** ; identifier les **pics de DD latent invisibles** sur les trades clôturés ; calibrer le **seuil kill-switch**.

- **Journalisation « système de risque comme canvas »** : logger, pour chaque trade, **toutes les bornes** (perte max /pos, /jour, /sem, /mois ; tentatives restantes) pour audit et amélioration continue.
  - *Code/logger* : extension du schéma **Postgres `trading-pg`** + digest email/Telegram.
  - *Test Zone 1 + démo VPS* : ajouter ces champs au logger ; vérifier qu'ils **remontent dans le digest** et permettent de **détecter a posteriori les violations de budget**.

### 9.6 — Séparation capital de survie / compte démons

- **Séparation stricte « capital de survie » vs « compte démons »** : flag de compte dans OMNI **interdisant les modes agressifs** (dosing/martingale/10 %) sur le compte réel de survie.
  - *Code/logger* : config EA `AccountRole = survie | demons` + gate désactivant les modes agressifs selon le rôle ; **relié à `AllowDemoOnly`**.
  - *Test Zone 1* : implémenter le flag ; tester en démo qu'un compte **« survie »** rejette bien les ordres au-delà du risque autorisé, et qu'un compte **« démons » démo** autorise le dosing pour **cartographier la ruine**.

### 9.7 — Liste condensée « à tester en Zone 1 »

1. Backtester le risque/position sur **0,25 % / 0,5 % / 1 % / 2 % / 5 % / 10 %** et tracer les **courbes de croissance ET de ruine** (compounding inclus), sans a priori.
2. Tester le **trailing « creux/pic validé »** contre le **FIX 1R** sur le Portefeuille B (remesurer même si le ledger favorise FIX 1R).
3. Tester la **sortie anticipée sur divergence** en shadow ; mesurer le R gagné/perdu vs la sortie mécanique.
4. Simuler un **cap d'exposition mensuel 5-10 %** sur 2021-2026 ; impact sur **DD 18,3 %** et **+39,9 %/5 ans**.
5. Tester le **de-risking dynamique** après +20 % de perf ou après série gagnante ; comparer la forme de l'equity curve.
6. Enregistrer le **DD latent minute par minute** pour révéler les pics invisibles sur trades clôturés et calibrer un **kill-switch** (utile FTMO).
7. Comparer **SL structurel validé vs SL fixe/ATR** : taux de sorties prématurées et R:R réalisé.
8. Tester la **technique double obstacle** (SL sous le 2ᵉ support) sur M5/M15 en shadow.
9. Tester le **SL resserré par timeframe-drill** (M5/M15) contre le SL H4 large : meilleur R:R vs plus de sorties prématurées.
10. Monter un **compte « démons » démo** (dosing/martingale, 10 %/pos, tout miser sur zone) pour mesurer empiriquement la **courbe de ruine** — la charte autorise explicitement grid/martingale/levier en démo.
11. Tester l'**égalisation stricte du risque** entre les 3 flux (EURUSD-OB / USDJPY / XAU) vs un éventuel sur-sizing ; mesurer PF/DD.
12. Vérifier en démo que **100 % des ordres OMNI** partent avec un **SL attaché atomiquement** (injecter un cas sans SL pour tester le rejet).
13. Tester la **conversion de valeur de pip** sur USDJPY (règle 1000 unités) et un cross non-USD pour valider l'exactitude du sizing.
14. Tester un **plafond de positions/jour** et de positions concurrentes dérivé du budget mensuel ; mesurer la corrélation jours-surchargés / pertes.

---

### Synthèse en une phrase

> **Cette formation n'apporte pas un edge d'entrée** (elle ne touche pas au signal, là où le ledger a déjà mesuré que l'IA/ML/news n'ajoute rien) — **elle apporte un système de sizing et de protection du capital** : lot exact par montant-risque, SL structurel qui invalide vraiment le scénario, munitions (0,5 %/pos), plafond mensuel (5-10 %), de-risking après gains, DD mesuré sur le flottant, et séparation stricte capital de survie / compte démons. C'est précisément le **couloir « risque/sizing 1×/jour »** que la charte OMNI reconnaît comme le **seul rôle défendable** — donc l'apport le plus directement testable et le plus susceptible d'améliorer le DD (18,3 %) sans surajuster le PF.