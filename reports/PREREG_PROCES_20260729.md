# PROCÈS PRÉ-INSCRITS — 2026-07-29

> **Règle du protocole (non négociable) :** les seuils et les critères de décision ci-dessous sont
> écrits **AVANT** d'observer la fenêtre de données concernée. Ils ne se modifient pas en cours de
> procès. Si un critère n'est pas atteint, on le DIT et la brique retourne en Zone 1 — pas de
> repêchage, pas de « encore un peu de données ».
>
> Ce fichier est le contrat. Le veilleur (`infra/vps/mt5-monitor/verdict_watch.sh`) alerte sur
> Telegram quand un `n` de jugement est atteint ; c'est l'utilisateur qui tranche ensuite.

---

## PROCÈS 1 — FILTRE DE SESSION (fin de séance toxique)

**Question posée.** Faut-il refuser d'armer une limite pendant la session New York
(16h-23h UTC, qui contient la fin de séance ≥18h UTC) ?

**Ce qu'on a déjà vu (POST-HOC, donc non probant — c'est ce qui motive le procès, pas ce qui
le tranche).** Sur le moteur vivant au 29/07 : `late` (≥19h locale = ≥18h UTC) n=112, −28.0 R,
PF 0.60 · session UTC `newyork` n=121, −17.9 R, PF 0.74 · `overlap` n=70, +23.0 R, PF 2.00.
Les deux découpages, indépendants, désignent la même fenêtre. Aucun seuil n'avait été écrit à
l'avance → ces chiffres ne peuvent PAS servir de verdict, seulement d'hypothèse.

**Aveu honnête inscrit au procès.** Le drapeau `strategy_session_veto_list` n'ajoute AUCUN pouvoir
de mesure : `session_veto_observed` n'est qu'une recopie de `session_utc = 'newyork'`, déjà en base.
Ce qu'on arme ici, ce n'est pas une mesure nouvelle — c'est un **engagement écrit** et un
**interrupteur prêt**. Le pouvoir vient de la fenêtre OOS et du critère figé ci-dessous.

**Fenêtre OOS.** Setups créés à partir du **2026-07-30 00:00 UTC** (strictement après ce fichier).
Les 628 setups antérieurs sont IN-SAMPLE et n'entrent pas dans le verdict.

**Seuil de jugement.** n ≥ **150** setups résolus dont la session de décision est `newyork`,
dans la fenêtre OOS.

**Critère d'adoption (figé).** On active `strategy_session_veto_enforce=true` UNIQUEMENT si, sur
la fenêtre OOS et à n≥150 :
1. `newyork` a une espérance **avg_r ≤ −0.05 R**, ET
2. son **PF ≤ 0.90**, ET
3. le retrait de `newyork` **augmente** la somme R du moteur vivant sur la même fenêtre, ET
4. le phénomène est réparti sur **≥ 5 jours de bourse distincts** (pas une seule journée noire).

**Critère de rejet (figé).** Si à n≥150 une seule de ces quatre conditions manque : la fenêtre
New York **n'était pas toxique**, on le dit, le drapeau reste OFF définitivement pour cette
formulation, et on ne re-teste pas la même question sur une autre découpe horaire sans un
nouveau procès pré-inscrit.

**Effet pendant le procès.** AUCUN. `strategy_session_veto_enforce=false` : la session est annotée,
la zone reste cartographiée, mesurée et armable. Zéro ordre touché.

---

## PROCÈS 2 — SCÉNARIO B (ordre STOP en cassure, NON ENSEIGNÉ)

**Question posée.** Le scénario B, retiré du live le 23/07 parce qu'il n'est pas enseigné dans les
cours, mérite-t-il d'y revenir sur la foi de la mesure ?

**Ce qu'on a déjà vu (POST-HOC).** Moteur vivant, n=628 résolus : B n=233, **+33.9 R, PF 1.34**
(133 TP / 99 SL) contre A n=387, **−5.1 R, PF 0.97**. Robustesse vérifiée le 29/07 :
- l'avantage **survit au correctif du résolveur STOP** du 21/07 (après correctif : B n=198 PF 1.30
  vs A n=334 PF 0.95) ;
- il **survit à la fenêtre récente** (depuis le 23/07 : B n=166 PF 1.48 vs A n=287 PF 0.96) ;
- il est **présent sur les trois horizons** (M15 +21.9 R, H1 +7.0 R, H4 +5.0 R) ;
- A et B sont résolus sur la **même UT (M1)** → pas de biais de granularité ;
- `BOTH_HIT_SAME_BAR` : A=2, B=0 → la règle asymétrique de la bougie de remplissage (qui écarte un
  TP pour une limite et un SL pour un stop) ne peut pas expliquer l'écart.

**Les deux réserves qui empêchent d'y toucher aujourd'hui.**
1. **Aucun slippage n'est simulé.** Un ordre STOP se remplit exactement au niveau de cassure dans
   la simulation ; dans la réalité, c'est précisément là que ça glisse. Test de résistance
   (sorties approximées à ±1R, glissement `s` exprimé en fraction du risque) :

   | glissement `s` | Σ R de B | PF de B |
   |---|---|---|
   | 0 % (mesure brute) | +34.0 | 1.34 |
   | 5 % | +22.4 | 1.22 |
   | 10 % | +10.8 | 1.10 |
   | **14.7 %** | **0.0** | **1.00** |
   | 20 % | −12.4 | 0.90 |

   **L'edge de B meurt à ~15 % du risque en glissement.** Une limite (scénario A) ne subit pas ce
   coût — elle se remplit au prix ou mieux. La comparaison brute A/B est donc structurellement
   favorable à B.
2. **B n'a JAMAIS été exécuté pour de vrai.** 100 % de ses 233 résultats sont de la simulation sur
   bougies. Et le registre `omni_setups` n'écrit `ea_ticket`/`forward_trade_id` sur **aucune** de ses
   2458 lignes — le lien setup ↔ ticket broker n'existe pas, donc même pour A on ne sait pas
   confronter le plan au remplissage réel ligne à ligne. *(Trou de mesure identifié le 29/07, à
   traiter séparément.)*

**Fenêtre OOS.** Setups créés à partir du **2026-07-30 00:00 UTC**.

**Seuil de jugement.** n ≥ **250** setups B résolus dans la fenêtre OOS.

**Critère d'adoption (figé).** On propose le retour de B au live UNIQUEMENT si, à n≥250 sur la
fenêtre OOS, B tient **PF ≥ 1.25 APRÈS application d'un glissement de 10 % du risque** — c'est-à-dire
PF brut ≥ ~1.53 — et reste devant A sur la même fenêtre. En dessous, B est un artefact de
simulation sans coût, et on le dit.

**Critère de rejet (figé).** PF ajusté < 1.25 à n≥250 → B reste en shadow définitivement pour cette
formulation. Aucun repêchage sur sous-échantillon (par symbole, par horizon, par session).

**Rappel de cadre (charte).** Même si B passait, ce serait une **décision explicite de
l'utilisateur** : B n'est enseigné dans aucun cours. La mesure peut ouvrir la porte, elle ne
la franchit pas toute seule.

**Effet pendant le procès.** AUCUN. `strategy_scenario_b_enforce=false` inchangé : le live reste en
LIMITES seules, B continue d'être mesuré.

---

## PROCÈS 3 — PORTE DE CONFIRMATION P1 (`strategy_confirm_min_score`)

**Question posée.** La porte déployée le 29/07 (n'armer une limite `price_action` que si
`confirm_score ≥ 0.5`) aide-t-elle ou coûte-t-elle ?

**Correction d'une lecture erronée du 29/07.** Sur le panier `price_action` TOUS scénarios
confondus, les recalés (n=84, PF 1.44) semblaient battre les admis (n=203, PF 1.27) — j'en avais
conclu que la porte coûtait. **C'est faux, et voici pourquoi** : ce panier recalé est porté
entièrement par le scénario B.

| | scénario | n | Σ R | PF |
|---|---|---|---|---|
| **recalé** par P1 | **A** | 33 | **−7.9** | **0.60** |
| recalé par P1 | B | 51 | +23.0 | 2.64 |
| **admis** par P1 | **A** | 108 | **+10.0** | **1.20** |
| admis par P1 | B | 93 | +9.9 | 1.24 |

**Sur le scénario A — le SEUL qui pilote réellement des ordres — la porte fait exactement son
travail** : elle écarte un panier perdant (PF 0.60) et garde un panier gagnant (PF 1.20). Ce
qu'elle « coûte », ce sont des setups B qui ne sont pas au live de toute façon.
Confirmation sur la fenêtre récente (≥24/07, tous scénarios) : admis +20.0 R, recalés −4.0 R.

**Décision : la porte P1 RESTE ACTIVE** (`strategy_confirm_min_score=0.5`). Pas de procès sur son
existence.

**Le vrai défaut, lui, est ouvert.** Le score de confirmation **n'est pas monotone** :

| bande `confirm_score` | n | Σ R | PF |
|---|---|---|---|
| < 0.30 | 53 | +14.1 | 1.74 |
| 0.30 – 0.49 | 31 | +1.0 | 1.07 |
| 0.50 – 0.84 | 156 | +26.0 | 1.40 |
| **≥ 0.85 (CHoCH)** | **49** | **−4.1** | **0.84** |

La bande réputée la plus forte — le CHoCH intrazone, à 0.85 — est la **seule négative**. Le seuil
à 0.5 tient, mais la hiérarchie interne du score est fausse.

**Fenêtre OOS.** Setups créés à partir du **2026-07-30 00:00 UTC**.

**Seuil de jugement.** n ≥ **120** setups `price_action` résolus avec `confirm_score ≥ 0.85` dans la
fenêtre OOS.

**Critère (figé).** Si à n≥120 la bande ≥0.85 reste sous **PF 1.00**, le CHoCH intrazone cesse
d'être traité comme la confirmation la plus forte : sa contribution au score est ramenée au niveau
d'un sweep (0.5), et `strategy_require_choch_intrazone` est abandonné pour de bon. Si elle repasse
au-dessus de PF 1.20, on garde la hiérarchie actuelle et on conclut que les 49 premiers cas étaient
du bruit.

---

## PROCÈS 4 — ESCALADE DU RISQUE (100 trades réels démo) — *rebranché, pas rouvert*

**Ce n'est pas un procès neuf.** Il a été pré-inscrit le **14/07** avec ses paliers. Ce qui change le
29/07, c'est la **source de données** : il comptait `forward_trades`, le journal de l'ancien EA, qui
ne reçoit plus **aucune entrée ni clôture depuis le 19/07** (l'exécution est passée au chemin zone,
qui écrit dans `omni_trades`). Le compteur était **gelé à n=56 et n'aurait jamais sonné** : le palier
d'escalade du risque était en panne sans que personne le sache.

**Les paliers du 14/07 sont recopiés MOT POUR MOT** — monter le risque si `avg ≥ +0.10 R` **ET**
`maxDD ≤ 14 R` **ET** `winrate(50 derniers) ≥ 40-43 %` ; arrêter si `DD > 14 R` ou `WR < 35 %`.
Rebrancher une source n'est pas renégocier un critère.

### (a) Lecture INDICATIVE des trades déjà enregistrés — **ne peut pas justifier une hausse de risque**

Décision utilisateur du 29/07 : « les deux, bien séparés ». Voici la lecture, étiquetée non fiable.

| n | espérance | Σ R | argent réel | pire creux | réussite (50 derniers) |
|---|---|---|---|---|---|
| 73 | **−0.073 R** | −5.30 R | **−122.33 $** | 12.98 R | 42.0 % |

Contre les paliers : **l'espérance est NÉGATIVE → aucune escalade**, et le creux de 12.98 R frôle
déjà la barre d'arrêt de 14 R. **Pourquoi ces 73 ne peuvent pas décider** : on les a regardés
ensemble avant d'écrire le seuil. S'appuyer dessus pour monter le risque serait exactement le
surajustement que la charte interdit.

**Le fait le plus important de cette lecture** : l'exécution RÉELLE est légèrement **perdante**
(−122 $) alors que la mesure shadow du moteur vivant affiche **+34.8 R**. Cet écart réel/shadow est à
suivre — il est déjà instrumenté (`storage.shadow_real_divergence`).

### (b) Le procès, propre

**Fenêtre OOS** : trades `omni_trades` avec `status='CLOSED'` et `closed_at ≥ 2026-07-30 00:00 UTC`.
**Seuil** : n ≥ **100**. **Seule cette fenêtre peut autoriser une hausse de risque.**

**Ce qu'on ne fera pas** : additionner les trades de l'ancien EA et ceux du chemin zone dans un même
verdict. Deux systèmes différents dans un même échantillon, c'est la faute que ce rebranchement répare.

---

## PROCÈS CLOS — FLUX D'EXÉCUTION TV (pré-inscrit le 15/07)

**Clos le 29/07, sans objet.** Il comptait les entrées portant `gate_src=TV`, une étiquette qui
n'existe que dans l'ancien chemin d'exécution (arrêté le 19/07). En architecture zone, **TV est une
annotation qui ne commande aucune exécution** : il n'y a physiquement plus de « flux d'exécution TV »
à juger. Le compteur était gelé à n=8.

**On ne le rebranche pas** : ce serait inventer un flux qui n'existe pas. La question « TV apporte-t-il
quelque chose ? » se juge désormais comme annotation — et la mesure du 29/07 dit qu'il est **à
l'envers** : TV− +25.8 R contre TV+ +7.0 R sur n=628. C'est dit, ce n'est pas enterré.

---

## Ce qui N'EST PAS jugé ici (et pourquoi)

- **Les briques du juge** (`GATE_VERDICTS.json`) suivent déjà leur propre protocole à n≥30, écrit
  avant. Rien à ajouter.
- **Tout le bloc « contexte externe »** (TC, TV, macro DXY, fusion, pivots PP, étoiles/score100)
  est mesuré nul ou inverse au 29/07. Ce sont des annotations, elles ne bloquent rien, elles ne
  coûtent rien : on les laisse tourner et on ne leur ouvre pas de procès tant que personne ne
  propose de les promouvoir en porte.
