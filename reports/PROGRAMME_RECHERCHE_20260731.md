# Où en est vraiment OMNI — 31/07/2026

> Écrit après une journée où **une conclusion spectaculaire a été mise en production puis retirée en
> quelques heures**. Ce document est l'inverse de ça : il dit d'abord ce qui n'est PAS établi.
> Méthode : 4 analyses de la base, chacune attaquée par 2 contradicteurs indépendants qui ont refait
> les requêtes de zéro. 13 agents, 233 requêtes. Ce qui suit a survécu aux attaques.

---

## 1. Ce qui est établi

**1.1 — Le moteur, tel qu'il tourne, joue à pile ou face.**
Scénario A (ordres limites — le seul réellement posé en live) : **50,1 % de réussite sur 495 signaux
tranchés**, du 18 au 31 juillet. Le hasard sur cet échantillon vaut ±4,5 points. Le seuil de
rentabilité, avec un objectif fixé à 1 fois le risque, est de **51 %**. On est sous le point mort,
à l'intérieur du bruit.

Ce chiffre a résisté à tout : 495 signaux = 494 zones distinctes (aucune opportunité comptée deux
fois) ; stable dans le temps (51,2 % sur la première moitié, 49,3 % sur la seconde — écart 1,9 point
pour un bruit de 4,5) ; identique à l'achat (49,4 %) et à la vente (51,6 %).
**Pour distinguer 50,1 % de 51,0 %, il faudrait ~23 700 signaux. On en a 495.**

**1.2 — Aucun indicateur de qualité affiché ne prédit quoi que ce soit.**
**61 découpages testés.** Tous dans le bruit, sans exception : premium/discount, Order Block contre
FVG, liquidité balayée, zone OTE, accord biais Jour↔4h, Trading Central, TradingView, news, IA, veto
synergie, largeur de zone, distance/ATR, jour de la semaine. Y compris :

| Ce qui est affiché | Ce que ça prédit |
|---|---|
| Les étoiles | 1★ 50,9 % · 2★ 49,1 % · 3★ 51,3 % · 4★ 48,2 % — **aucune progression** |
| Le score sur 100 | 54,3 · 48,7 · 50,4 · 40,9 % par tranches — **sans ordre** |

C'est un résultat négatif, et c'est le plus solide du dossier : **la note montrée dans les messages
ne dit rien sur l'issue du trade.**

**1.3 — Le compte a perdu, mais la perte n'est pas distinguable de la malchance.**
81 trades réels, **−323,48 $ / −11,63 R**, soit −0,14 R par trade. Le hasard sur 81 trades vaut
±0,23 R par trade et **±676 $ sur le total**. L'argent est bel et bien parti — mais avec ce volume on
ne peut prouver ni que le système perd, ni qu'il gagne.

**1.4 — Le juge shadow est aveugle à une partie du réel.**
**12 trades réels sur 82 (14,6 %) portent un signal que le juge classe « jamais rempli »** : il dit
qu'il n'y a pas eu de trade là où le compte a perdu **87,41 $**. Dans l'autre sens, sur 793 signaux
jugés, **81 seulement (10,2 %) ont été confrontés au réel**, et 80 % de ces confrontations tombent
sur 4 jours (20-23/07) sous un réglage qui n'existe plus. La concordance de 68/70 souvent citée est
donc démontrée sur **8,8 %** de ce que le juge mesure. *(Je l'avais présentée le matin comme une
preuve de fiabilité générale — c'était trop fort.)*
Détail qui casse les jointures en silence : **un signal (id 23203) porte 2 trades réels distincts.**

**1.5 — Pendant ~50 heures, un garde-fou a refusé 100 % de la production, et personne ne sait
pourquoi.**
Du **26/07 23h au 29/07 01h** : **450 signaux refusés par `BLOCK_CLUSTER`, zéro laissé passer**,
aucune heure de répit, alors que le compte n'ouvrait que 3 trades. Ce n'est pas une fluctuation,
c'est 0 sur 450. L'explication avancée (« les ordres en attente monopolisaient la capacité ») est
**exclue par l'historique du code** : la ligne qui les fait compter n'a été écrite que le 28/07 à
18h04, et le blocage a continué 7 heures après.
**La valeur du compteur au moment du refus n'était journalisée nulle part.** → *corrigé ce jour, §4.*

---

## 2. Ce qui est réfuté ou injugeable

**2.1 — « Le scénario B bat le scénario A ». INJUGEABLE.** *(C'était ma conclusion du matin.)*

La comparaison honnête raisonne **par opportunité** : sur chaque zone ayant produit un jumeau A et
un jumeau B, on compte **0 R quand l'ordre n'a jamais travaillé**. Sur 368 paires jumelles, B fait
+0,115 R de mieux que A — pour un bruit de ±0,115 R. **L'écart est au bord du bruit, pas au-dessus**
(1 chance sur 8 à 1 sur 10 de l'obtenir par hasard).

**L'erreur exacte, à retenir :** si on jette les ordres jamais remplis, **le signe s'inverse** —
A bat B de 0,328 R sur les 160 paires remplies des deux côtés. B se remplit plus souvent (71,5 %
contre 66,3 % sur les mêmes zones), donc en ne gardant que les remplis on ne compare plus les mêmes
occasions. **Dans ce système, la convention de comptage décide du signe de la réponse.** Toute
comparaison future : par opportunité, non rempli = 0 R, sur les mêmes zones.

Trois raisons de ne pas y toucher : l'avantage naît **sur 4 jours** (21-27/07 : +0,004 R, zéro
absolu ; 28-31/07 : +0,262 R) · **4 % de glissement sur la jambe stop — un quart de pip sur EURUSD —
efface l'écart** ; il est plus petit que l'erreur du simulateur · ce n'est pas « stop contre limite »
à conditions égales (A attend un repli de 1,60 ATR, B paie 0,26 ATR de continuation : **deux paris
différents**).

**2.2 — « Le plafond de 2 positions coûte du volume rentable ». INJUGEABLE, et rien ne plaide pour
desserrer.** Ce qu'il refuse : 50,2 % sur 205 signaux, +1 R. Ce qu'il laisse passer : 49,5 % sur 91,
−1 R. **Les deux groupes sont sous le point mort.** Desserrer n'achèterait que du volume à espérance
nulle. *(C'était mon hypothèse H2 « levier n°1 » — elle tombe.)* Et le chiffre des 567 blocages est
trompeur : **96 % viennent du régime cassé du §1.5** ; hors fenêtre de panne, le plafond refuse
10,2 %.

**2.3 — « Les signaux nés entre 18h et 23h UTC perdent ». PISTE SÉRIEUSE, PAS UN FAIT.**
Le seul découpage sur 61 qui sorte : **37,0 % sur 108 signaux tardifs contre 53,7 % sur 387
ailleurs**. Robuste au retrait des journées une à une (−15 à −21 points). Mais :
- **le découpage a été cherché** : l'heure a été choisie après avoir vu le tableau des 24 heures ;
  refait proprement, **du bruit pur fait aussi bien 1 fois sur 4** ;
- la « réplication sur le scénario B » était **fausse** (un B partage l'identifiant de zone de son A) ;
  sur le seul échantillon vraiment neuf, **l'effet s'inverse** ;
- **3 journées très particulières** pèsent 44 des 108 signaux et −20 R des −28 R : Fed du 29/07
  (~18h UTC), résultats des géantes tech du 28/07 (~20h), et l'ouverture du dimanche 26/07 à 22h.

---

## 3. Ce que ça veut dire pour le compte

**Ce système n'a aucun avantage démontré à ce jour.** Ce n'est pas une formule de prudence : la
partie qui pose réellement des ordres tombe juste sur 50 % là où il en faut 51, et aucun des 61
filtres, notes, étoiles, confirmations ou sources externes ne sépare les gagnants des perdants.

**Il n'est pas démontré perdant non plus.** −323 $ avec une marge de hasard de ±676 $, sur 11 jours
et **un seul régime de marché**. On ne peut rien conclure dans un sens ni dans l'autre.

Trois défauts **coûtaient de l'argent indépendamment de tout débat de stratégie** — tous les trois
réparés le 31/07 : le sizing allait de 1 à 16 (`138fde8`) · un bug de réarmement a posé 12 ordres
derrière des signaux morts, −87,41 $ (`0a08517`) · le compteur des 50 heures n'était pas journalisé
(§4). **C'était de la plomberie, pas de la stratégie.**

Point important : **la mesure ne dépend pas de l'exposition du compte.** Les 1602 signaux et les 368
paires jumelles n'ont jamais été posés sur le marché. **Arrêter d'exposer le compte n'arrête pas la
mesure.**

---

## 4. Les prochains pas

### Mesures — aucun risque pour le compte

| | Quoi | Combien de temps | Ce qui le tue |
|---|---|---|---|
| **A1** | ✅ **fait** — journaliser les compteurs au moment du refus (`meta['guard_ctx']` → colonne `shadow`) | réponse au prochain blocage | si le journal montre le plafond réellement atteint, la thèse de la panne meurt |
| **A2** | Réconcilier juge et réel : un remplissage réel doit **toujours** réécrire le signal | immédiat | rien, c'est de l'hygiène — sinon 14,6 % du réel reste invisible |
| **A3** | **Figer maintenant** la définition « 18h-23h UTC » et la relire sur les signaux créés **après le 31/07** | ~200 signaux tardifs = 2-3 semaines | si l'écart tombe sous 8 points, on abandonne et on n'en reparle plus |
| **A4** | Continuer A contre B **par opportunité**, en ajoutant un coût sur la jambe stop | ~750 paires = 3 semaines *si* l'écart vaut ce qu'on a vu ; sinon ~4 ans | si le simulateur ne modélise pas le glissement, la question reste sans réponse par construction |
| **A5** | Compter **séparément avant / après le 23/07** dans toute analyse | — | le système a changé de réglage au milieu de l'échantillon |

### Changements du live — avec risque, décision consciente

- **Égaliser le risque par trade** — ✅ **fait** (`138fde8`). C'est ce que la charte demandait déjà.
- **Couper le créneau 18h-23h UTC** — **ne pas faire avant A3.** On jetterait 22 % de la production
  sur un découpage que le bruit reproduit 1 fois sur 4. Et retirer un perdant **ne prouve pas** que
  le reste gagne : les 53,7 % restants ne sont qu'à un écart-type au-dessus du point mort.
- **Desserrer le plafond de positions** — **à ne pas faire.** Ce qu'il refuse a une espérance nulle.
- **Remettre B en live** — **à ne pas refaire tant que A4 n'a pas tranché.** Déjà tenté et annulé le
  31/07.

---

## 5. La question honnête

Au bout de 11 jours de mesure sérieuse : **50,1 % de réussite là où il en faut 51, et aucune des 61
caractéristiques mesurées ne distingue un bon signal d'un mauvais.** C'est un tirage à pile ou face,
avec des frais. Trois options, toutes légitimes — c'est une décision du propriétaire, pas de Claude.

1. **Continuer à mesurer en réduisant l'exposition.** Le système mesure déjà tout sur papier. On
   pourrait ramener le risque au minimum (ou suspendre le live) sans rien perdre de l'apprentissage.
   *Dans 3-4 semaines* : réponse sur le créneau horaire, sur le plafond, probablement sur A contre B.
2. **Changer d'approche.** La lecture la plus dure : ce n'est pas qu'un réglage est mauvais, c'est
   qu'**aucun des outils empilés n'a d'effet mesurable**. Si rien ne sort dans trois semaines, la
   question devient « la géométrie top-down par zones, telle qu'implémentée ici, produit-elle un
   avantage ? ». Le fait déjà mesuré — facteur de profit plafonnant vers 1,16 — reste le meilleur
   garde-fou contre l'idée qu'un réglage de plus va tout changer.
3. **Arrêter d'exposer le compte.** Pas un aveu d'échec : sur 81 trades la perte n'est pas
   distinguable de la malchance, mais rien ne prouve que continuer la récupérera.

## Le verrou à adopter

Aujourd'hui, une conclusion est passée en production puis a été retirée en quelques heures parce que
la comparaison jetait les ordres non remplis. Le seul verrou qui aurait évité ça :

> **Avant tout changement du live, exiger que le résultat ait été vérifié sur des signaux créés
> APRÈS le jour où l'idée est née.**

**Aucun des quatre dossiers de cette journée ne remplit encore cette condition.** C'est le pendant
manquant de la règle d'or de la charte : celle-ci dit comment un outil **entre** en live ; il
manquait la règle qui dit ce qu'on exige avant de l'y mettre — et comment il en **sort**.
