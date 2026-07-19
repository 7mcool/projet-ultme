# BACKLOG OMNI — tout appliquer, tout tester (Zone 1, sans rien rejeter)

> Périmètre : upgrades tirés des formations SMC/ICT (Roland Trading, 5 parties + Formation complète 6.6 h), Gestion du risque rentable (1.6 h), Stratégie de trading rentable (2.4 h) et la série Indices boursiers (modules 1→7). Chaque idée enseignée devient un **item à mesurer**, jamais un item à écarter. Baseline à battre = **Portefeuille B verrouillé : PF 1.16, DD 18.3 %, +39.9 %/5 ans** (Variante A : PF 1.17, DD 9.5 %). Faits mesurés servant d'ancrage (à re-tester librement en Zone 1, pas d'interdiction) : FIX 1R domine, filtrage IA/ML/news → AUC ≈ 0.50 sur 2208 signaux, grid contre-tendance ruine le compte, PF plafonne honnêtement à ~1.16.

---

## 0. Principe : chaque item se MESURE en shadow/démo ; rien n'est écarté d'avance ; la donnée tranchera

1. **Shadow d'abord, gate ensuite.** Tout flag/feature est d'abord *loggé sans filtrer* sur les signaux existants (CHoCH H4, OB, AlphaGo+sweep) → coût de mesure quasi nul quand le flag est déjà dans le contexte loggé (cf. confluence OB déjà validée à coût nul).
2. **Deux bancs d'essai** : (a) **backtest costé Zone 1** via `run_suite` sur EURUSD(OB)/USDJPY/XAU 2021-2026 + OOS ; (b) **démo VPS** (compte Zero #81676582 / Trial10, Postgres `trading-pg`, digest Telegram/email) pour spread/slippage/exécution réels.
3. **Critère de conservation** : un item n'est activé en gate/sizing que s'il **bat la baseline costé + OOS** sur **n ≥ 30 trades** (fenêtre d'évaluation méthode 20-30 trades enseignée) **sans casser la décorrélation** des flux (le vrai levier portefeuille).
4. **Ré-ouverture autorisée** : même les mesures « FIX 1R domine / news inutile / trailing rejeté » se re-testent — la charte Zone 1 l'autorise ; on tranche par la donnée fraîche, pas par le souvenir.
5. **Objectif 1 %/jour** traité comme une **hypothèse mesurable** (section 4), pas comme un slogan : on mesure quelles combinaisons risque × fréquence × RR × décorrélation la rendraient atteignable, et à quel coût de DD.

---

## 1. Instrumentation & logger (ce qu'il faut mesurer AVANT de juger)

> Tous ces champs sont à ajouter au logger intra-trade / au contexte `ctx` (déjà identifié comme la plus haute valeur non-TC) et à répliquer dans Postgres `trading-pg`. Coût nul quand le flag existe déjà.

- **I1 — Session/horaire** : `in_session`, `session_name` (asian/london/ny/overlap/closed), `is_london_open`, `is_london_close`, `hours_since_session_open`, `in_killzone`. *Test live :* logger sur chaque signal, ventiler PF/winrate par bucket horaire (SMC p1/p2/p4/p5, Formation complète).
- **I2 — Type de cassure** : `break_type` (wick|body|ideal), `% corps au-delà`, `close_beyond_level`, `reintegration_next_bar`, `choch_body_ratio`. *Test live :* comparer l'issue casse-mèche vs casse-corps vs idéale (SMC p1/p2/p3/p5).
- **I3 — Displacement normalisé** : `displacement_ratio = range_bougie_casse / ATR`, `ctx_break_body_atr`. *Test live :* corréler avec l'issue, balayer seuils 1.0 / 1.5 / 2.0 / 3.0 ATR (Formation complète, SMC p4/p5).
- **I4 — Imbalance/FVG** : `ob_has_imbalance` / `ctx_has_imbalance`, `imbalance_position` (above/inside), `ctx_imbalance_size`, `fvg_width_atr`, `fvg_in_void`, `fvg_supported_by_zone`, `zone_touched_before`, `ctx_zone_mitigated`, `implied_fvg_has_inner_zone`. *Test live :* segmenter par imbalance fraîche vs consommée (SMC p1/p2/p3/p4/p5).
- **I5 — Qualité de zone** : `n_erc`, `zone_width_pips`, `engulfing`/`engulfing_pct`, `body_ratio`, `base_candle`, `erc_departure`, `departure_strength`, `zone_eliminated_prev_opposite`/`zone_broke_previous_opposite`, `swing_valid`. *Test live :* corréler MFE/winrate avec chaque flag (SMC p1/p3/p5, Stratégie).
- **I6 — Position dans le range / Fibonacci** : `range_low`, `range_high`, `entry_position_in_range_pct`, `range_pct`, `fib_level`/`ctx_fib_depth`, `retracement_pct`/`retracement_depth`, `fib_position`, `ctx_at_fib`, `ctx_fib_ratio`, `dist_to_fib`. *Test live :* PF par tranche 0-25 / 25-50 / 50-75 / 75-100 % et par niveau 38.2/50/61.8/78.6 (SMC p1/p2/p3/p4, Indices 4).
- **I7 — Liquidité & obstacles** : `liquidity_below_zone`, `n_obstacles_to_tp`, `nearest_obstacle_dist`, `tp_is_beyond_obstacle`, `next_draw_on_liquidity_level`, `dist_to_PDH/PDL/DH/DL`, `n_touches`, `equal_hl_at_zone`, `liquidity_trap_nearby`, `distance_to_array` (ATR). *Test live :* mesurer stop-out par extension et taux d'atteinte TP selon obstacles (SMC p1/p2/p5, Formation complète).
- **I8 — Sweep/manipulation** : `pre_entry_sweep`, `swept_before_entry`, `sweep_then_close_beyond`, `run_vs_sweep_class`, `asian_range_high/low`, `sweep_detected`, phase `AMD`. *Test live :* PF entrées précédées d'un sweep vs sans (SMC p1/p3, Formation complète).
- **I9 — Biais HTF** : `bias_H4`, `bias_D1`/`d1_bias`, `htf_bias_weekly`, `bias_aligned`/`htf_aligned`/`signal_aligned_with_HTF_bias`, `bias_source`, `recent_swing_direction`, `choch_inside_HTF_zone`, `zone_aligned_trend`. *Test live :* PF alignés vs non-alignés (SMC p2/p3/p4/p5, Formation complète).
- **I10 — Structure interne/externe** : `break_internal_vs_external`, `nearest_internal_FVG`, `nearest_external_swing`, IRL/ERL. *Test live :* winrate CHoCH internes vs externes (SMC p1, Formation complète).
- **I11 — SL / R:R planifiés** : `sl_pips`, `sl_to_atr_ratio`, `type SL` (fixe/structurel/ATR), `SL_beyond_swing`, `ctx_sl_invalidation_price`, `planned_SL_points`, `planned_TP_points`, `planned_RR`/`rr_estime`, `expected_value`, `perte_realisee_vs_risque_cible`, `planned_risk_eur` vs `realized_risk_eur`. *Test live :* écart-type de la perte/trade, distribution du RR planifié vs réalisé (Risque, Indices 4/5/7).
- **I12 — MFE/MAE** : `ctx_mfe`, `MAE`, `holding_time`. *Test live :* mesurer combien de R était réellement disponible (base de tous les tests de runner/partiels) (SMC p4/p5, Indices 5).
- **I13 — Exécution réelle** : `spread_entry`/`spread_at_entry`, `spread_exit`, `slippage_entry`, `slippage_exit`, `effective_leverage`, `tick_value`/`contract_size` par symbole, `has_sl`, `has_tp`, `floating_pnl` vs `realized_pnl`. *Test live :* stats spread/slippage par heure et par paire sur démo VPS, audit 100 % ordres avec SL (SMC p3, Indices 3, Risque).
- **I14 — News** : `near_high_news`, `delta_minutes_to_news`, `surprise` (réel − prévision), `news_high_within_X_min`, `news_impact`. *Test live :* corréler surprise vs sens du mouvement H4 (branché sur ecocal HIGH 2023-26) (SMC p5, Indices 2).
- **I15 — Volatilité/régime** : `ctx_atr`, `atr_daily`, `daily_range_consumed_pct`, `ctx_range_state`, `bb_width`, `bb_squeeze_flag`, `regime_state` (range/trend), `vix_level`, `vix_regime` (CALM 10-20 / NERVOUS 20-30 / CRISIS >30), `vix_roc`, `global_risk_score`, `volatility_rank`. *Test live :* bucketiser toute la perf par régime (SMC p2/p4, Indices 4/6).
- **I16 — Indicateurs mécaniques** : `ctx_rsi14`, `rsi_zone` (30/50/70), `ctx_divergence` (bull/bear), RSI 21 OHLC4, `dist_to_ma20/50/100/200`, `ma_stack`, `ctx_dist_round_level`. *Test live :* AUC de chaque feature sur l'issue (Indices 4/7, Stratégie).
- **I17 — Confluence & méta** : `confluence_count`/`confluence_score`, `has_breaker`, `has_fvg`, `has_mitigation`, `has_propulsion`, `pattern_type`, `pattern_confirmed`, `entry_method_variant`/`entry_mode`, `asset_class` (FX/métal/indice/matière), `pairwise_corr`, `corr_conflict`, `effective_exposure`, `cross_confirm`, `smt_divergence`. *Test live :* classer les trades par score et par classe d'actif, matrice de corrélation glissante (SMC p2/p5, Formation, Indices 1/4).
- **I18 — Journal enrichi** : `why_win`/`why_loss` catégorisés, `zone_large`, `exit_reason`, `direction_change_at_NY_open`, `be_moved`, `be_trigger_level`, `struct_break_event`. *Test live :* agréger les catégories de pertes récurrentes façon journal Notion du formateur (SMC p2/p3, Indices 7).
- **I19 — Survie/risque cumulé** : `trades_to_ruin = 1/RiskPercent` (50 à 2 %, 200 à 0.5 %), risque cumulé jour/semaine/mois, `drawdown_from_peak`, `consecutive_losses`. *Test live :* pousser au digest Telegram/email (Risque, Indices 5).
- **I20 — Intégrité données/temps** : audit `close-only` vs `intrabar` (anti-repaint), cohérence UTC entre bougies / ecocal / Postgres, détection des gaps de roll-over futures vs CFD-continu sur indices. *Test live :* cross-check d'un événement ecocal connu contre l'horodatage bougie ; alerte si désalignement (Indices 1/2).

---

## 2. Règles d'ENTRÉE à tester (setups, filtres, confluences)

- **E1 — Gate de session par actif** : EURUSD = overlap Londres/NY (12h-16h GMT), XAU = Londres+NY, indices = NY ; pondérer début Londres, pénaliser clôture Londres ; killzone = 3-4 h post-ouverture. *Test :* PF/DD in-session vs hors-session, overlap seul vs toutes heures (SMC p1/p2/p4/p5, Formation).
- **E2 — Filtre « casse idéale »** : clôture du corps au-delà de la mèche extrême + ≥ 50 % du corps au-delà + option 2ᵉ bougie de confirmation ; rejeter casse-mèche et casse-corps réintégrée. *Test :* PF idéal vs body vs wick (SMC p1).
- **E3 — Displacement obligatoire** : valider CHoCH/BOS seulement si corps « violent » (balayer corps/ATR de 1.0 à 3.0). *Test :* point de bascule où la casse devient indiscutable, gain de PF vs casse simple (SMC p2/p3/p4/p5, Formation).
- **E4 — Imbalance/FVG sur l'OB d'entrée** : n'entrer que si la zone contient une imbalance non comblée (zone fraîche). Renforce l'edge OB déjà validé. *Test :* PF avec vs sans imbalance, coût nul via flags ctx (SMC p1/p2/p3/p4/p5, Stratégie).
- **E5 — Zone déjà mitigée = skip** : mèches ayant comblé la zone → mitigation déjà faite en LTF. *Test :* espérance zones mitigées vs fraîches, vérifier que le skip n'enlève pas plus de bons que de mauvais (SMC p4, Stratégie).
- **E6 — Constitution de zone** : ne valider un OB que s'il a éliminé/cassé la zone opposée précédente (BOS confirmé). *Test :* PF OB qui cassent la zone opposée vs non (SMC p1/p5).
- **E7 — Discount/Premium (OTE)** : achats seulement en 0-50 % du range HTF (idéal 0-25 %, sous Fib 61.8), interdire 75-100 % ; OTE 0.62/0.705/0.819. *Test :* PF par tranche de range et par niveau OTE vs 50 % vs entrée directe (SMC p1/p2/p3/p4, Formation).
- **E8 — Fibonacci de profondeur** : n'accepter le pullback que si retracement ≥ 50 % (rejeter 38 %, idéal 61.8 %). *Test :* balayer seuil 38/50/61.8 %, courbe PF vs profondeur (SMC p2/p4).
- **E9 — Gate biais HTF (Dow)** : n'autoriser l'entrée H4 que si structure H4 **et** D1 (HH/HL ou LH/LL) confirme le sens. *Test :* PF alignés vs non-alignés sur les 2208 signaux ; gate ON/OFF (SMC p2/p3/p4/p5, Formation).
- **E10 — Pré-sweep exigé** : exiger un sweep/manipulation avant l'entrée sur zone HTF ; étendre le filtre sweep (gagnant XAU) à EURUSD/USDJPY. *Test :* PF avec vs sans sweep par actif ; sweep « mèche » vs sweep + clôture au-delà (SMC p1/p2, Formation, Stratégie).
- **E11 — Interne vs externe** : ne trader que les cassures externes (bornes du range HTF dépassées). *Test :* winrate CHoCH internes vs externes, réduction des faux signaux (SMC p1).
- **E12 — Casse par le corps + pivot valide** : close au-delà + ne compter un pivot que s'il a lui-même cassé un niveau antérieur. *Test :* réduction des faux CHoCH (SMC p3, Stratégie).
- **E13 — Anti-inducement / pénétration** : n'armer que si le prix a réellement pénétré la zone (`ctx_zone_penetration_pct` minimal) ; rejeter equal high/low formé légèrement hors zone. *Test :* corréler pénétration avec l'issue (SMC p4/p5).
- **E14 — Pièges de liquidité** : détecter equal highs/lows, double top/bottom, lignes de tendance, ranges → ne pas entrer naïf sur breakout, attendre sweep + réintégration. *Test :* DD/stop-out près de ces niveaux, gate d'attente de sweep (SMC p1/p2, Stratégie).
- **E15 — Confluence FVG stricte** : la FVG doit coïncider avec une vraie S/D ou une inversion de polarité S/R ; rejeter FVG « dans le vide » et FVG trop larges (> seuil ATR). *Test :* buckets fvg_supported vs isolée, largeur </> seuil (SMC p5).
- **E16 — Setup Quasimodo Level (QML)** : sweep léger du dernier extrême + CHoCH opposé + bougie institutionnelle, dans le sens de la tendance sur zone forte. *Test :* shadow multi-paires, PF/OOS + décorrélation vs CHoCH/AlphaGo (SMC p4).
- **E17 — SMT divergence** : paires corrélées (EURUSD/GBPUSD, NASDAQ/SP500, XAU vs métal) ; l'une fait un plus-haut, l'autre non. *Test :* AUC/lift du flag sur l'issue ; candidat 4ᵉ flux décorrélé, prouver OOS avant embarquement (SMC p3, Formation).
- **E18 — Bougie englobante / institutionnelle** : bonus de score si la zone est créée par une bougie qui avale la précédente avec grand corps. *Test :* PF englobants vs non-englobants (SMC p3/p5, Stratégie).
- **E19 — Hidden base H4/Daily** : (1) mèche traversant la mèche précédente ; (2) 2 bougies même couleur collées à mèches. *Test :* réactions exploitables, valider OOS avant embarquement (SMC p2/p3).
- **E20 — Round numbers 00/20/50/80** : distance au niveau rond comme feature de scoring (jamais signal seul). *Test :* espérance si < X pips d'un niveau rond, coût de mesure nul (SMC p4).
- **E21 — Deux modes d'entrée A/B** : « avec confirmation CHoCH LTF » (total) vs « sans confirmation, limite sur imbalance interne raffinée » (prématuré). *Test :* PF, DD, R:R moyen, taux de fill par mode et par actif (SMC p1/p2/p4).
- **E22 — Nested LTF entry** : descendre en M15/M5/M1 pour une micro-CHoCH imbriquée dans la zone H4 et resserrer le SL (RR passe de ~4 à ~9-10). *Test :* RR moyen, DD, PF vs entrée H4 directe + **taux d'opportunités ratées** (le prix ne revient pas) (SMC p3/p4/p5, Stratégie).
- **E23 — Scalping zones H4** : buy/sell limit sur supply/demand H4, TP 5-10 pips, comme flux décorrélé additionnel. *Test :* PF/DD isolé + corrélation avec CHoCH/AlphaGo (SMC exits, Stratégie).
- **E24 — Première impulsion uniquement** : ne prendre que la 1ʳᵉ entrée post-CHoCH, bloquer les ré-entrées. *Test :* winrate impulsion #1 vs #2+ (Stratégie).
- **E25 — Distance confirmation→zone** : rejeter si, après confirmation, le prix est trop loin (SL trop large). *Test :* espérance par bucket de distance (Stratégie, SMC).
- **E26 — Contre-tendance conditionnée** : autoriser le contre-tendance si zone forte + confirmation forte (score de zone élevé). *Test :* PF/DD mesurés séparément avant intégration (SMC p2, Stratégie).
- **E27 — RSI mécanique (14 / 21 OHLC4)** : gate de neutralité RSI ~50 sur pullback, gate < 68 sur breakout, + divergence contraire. Filtre mécanique (≠ ML). *Test :* AUC réelle sur nos setups ; si ≈ 0.50 comme XGBoost → documenter ; sinon garder (Stratégie, Indices 4/7).
- **E28 — Range midpoint** : ne pas entrer au-delà de 50 % du range HTF vers la zone opposée. *Test :* winrate/R:R par quartile de position dans le range (SMC p3, Stratégie).
- **E29 — Confluence stacking / squeeze / polarité** : score de confluence (swing S/R + oblique + fibo + MM + Bollinger + RSI zone) ; squeeze Bollinger comme gate d'armement de breakout ; flip S/R (support cassé → résistance). *Test :* PF par `confluence_count` (0/1/2/3+), breakouts après squeeze vs sans, retests de niveaux flippés (Indices 4).
- **E30 — Pullback/retest post-breakout (straw-back)** : entrer sur le retest tenu du niveau cassé plutôt que sur la cassure. *Test :* prix moyen, winrate, R:R, taux de retests non atteints vs entrée-cassure directe (Indices 4/7).
- **E31 — Confirmation de cassure N+1** : valider un breakout seulement sur clôture (+ confirmation bougie suivante), jamais intra-bougie. *Test :* réduction des faux breakouts, impact PF (Indices 4/7).
- **E32 — Régime range vs tendance** : classifieur qui bascule mean-reversion (bords de range) ↔ trend/breakout. *Test :* perf de chaque logique dans son régime vs application indiscriminée (Indices 4/7).
- **E33 — Filtre de tendance 4 points / multi-degrés** : n'entrer que si tendance de fond ET intermédiaire alignées (HH/HL). *Test :* espérance alignés vs non-alignés (Indices 4/7).
- **E34 — Figures chartistes** : triangles, biseaux, ETE, marteau/pendu/étoile filante comme confluences (ratio corps/mèche, contexte de tendance) ; attendre la cassure validée. *Test :* taux de réussite par figure sur XAU/EURUSD/USDJPY avant tout gate (Indices 2/4).
- **E35 — VIX comme filtre de régime** : gate/sizing selon VIX 10-20 (calme) / 20-30 (nerveux) / >30 (crise) ; pic/ROC VIX comme confirmateur baissier indices. *Test :* PF/DD par palier VIX, couper/réduire longs sur spike (fév-2018, mars-2020) (Indices 6).
- **E36 — Biais leaders US** : tendance H4/D1 du S&P 500 + Dow comme filtre directeur risk-on/risk-off. *Test :* filtrer les trades alignés au biais US, PF/DD, coût nul via flag ctx (Indices 6).
- **E37 — Gate news blackout** : bloquer les entrées −60/−120 min avant et +30 min après news HIGH, ciblé par pays de l'actif (K40→FR/EU, US30→US, XAU→US/global). *Test :* PF/DD hors-fenêtre vs dans-fenêtre, version « toutes news » vs « pays de l'actif » (SMC p3, Indices 2/6).
- **E38 — Symétrie long/short indices** : vérifier l'absence de biais long implicite (drift haussier equity) ; tester filtre long-only sur indices seulement si le short est structurellement perdant. *Test :* winrate/PF LONG vs SHORT séparés par indice (Indices 1).

---

## 3. Règles de SORTIE & gestion de trade à tester

- **S1 — TP au prochain obstacle atteignable (HRLR/LRLR)** : compter pics/OB/FVG opposées entre entrée et TP, viser le 1ᵉʳ obstacle plutôt qu'un pool lointain. *Test :* taux d'atteinte selon `n_obstacles`, « 1ᵉʳ obstacle » vs « pool lointain » vs FIX 1R (SMC p1).
- **S2 — TP au draw on liquidity / zone opposée** : cible = liquidité/obstacle HTF, sortie AVANT le niveau non cassé. *Test :* taux de touche du TP et PF vs FIX 1R sur XAU/EURUSD (SMC p2/p3/p5, Formation, Stratégie).
- **S3 — Trailing structurel** : SL en BE après 1ᵉʳ franchissement de niveau, puis derrière chaque nouveau pic/creux valide / nouvelle OB ; sécuriser à 50 % du range. *Re-mesure* de « FIX 1R domine », spécifiquement sur XAU. *Test :* PF/DD/espérance vs FIX 1R (SMC p1/p3, Risque, Indices 7).
- **S4 — Breakeven temporisé** : passer BE seulement après avancée seuil (0.5R / 1R / 1.5R), jamais tôt. *Test :* A/B des seuils vs pas de BE (baseline) (SMC p3, Indices 7).
- **S5 — Partiels ICT** : 50 % à 1R, reste en trailing/obstacle (voire 3-4 partiels). *Test :* espérance, DD, variance vs FIX 1R tout-ou-rien (SMC p5, Indices 7).
- **S6 — Runner + R:R élevés** : 2ᵉ position TP lointain (1:3, 1:5, 1:10). *Prérequis :* d'abord logger le MFE réel de chaque gagnant pour voir combien de R était disponible, puis simuler split 50/50. *Test :* courbe d'équité vs FIX 1R (SMC p4, Indices 5).
- **S7 — FIX R multiples** : comparer FIX 1R vs 1.5R vs 2R vs 3R vs 5R. *Test :* PF/expectancy sur portefeuille B costé (Formation, Indices 5).
- **S8 — Sortie sur invalidation de structure** : couper si la figure génératrice casse (sortie de canal/oblique, re-cassure du support d'entrée) même en gain, avant SL. *Test :* espérance « sortie à la cassure » vs « garder jusqu'au SL/TP » (Indices 7).
- **S9 — TP structurel de figures** : triangle = hauteur base reportée ; ETE = hauteur tête (R:R ~4.5 : 16 pts risque / 72 pts gain). *Test :* PF/expectancy vs FIX 1R sur le sous-ensemble à figure (Indices 4).
- **S10 — Sortie anticipée sur divergence** : clôturer sur divergence RSI/MACD en fin d'impulsion. *Test :* R gagné/perdu vs sortie mécanique, en shadow (Risque).
- **S11 — Cap TP au range daily restant** : si `daily_range_consumed_pct` élevé, réduire TP / passer BE / skip ; n'accepter un R:R que si TP atteignable vu le range journalier (marge min 15 pips forex / 10 pts indices). *Test :* corréler consommation daily avec atteinte du TP (SMC p2).
- **S12 — SL structurel vs fixe** : SL sous dernier creux/pic **valide** (a cassé le précédent) vs SL fixe/ATR. *Test :* taux de sorties prématurées (SL touché puis reprise) et R:R réalisé (Risque, SMC p4).
- **S13 — SL = k·ATR (adaptatif volatilité)** : élargir sur XAU/US30, resserrer sur actifs calmes ; buffer anti-mèche k·ATR à l'intérieur du niveau. *Test :* balayer k (0.5/1/1.5/2), taux de stop-out prématuré vs perte moyenne, par instrument (SMC p4, Indices 4/7).
- **S14 — SL à l'invalidation du scénario** : au-delà du pic/creux swept. *Test :* rejouer PF/DD/winrate vs baseline (SMC p4, Formation).
- **S15 — Double obstacle SL** : placer au-delà d'un 2ᵉ support/résistance. *Test :* taux de survie et R:R SL 1ᵉʳ vs 2ᵉ obstacle sur M5/M15 (Risque).
- **S16 — Timeframe-drill SL** : descendre M5/M15 pour le dernier plus bas/haut. *Test :* meilleur R:R vs surcroît de sorties prématurées (Risque, raffinement SMC).
- **S17 — SL « logique »** : interdire les SL trop serrés (1-2 pips) ET trop larges à TP irréaliste ; borne max relative à l'ATR. *Test :* distribution SL touchés prématurés vs bons, impact sur winrate/DD (SMC p5, Risque).
- **S18 — Stop obligatoire atomique** : refuser tout OrderSend sans SL attaché (SL != 0), y compris pending. *Test :* injecter un ordre sans SL en démo et vérifier le rejet ; audit 100 % des ordres VPS (Risque, Indices 3/5).
- **S19 — Stop jamais élargi (invariant)** : interdire toute modification de SL augmentant le risque ; n'autoriser que le resserrement ; alerte Telegram si violation. *Test :* audit statique + logger chaque OrderModify (Risque, Indices 5/7).
- **S20 — Raffinement LTF de zone pour le RR** : resserrer entrée/SL sur sous-zone extrême à imbalance (H4→H1/M30→M1), viser RR 7-10. *Test :* RR moyen, DD, PF **et taux d'opportunités ratées** (SMC p3/p4/p5, Stratégie).
- **S21 — Grille PD Array pour TP** : ordonner mitigation/breaker, liquidity void, FVG, OB, rejection block, ancien high/low ; premier obstacle = 1ᵉʳ TP. *Test :* fréquence à laquelle chaque PD Array agit comme réaction/TP, calibrer un TP dynamique (SMC p5).
- **S22 — Trois philosophies de sortie A/B/C** : (A) trailing progressif sur pics/creux, (B) « jamais de BE » laisser SL/TP, (C) FIX 1R actuel — elles se contredisent, la mesure tranche. *Test :* PF/DD/expectancy sur le même flux (Stratégie).
- **S23 — Deux zones proches → viser la plus éloignée** pour le TP et le choix de zone. *Test :* mesurer où le prix réagit réellement (proche vs lointaine) (Stratégie).
- **S24 — Scaling-out sur signal technique** : fermer 50 % à un jalon (résistance / haut de range / mèche de rejet), reste en BE, laisser courir. *Test :* variance des gains, PF, DD vs tout-ou-rien (Indices 7).
- **S25 — Cadence décisions aux clôtures** : n'agir qu'aux clôtures de bougie du TF de travail (anti micro-gestion, cohérent « IA 1×/jour »). *Test :* PF/DD gestion aux clôtures vs continue (Indices 7).

---

## 4. Sizing, risque, compounding (dont l'objectif 1 %/jour)

**Comment tester si un edge par trade rend 1 %/jour atteignable — protocole, pas verdict :**

- **Repère de compounding** : 1 %/jour composé ≈ (1.01)^252 ≈ **×12.3/an**. La baseline mesurée (+39.9 %/5 ans ≈ **~6.95 %/an** composé) situe l'écart à combler → on mesure, en Zone 1, **quelles combinaisons risque × fréquence × RR × décorrélation** relèvent la médiane journalière vers +1 % et à quel coût de DD/ruine.
- **Chaîne de mesure** : espérance par trade `E = winrate·avgWin − lossrate·avgLoss` → rendement/jour ≈ `E × risque% × trades/jour`. On rejoue le portefeuille avec compounding et on **sort la distribution des rendements journaliers, le % de jours ≥ +1 %, le DD max et la probabilité de ruine** pour chaque jeu de paramètres.
- **Leviers testables pour rapprocher l'objectif** (tous en Zone 1, sans plafond) : monter le risque%, augmenter la fréquence (nouveaux flux/actifs décorrélés), viser des RR plus hauts via nested/runner, empiler des flux peu corrélés (le vrai multiplicateur portefeuille). On garde ce qui **relève le rendement composé sans faire exploser la courbe de ruine**.

Items :

- **R1 — Sizing par montant-risque exact** : `Lot = risque / (SL_pips × valeur_pip)`, avec conversion devise pip→devise compte. Garantit une perte identique par trade. *Test :* logger `perte_realisee_vs_risque_cible`, vérifier chute de l'écart-type, sur EURUSD/USDJPY/XAU + un cross non-USD (Risque, Indices 3/5).
- **R2 — Fixed-fractional strict** : 2 % du capital piloté par la distance de stop réelle. *Test :* équité 2 % vs config actuelle sur portefeuille B (Indices 5).
- **R3 — Balayage RiskPercent** : 0.25 / 0.5 / 1 / 2 / 5 / 10 %, tracer **courbe de croissance ET courbe de ruine** (compounding inclus), localiser l'overbet (Kelly). *Test :* frontière risque/DD, %/an vs PF 1.16 (SMC p1, Risque, Indices 3/5).
- **R4 — Risque sur equity courante vs balance fixe** : compounding dynamique (taille grandit/rétrécit avec le compte). *Test :* écart de CAGR et DD sur 5 ans (Indices 5).
- **R5 — Caps hiérarchiques configurables (GV)** : 0.5-1 %/trade, 1-2 %/jour, 5-10 %/mois. *Test :* DD, temps de récupération, %/an vs portefeuille B (SMC p1, Risque).
- **R6 — Réduction auto post-objectif (de-risking)** : /2 puis /4 après +25 % mensuel ; ou +20 % → 0.5 %→0.25 % ; ou après série gagnante. *Test :* forme de l'equity curve avec vs sans (SMC p1, Risque).
- **R7 — Circuit-breaker série noire** : halve size après 4 pertes consécutives (≈10 % du compte), pause/stop à −10 % depuis le pic, reset au nouveau pic. *Test :* équity/DD/récupération avec différents N (SMC p1, Indices 5).
- **R8 — Drawdown latent minute par minute** : kill-switch si le flottant dépasse un seuil intraday (utile FTMO). *Test :* rejouer l'equity flottante, révéler les pics invisibles sur trades clôturés, calibrer le seuil (Risque).
- **R9 — Cap d'exposition mensuel dur** : bloquer les nouvelles entrées à 5-10 % de risque cumulé/mois. *Test :* nombre de mois plafonnés, effet sur DD 18.3 % et +39.9 %/5 ans (Risque).
- **R10 — Cap d'exposition agrégée** : plafonner la somme des risques ouverts + clusters corrélés (5/10/15/20 %), corrige le défaut OMNI cap 20 %. *Test :* impact DD, concentration EUR déjà notée (Risque, Indices 5/7).
- **R11 — N tentatives cibles** : risque% = 1/N (0.5 %=200, 2 %=50), réduction auto quand le capital grossit ; métrique `trades_to_ruin` au digest. *Test :* courbes de ruine 0.25/0.5/1 %, métrique qui bouge avec RiskPercent (Risque, Indices 5).
- **R12 — Même risque tous les setups** : auditer l'absence de sur-sizing par famille de signal (EURUSD-OB / USDJPY / XAU). *Test :* égaliser et mesurer PF/DD (Risque).
- **R13 — Sizing vol-normalisé (target volatility)** : position ∝ 1/ATR par actif/session (XAU vol ≫ indices 1-2 %). *Test :* lissage du DD, stabilité du PF vs sizing fixe (Indices 3/6/7).
- **R14 — Sizing pondéré par score de confluence** : plus de confluences (displacement + zone validée + biais HTF + killzone + sweep + départ violent) → position plus grosse, via le rôle risque/sizing 1×/jour. *Test :* corréler `confluence_score` et résultat, PF/DD/compounding (SMC p5, Indices 4).
- **R15 — Gate R:R minimum** : rejeter (ou logger comme sous-optimal) tout trade RR < seuil (tester 1.5 / 2 / 3 ; formation pose 2:1 min, vante 5:1). *Test :* PnL réel des trades RR<2 en shadow avant blocage (Indices 4/5/7).
- **R16 — Levier effectif loggé + capé** : `effective_leverage = notionnel/equity`, alerte si > x10/x20 ; sweep x1/x2/x3/x5/x10 (voire x600 démo) pour cartographier la ruine. *Test :* corréler levier élevé et DD (Indices 3).
- **R17 — Conversion points→valeur par instrument** : `tick_value/contract_size` par symbole (futures 1 pt = 10 $, CFD 0.1 €/pt), cohérence pips/points/tick (EURUSD 5 digits, USDJPY 3, XAU 2). *Test :* risque € réalisé = cible sur chaque instrument (Risque, Indices 3/5).
- **R18 — Séparation « capital survie » vs « compte démons »** : flag `AccountRole` reliant `AllowDemoOnly` ; le rôle « survie » désactive les modes agressifs, « démons » (démo) les autorise. *Test :* vérifier en démo que le rôle survie rejette au-delà du risque autorisé (Risque).
- **R19 — Micro-lot d'onboarding réel** : au passage Zone 2 (décision explicite utilisateur), démarrer en micro-lots puis ramp-up. *Test :* simuler la montée en taille en démo, pas de biais de sizing (Indices 5).
- **R20 — Positions/jour & concurrentes** : plafond dérivé du budget mensuel (anti-overtrading). *Test :* corrélation jours surchargés / pertes (Risque).
- **R21 — Gain/perte potentiels pré-trade** : logger `planned_gain`, `planned_loss`, `planned_RR`, `expected_value` avant l'entrée. *Test :* corréler `planned_RR` et résultat réel a posteriori (Indices 5).

---

## 5. Multi-timeframe, structure, biais

- **M1 — Biais source = structure HTF uniquement** : verrouiller le biais sur structure H4/Daily, jamais dérivé d'un niveau de liquidité (`bias_source`). *Test :* audit 100 % des biais viennent de la structure ; comparer un biais liquidité-based (SMC p1).
- **M2 — Gate d'alignement D1/W1** : n'autoriser l'entrée H4 que dans le sens du biais Daily/Weekly (Dow, pas ML). *Test :* espérance dans le sens vs contre-biais vs sans biais (SMC p2/p3/p4/p5, Formation).
- **M3 — Réalignement prématuré vs total** : CHoCH LTF seul vs CHoCH + BOS. *Test :* winrate, R:R moyen, DD, taux de fill par mode (SMC p2/p4).
- **M4 — Range HTF défini** : `range_low`/`range_high`, interdire achats dans la moitié haute, protection près du haut. *Test :* rejeter > 50 % du range, effet DD/PF (SMC p2/p3).
- **M5 — Structure interne/externe (IRL/ERL)** : viser FVG internes en correction, swings externes comme DOL. *Test :* winrate/R entrée sur FVG interne vs directe (SMC p1, Formation).
- **M6 — Raffinement de zone descendant** : H4→H1→M30→M1 pour resserrer proximal/SL. *Test :* RR et DD SL large H4 vs SL affiné (SMC p3/p4/p5, Stratégie, Risque).
- **M7 — Swing récent orienteur** : `recent_swing_direction` pour « quelle liquidité sera prise » (feature du sizing 1×/jour). *Test :* corrélation avec la direction gagnante, offline (SMC p3).
- **M8 — Re-distribution / re-accumulation (continuation)** : quand le biais HTF est clair, traiter chaque range LTF sur le chemin comme continuation → add-on directionnel (≠ grid contre-tendance). *Test :* PF/DD add-on de continuation vs single-entry (SMC p3).
- **M9 — SMT divergence comme 4ᵉ flux** : paires corrélées, détecteur offline, décorrélation vérifiée avant embarquement. *Test :* costé + OOS, corrélation vs flux existants (SMC p3, Formation).
- **M10 — Modèle AMD / Power of 3** : entrer après la phase de manipulation (sweep du range asiatique) à l'ouverture London/NY. *Test :* entrée H4 directe vs post-manipulation, surtout EURUSD/GBPUSD/XAU (Formation).
- **M11 — Anticipation bougie daily/weekly** : biais par le mouvement en cours (pas la clôture) comme filtre directionnel additionnel. *Test :* shadow vs biais structurel Dow (SMC p2).
- **M12 — Filtre de tendance multi-degrés** : fond + intermédiaire (obliques + HH/HL 4 points). *Test :* espérance alignés vs non (Indices 4/7).
- **M13 — PDH/PDL & Daily High/Low** : niveaux de liquidité/DOL loggés, CHoCH après échec de cassure du PDH/PDL. *Test :* fréquence des sweeps sur PDH/PDL, winrate CHoCH post-échec (SMC p1, Formation).
- **M14 — Décorrélation portefeuille & confirmation croisée** : interdire l'ouverture simultanée de positions fortement corrélées (>~80 % MATAF) même sens ; renforcer un signal si une paire corrélée négativement confirme. *Test :* DD avec vs sans gate de corrélation, issue cross_confirm=true vs false (SMC p2).
- **M15 — Biais leaders US (S&P + Dow)** comme filtre directeur global. *Test :* filtrer contre-tendance US, PF/DD (Indices 6).
- **M16 — Anti-surajustement (méta-garde-fou)** : garder OMNI sur structures simples (CHoCH/BOS/Dow) ; tout pattern complexe (breaker chains, structures imbriquées) doit prouver un gain OOS net avant embarquement ; pas de trendlines comme liquidité (horizontal only). *Test :* comparer chaque pattern complexe à la structure simple (SMC p4, Formation).

---

## 6. Idées audacieuses / agressives à filmer en Zone 1

> But charte : **apprendre où ça casse** (courbes de ruine), tout journaliser. Aucun garde-fou requis, aucun argent réel.

- **A1 — Balayage risque extrême** : 5 %, 10 %+ par position + compounding sur le setup cœur, tracer la courbe de ruine vs croissance (toutes formations).
- **A2 — Nested M1 à RR mega** : entrée M1 imbriquée, viser 1:10 → 1:30 (voire 1:50 / 1:100) avec plan de partiels, mesurer taux de fill réel et expectancy nette costée (SMC p1/p5, Stratégie).
- **A3 — Multi-position empilée** : 10 positions à 1 % chacune, vérifier empiriquement « un 1:10 récupère 10 pertes » ; empiler seulement sur actifs à corrélation nulle pour ne pas doubler l'exposition (Stratégie, SMC p2).
- **A4 — Add-on / pyramiding directionnel** sur ranges LTF alignés au biais Daily (re-distribution/re-accumulation) — variante contrôlée distincte du grid contre-tendance (SMC p3).
- **A5 — Double entrée à risque partagé** : 25 %/75 % (ou 50/50) du 1 % sur 2 sous-zones à imbalance dans une zone H4 (SMC p2/p3/p4).
- **A6 — Scalping killzones sans biais** : entrées sur zone sérieuse, petite variation, R:R faible mais fréquence élevée, mesurer l'expectancy nette costée (SMC p2).
- **A7 — Scalping XAU niveaux H4/Daily** : TP 2-3-5 pips, buy/sell limit, gestion active ; scalping 5 min pur (déconseillé formation) pour mesurer objectivement slippage/spread/DD (SMC p3, Stratégie, Indices 6).
- **A8 — News straddle** : buy-stop/sell-stop avec trailing 10 pips sur XAU pendant news HIGH, isolé sur sous-compte démo, mesurer le vrai comportement spread/slippage (SMC p3).
- **A9 — Trading directionnel des news** (contre le finding passé) : purement pour mesurer la courbe de ruine et confirmer/infirmer l'AUC ~0.50 (Indices 2).
- **A10 — Contre-tendance agressif** : risque 0.85-1 %+ sur zone HTF opposée après CHoCH, tracer la courbe de ruine (SMC p2).
- **A11 — Compte « démons »** : grid/martingale, 10 %/position, « tout miser sur zone », levier x600 — cartographier empiriquement la ruine (Risque, Indices 3, charte).
- **A12 — Super-gate toutes confluences** : empiler displacement + swing majeur + P/D + OB/breaker/FVG + sweep+réintégration + MTF align + PDH/PDL + killzone et mesurer où le winrate plafonne et où le nombre de trades s'effondre (courbe qualité vs fréquence) (Formation).
- **A13 — Silver Bullet complet** : killzones NY/London + draw on liquidity + FVG/OTE + TP à la liquidité, en démo automatisée, PF par killzone (SMC p2).
- **A14 — Setup manipulation/inducement complet** : fausse cassure + réintégration + displacement comme variante d'entrée agressive sur EURUSD/XAU (SMC p5).
- **A15 — Micro-réactions in-zone** : prendre 5-10 pips à chaque micro-réaction avant la cassure, mesurer la courbe de risque (SMC p5).
- **A16 — Sur-dimensionnement sur stop ultra-serré** : jouer plus gros quand le stop est très serré (bas-de-range ~20 pts), mesurer ruine/compounding (Indices 7).
- **A17 — Mean-reversion Bollinger pur** + pyramidage sur retests répétés d'un même niveau (le DAX testé 3 fois), mesurer la ruine potentielle (Indices 4).
- **A18 — Multi-figures agressif** : entrer sur chaque marteau/étoile filante détecté (5 min → hebdo), risque 5-10 %, compounding, tout journaliser (Indices 2).
- **A19 — Compounding profit protégé** : façon « 50-100 $ sur +500 $ », réinvestir uniquement le profit protégé, mesurer la courbe (SMC p1).
- **A20 — Replay manuel style Soft4FX** : spread fixe, New York Close, news intégrées, pour cross-valider les stats du moteur automatique OMNI (SMC p5).
- **A21 — Univers étendu agressif** : indices majeurs (US100/US500/GER40/US30/JP225/CAC40/Stoxx50/FTSE) + crypto whitelist BTC/ETH, en scalping court terme risque élevé, mesurer edge + décorrélation (Indices 1/6, SMC p1 crypto).

---

## 7. Tableau récapitulatif : item | source | où dans OMNI | comment tester en live | seuil de succès

| # | Item | Source formation | Où dans OMNI | Comment tester en live | Seuil de succès à fixer |
|---|------|------------------|--------------|------------------------|-------------------------|
| E1 | Gate de session/killzone par actif | SMC p1/p2/p4/p5, Formation | Gate d'entrée + `session_name`/`in_killzone` | Shadow-log session sur tous signaux → PF/DD in-session vs hors, overlap 12-16h GMT | ΔPF ≥ +0.10 in-session, DD ≤ 18.3 %, n≥30 OOS |
| E3 | Displacement (corps/ATR) | SMC p2/p3/p4/p5, Formation | Détecteur CHoCH/BOS + `displacement_ratio` | Balayer seuil 1.0/1.5/2.0/3.0 ATR en backtest costé | PF > 1.16 costé+OOS au seuil retenu |
| E4 | Imbalance/FVG sur l'OB | SMC p1→p5, Stratégie | Gate + `ob_has_imbalance` (ctx) | Segmenter PF avec/sans imbalance, coût nul | PF(imbalance) − PF(sans) ≥ +0.15 |
| E7 | Discount/Premium (OTE) | SMC p1/p2/p3/p4, Formation | Gate `range_pct`/`fib_level` | PF par tranche 0-25/25-50/50-75/75-100 % | Tranche 0-50 % bat baseline, 75-100 % nettement < |
| E9 | Gate biais HTF (Dow D1+H4) | SMC p2→p5, Formation | Gate directionnel + `bias_aligned` | PF alignés vs non-alignés sur 2208 signaux | PF alignés > 1.16 sans perdre >40 % du volume |
| E10 | Pré-sweep exigé (extension XAU→FX) | SMC p1/p2, Formation, Stratégie | Gate + `pre_entry_sweep` | PF avec vs sans sweep par actif | Généralise hors XAU : PF > 1.16 sur ≥2 actifs |
| E11 | Interne vs externe | SMC p1 | Détecteur + `break_internal_vs_external` | Winrate CHoCH internes vs externes | Faux signaux −20 %, PF externe > interne |
| E22 | Nested LTF entry (RR ~9-10) | SMC p3/p4/p5, Stratégie | Module entrée/SL refine LTF | RR moyen + DD + **taux d'opportunités ratées** vs H4 | RR moyen ↑ sans PF net < 1.16 après ratés |
| E27 | RSI 14/21 OHLC4 (mécanique) | Stratégie, Indices 4/7 | Gate + `ctx_rsi14`/`ctx_divergence` | AUC du filtre sur nos setups | AUC > 0.55 (sinon documenter comme neutre) |
| E29 | Confluence stacking / squeeze / polarité | Indices 4 | Score + `confluence_count`/`bb_squeeze` | PF par bucket 0/1/2/3+ confluences | Monotone croissant + bucket 3+ PF > 1.30 |
| E30 | Retest post-breakout (straw-back) | Indices 4/7 | Règle d'entrée `retest` | Prix moyen/winrate/R vs entrée-cassure | R:R net > cassure directe, taux retest atteint acceptable |
| E32 | Régime range vs tendance | Indices 4/7 | Classifieur `regime_state` | Perf logique dédiée dans son régime vs indiscriminée | Gain PF ≥ +0.10 vs application aveugle |
| E35 | VIX régime (10-20/20-30/>30) | Indices 6 | Gate/sizing + `vix_regime` | Shadow VIX historique, PF/DD par palier | Edge concentré ou coupe crise réduit le DD |
| E37 | News blackout ciblé pays | SMC p3, Indices 2/6 | Gate temporel (ecocal HIGH) | PF/DD hors-fenêtre vs dans (−120/+30 min) | DD extrême réduit sans amputer PF |
| S2 | TP au draw on liquidity | SMC p2/p3/p5, Formation | Module sortie `tp_type` | Taux de touche + PF vs FIX 1R | PF ≥ FIX 1R et taux de touche stable |
| S3 | Trailing structurel (BE→pics/creux) | SMC p1/p3, Risque, Indices 7 | Module exits | Re-mesure vs FIX 1R, spécifiquement XAU | Bat FIX 1R en PF **ou** DD sur ≥1 actif |
| S5 | Partiels ICT 50 % à 1R | SMC p5, Indices 7 | Module sortie partiels | Espérance/DD/variance vs FIX 1R | Variance ↓ sans PF < FIX 1R |
| S6 | Runner + RR élevés (1:3/1:5/1:10) | SMC p4, Indices 5 | Sortie + `ctx_mfe` | Logger MFE d'abord, puis split 50/50 | Un RR dispo mesuré > 3R sur ≥25 % des gagnants |
| S7 | FIX 1R vs 1.5R/2R/3R/5R | Formation, Indices 5 | Module sortie R multiple | Rejouer portefeuille B costé | Confirme/infirme domination 1R, chiffré |
| S13 | SL = k·ATR + buffer anti-mèche | SMC p4, Indices 4/7 | Placement SL `sl_to_atr_ratio` | Balayer k (0.5-2), stop-out prématuré vs perte | k optimal réduit DD sans casser le winrate |
| S18 | Stop atomique obligatoire | Risque, Indices 3/5 | OrderSend (assert SL≠0) | Injecter ordre sans SL en démo → rejet | 100 % des ordres VPS avec SL, 0 violation |
| S19 | Stop jamais élargi (invariant) | Risque, Indices 5/7 | Gestionnaire d'ordres | Logger chaque OrderModify défavorable | 0 occurrence en démo, alerte si violation |
| S20 | Raffinement zone H4→M1 pour RR | SMC p3/p4/p5, Stratégie, Risque | Module entrée/SL | RR gagné vs entrées ratées | RR net ↑ après comptage des ratés |
| S22 | 3 philosophies sortie A/B/C | Stratégie | Module exits | Trailing vs jamais-BE vs FIX 1R, même flux | La dominante chiffrée par actif |
| R1 | Sizing risque exact + conversion devise | Risque, Indices 3/5 | Module sizing | Logger perte réalisée vs cible | Écart-type perte/trade → ~0, erreur ≤ ±1 % |
| R3 | Balayage RiskPercent 0.25→10 % | SMC p1, Risque, Indices 3/5 | Input `RiskPercent` + `run_suite` | Courbes croissance ET ruine, compounding | Frontière risque/DD tracée, point de ruine localisé |
| R4 | Risque sur equity courante (compounding) | Indices 5 | Base de calcul sizing | Equity courante vs balance fixe sur 5 ans | ΔCAGR chiffré, DD acceptable |
| R6 | De-risking post-objectif (/2,/4) | SMC p1, Risque | Module sizing `f(perf,streak)` | +25 % mensuel → /2 puis /4 ; +20 % → 0.25 % | DD ↓ sans couper significativement le +39.9 %/5 ans |
| R7 | Circuit-breaker série noire | SMC p1, Indices 5 | GV `consecutive_losses`/`dd_from_peak` | Halve après 4 pertes, stop −10 %, reset pic | Récupération ↑, DD max ↓ vs sans |
| R10 | Cap exposition agrégée (corrige 20 %) | Risque, Indices 5/7 | GV cap risque | Backtester 5/10/15/20 %, cluster EUR | DD ↓ sur la concentration EUR notée |
| R13 | Sizing vol-normalisé (target vol) | Indices 3/6/7 | Sizing ∝ 1/ATR | vs sizing fixe sur EURUSD/USDJPY/XAU | DD lissé, PF stable |
| R14 | Sizing pondéré par confluence | SMC p5, Indices 4 | Sizing 1×/jour + `confluence_score` | Corréler score et résultat, sizing croissant | Compounding ↑ sans DD > tolérance |
| R15 | Gate R:R minimum (1.5/2/3) | Indices 4/5/7 | Gate pré-exécution `rr_estime` | Shadow : PnL des trades RR<2 | Trades RR<2 nets perdants → activer gate |
| R16 | Levier effectif loggé + capé | Indices 3 | Logger + gate sizing | Sweep x1→x10 (x600 démo), corr. DD | Levier optimal risque-ajusté identifié |
| R17 | Conversion points→€ par instrument | Risque, Indices 3/5 | Table `tick_value` par symbole | Risque € réalisé = cible XAU/JPY/indices | Erreur ≤ ±1 % sur chaque symbole |
| M2 | Gate alignement D1/W1 | SMC p2→p5, Formation | Gate `d1_bias` | Espérance dans-sens vs contre vs sans | Dans-sens > 1.16, réduction volume tolérée |
| M6 | Raffinement de zone descendant | SMC p3/p4/p5 | Module zone distal/proximal | RR SL large H4 vs affiné H1/M30 | RR ↑ et PF net ≥ 1.16 |
| M9 | SMT divergence = 4ᵉ flux | SMC p3, Formation | Détecteur SMT + `smt_divergence` | Costé + OOS + corrélation vs flux | PF > 1.16 **et** corrélation faible aux 3 flux |
| M10 | AMD / sweep range asiatique | Formation | Timing d'entrée + `phase AMD` | Entrée H4 directe vs post-manipulation | Winrate ↑ EURUSD/GBPUSD/XAU |
| M14 | Gate décorrélation (>80 % MATAF) | SMC p2 | Gate portefeuille `pairwise_corr` | DD avec vs sans gate, matrice glissante | DD portefeuille ↓, corrélation flux ↓ |
| A1 | Balayage risque 5-10 %+ (ruine) | Toutes | Sizing démo | Compounding + risque extrême, tout logger | Courbe de ruine cartographiée (objectif : apprendre) |
| A3 | Multi-position 10×1 % décorrélé | Stratégie, SMC p2 | Gestion multi-position | DD portefeuille, test « 1:10 récupère 10 pertes » | Exposition effective mesurée, DD borné |
| A12 | Super-gate toutes confluences | Formation | Empilement gates | Où winrate plafonne / volume s'effondre | Courbe qualité vs fréquence tracée |
| I13 | Spread/slippage réels loggés | SMC p3, Indices 3 | Logger exécution démo VPS | Stats par heure/paire, réconcilier fills | Cost-model calé sur fills réels ±1 pip |
| I19 | `trades_to_ruin` au digest | Risque, Indices 5 | Monitor Telegram/email | 1/RiskPercent, bouge avec le risque | Métrique affichée et cohérente (50 à 2 %) |
| I20 | Audit close-only + UTC + roll-over | Indices 1/2 | Pipeline data/temps | Cross-check ecocal vs bougie, gaps CFD/futures | 0 repaint, 0 désalignement, edge non pollué |
| Obj | 1 %/jour : distribution des rendements | Toutes (synthèse) | `run_suite` compounding | Rejouer portefeuille, % jours ≥ +1 %, DD, ruine | Combinaisons risque×fréq×RR×décorrélation qui atteignent +1 %/j médian avec ruine acceptable |

> Univers d'actifs à ouvrir en parallèle (flux décorrélés candidats, tous à valider costé+OOS avant embarquement) : **US100/US500/GER40/US30/JP225/CAC40/EuroStoxx50/FTSE** (indices), **BTC/ETH** (crypto whitelist), en plus d'EURUSD(OB)/USDJPY/XAU. Le levier portefeuille = **flux peu corrélés**, pas un PF rêvé : chaque ajout se juge sur PF, DD **et** matrice de corrélation glissante.