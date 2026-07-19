Critique adverse de complétude effectuée, appuyée sur le code réel (`src/EA_OMNI.mq5`, `infra/vps/mt5-monitor/shadow_outcomes_seed.sh`, `verdict_watch.sh`). Voici les manques, contradictions d'ordre et dépendances non-dites, du plus bloquant au plus fin.

## 1. Contradictions de SEUILS entre volets (bloquant transversal — à régler AVANT tout)

- **Deux standards de verdict incompatibles coexistent.** Volet 4 étape 1 fige le standard E3 unique : `PF>=1.25 ET avg>=+0.10R ET t_jour>=2 ET DD<=14R`, winrate descriptif. Mais Volet 2 **T1.0 exige `PF>=1.5 ET t_jour>=2 ET PF-hors-top3>1.2`** — seuil différent, métrique différente (hors-top3 au lieu de DD<=14R, pas d'avg>=+0.10R). Rien ne dit lequel gouverne, ni pourquoi la FVG-near serait tenue à 1.5 quand tout le reste est à 1.25. **Correction : unifier E3 comme standard racine et ne dériver les seuils par-test qu'avec justification écrite ; faire de « unifier E3 » (Volet 4 ét.1) l'étape #0 de TOUT le programme, pas une étape interne au volet 4.**
- **Standard de dé-confondage non homogène.** T1 retire les *top-3 trades*, T3/tv_join retirent *le 09/07*, T4 exige *« pas un seul jour »*. Trois protections différentes contre le même risque (PF porté par peu d'observations). **Correction : imposer les TROIS à chaque gate d'edge (hors-09/07 + hors-top3 + t clusterisé-jour), sinon un edge fragile passe par la porte que son gate n'a pas fermée.**

## 2. Duplication non réconciliée des chantiers d'instrumentation

Il existe **deux pistes parallèles de réparation du logger qui ne se parlent pas** :
- Piste E (Volet 1 : E1→E8) → sweep, ob_age, choch_disp, fvg_dist, bump `smc_ver=3`.
- Piste T4.0/T4.1 (Volet 2) → « réparer sweep, ob_age, ob_ctx » + displacement. **C'est le même travail décrit deux fois**, avec risque de deux définitions divergentes et de deux bumps `smc_ver`.
- **Bricks logger oubliées par le Volet 1 alors que des tests en dépendent :** j'ai vérifié le seed — `shadow_outcomes_seed.sh` **n'extrait AUCUNE** des clés `family`, `near`, `mit`, `gate_src`, `smc_ver`, `sweep`. Or E5 ne liste dans sa vue de couverture QUE les 16 clés SMC — **il omet `family`, `near`, `mit` (requis par T1.1/T3) et `gate_src` (requis par le compteur gate_ab du Volet 4)**. Donc la promesse « 100 % de couverture » du verrou E7 ne couvre pas les clés dont T1, T3 et gate_ab ont besoin.
- **Correction : fusionner E-track et T4.0-track en UN seul lot d'instrumentation, et étendre la vue de couverture E5 + le verrou E7 à `family/near/mit/gate_src/entry_plan/distance-FVG`. Tant que ces clés ne sont pas sous le même verrou 14 j, T1/T3/T5/gate_ab mesureraient sur des clés non garanties — violation directe de la règle « rien ne se mesure avant logger sain ».**

## 3. Ordre des prérequis : le verrou E7 est contourné par les Volets 2 et 4

- E7 interdit tout chiffre d'edge sur sweep/ob/displacement/fvg avant 14 j de couverture. **Mais T1 (FVG-near), T5 (distance-FVG, malus chasse) et le combo sweep+FVG (T4.3) ne citent jamais E4/E7 comme prérequis.** T1.1 refait sa propre réparation family/near/mit indépendamment et peut donc conclure AVANT le verrou. **Correction : rendre E7 explicitement prérequis de T1, T4, T5 et du compteur gate_ab, et non seulement des « volets d'edge » abstraits.**
- **Couplage caché mesure↔mesure (vérifié dans le code).** `ComputeSMCContext()` (l.1635) alimente les globals `g_fvgZHi/g_fvgZLo/g_fvgDir` qui sont **réutilisés par `BuildZoneRegistryContext` (l.678) pour `zone_retest`**. E4 modifie précisément ces globals. Donc changer le détecteur FVG pour E4 change silencieusement la définition de `zone_retest` — **une rupture de définition de type smc_ver non tracée**. Non-dit. **Correction : E8 doit versionner AUSSI `zone_retest` (et toute clé dérivée des globals FVG/OB), pas seulement ob_age/sweep/choch/fvg_dist.**

## 4. Atomicité du déploiement — la fenêtre 14 j se réinitialise en boucle (non-dit majeur)

E7 stipule « ne rien déployer de neuf pendant la fenêtre ». Or **le plan prévoit des déploiements EA dispersés** : E6 (SMC), puis T1.1 (family), T4.0/T4.1 (displacement), T5.0 (distance-FVG), **plus les garde-fous du Volet 3 (log-only) et Volet 4 ét.10**. Chaque restart conteneur remet le compteur 14 j à zéro. **Le plan ne dit jamais que TOUTE l'instrumentation (SMC + family/near/mit + entry-plan + displacement + garde-fous log-only) doit être livrée en UN seul release, gelée, PUIS la fenêtre 14 j démarrée, PUIS seulement les tests ouverts.** Sans cette séquence explicite, la fenêtre ne se ferme jamais. **Correction : ajouter une étape « release consolidé unique » entre le codage et E7.**

## 5. Bricks entièrement manquantes

- **(a) Validation du modèle de coût du resolver shadow.** Tout l'édifice juge en « PF net / avg net de coûts ». **Aucune étape ne prouve que le resolver shadow déduit réellement spread+commission+swap.** Si le shadow résout au mid TP/SL théorique, tous les PF shadow sont optimistes et « net » est un mensonge. C'est l'ancrage même du projet (net de spread = 0.746). **Ajouter une étape : auditer/valider que la résolution shadow applique les coûts réels, sinon aucun « net » n'est net.**
- **(b) Détecteur de trous (liveness) supposé exister mais démontré défaillant.** E7 fait dépendre la validité des 14 j de `mt5-shadow-liveness`, cité comme « déjà en place » — **or l'état mesuré rapporte une panne silencieuse de 4 jours sans insertion déjà survenue.** Donc le détecteur soit n'existait pas, soit a échoué. **Aucune étape ne le construit/valide.** Un trou silencieux non détecté ⇒ on certifierait une fausse fenêtre 14 j. **Ajouter : construire ET tester l'alerte liveness AVANT de s'appuyer sur E7.**
- **(c) Test d'invariance de décision (log-only prouvé, pas asserté).** Le plan répète « strictement log-only » mais E2 modifie le *détecteur* dans `ComputeSMCContext`. J'ai confirmé que cette fonction n'alimente aujourd'hui que des chaînes de mesure — mais **aucune étape ne PROUVE que ProcessClosedBar produit des décisions byte-identiques avant/après le lot.** Une réparation de détecteur = candidate à effet de bord. **Ajouter un diff de décision (signaux exécutés identiques) sur rejeu.**
- **(d) Correction de tests multiples.** Le programme tire >10 gates pré-enregistrés à `t>=2` (~p<0.05) : T1–T5, gate_ab×3, tv_join, entry_plan_d, exec_real, + les edges débloqués par E7. **~0.5 faux positif attendu par pur hasard, non corrigé.** Contradictoire avec l'éthos anti-surajustement du projet. **Ajouter un budget de découverte (Bonferroni/FDR) ou un seuil t relevé quand N gates tournent en parallèle.**
- **(e) Tag « news » manquant dans la population shadow.** La discipline dit « rester dehors en news » (comportement). Mais le shadow résout les signaux news ⇒ le PF shadow inclut des trades que la démo/le réel n'auraient pas pris ⇒ divergence shadow→démo structurelle. **Ajouter un flag news dans le seed pour aligner la population shadow sur le comportement live visé.**
- **(f) Parité de logging du forward Portefeuille B.** Volet 4 ét.9 lance le forward B sur **EA_CHOCH_H4 et EA_AG_TRADER — pas EA_OMNI.** Tout le chantier instrumentation/smc_ver/coverage porte sur EA_OMNI. **Ces EAs n'ont pas la même chaîne de log ; leur couverture n'est garantie par aucune étape.** Non-dit. **Ajouter la parité logger de ces EAs, ou router le forward B via le même logger.**
- **(g) Levier de largeur pour atteindre n en H4.** T4.2 (n=200 CHoCH H4) et gate_ab (250) sont reconnus « lents » mais **aucune estimation de délai calendaire ni levier**. La mémoire dit « la largeur (12 paires) compense la profondeur » — mais **pooler des CHoCH H4 cross-symboles contredit le traitement par-symbole du Portefeuille B** (EURUSD/USDJPY/XAU jugés séparément). Tension non arbitrée : pooler pour le n vs edge par-symbole. **Expliciter la règle de pooling et son coût statistique.**

## 6. Conclusions sur n faible côté DÉMO (le plan protège le shadow mais pas la démo)

Les promotions démo (T1.3 `PF>=1.3`, T3.3 `PF>=1.1`, T5.2) statuent sur **n>=30 trades seulement** — trop faible pour distinguer PF 1.3 de 1.0. Le projet interdit « conclure sur n faible » côté shadow (150/200/250) mais **s'autorise un verdict démo sur 30**. La baisse de seuil 1.5→1.3 est de surcroît arbitraire. **Correction : cadrer explicitement la démo comme « confirmation, pas re-preuve » (comme c'est fait pour le Portefeuille B ét.9) OU relever le n démo ; ne pas re-trancher un edge sur 30 trades.**

## 7. Chaîne shadow→démo→réel : maillons faibles

- Le **journal d'écart en R / slippage_r** (Volet 4 ét.11) n'est cité par AUCUN des 5 tests au moment où ILS passent en démo (T1.3/T3.3/T4.3/T5.2). Seul T5.2 mesure le fill-rate. **Correction : rendre slippage_r obligatoire pour toute promotion démo, pas seulement pour le chemin Portefeuille B.**
- **Piège capital 10 $ non mitigé pour les compteurs d'exécution.** Le compte démo OMNI partagé (~9846 $, risk 2 %, cap 8 %) peut dériver ; si l'équity tombe, `exec_real_100`/`tv_exec_50` se figent en OBS_LOT_OR_MARGIN. C'est listé en risque mais **aucune étape ne surveille un plancher d'équity comme précondition de validité de ces compteurs.** **Ajouter un garde plancher-équity qui invalide/annote la fenêtre des compteurs d'exécution.**
- **Le combo sweep+FVG (item D) n'a pas de gate complet.** T4.3 dit « gate distinct à pré-enregistrer » sans n ni seuil — **une porte d'edge nommée dans les dépendances mais jamais spécifiée.** À compléter avant E7-vert, sinon elle s'ouvrira sans pré-enregistrement (data-mining).

## Ordre corrigé recommandé (synthèse)

1. **Unifier E3** (Volet 4 ét.1) — racine gouvernance, avant tout.
2. **Fusionner E-track + T4.0** en un lot instrumentation unique, **étendu à family/near/mit/gate_src/entry-plan/distance-FVG**, + valider coût-shadow (5a) + liveness (5b) + invariance décision (5c) + versionnage zone_retest (§3).
3. **Release consolidé unique** puis **gel** (§4).
4. **E7 = 14 j** sur TOUTES les familles de clés (pas seulement les 4 SMC).
5. **Seulement alors** ouvrir T1/T3/T4/T5 et les compteurs d'edge, avec seuils E3 unifiés + triple dé-confondage + correction tests multiples.
6. Garde-fous démo (Volet 3) + chemin Zone 2 inchangés, mais slippage_r + plancher-équity rendus prérequis de toute promotion, et parité-logger imposée au forward Portefeuille B.

Aucun fichier écrit. Références de grounding : `src/EA_OMNI.mq5` l.1635/1851 (ComputeSMCContext log-only mais globals réutilisés l.678), `infra/vps/mt5-monitor/shadow_outcomes_seed.sh` (0 extraction de family/near/mit/gate_src/smc_ver/sweep — confirme les bricks manquantes des vues E5).