# BACKLOG OMNI — corpus ALTI : tout appliquer, tout tester (Zone 1, sans rien rejeter)

> Base : 15 sources ALTI (livres DAYTRADER PRO / DTP, Supports 1-3, Boot Camp, classeurs Excel/VBA « Tableau de Bord », « Mental Gagnant », « BackTest », « Petits outils », plans d'action Étapes 1-4). Tout ce qui est enseigné devient un **item à mesurer**, jamais un item rejeté. Ancrage honnête conservé : chaque item porte son **seuil de succès** et sa **mesure**, la donnée tranche.

---

## 0. Principe : chaque item se MESURE en shadow/demo ; rien n'est écarté d'avance ; la donnée tranchera

**Règle de traitement unique pour tout ce backlog :**

1. **Log-only d'abord (coût nul).** Tout filtre/flag candidat est d'abord *journalisé* sur les signaux existants (CHoCH H4, AlphaGo+sweep, Portefeuille B EURUSD-OB/USDJPY/XAU) **sans rien bloquer**. On mesure le winrate/PF *conditionnel* au flag avant d'activer quoi que ce soit.
2. **Backtest costé + OOS ensuite.** Ce qui passe le log-only est A/B-testé sur 2021-2026 costé + OOS via `run_suite`, contre la **baseline mesurée** (PF ~1.16, DD 18.3 %, +39.9 %/5 ans ; FIX 1R dominant).
3. **Démo/forward VPS enfin.** Ce qui bat la baseline passe en forward-test démo (compte Zero, digest Postgres `trading-pg` + Telegram/email) avant toute décision de bascule réelle par l'utilisateur.
4. **Ledger = point de départ, pas verdict final.** Les faits mesurés (filtre news « n'ajoute rien », ML AUC≈0.50, FIX 1R domine, trailing/partiel rejetés, grid ruine) sont **re-testables** : la charte Zone 1 l'autorise explicitement. On re-mesure sur les flux du Portefeuille B *spécifiquement*, sans a priori.
5. **Décision = effet NET sur l'espérance costée**, jamais sur le winrate seul ni sur une intuition.

**Convention d'ID** : `SZ` = sizing/garde-fous, `JR` = journal/KPI, `EN` = entrée, `SO` = sortie, `MN` = mental/discipline.

---

## 1. SIZING & garde-fous de compte — le cœur ALTI

> C'est le volet le plus fort du corpus. Formule de lot identique dans **7 fichiers** ALTI (verbatim ci-dessous). Rôle IA défendable de la charte = **risque/sizing 1×/jour**.

### Formule canonique (verbatim, à faire du socle de sizing OMNI)

```
Nb micro-lots = ROUNDDOWN( (Capital × Risque%) / (Valeur_point_par_lot × Stop_en_points) , 0 )

DTP v3 :  =ROUNDDOWN(((E8*E14)/(E17*E11)),0)  => 100   (Capital 10000, Risque 1%, Valeur 0.1, Stop 10)
v5     :  =ROUNDDOWN(((E5*E11)/(E14*E8)),0)   => 50    (Capital 5000,  Risque 1%, Valeur 0.1, Stop 10)
v2     :  =ROUNDDOWN(((E5*E11)/(E14*E8)),0)   => 31    (Capital 1000,  Risque 1%, Valeur 0.1, Stop 3.2)
MPPEB  :  =ROUNDDOWN(((I5*I11)/(I14*I8)),0)   => 1     (Capital 1000,  Risque 1%, Valeur 0.1, Stop 70)
```

**Abaque lots par distance de stop (valeur 0.1€/pt) :** stop 15 pts → 66 ; 10 → 100 ; 5 → 200 ; 1 → 1000.
**Abaque PRT (valeur 1€/pt) :** stop 15 → 6 ; 10 → 10 ; 5 → 20 ; 1 → 100.

**Sizing ACTIONS avec plafond anti-levier (verbatim) :**
```
=IF( ((((E33/((E29-E30)/E29)*E26))/E29)*E29) > E26 , E26/E29 , ((E33/((E29-E30)/E29)*E26))/E29 )
équiv. Nb_actions = (Risque% × Capital) / (Entrée − Stop) ; plafonné à Capital/Entrée (pas de levier)
Ex : (0,01×850)/(7,53−7,10) = 19,767 actions
```

**Chaînes ex-ante (à logger avant chaque entrée) :**
```
Valeur €/point position = Valeur_point × Nb_lots      (E22=E17*E18 => 0.1*100 = 10)
Gain prévisionnel        = Objectif_pts × €/point       (E25=E21*E22 => 30*10 = 300)
Perte prévisionnelle     = −(€/point × Stop_pts)        (E26=−(E22*E11) => −100)
Risk/Rendement           = −(Gain_prév / Perte_prév)    (E27 => 3  → RR 3:1)
% évolution capital si TP = Gain_prév / Capital          (E28=E25/E8 => 0.03 = 3%)
```

### Items

- **SZ1 — Sizing risk-based unifié.** Le lot dérive TOUJOURS du risque € et de la distance de stop réelle, jamais l'inverse. *Test live :* logger `lot_omni` vs `lot_ALTI-formule` + risque € implicite des deux sur chaque signal démo ; **seuil : écart nul, perte au stop = risque% × equity**.
- **SZ2 — ROUNDDOWN strict (jamais arrondir au-dessus du risque).** Auditer la normalisation de volume (pas de round-half-up). *Test live :* injecter stops variés en backtest ; **seuil : risque_réalisé_€ ≤ risque_cible_€ sur 100 % des trades**, flag toute violation.
- **SZ3 — Risque% unique piloté par une seule GV** (1 % défaut, 2 % max, plage ALTI [0,125 % ; 2 %]). Corrige le défaut incohérent **cap 20 %** détecté dans EA_OMNI. *Test live :* figer risk%, logger risque € effectif → **seuil : invariance ± arrondi**.
- **SZ4 — Valeur du point recalculée dynamiquement par symbole** (`TICK_VALUE/TICK_SIZE`) : piège JPY/XAU/indices vs 0,10€/pt codé en dur chez ALTI. *Test live :* logger risque_réalisé/equity par symbole (EURUSD, USDJPY, XAU) → **seuil : = risque%_cible pour chacun**.
- **SZ5 — Cap notionnel / anti-levier agrégé** (inspiré du `IF` Actions ALTI, plafond 100 %). *Test live :* logger notionnel/equity par position + somme des positions corrélées EUR ; balayer 100/200/500 % → **seuil : DD max réduit sans amputer le PF**.
- **SZ6 — Daily-loss kill-switch** = −2 % (règle ALTI E15=0.02), balayage {2 %, 3 %, 5 %}. *Test live :* logger PnL_jour cumulé + flag `would_block` en shadow → **seuil : DD max ↓ ≥ 15-20 % sans couper > X % du rendement**.
- **SZ7 — Stop après N pertes consécutives** (ALTI : 3, surtout en range ; plage 3-8/3-10). *Test live :* compteur `losing_streak`, marquer les trades `skipped_by_streak` → **seuil : delta PnL/DD favorable pour un N∈{3..8}**.
- **SZ8 — Stop-win : objectif journalier atteint → arrêt des entrées** (0,5-2 %, +1R). *Test live :* rejouer avec coupe à +1R/+1 % → **seuil : variance/DD ↓ sans amputer l'espérance de façon disproportionnée** (arbitrage explicite).
- **SZ9 — Compounding fixed-fractional** : risque% sur **equity courante** vs capital fixe. *Test live :* rejouer Portefeuille B les deux modes → **seuil : CAGR ↑ sans DD au-delà du seuil toléré**. Confirme/nuance le +39,9 %/5 ans sous compounding.
- **SZ10 — Refus d'ouverture sans SL** (règle ALTI « Stop Loss dans tous les cas »). *Test live :* injecter signaux sans SL en démo → **seuil : 100 % rejetés/loggés, aucune position live sans SL**.
- **SZ11 — Balayage caps de risque 1/2/5/10/20 %** + tracé courbe de ruine/DD (Zone 1 autorise les caps élevés — « apprendre où ça casse »). *Test live :* 5 backtests identiques + Monte-Carlo → **seuil : cartographier le point de rupture**, documenter au journal.
- **SZ12 — Mode sizing « valeur pip figée » vs %-equity** (BackTest MG fige 2€/pip toute la période). *Test live :* A/B sur Portefeuille B → **seuil : meilleur ratio rendement/DD retenu**.
- **SZ13 — Gain/perte prévisionnels + R:R + % capital affichés/loggés ex-ante** à chaque ordre (calc CFD : gain 132,5 vs risque 50 = 2,65:1). *Test live :* logger `rr_theorique` vs `r_realise`, `tp_hit` → **seuil : distribution cohérente, aucun trade R:R < seuil choisi**.
- **SZ14 — Monte-Carlo bootstrap des R OOS** (1000 chemins, réinvestissement) pour DD p95 et prob. de ruine à risk% 1/2/5/10 %. *Test live :* médiane, p5/p95 d'equity + DD max → **seuil : opposer à la projection naïve 1 %/jour**, choisir le risk% sous DD toléré.

---

## 2. JOURNAL DE TRADING & KPI à logger

> Rapprochement 1:1 des colonnes ALTI avec notre logger shadow + Postgres `trading-pg` + digest email/Telegram (déjà en place).

### Schéma colonnes ALTI (verbatim — à mapper sur notre logger)

**Journal CFD-FOREX :**
`[N°][ACTIF][ORDRE achat/vente][DATE entrée][NIVEAU D'ENTRÉE][NOMBRE DE LOTS][VALEUR DU POINT] | [DATE sortie][NIVEAU DE SORTIE][ECART PIPS][GAINS ou PERTES] | [CAPITAL][GAINS & PERTES CUMULEES][RENTABILITE TOTALE %] | [STRATEGIES][CLÔTURE DU TRADE][UT][RESPECT DES REGLES ?]`

**TraderRentable :** `[DATE][Nb gagnants][Nb perdants][% gagnants][Niveau winrate 1-5][Gains cumulés][Pertes cumulées][Ratio P/P][Niveau ratio 1-5][G/P jour][Capital après][Rentabilité %][Confiance BON/MOYEN/FAIBLE][Points d'amélioration]`

**BackTest MG :** `[Journées][Trade n°][Date][En pips/R][Cumulé pips][En €][Cumulé €]`

### Formules KPI (verbatim)

```
Gain/perte trade      = Valeur_point × Écart_pips           (M7=H7*L7 => 19)
Capital courant       = Capital_préc + Résultat              (O8=O7+M8)
P&L cumulé            = P&L_préc + Résultat                  (P8=P7+M8)
Rentabilité totale %  = (Capital_courant − Capital_départ)/Capital_départ  (Q7 => 0.019)
% trades gagnants     = D/(D+E)                              (F7 => 0.8 ; TOTAL 0.68)
Ratio profit/perte    = −(Gains/|Pertes|)                    (J38=−(775/−189) => 4.10)
Profit Factor (SUMIF) = SUMIF(>0) / |SUMIF(<0)|              (226.4/65.4 = 3.46 ; 1427.1/336.9 ≈ 4.24)
Profit factor du jour = IFERROR(AC/−AB, 2)                   (sentinelle 2 si pas de perte)
Pips moyens/trade     = AVERAGE(E11:E102)                    (=> 3.5)
Répartition pertes    = COUNTIFS(">-15","<0") | breakeven=COUNTIF(0) | gains=COUNTIFS("<1000",">0")
Journées gagn/perd    = COUNTIFS(AD,">0",D,"1") | COUNTIFS(AD,"<0",D,"1")
Niveau winrate 1-5    = IF(F<50%,1,IF(F<60%,2,IF(F<70%,3,IF(F<80%,4,5))))
Niveau ratio 1-5      = IF(J<1.5,1,IF(J<2,2,IF(J<3,3,IF(J<4,4,5))))
KPI Étoile (score /15): Perdant 1-3 | Rentable Débutant 4-7 | Amateur 8-11 | Expert 12-15
  - dim %gagnants : 1<50, 2=50-60, 3=60-70, 4=70-80, 5>80
  - dim R:R       : 1<1/1, 2=1.5/1, 3=2/1, 4=3/1, 5=4/1
  - dim régularité: 1=aucune, 2=1-2 sem, 3=3-4 sem, 4=5-6 sem, 5>6 sem consécutives positives
Coût aller-retour    = 2 × frais/ordre  (banque physique 20€ vs en ligne 3,98€, ~80% d'économie)
P&L net actions      = (−Entrée×Nb + Sortie×Nb) − Frais      (L8=(-E8*F8+J8*F8)-K8 => 18)
```

### Items

- **JR1 — Répliquer le schéma colonnes ALTI complet** dans le logger (ajouter les manquants : STRATÉGIE, CLÔTURE DU TRADE, UT, RESPECT DES RÈGLES). *Test live :* rejouer un backtest costé, **seuil : KPI reconstitués = rapport (PF 1.16, DD 18.3 %), 0 trade manquant**.
- **JR2 — Flag `rule_compliant` (RESPECT DES RÈGLES Oui/Non)** auto-dérivé = toutes les gates vraies à l'entrée + code de déviation. *Test live :* comparer PF conformes vs non-conformes → **seuil : non-conformes sous-performent** (sinon = bug d'exécution à corriger ; OMNI mécanique → tout doit être Oui).
- **JR3 — Tableau KPI « Étoile »** (winrate/ratio/régularité notés 1-5, score /15) branché au digest quotidien. *Test live :* recalculer sur historique démo → **seuil : cohérence avec les backtests, lisibilité**.
- **JR4 — Profit factor glissant jour + semaine** (méthode SUMIF). *Test live :* PF glissant après chaque trade → **seuil : alerte si `pf_week` < 1 sur 2 semaines** (détection de dérive).
- **JR5 — Double equity curve : cumul en R/pips ET en devise, séparés.** Diagnostique si une baisse vient de l'**edge** (R/pips) ou du **sizing** (€). *Test live :* deux cumuls en parallèle → **seuil : profils identiques hors effet sizing**.
- **JR6 — Winrate au niveau JOUR** en plus du trade (COUNTIFS journées). *Test live :* winrate_jour vs winrate_trade → **seuil : lequel prédit le mieux les mois perdants**.
- **JR7 — Histogramme de dispersion des R** (buckets < −1R, −1..−0.5, ~0, 0..0.5, 0.5..1, >1R). *Test live :* comparer histo démo vs backtest → **seuil : détecter une queue gauche épaisse = slippage/coûts sous-estimés** (pertes > 1R = stops sautés).
- **JR8 — Coûts loggés séparément** (`gross_pnl`, `spread_cost`, `commission`, `swap`, `net_pnl`). *Test live :* coût réel/trade vs coût backtest → **seuil : si réel > modèle, réajuster les hypothèses de coût** (le coût « décide »).
- **JR9 — Comptage breakeven/scratch** distinct des gains/pertes (`be_rate`). *Test live :* classer perte/BE/gain → **seuil : mesurer si le BE dilue l'edge** (nourrit le débat FIX 1R vs BE).
- **JR10 — Niveau de confiance auto (BON/MOYEN/FAIBLE) + points d'amélioration** dérivés d'indicateurs objectifs (winrate jour, ratio, respect des règles). *Test live :* **seuil : les journées « FAIBLE » prédisent-elles les DD suivants ?**
- **JR11 — KPI de robustesse absents d'ALTI mais appelés par lui** : max DD €, plus longue série perdante, ratio meilleur/pire trade, écart-type. *Test live :* **seuil : cohérence max_DD avec Portefeuille B (DD 18.3 %)**, suivre `max_losing_streak` comme alerte de régime.
- **JR12 — Double suivi exécuté vs théorique** (as-executed vs as-designed, sans slippage/latence — feuille AVANCÉ). *Test live :* écart systématique = drag de friction réel sur XAU → **seuil : quantifier, décider si un ajustement d'exécution le récupère**.
- **JR13 — `traded_today` (0/1) + raison no-trade** (hors horaires / pas de setup / maintenance Exness). *Test live :* croiser jours flat avec fenêtres de maintenance/déconnexion (monitor VPS) → **seuil : distinguer flat volontaire d'une panne silencieuse**.
- **JR14 — Journal par flux + matrice de corrélation** des PnL journaliers (EURUSD-OB / USDJPY / XAU + candidats). *Test live :* KPI (PF, winrate, R moyen, DD) par flux → **seuil : décorrélation revendiquée vérifiée** ; 4e flux seulement s'il baisse le DD portefeuille.
- **JR15 — Post-mortem 8 points DTP + 4 questions pertes répétitives** auto-rempli (structure de la perte, tendance, news/externes, dynamisme/volumes, placement SL, signal de clôture, niveau de risque, respect des règles). *Test live :* analyse hebdo des causes récurrentes → **seuil : repérer un pattern de perte actionnable**.
- **JR16 — Execution quality score** (slippage points, délai ms, fill vs requested). *Test live :* corréler score bas ↔ sous-performance → **seuil : alerte si score < seuil, prédicteur validé**.

---

## 3. Règles d'ENTRÉE / setups DAYTRADER PRO à tester (checklists plans d'action)

### Ichimoku (paramètres standards 9/26/52, décalage 26) — verbatim

```
Tenkan (Conversion) = (Plus_Haut(9)  + Plus_Bas(9))  / 2
Kijun  (Base)       = (Plus_Haut(26) + Plus_Bas(26)) / 2       ← signal principal entrée/sortie
Senkou Span A (SSA) = (Tenkan + Kijun) / 2 , projetée +26
Senkou Span B (SSB) = (Plus_Haut(52) + Plus_Bas(52)) / 2 , projetée +26   ← droite la plus forte
Chikou Span         = Clôture actuelle décalée de −26 (passé)
Kumo (nuage)        = zone entre SSA et SSB (+26) ; haussier si SSA>SSB, baissier si SSB>SSA
```

### Points Pivots (standard) — verbatim

```
P  = (High + Low + Close) période précédente / 3
R1 = 2P − Low        S1 = 2P − High
R2 = P + (High−Low)  S2 = P − (High−Low)
R3 = High + 2(P−Low) S3 = Low − 2(High−P)
Règle de biais : au-dessus du PP → longs privilégiés ; en dessous → shorts privilégiés
```

### Filtres/gates candidats (tous log-only d'abord, coût nul)

- **EN1 — Filtre Ichimoku directionnel** (prix vs Kumo, Tenkan>Kijun, épaisseur nuage). Flags `ctx_kumo_side`, `ctx_kijun_side`, `ctx_tenkan_slope`, `above_kumo`, `kumo_thickness`. *Test live :* winrate/PF « aligné Ichimoku » vs « contre-Ichimoku » sur signaux existants → **seuil : garder le gate si PF ↑ sans réduire le volume > 20 %**.
- **EN2 — Convergence multi-UT « méthode des 3 UT »** : `mtf_align_score` 0-3 (H4+D1+W1 ou M15+H1+H4). 3 alignées = taille pleine, 2/3 = réduite, UT+2 opposée = veto. *Test live :* PF/DD par bucket d'alignement → **seuil : bucket score=3 domine nettement**.
- **EN3 — Condition « Chikou libre »** (lagging span dégagée du prix passé) = proxy momentum/espace. Flag `chikou_free`. *Test live :* winrate conditionnel binaire (avant tout ML, rappel AUC≈0.50) → **seuil : lift de winrate net**.
- **EN4 — Filtre chiffres ronds** (00/50 FX, entiers XAU : 2000/2050 = aimants). Flags `dist_round_pips`, `near_round_bool`. *Test live :* winrate/PF par bucket de distance au round → **seuil : edge net hors coûts sur un bucket** (rebond vs barrière).
- **EN5 — Filtre de tendance MM** (MM20/MM50/MM200) : longs si prix>MM200 (ou MM50>MM200), miroir shorts. `SMA = Σ(n clôtures)/n`. *Test live :* PF/DD « pro-tendance MM » vs « contre-tendance » → **seuil : sous-ensemble pro-tendance domine**.
- **EN6 — Trendline à 3 contacts** comme confluence (`trendline_valid`). *Test live :* uplift de PF quand filtre actif → **seuil : coût nul façon filtre Order Block**.
- **EN7 — Polarité support↔résistance (retest post-cassure)** comme flux additionnel décorrélé. Flags `level_broken`, `retest_bool`, `side_flip`. *Test live :* winrate/R du setup polarité isolé → **seuil : PF>1 costé ET décorrélé avant ajout**.
- **EN8 — Filtre horaire / session** : bloquer 12h-14h, avant 9h, après 19h ; privilégier 8h-12h et overlap Londres-NY (Londres 35 %, NY 20 % des volumes). Flag `session_bucket`. *Test live :* PF/winrate par tranche horaire UTC (adapter au fuseau broker) → **seuil : plages nettement perdantes exclues sans trop réduire le volume**.
- **EN9 — Blackout NEWS HIGH à l'ENTRÉE** (±15/30/60 min, ecocal 2023-26 complet) — distinct du filtrage de *direction* mesuré inutile. Flags `near_high_news`, `dist_to_next_news`. *Test live :* PnL « in-window » vs « out » → **seuil : re-mesurer sans a priori, garder si edge net** (la charte autorise le re-test).
- **EN10 — Biais directionnel Point Pivot journalier** (longs>PP, shorts<PP) + anti-signal « rebond sur pivot non cassé + Tenkan opposée ». *Test live :* winrate des signaux filtrés → **seuil : le filtre de sens améliore le winrate sans couper l'edge**.
- **EN11 — Veto zone d'indécision** : `in_kumo` / `in_indecision_zone` (Kumo mince, ATR bas, prix coincé entre EMA) / contre-tendance dur. *Test live :* espérance « clairs » vs « indécision » → **seuil : écart net → activer le veto**.
- **EN12 — Filtre qualité de cassure** : `break_strength` (corps vs ATR), `wick_body_ratio` (mèche 2-3× corps). *Test live :* corréler force de cassure ↔ PnL → **seuil : cassures franches surperforment → seuil activé**.
- **EN13 — Chandelier de confirmation** : rejeter doji/petit corps à l'entrée, exiger corps directionnel (avalement/marteau). Flag `entry_candle_type`. *Test live :* espérance doji vs grand corps → **seuil : dojis dégradent → filtrer**.
- **EN14 — Détecteur d'essoufflement** (petit corps + longues mèches / changement couleur) pour éviter les entrées de fin de tendance. *Test live :* filtrer les entrées après bougie d'essoufflement → **seuil : réduction des pertes vs FIX 1R**.
- **EN15 — Plafond d'entrées consécutives même sens** sans reconfirmation UT supérieure (règle « arrêter après 3 signaux Tenkan »). *Test live :* espérance de la Nième entrée (N≥4) → **seuil : dégradée → plafonner**.
- **EN16 — Filtre R:R minimum 1,5** (règle ALTI explicite). Flag `rr_projete`. *Test live :* espérance par bucket R:R (<1.5, 1.5-2, >2) → **seuil : <1.5 non rentables → rejet** (balayer aussi 0.8/1.0/1.2).
- **EN17 — Double confirmation « Tenkan déjà cassée »** avant Kijun. *Test live :* winrate/espérance avec vs sans confirmation Tenkan → **seuil : gain de winrate net du nombre de signaux perdus**.
- **EN18 — Détecteur de régime range/tendance** (largeur Kumo, ADX, pente Kijun, écart MM50-MM200 normalisé) → politique différenciée. Flags `regime_flag`, `range_amplitude`. *Test live :* winrate/PF par régime → **seuil : trades « range » nettement moins bons → veto/sizing réduit**.
- **EN19 — Filtre de phase de tendance** (n'entrer qu'en phase 2/3, éviter phase 4). Proxy `trend_phase_proxy` (bougies depuis cassure, extension vs ATR). *Test live :* edge par ancienneté de tendance → **seuil : edge concentré en début/milieu → plafond d'extension**.
- **EN20 — Score de force de signal + top décile** (confluences : MTF + news + régime + candle + R:R). Flag `signal_strength_score`. *Test live :* espérance par décile → **seuil : trader seulement les déciles rentables** (« moins de trades, meilleure espérance ? »).

### Nouveaux flux d'entrée candidats (décorrélation = LE levier, +85.8 %/3Y au ledger)

- **EN21 — Flux « KijunBreak H4 »** : entrée cassure Kijun en clôture hors nuage du bon côté, sortie cassure inverse Kijun. *Test live :* PF/DD costé+OOS EURUSD/USDJPY/XAU + **corrélation aux flux CHoCH/AlphaGo** → **seuil : décorrélé ET costé-positif** (valeur même à PF~1.1).
- **EN22 — Flux Ichimoku standalone** (croisement Tenkan sens-tendance + sortie nuage + cassure Kijun/pivot, façon Erika/8 setups DTP M15). *Test live :* PF/DD standalone + corrélation → **seuil : retenir seulement si décorrélé et net de coûts** (scalping M1 très sensible au spread → mesurer le coût d'abord).
- **EN23 — Flux intraday « profil rapide »** (M15/H1, type Intraday Rapide/Scalping Gourmand, risque réduit/trade). *Test live :* PF/DD + corrélation de courbe avec le flux H4 → **seuil : corrélation faible ET espérance positive après coûts** (volume scalping était insuffisant → re-mesurer).
- **EN24 — Flux indice DJI/US30** (méthode ALTI l'utilise). *Test live :* CHoCH/sweep sur US30 costé + OOS + corrélation avec forex+XAU → **seuil : edge costé+OOS ET corrélation faible**.
- **EN25 — Entrée close-confirm vs intra-barre** : confirmer qu'OMNI décide sur bougie **fermée**. *Test live :* A/B « signal au tick intra-barre » vs « confirmé à la clôture » → **seuil : mesurer le biais de repaint** (l'intra-barre gonfle l'edge artificiellement) ; aligner sur la clôture.
- **EN26 — Entrée anticipée 10-15s avant clôture** (capter quelques ticks, XAU volatil). *Test live (démo seulement) :* prix T-15s vs clôture, slippage simulé, taux de faux déclenchements (bougie qui se retourne) → **seuil : gain net en points > surcoût en faux signaux**.
- **EN27 — Sélecteur multi-actifs « top convergence du jour »** sur les 12 paires `run_suite` (n'armer que le top-N score 3-UT). Flag `convergence_score`. *Test live :* « top-N » vs « tout trader » → **seuil : PF ↑ sans trop réduire le volume**.
- **EN28 — Gate à 4 conditions cumulatives + analyse d'ablation** (chaque condition loggée en booléen). *Test live :* retirer/ajouter chaque condition, mesurer la contribution marginale → **seuil : identifier conditions bruit vs porteuses d'edge**.

---

## 4. Règles de SORTIE & gestion de trade à tester

> Rappel ledger : **FIX 1R domine, trailing/partiel rejetés** — mais la charte Zone 1 autorise le re-test propre, surtout sur XAU (tendanciel). Baseline à battre = FIX 1R.

- **SO1 — Sortie en 2X (70/30 et 50/50)** : 1ère tranche à 1R (ou 1er pivot), reste laissé courir jusqu'à cassure inverse Kijun/pivot suivant. Logger R par jambe (`leg1`, `leg2`). *Test live :* A/B FIX 1R vs 70/30 vs 50/50, priorité XAU → **seuil : PF/expectancy/DD battent FIX 1R de façon robuste OOS**.
- **SO2 — Breakeven à +1R** (seuil = distance entrée−SL atteinte ; variantes 0,5R/1,5R). Flag `be_triggered`. *Test live :* quantifier **coût** (gagnants scratchés puis repartis) vs **bénéfice** (perdants évités) → **seuil : effet NET positif sur l'espérance** (pas le winrate seul).
- **SO3 — Breakeven désactivé en régime range** (règle DTP : pas de BE en range). *Test live :* BE-toujours vs BE-en-tendance-seulement vs jamais-BE → **seuil : DD ↓ sans perte d'expectancy**.
- **SO4 — TP sur Points Pivots** (R1/R2/S1/S2 journaliers + horaires) vs/avec FIX 1R. Logger `nearest_pivot_dist`, pivot atteint. *Test live :* A/B TP=pivot vs TP=1R, flux par flux → **seuil : R moyen/PF > FIX 1R sur ≥ 1 flux** (XAU/indices).
- **SO5 — Sortie cassure inverse Kijun (runner)** pour capter les tendances XAU/indices. *Test live :* distribution des R « cassure inverse Kijun » vs FIX 1R sur les gagnants → **seuil : la queue de gros gagnants compense le winrate plus faible** (asymétrie mesurée +31.5/+21 pips en exemple).
- **SO6 — SL structurel** = extrême de la bougie de setup + buffer (« piège de la Kijun »), vs SL fixe/ATR. Logger `sl_distance_technique` vs actuelle, hit-rate. *Test live :* taux de stop-out prématuré + chasse aux stops → **seuil : moins de stops-bruit, PF/DD améliorés**, recalibrer le lot.
- **SO7 — Modes de SL paramétrables** (`sl_mode` = fixe | swing | OB-based | ATR-mult), spécialement EURUSD(OB). *Test live :* PF/DD/winrate/R par mode → **seuil : ratio net après coûts amélioré**.
- **SO8 — Pyramidalisation « add to winners » séquencée** (tranche 2 seulement si tranche 1 au BE, en tendance marquée), XAU/USDJPY. *Test live :* position unique FIX 1R vs pyramide → **seuil : PF ↑ / DD maîtrisé**, nb séquences gagnantes vs avortées.
- **SO9 — TP fixe en R : 1R vs 2R vs 3R** (calculatrice ALTI RR=3). *Test live :* rejouer les setups aux 3 cibles → **seuil : ne dépasser FIX 1R que si 2R/3R bat l'espérance nette costée**.
- **SO10 — Cible « dernier swing high/low »** (structure). *Test live :* TP=dernier swing vs FIX 1R → **seuil : R capturé moyen ↑, part de sorties « trop tôt » acceptable**.
- **SO11 — Cible « chiffre rond »** (00/50, entiers XAU). *Test live :* taux d'atteinte + réaction (rebond) aux ronds → **seuil : R moyen/stabilité > FIX 1R sur XAU/indices**.
- **SO12 — Classification des SL touchés** : `sl_hit_type` = bruit (prix repart sans nous, MFE post-SL élevé) vs invalidation réelle. *Test live :* MFE dans X barres après SL → **seuil : taux élevé de « SL bruit » → tester SL plus large**.
- **SO13 — Banc d'essai de sorties multiples en parallèle** (FIX 1R vs pivot vs fin-de-séance vs Ichimoku inverse, shadow sur les MÊMES entrées). *Test live :* expectancy/DD comparés → **seuil : bascule live seulement si une variante bat FIX 1R robuste OOS**.
- **SO14 — Règle non-sortie sur gap de weekend isolé** tant que structure/MM tient (Zone 1 seulement, risque réel écarté). *Test live :* logger gaps dominicaux et résolution → **seuil : ignorer un stop touché uniquement par un gap isolé change-t-il l'espérance ?**

---

## 5. MENTAL / discipline / routine — ce qui est câblable en règle dure

> Le mental ALTI se traduit en OMNI par des **circuit-breakers automatiques** et des **gates de process** : la machine impose la discipline que l'humain oublie.

- **MN1 — Circuit-breaker N pertes consécutives** (règle dure, N∈{2,3,4,5}, 3 en range). *Test live :* rejouer avec arrêt jusqu'au lendemain → **seuil : DD max ↓ pour un N optimal**.
- **MN2 — Daily-loss stop dur** (−0,5/1/2/3 % equity du jour, reset minuit broker, GV). *Test live :* nb de journées coupées + effet DD/rendement → **seuil : coupe la queue de DD sans amputer l'edge**.
- **MN3 — Daily-target stop-win** (+1R/+1 %/+2 % → arrêt des entrées). *Test live :* variance réduite vs gains coupés → **seuil : lissage de l'écart-type des journées** sans perte disproportionnée.
- **MN4 — Notification de pause disciplinaire (Telegram)** après N pertes / daily-stop atteint (cron déjà en place). *Test live :* déclencher la notif en démo → **seuil : couper après ce seuil aurait-il amélioré le net journalier ?**
- **MN5 — Assertion anti-moyennage & anti-recul-de-stop** (erreurs capitales ALTI) : OMNI ne moyenne jamais, ne recule jamais un SL ; logger toute modif de SL. *Test live :* audit code + shadow → **seuil : 0 moyennage, 0 recul de stop en fonctionnement normal ; alerte sinon**.
- **MN6 — Checklist pré-session go/no-go** encodée en flags booléens (périmètre actifs, tendance de fond H4, S/R, news HIGH du jour via ecocal, go/no-go). Rôle « LLM = contexte 1×/jour ». Logger `daily_context` (trend_bias, news_high_today, key_levels). *Test live :* mesurer si les « no-go » évités auraient sauvé des trades perdants → **seuil : lift a posteriori positif** (ne rien câbler live tant que non prouvé OOS).
- **MN7 — Cap trades/jour anti-overtrading + cooldown anti-réentrée** (5/15/30/60 min après chaque sortie). *Test live :* les réentrées rapides sont-elles perdantes ? bande normale de trades/jour → **seuil : sortie de bande = alerte** ; cooldown gardé si PF ↑.
- **MN8 — Sélectivité « signaux forts uniquement »** (limiter à ~3 UT convergentes, séance courte 1h-1h30). *Test live :* espérance par décile de force → **seuil : moins de trades, espérance ↑**.
- **MN9 — Boucle « 1 hypothèse / fenêtre fixe / décision »** institutionnalisée (harness `run_suite` + dashboard). *Test live :* une variante = une hypothèse, fenêtre définie, décision sur PF/DD/R vs baseline → **seuil : refus d'adoption sans amélioration mesurée** (anti-surajustement).
- **MN10 — Pre-flight gate démo→réel** : bascule Zone 2 autorisée seulement si (a) plan écrit versionné existe, (b) sizing/calculateur validé en démo, (c) journal démo rempli avec KPI conformes. Renforce `AllowDemoOnly` conscient. *Test live :* script pre-flight qui bloque tant que les 3 livrables ne sont pas cochés → **seuil : aucune bascule réelle silencieuse possible**.
- **MN11 — Versionnage automatique des sets/config + hash de la spec verrouillée** (macro VBA « sauvegarde/restauration de profil » ALTI ; liste blanche d'inputs modifiables vs `PORTFOLIO_B_LOCKED`). Logger `param_override_attempt`. *Test live :* snapshot set+hash EA à chaque déploiement → **seuil : reconstituer la config exacte d'un trade passé ; alerte sur override d'un paramètre verrouillé**.
- **MN12 — Objectifs à 6 mois suivis au digest** (cible courbe de capital, PF plancher, DD max toléré). *Test live :* écart réel vs objectif calculé par le monitor cron → **seuil : cadrage résultat**, observabilité pure Zone 1.
- **MN13 — Plan de trading écrit par config** (instruments, UT, règle d'entrée exacte, risque %, sizing, horaires, objectifs, plafonds) en miroir de `PORTFOLIO_B_LOCKED.md`. *Test live :* générer la fiche plan depuis les inputs EA, vérifier que chaque trade démo correspond au plan → **seuil : taux de conformité = 100 %**.

---

## 6. Objectif 1 %/jour : comment on le teste, chiffres à l'appui

> **Sans décourager : on pose l'expérience.** Voici l'arithmétique exacte, les leviers, et le protocole Zone 1 pour mesurer si un edge par trade + le sizing ALTI rendent 1 %/jour atteignable. La charte impose de dire l'espérance mesurée : on la dit, puis on teste tout.

### 6.1 Ce que 1 %/jour signifie (compounding, verbatim ALTI)

```
Capital_final = Capital_initial × (1 + taux)^n
1 %/jour, 1000€ : J+12 = 1126,83€ | +1 an (252j) = 12 032,16€ | +1103,22 % | ≈ +22 %/mois
1 %/mois, 1000€ : 12 mois = 1126,83€ | +12,68 %
5 %/mois, 1000€ : 1795,86€ | +79,59 %
10 %/mois,1000€ : 3138,43€ | +213,84 %
Moteur récurrence : B(n) = B(n−1) × (1 + r)  [ex. B250 = 6016,08 à r=1%/j depuis 500€ ; 544 j → 112 149,50€]
```

### 6.2 Point de départ mesuré (ancrage honnête)

| Métrique | Valeur mesurée (Portefeuille B) |
|---|---|
| Profit Factor | ~1,16 (plafond honnête ; le forcer = surajustement) |
| Winrate implicite en FIX 1R (PF=W/(1−W)) | W ≈ 1,16/2,16 = **53,7 %** |
| Espérance/trade FIX 1R | E = 0,537 − 0,463 = **0,074 R/trade** |
| Performance | **+39,9 %/5 ans** = CAGR ~6,94 %/an ≈ **+0,56 %/mois** ≈ **~0,027 %/jour ouvré** |
| DD max | 18,3 % |

**Écart brut à mesurer :** 1 %/jour ≈ +22 %/mois vs mesuré +0,56 %/mois → **facteur ~39×**. Ce n'est pas un verdict, c'est la distance que l'expérience Zone 1 doit chercher à réduire — en actionnant les 4 leviers ci-dessous, chacun testable.

### 6.3 Les 4 leviers et l'arithmétique du winrate requis

Avec risque 1 %/trade (1R = 1 % d'equity), il faut `N_trades/jour × E_par_trade(R) = 1`.
Winrate requis : **W = (1/N + 1) / (G + 1)** où G = R:R (reward en R).

| R:R (G) | N=1 trade/j | N=2/j | N=3/j | N=5/j | N=10/j |
|---|---|---|---|---|---|
| **FIX 1R** (G=1) | 100 % (impossible) | 75 % | 66,7 % | 60 % | 55 % |
| **2:1** (G=2) | 66,7 % | 50 % | 44,4 % | 40 % | 36,7 % |
| **3:1** (G=3) | 50 % | 37,5 % | 33,3 % | 30 % | 27,5 % |

Lecture : au winrate mesuré (**53,7 %**, FIX 1R), il faudrait **~13,5 trades/jour** pour 1 %/jour — or H4 × 3 flux en délivre bien moins. **La contrainte qui mord est la fréquence (N).** D'où les leviers :

- **Levier 1 — Espérance/trade (E) :** monter le winrate (gates EN1-EN20) ou le R:R (SO4/SO5/SO9). *Test :* PF conditionnel par filtre. **Cible test :** W≈44 % à 2:1 avec 3 trades/j → 1 %/jour (plausible à **tester**, pas à présumer).
- **Levier 2 — Fréquence (N) :** empiler des **flux décorrélés plus rapides** (EN22/EN23/EN24 intraday/Ichimoku/indices). *Test :* PF costé + corrélation ; c'est le levier le plus direct sur N.
- **Levier 3 — Risque% :** SZ11 balaye 1/2/5/10/20 % ; multiplier risk% multiplie le % journalier **et le DD/ruine**. *Test :* courbe de ruine + Monte-Carlo (SZ14) → où ça casse.
- **Levier 4 — Compounding (SZ9) :** réinvestir 100 % sur equity courante. *Test :* CAGR vs DD sous compounding par trade.

### 6.4 Protocole de mesure « 1 %/jour » (Zone 1, sans garde-fou requis)

1. **Espérance brute glissante** (`E` en R, `pips/R moyen` AVERAGE) affichée en continu (JR5) → suivre si E reste > 0.
2. **Sweep risque 1/2/5/10 % + Monte-Carlo** (SZ11/SZ14) : tracer taux de compounding journalier réalisé, DD p95, prob. de ruine.
3. **Empiler les flux rapides décorrélés** (EN22-24) : mesurer N effectif/jour et corrélation, recalculer le % journalier composé du portefeuille.
4. **Projeter avec la distribution de R OOS réelle** (pas le 1 %/jour constant) : médiane + bande best/median/worst, comparer aux jalons ALTI (12,68 % / 79,59 % / 213,84 %/an).
5. **Comparer à l'ancre +39,9 %/5 ans** et documenter, sans surajuster : on garde ce qui est mesuré, on note où l'écart se réduit et à quel coût en DD/ruine.

**Conclusion opérationnelle (honnête, non décourageante) :** 1 %/jour au winrate/R:R/fréquence actuels demanderait un saut d'un facteur ~39× sur le rendement mensuel — donc l'expérience porte sur **combien chaque levier réduit cet écart**, en Zone 1, argent fictif, « pour apprendre où ça casse ». On pose l'expérience ; la donnée dira jusqu'où on monte.

---

## 7. Tableau récapitulatif : item | source ALTI | où dans OMNI | comment tester en live | seuil de succès

| ID | Item | Source ALTI | Où dans OMNI | Comment tester en live | Seuil de succès |
|---|---|---|---|---|---|
| SZ1 | Sizing risk-based `ROUNDDOWN((eq×r%)/(val_pt×stop))` | DTP v3/v5/v2, MPPEB, BMP | Module sizing (pré-OrderSend) | Logger lot_omni vs lot_ALTI + risque € | Écart nul ; perte au stop = r%×eq |
| SZ2 | Arrondi vers le bas garanti | Tous classeurs | Normalisation volume | Stops variés en backtest | risque_réalisé ≤ cible 100 % |
| SZ3 | Risque% unique via GV (1 %, max 2 %) | Supports 1-3, DTP | GV cap risque (Phase0) | Figer r%, logger risque € | Invariance ; corrige cap 20 % |
| SZ4 | Valeur point dynamique/symbole | Petits outils | `TICK_VALUE/TICK_SIZE` | Risque réalisé/eq par EURUSD/USDJPY/XAU | = r% cible pour chacun |
| SZ5 | Cap notionnel/anti-levier agrégé | Calc Actions, v5 | Garde-fous compte | Logger notionnel/eq, balayer 100/200/500 % | DD ↓ sans amputer PF |
| SZ6 | Daily-loss kill-switch −2/−3/−5 % | v3 (E15=0.02), Boot Camp | Garde-fous GV | Flag would_block shadow | DD ↓ ≥15-20 % sans couper l'edge |
| SZ7 | Stop après N pertes consécutives (3-8) | DTP, Boot Camp, v3 | Compteur losing_streak | Marquer skipped_by_streak | Delta PnL/DD favorable |
| SZ8 | Stop-win objectif journalier | v3/v5, Mental Gagnant | Gate compte | Coupe à +1R/+1 % | Variance ↓ sans amputer l'espérance |
| SZ9 | Compounding fixed-fractional | Tous supports | Sizing base=equity | Rejouer % eq vs capital fixe | CAGR ↑, DD sous seuil |
| SZ10 | Refus d'ordre sans SL | Support 1, Boot Camp | Pré-trade check EA | Injecter signaux sans SL | 100 % rejetés |
| SZ11 | Sweep caps 1/2/5/10/20 % + ruine | Support 1-3 (Zone1) | Sizing + backtest | 5 backtests + courbes | Cartographier point de rupture |
| SZ12 | Sizing pip figé vs %-equity | BackTest MG | Module sizing | A/B Portefeuille B | Meilleur ratio rendement/DD |
| SZ13 | Gain/perte/R:R ex-ante loggés | Calc CFD (2,65:1) | Logger + gate | rr_theorique vs r_realise | Aucun trade sous R:R seuil |
| SZ14 | Monte-Carlo bootstrap ruine | v5 (Zone1) | Script reporting | 1000 chemins sur R OOS | DD p95 + prob. ruine par r% |
| JR1 | Schéma colonnes journal ALTI complet | Journaux CFD-FOREX | Logger + Postgres | Rejouer backtest costé | KPI = rapport, 0 trade manquant |
| JR2 | Flag `rule_compliant` (RESPECT RÈGLES) | Tous journaux | Logger d'entrée | PF conformes vs non | Non-conformes sous-performent |
| JR3 | KPI Étoile 1-5 (score /15) | Livre DTP, TraderRentable | Digest KPI | Recalcul historique | Cohérence backtests |
| JR4 | Profit factor glissant jour/sem | BackTest MG, AVANCÉ | KPI logger | PF après chaque trade | Alerte pf_week<1 sur 2 sem |
| JR5 | Double equity curve R/pips ET € | BackTest MG (F/H) | Logger 2 cumuls | Comparer profils | Diagnostic edge vs sizing |
| JR6 | Winrate JOUR vs trade | Journaux (COUNTIFS) | Agrégat journalier | Calculer les deux | Lequel prédit mois perdants |
| JR7 | Histogramme dispersion des R | v5, v2 (répartition ±15) | KPI bucket_R | Histo démo vs backtest | Queue gauche = slippage détecté |
| JR8 | Coûts loggés séparément | v5/v2 (K frais) | Logger coûts | Coût réel vs modèle | Réajuster si réel > modèle |
| JR9 | Comptage breakeven/scratch | Mental Gagnant | Catégorie sortie | Classer perte/BE/gain | Mesurer dilution d'edge |
| JR10 | Confiance auto + points d'amélioration | TraderRentable | Digest KPI | Dériver d'indicateurs objectifs | « FAIBLE » prédit DD ? |
| JR11 | Max DD, série perdante, best/worst, σ | BackTest MG (déduit) | KPI logger | Calculer sur cumul démo | Cohérence DD 18.3 % |
| JR12 | Suivi exécuté vs théorique | Mental Gagnant (AVANCÉ) | Shadow-logger | as-executed vs as-designed | Quantifier drag XAU |
| JR13 | traded_today + raison no-trade | v2 (Journée 1/0) | Logger journalier | Croiser maintenance VPS | Flat volontaire vs panne |
| JR14 | Journal par flux + corrélation | v2/v5 (CFD vs Actions) | Logger + matrice | KPI + corr PnL par flux | Décorrélation vérifiée |
| JR15 | Post-mortem 8 points DTP | DTP V2 | Logger post-trade | Analyse hebdo causes | Pattern de perte actionnable |
| JR16 | Execution quality score | Journal Émotionnel | Observabilité VPS | Slippage/latence/fill | Prédicteur sous-perf validé |
| EN1 | Filtre Ichimoku (Kumo/Kijun/Tenkan) | Livre DTP, Support 2, Boot Camp | Gate + flags ctx | Winrate aligné vs contre | PF ↑ sans −volume >20 % |
| EN2 | Convergence 3 UT (score 0-3) | DTP, Boot Camp, BMP | Gate MTF + sizing | PF/DD par bucket | Bucket score=3 domine |
| EN3 | Chikou libre (binaire) | Livre DTP | Gate/feature | Winrate conditionnel | Lift net (avant ML) |
| EN4 | Chiffres ronds 00/50 | Supports 1-3 | Flag dist_round | Winrate par bucket distance | Edge net hors coûts |
| EN5 | Tendance MM50/MM200 | Support 1/3, BMP | Gate + flags MM | Pro vs contre-tendance | Pro-tendance domine |
| EN6 | Trendline 3 contacts | Support 1 | Détecteur pivots | Uplift PF filtre actif | Coût nul façon OB |
| EN7 | Polarité S/R retest (flux) | Support 1 | Module niveaux | Winrate/R isolé | PF>1 ET décorrélé |
| EN8 | Filtre horaire/session | DTP, Support 1-2, Boot Camp | Gate + session_bucket | PF/winrate par heure UTC | Plages perdantes exclues |
| EN9 | Blackout news HIGH ±15/30/60 (entrée) | DTP V2, Boot Camp | Gate news (ecocal) | PnL in-window vs out | Edge net (re-test autorisé) |
| EN10 | Biais directionnel Point Pivot | Support 2, DTP | Gate directionnel | Winrate signaux filtrés | Améliore sans couper l'edge |
| EN11 | Veto zone indécision/in-kumo | Support 2, DTP V2 | Gate rejet | Espérance clairs vs indécis | Écart net → veto |
| EN12 | Qualité de cassure (corps/ATR, mèche) | DTP V2, Support 1 | Gate + break_strength | Corréler force ↔ PnL | Cassures franches surperf |
| EN13 | Chandelier confirmation (anti-doji) | Boot Camp | Gate candle | Doji vs grand corps | Dojis dégradent → filtrer |
| EN14 | Détecteur d'essoufflement | Support 1 | Logger morphologie | Filtrer après essoufflement | Pertes ↓ vs FIX 1R |
| EN15 | Plafond entrées consécutives (3 Tenkan) | DTP V2, v3 | Compteur/flux | Espérance Nième (N≥4) | Dégradée → plafonner |
| EN16 | Filtre R:R minimum 1,5 | Boot Camp | Gate + rr_projete | Espérance par bucket R:R | <1.5 non rentables → rejet |
| EN17 | Confirmation Tenkan cassée | Support 2 | Gate double-confirm | Avec vs sans Tenkan | Gain winrate net |
| EN18 | Détecteur régime range/tendance | DTP V2, BMP, Boot Camp | Classifieur + flags | Winrate/PF par régime | Range moins bon → veto/sizing |
| EN19 | Filtre phase de tendance | Boot Camp | Gate trend_phase | Edge par ancienneté | Concentré début/milieu |
| EN20 | Score de force + top décile | Boot Camp | Gate + score | Espérance par décile | Déciles rentables seuls |
| EN21 | Flux KijunBreak H4 | Support 2 | Nouveau flux | PF/DD+OOS + corrélation | Décorrélé ET costé+ |
| EN22 | Flux Ichimoku standalone | Boot Camp, v3, BackTest MG | Nouveau flux | PF/DD + corrélation | Décorrélé ET net de coûts |
| EN23 | Flux intraday M15/H1 (rapide) | Étape 3, plans d'action | Nouveau flux/profil | PF/DD + corr avec H4 | Corr faible ET espérance+ |
| EN24 | Flux indice DJI/US30 | Étape 4 (DJI) | Univers backtest | Costé+OOS + corrélation | Edge+ ET corr faible |
| EN25 | Close-confirm vs intra-barre | BMP, Boot Camp | Timing moteur | A/B intra vs clôture | Mesurer biais repaint |
| EN26 | Entrée anticipée 10-15s | Livre DTP | Timing exécution | Prix T-15s vs clôture (démo) | Gain net > faux signaux |
| EN27 | Sélecteur multi-actifs top convergence | Étape 3 | Scoring pré-entrée | top-N vs tout trader | PF ↑ sans −volume |
| EN28 | Gate 4 conditions + ablation | Plans d'action, Étape 3 | Gate multi-conditions | Retirer/ajouter chaque cond | Isoler bruit vs edge |
| SO1 | Sortie 2X 70/30 et 50/50 | Livre DTP, DTP V2, Boot Camp | Module sortie | A/B vs FIX 1R (XAU) | Bat FIX 1R robuste OOS |
| SO2 | Breakeven +1R (0,5R/1,5R) | DTP V2, BMP, Support 2 | Gestion position | Coût scratch vs bénéfice | Effet NET positif |
| SO3 | BE désactivé en range | Livre DTP, DTP V2 | Gestion + régime | BE-toujours vs en-tendance | DD ↓ sans −expectancy |
| SO4 | TP Points Pivots | Livre DTP, Support 2, Boot Camp | Module sortie | A/B TP=pivot vs 1R | R/PF > 1R sur ≥1 flux |
| SO5 | Cassure inverse Kijun (runner) | Livre DTP, Support 2, BackTest MG | Module sortie | Distribution R gagnants | Queue compense winrate |
| SO6 | SL structurel (extrême bougie+buffer) | Livre DTP, Support 2, Étape 3 | Règle SL | Stop-out prématuré | Moins de stops-bruit |
| SO7 | Modes SL (fixe/swing/OB/ATR) | Étape 3 | Règle SL param | PF/DD/R par mode | Ratio net amélioré |
| SO8 | Pyramidalisation add-to-winners | BMP | Sizing multi-position | Unique vs pyramide (XAU) | PF ↑ / DD maîtrisé |
| SO9 | TP fixe 1R/2R/3R | v3 (RR=3), v5 | Règle sortie | Rejouer aux 3 cibles | 2R/3R bat espérance nette |
| SO10 | Cible dernier swing high/low | BMP | Module TP | TP swing vs 1R | R capturé ↑ |
| SO11 | Cible chiffre rond | BMP, Support 2 | Module TP | Taux atteinte/rebond | R moyen > 1R sur XAU |
| SO12 | Classification SL touché (bruit/vrai) | Étape 3 | Post-trade analyzer | MFE post-SL | SL bruit élevé → SL large |
| SO13 | Banc d'essai sorties parallèles | Plans d'action, Étape 3 | Module sortie config | Shadow multi-sorties | Variante bat 1R robuste |
| SO14 | Non-sortie gap weekend isolé | BMP (Zone1) | Garde-fou ouverture | Logger gaps dominicaux | Espérance change ? (Zone1) |
| MN1 | Circuit-breaker N pertes (dur) | DTP, Boot Camp, v3 | Garde-fou GV | Arrêt jusqu'au lendemain | DD max ↓ pour N optimal |
| MN2 | Daily-loss stop dur | v3/v5, Boot Camp | Garde-fou GV | Nb jours coupés + DD | Coupe queue DD sans amputer |
| MN3 | Daily-target stop-win | v3, Mental Gagnant | Garde-fou compte | Variance vs gains coupés | Écart-type journées ↓ |
| MN4 | Notif pause disciplinaire Telegram | BackTest MG | Monitor cron | Déclencher en démo | Couper aurait amélioré net |
| MN5 | Assertion anti-moyennage/anti-recul SL | Boot Camp | Moteur exécution | Logger modifs SL | 0 en fonctionnement normal |
| MN6 | Checklist pré-session go/no-go | v3, Étape 4, Support 1 | Gate armement 1×/j | no-go évités a posteriori | Lift positif (prouver OOS) |
| MN7 | Cap trades/jour + cooldown réentrée | Boot Camp, v2 | Gate d'entrée | Bande normale + cooldown | Sortie de bande = alerte |
| MN8 | Sélectivité signaux forts | Boot Camp | Gate + score | Espérance par décile | Moins de trades, espérance ↑ |
| MN9 | Boucle 1 hypothèse/fenêtre/décision | Boot Camp, Étape 3 | Harness run_suite | Variante isolée, fenêtre fixe | Pas d'adoption sans preuve |
| MN10 | Pre-flight gate démo→réel | Étape 4 | AllowDemoOnly + checklist | Script bloquant 3 livrables | 0 bascule silencieuse |
| MN11 | Versionnage sets + hash spec verrouillée | Petits outils (VBA), v5 | Déploiement + snapshot | Snapshot set+hash EA | Reconstituer config/trade |
| MN12 | Objectifs 6 mois au digest | Plans d'action | Config objectifs + digest | Écart réel vs objectif | Cadrage résultat |
| MN13 | Plan de trading écrit/config | Étape 4 | Fiche plan + set | Trade démo vs plan écrit | Conformité 100 % |
| 1J | Protocole test « 1 %/jour » (leviers E/N/r%/compounding) | Compounding ALTI | Sizing + flux + MC | Sweep r% + flux rapides + projection R OOS | Mesurer réduction de l'écart ~39× vs ancre +39,9 %/5 ans |

> **Total : ~90 items testables** (14 sizing/garde-fous, 16 journal/KPI, 28 entrée, 14 sortie, 13 mental, 1 protocole 1 %/jour). Aucun n'est écarté ; chacun entre par le log-only coût nul, passe le backtest costé+OOS, puis le forward démo. La donnée tranche — on garde ce qui bat la baseline, on documente le reste.