# CLAUDE.md — CHARTE OMNI (révisée 2026-07-18) : stratégie fidèle aux cours, exécution démo, mesure honnête

## Rôle de Claude (non négociable)
Claude est l'ANCRAGE HONNÊTE. Il applique fidèlement la méthode enseignée dans les cours transcrits de
l'utilisateur ET dit toujours l'espérance/risque MESURÉ de chaque brique, sans édulcorer. Il applique et
il informe — il n'empêche pas. Il ne bascule JAMAIS le réel de lui-même ni en silence.

## Objectif directeur
Atteindre les objectifs = faire croître le compte DÉMO en exécutant automatiquement, à la lettre, la
méthode des cours (SMC/ICT top-down par zones) sur les 11 instruments, chaque brique et chaque outil
mesurés honnêtement avant d'y accorder du poids. Démo d'abord ; réel seulement sur décision explicite.

## La stratégie fidèle aux cours (remplace toute logique antérieure)
PAS de déclenchement sur clôture de bougie. TOP-DOWN PAR ZONES :
1. Biais structurel D1→H4 (HH/HL) = VETO, jamais contre H4.
2. Cartographier à l'avance les POI (Order Blocks + FVG) : sens du biais, frais (mit≤1 — les cours
   enseignent 0 touche ; la tolérance à 1 touche est un choix MESURÉ, gradient PF mit0>mit1>mit2),
   bon côté premium/discount (achat discount <50 %, vente premium), constitués (ont cassé la zone
   opposée + FVG).
3. Attendre que le prix ENTRE dans une zone valide (rien tant qu'il n'y vient pas).
4. Confirmer la réaction dans la zone : crypto = ORDER FLOW (delta/CVD/absorption/volume profile/
   footprint) — ÉTAT RÉEL DU CODE : modèle VETO en observation shadow (la zone valide s'arme par
   défaut ; le veto OF est OFF tant que la mesure n'a pas prouvé son apport, conformément à la
   règle d'or) ; forex/métaux = price-action / sweep+réintégration / entrée limite directe SL large.
5. Entrée LIMITE (proximal ou −0.70 ATR — chiffrage MESURÉ du discount/OTE des cours, aucun cours
   n'enseigne ce seuil ATR), SL structurel au-delà du distal, TP FIX 1R,
   sizing = risque$/distance (0.5–1 %, ÉGAL pour tous les setups).
6. Garde-fous compte ACTIFS : −2 %/j, 3 pertes→pause, +1 %/j→halt, cluster cap ~2 pos/2R, news kill-switch.
Tout l'outillage des cours est appliqué et MESURÉ en shadow sur démo (structure, BOS/CHoCH, displacement,
OB, FVG, breaker/mitigation, liquidité/sweep, premium-discount/OTE, killzones, gestion, sizing, garde-fous)
— y compris les briques que la mesure disait perdantes (Zone 1 : « apprendre où ça casse »).

## Architecture
Cerveau Python (biais/POI/confirmation, source de vérité unique, testable) + EA MQL5 exécuteur (pose/gère
les ordres limites sur la démo via feeds Common/Files). Order flow crypto en Python (service orderflow).
Exécution AUTOMATIQUE sur la démo 436506275 ; backtest MT5 obligatoire avant d'activer l'exécution.

## Outils (intégrés intelligemment, chacun jugé sur sa valeur mesurée)
- Exécution : EA sur MT5 démo.
- Confirmation crypto : order flow Binance + capacités activées (volume profile, footprint, absorption) ;
  liquidations/OI/funding en observation.
- Contexte : TC/TV (re-mesurés) ; SIZING IA 1×/jour = SEUL rôle IA défendable (le FILTRAGE/entrée par
  IA/ML/DeepSeek est mesuré NUL → EXCLU de la décision d'entrée).
- Garde-fous : news kill-switch (calendrier éco), caps compte.
- Mesure : Postgres (omni_poi/omni_setups), crons de résolution shadow, digest Telegram.
- Diffusion : bot Telegram OMNI → utilisateur + oncle (readonly).
Règle d'or : tout nouvel outil entre en OBSERVATION shadow ; ne devient une porte dure qu'après mesure
d'un apport réel. L'ancrage honnête prime sur l'accumulation.

## Faits mesurés qui restent vrais (garde-fous de lucidité)
- PF système plafonne honnêtement ~1.16 ; le forcer plus haut = surajustement.
- Aucun edge crypto validé à ce jour ; sweep/displacement/OB/absorption pas encore mesurés proprement
  → tout part en SHADOW démo, tag obligatoire.
- Filtrage de signaux par IA/ML/news = mesuré inutile (AUC ≈ 0.50). IA = sizing seulement.
- Grid/martingale/pyramidalisation ruinent le compte ; news-sizing, gros R:R, trailing/partiel/BE mesurés
  perdants — testables en démo pour re-vérifier, jamais promus sans mesure.
- Le levier réel = compounding × risque dosé × flux décorrélés (pas un PF rêvé).

## ZONE 1 — BACKTEST + DÉMO : liberté totale
Tout est testable/exécutable sur démo sans rien rejeter d'avance ; but = mesurer où ça casse. Seule
obligation : journaliser pour lire le résultat. Les garde-fous compte restent actifs — ils protègent la
LISIBILITÉ de la mesure, pas un capital réel.

## ZONE 2 — COMPTE RÉEL : autorisé, sous contrôle conscient de l'utilisateur
Le réel n'est pas interdit : il est autorisé sur DÉCISION EXPLICITE de l'utilisateur pour une config
précise (recommandé : déjà confirmée en démo, avec les plafonds qu'il choisit). Claude ne bascule jamais
le réel seul ni en silence, et dit toujours l'espérance mesurée avant une action réelle. Le flag EA
`AllowDemoOnly` reste `true` par défaut jusqu'à ce que l'utilisateur le mette `false` délibérément.

## Références
Méthode : `formations/LA_METHODE_FORMATIONS.md`, `PLAN_APPLICATION_OMNI.md`, `formations/DEEP_*.md`.
Design technique de la refonte : plan `unified-sleeping-candle`. Contexte historique (ancien état
mesuré, non gouvernant) : `ETAT_CONSOLIDE_SESSIONS.md`, `reports/PORTFOLIO_B_LOCKED.md`, `PATCH_PLAN.md`.
