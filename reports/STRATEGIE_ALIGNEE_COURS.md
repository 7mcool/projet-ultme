# STRATÉGIE OMNI RÉALIGNÉE SUR LES COURS — spec de reconstruction (2026-07-18)

> Demande utilisateur : « APPLIQUE à la lettre tout ce qui est contenu dans les transcriptions » + « on ne trade
> pas sur une clôture de bougie, c'est con » + « H1 → D1, la stratégie multi-timeframes devient plus longue et large ».
> Ce document traduit **fidèlement** les cours transcrits (SMC/ICT Roland, Alti/Day Trader Pro, Gestion du risque,
> La Méthode) en spec d'implémentation. Sources : `formations/DEEP_*`, `LA_METHODE_FORMATIONS.md`, `BACKLOG_OMNI*`,
> `ROADMAP_EXPLOITATION_LIVE.md`. Zone 1 (démo) = on applique et on **mesure**, sans rien activer en réel.

---

## 0. Le diagnostic que l'utilisateur a raison de faire

OMNI actuel = **sondage à chaque bougie clôturée** (détecteurs → ordre marché). Les 4 cours disent l'INVERSE, à l'unanimité :

- **LA MÉTHODE** : *« On ne prédit pas, on réagit à des conditions définies à l'avance… on n'anticipe jamais une cassure. »*
- **SMC/ICT (Roland)** : *« On formule un scénario conditionnel et on attend qu'il se confirme… on n'anticipe JAMAIS une cassure de niveau. »*
- **Alti/DTP** : entrée = **événement** (cassure franche de la Kijun à la clôture, hors nuage), pas chaque bougie.

→ Le moteur doit devenir une **machine à états événementielle multi-UT** : un setup se **construit** (biais → zone → déclencheur), et on n'entre **que** quand la séquence complète se réalise **à un niveau technique**. La décision reste prise **sur bougie fermée** (anti-repaint) — ça, les cours ET nos mesures le gardent.

---

## 1. Hiérarchie multi-timeframes — décalée vers le haut (consigne user : « plus longue et large »)

Cascade native des cours : **Biais HTF → Structure → Zone/POI → Déclenchement LTF**. Décalée d'un cran vers le haut :

| Rôle | Cours (natif) | **OMNI réaligné (décalé haut)** |
|---|---|---|
| **Biais de fond** (veto directionnel) | W1 / D1 | **W1 (+ MN pour le fond)** |
| **Structure** (Dow HH/HL, CHoCH/BOS) | D1 / H4 | **D1** |
| **Zone d'attaque / POI + setup** | H4 | **H4** |
| **Déclenchement / raffinement entrée & SL** | H1 / M15 / M5 | **H1 (option M15)** |

Règles de la cascade (verbatim cours) : on réaligne **toujours** le petit TF sur le grand, jamais l'inverse ; « les TF supérieurs ont toujours raison (surtout le Daily) » ; **score d'alignement 3 UT** (EN2) : 3 alignées = taille pleine, 2/3 = taille réduite, **UT+2 opposée = veto**. Biais pris **par la structure**, **jamais** par la liquidité (M1).

> Horizon : trades **swing tenus plusieurs jours**. Lots plus petits pour le même % de risque (SL plus larges), overnight/weekend assumés.

---

## 2. MOTEUR A — SMC/ICT (Roland Trading), séquence à la lettre

Machine à états par symbole. On n'avance d'un état que si la condition est vraie **à la clôture** de l'UT concernée.

1. **BIAIS** (W1/D1) : structure de Dow. Haussier = HH/HL → on ne cherche QUE des achats. (Veto : jamais contre le biais.)
2. **DOL + ZONE HTF** : identifier la liquidité-cible (PDH/PDL, equal H/L, FVG, equilibrium) et la **zone d'attaque** valide côté **discount** (achat 0-50 % du range, idéal 0-25 %, jamais 75-100 %). Zone valide = **a cassé la zone opposée précédente (BOS)** + contient **imbalance/FVG non comblée** + départ ≥ 2 bougies ERC (corps > 50 %).
3. **ATTENTE DE PÉNÉTRATION** : ne RIEN faire tant que le prix n'est pas **bien entré dans la zone** (anti-inducement : un joli CHoCH au-dessus de la zone = piège, on ignore).
4. **SWEEP / MANIPULATION** : le prix va chercher une liquidité en sens inverse (Judas), **traverse** le niveau **puis clôture au-delà** (réintégration). Sinon = pas de sweep.
5. **DISPLACEMENT / CHoCH (LTF)** : descendre à l'UT « détails nécessaires » (H1). Cassure **au corps, violente**, ≥ 50 % du corps au-delà du niveau, qui **se termine de l'autre côté** du niveau manipulé (sinon = simple pullback → rejet). Laisse une **FVG**.
6. **ENTRÉE** : sur **ordre limite** dans la zone/FVG (proximal, « 1-2 pips dans la zone » ; zone large → milieu). *(Mode alternatif F1 : entrée directe à la casse, SL large — voir §5 contradictions.)*
7. **STOP LOSS** : à l'**invalidation structurelle** = au-delà de la **distal / du swing balayé** + buffer (k·ATR). Jamais dans la FVG, jamais 1-2 pips arbitraires.
8. **TAKE PROFIT** : liquidité opposée / prochain obstacle **atteignable** (equilibrium, PDH/PDL, equal H/L). **Sortir AVANT** le DOL lointain (double tranchant).

**Invalidations** (rejet ou sortie) : casse molle/mèche ; casse réintégrée à la bougie N+1 ; zone sans imbalance (déjà mitigée) ; zone n'ayant pas éliminé l'opposée ; prix hors zone ; achat en premium > 50 % ; retournement CHoCH inverse (toutes les zones du sens précédent deviennent invalides) ; hors killzone/session.

---

## 3. MOTEUR B — Alti / Day Trader Pro (Ichimoku 3 UT), séquence à la lettre

Ichimoku standard **9/26/52**. Les **4 conditions cumulatives** d'entrée (à réunir simultanément, à la clôture) :

1. **Sens de la tendance de fond** respecté (jamais contre-tendance).
2. **Nuage Kumo orienté** dans le même sens (achat : SSA > SSB ; vente : SSB > SSA) ; **jamais entrer DANS le nuage** (indécision).
3. **Cassure FRANCHE de la Kijun à la CLÔTURE** (signal principal), avec **Tenkan déjà cassée** (pente confirmant).
4. **Clôture EN DEHORS du nuage.**
   \+ filtre **Chikou libre** (dégagée du prix passé) ; \+ **convergence 3 UT** (W1/D1/H4 ou D1/H4/H1).

- **Deux déclenchements** : (1) retournement = le prix casse plusieurs droites Ichimoku ; (2) continuation = **rebond sur la Kijun** puis reprise (entrée sur pullback Kijun). En range : **cassure PUIS pullback**.
- **STOP LOSS** : juste **sous/sur la bougie qui a cassé la Kijun** (jamais collé à la Kijun — « piège de la Kijun »), sur niveau technique.
- **TAKE PROFIT** : (a) fixe (R:R ou pips) ; (b) **cassure inverse de la Kijun** (laisser courir) ; (c) **pivots** (R1/R2 achat, S1/S2 vente). **Sortie 2×** : 70/30 ou 50/50.
- **BREAK-EVEN** : à **+1R** (distance entrée→SL initial), **en tendance seulement, JAMAIS en range**.
- **Pivots** (PP/S1-2/R1-2) : objectifs & filtres, pas déclencheurs. Au-dessus du PP → achats (cibles R1/R2) ; en-dessous → ventes (S1/S2).

---

## 4. GESTION DU RISQUE — commune, non négociable (à la lettre)

- **Lot = Montant_risqué ÷ SL_pips ÷ Valeur_du_pip** (conversion devise obligatoire ; valeur du pip **par instrument** FX/JPY/XAU/XAG/BTC). Ordre : **structure → pips → lot**. Levier banni au début.
- **Risque/trade : 0,5 – 1 %** (100-200 « munitions »). **Jamais > 3 %** (5 % = zone rouge). Gros capital → descendre à 0,5 %.
- **Même risque pour TOUS les setups** (« pas de meilleur setup »). **Ne jamais** augmenter après un gros gain.
- **De-risking** : après série gagnante / +20 % mensuel → réduire (0,85 → 0,5 → 0,25 %) ou stopper le mois.
- **Stop journalier −2 %** (limite −3 %) → arrêt de session. **Plafond mensuel 5-10 %** (⇒ 10-20 trades/mois max).
- **Arrêt après 3 pertes consécutives** (paramétrable 3-8). *(→ corriger `MaxConsecutiveLosses=5` d'OMNI vers 3.)*
- **Objectif journalier atteint (ex. +1 %) → stop** (anti-overtrading). *(→ absent d'OMNI, à ajouter.)*
- **SL obligatoire, atomique** (refuser tout ordre sans SL). **SL jamais élargi** (invariant anti-martingale ; seul le resserrement autorisé).
- **Spécialisation 2-3 actifs**, session courte, **pas de trade avant news** à fort impact.
- DD mesuré sur le **flottant** (pas seulement le réalisé).
- **Cap d'exposition simultanée/corrélée** : PAS chiffré par les cours (contrôle indirect via budget mensuel) → on garde le cap agrégé OMNI + décorrélation (fait projet, à conserver).

---

## 5. CONTRADICTIONS INTERNES DES COURS — à trancher (on ne peut pas coder les deux)

« À la lettre » est **impossible verbatim** ici : les cours se contredisent. Défaut proposé = **mesurer les deux variantes en démo (Zone 1)**, sauf arbitrage utilisateur.

| Sujet | Version 1 | Version 2 | Défaut proposé |
|---|---|---|---|
| **R:R visé** | Roland F1 : **1:1–1:2 max** (WR élevé) | F2/SMC : **1:3+** ; DTP : 1,5–3:1 | A/B démo par moteur |
| **Break-even** | DTP : **BE à +1R** (tendance) ; F2 : BE puis trailing | SR v2 & divergence RSI : **JAMAIS de BE** ; FIX 1R (ledger) domine mesuré | Défaut **FIX 1R sans BE** (mesuré gagnant) + variante BE en shadow |
| **Confirmation** | F2/LA MÉTHODE : **confirmation obligatoire** | F1 Roland : **entrée directe** possible, SL large | A/B : les 2 modes d'entrée |
| **Sortie** | Fixe 1R | Trailing structurel / cassure inverse Kijun / partiels 70-30 | Défaut FIX 1R + variantes en shadow |
| **Après gains** | Réduire le risque | Réinvestir 100 % (compounding) | Réduire (aligné risque + mesure) |

**Choix d'architecture qui, lui, doit être tranché par l'utilisateur** (il change le moteur à construire) :
- **Quel(s) moteur(s) d'entrée** : A (SMC/ICT) seul, B (Ichimoku/DTP) seul, ou **les deux en parallèle** (flux séparés, chacun à la lettre, mesurés).
- **La cascade multi-UT** (§1) : validation du décalage W1→D1→H4→H1.

---

## 6. PLAN DE RECONSTRUCTION — par phases (chaque phase : compile 0/0 + non-régression + mesure démo)

**Prérequis (bugs logger, sinon le moteur SMC est aveugle)** — cf. ROADMAP §2 :
- `sweep` **jamais loggé** → réparer le détecteur (`ComputeSMCContext`).
- `ob_age` **figé à 2** (variance nulle) → recalcul réel.
- `displacement`/`choch_body_ratio` **non exposés** (`DetectCHoCH`) → ajouter.
- `fvg_dist`, position dans le range/Fibo → ajouter. Bumper `smc_ver=3`.

**Phase 1 — Squelette machine à états + cascade MTF + risque dur** (log-only d'abord)
- États : BIAIS(W1/D1) → ZONE(H4) → PÉNÉTRATION → SWEEP → DISPLACEMENT/CHoCH(H1) → ENTRÉE. Décisions **close-only**.
- Score d'alignement 3 UT (veto UT+2 opposée). Risque : sizing formule, stop −2 %/jour, 3 pertes, objectif +1 %/jour, SL atomique + jamais élargi, `MaxConsecutiveLosses` 5→3.

**Phase 2 — Moteur d'entrée retenu** (A et/ou B selon §5) : entrées **en limite** dans la zone (proximal / -0.70 ATR), SL structurel (distal/bougie de cassure + k·ATR), TP obstacle/pivots/inverse-Kijun.

**Phase 3 — Filtres de qualité mesurés** : displacement au corps ≥ 50 %, FVG fraîche (mit≤1), discount 0-50 %, killzone/session, anti-inducement.

**Phase 4 — Variantes en shadow** (les contradictions §5) : BE vs no-BE, R:R, confirmation vs direct, sorties. A/B mesuré, seuils pré-enregistrés (PF net ≥ 1.25, avg ≥ +0.10R, t-jour ≥ 2, DD ≤ 14R).

**Phase 5 — Démo contrôlée** puis, **seulement sur décision explicite de l'utilisateur**, chemin Zone 2 (`AllowDemoOnly` reste true jusqu'au GO nommé).

---

## 7. Ce que les cours ET nos mesures gardent (ne pas jeter)
Décision **close-only** (anti-repaint) ; **veto biais H4/D1** (seul filtre mesuré payant) ; **FIX 1R** (domine trailing/partiel/BE en mesuré) ; **flux décorrélés / Portefeuille B** (seul edge prouvé, PF 1.16) ; **news = kill-switch** ; filtre spread. La donnée reste juge (charte) — mais la **méthode d'entrée**, elle, se réaligne sur les cours.
