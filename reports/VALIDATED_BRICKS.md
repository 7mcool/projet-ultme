# VALIDATED_BRICKS.md — Accumulateur de briques validées

> But : **accumuler ce qui marche** pour tout déployer ensemble plus tard. Une brique n'entre dans la colonne
> PROUVE que si elle a passé le standard de rigueur que la session s'impose : **walk-forward OOS par paire
> (jamais poolé), permutation + Bonferroni, slippage modélisé AVANT de croire un edge de timing, robustesse
> multi-régime**. Ce fichier est l'état de vérité ; en cas de conflit avec un headline, c'est lui qui gagne.
>
> Cadre matériel (rappel) : bot MT5 Forex H4 retail, mono-compte, démo → compte cent $10 micro-lots, broker
> Exness. **Inaccessible** : carnet d'ordres HF, flux baleines/on-chain, sentiment social, tick-level pour DRL
> d'exécution. Toute approche « papier » qui suppose ces accès est **inapplicable ici** (voir REJETE).
>
> Date : 2026-06-23. Statut global : **aucun déploiement réel, aucune exécution VPS depuis ce fichier.**
> Sources : `reports/PORTFOLIO_B_LOCKED.md`, `REDTEAM_FINDINGS.md`, `ROADMAP_NEXT.md`, `EXITS_AI_DESIGN.md`,
> `REPORT_CHOCH_H4_COSTED.md`, `REPORT_AG_FILTER.md`, `ONNX_FILTER_INTEGRATION.md` ; memory `ai-news-architecture`,
> `backtest-data-depth`, `exits-portfolio-findings`, `observability-live`, `breadth-oos`.

---

## Légende des colonnes

- **PROUVE (déployable)** : a passé les tests rigoureux. Déployable en démo maintenant ; réel uniquement sur
  décision explicite de l'utilisateur (charte 2-zones). Un PROUVE peut porter un **CAVEAT** sans être déclassé.
- **PROMETTEUR-EN-ATTENTE** : non encore prouvé, mais **non réfuté** et avec un **test décisif nommé**. Ne gate
  aucune entrée, reste log-only / R&D jusqu'à promotion.
- **REJETE** : mesuré perdant en OOS, OU tué par le slippage, OU inapplicable au matériel retail. On n'y revient pas.

---

## COLONNE 1 — PROUVE (déployable)

| # | Brique | Mesure | Tests passés | Caveat |
|---|---|---|---|---|
| P1 | **Portefeuille B brut** : EURUSD(`RequireOBContext=true`) + USDJPY(CHoCH) + XAU(AlphaGo, FIX 1R), risque **1 %/flux** plat, `MaxTradesPerDay=3` | **PF 1.16, DD réel 18.3 %, +39.9 %/5 ans costé**, 518 trades, flux décorrélés | Backtest costé 2021-2026 (commission 3.5 $/lot/sens, halte DD OFF pour mesurer le vrai DD) ; OOS ; corrélations mensuelles faibles (EURUSD↔USDJPY +0.21, EURUSD↔XAU +0.08, USDJPY↔XAU −0.17, l'Or décorrèle le FX) | DD plancher **optimiste** (pas de slippage news/gaps/CHF-2015 modélisé) ; 5 ans = **1 seul régime macro** (resserrement Fed), zéro crise. Edge **réel mais modeste** ; le forcer plus haut = surajustement. |
| P2 | **Filtre Order Block sur EURUSD** (confluence structurelle, **≠ filtre IA/news**) | EURUSD **sans** OB = PF 0.92 / −10.5 % (perdant) → **avec** OB = PF 1.15 / +12.5 % | Confluence structurelle mesurée, flags ctx déjà loggés (coût nul) ; OOS dans le banc CHoCH | C'est une **règle structurelle transparente**, pas un modèle. Ne pas confondre avec « trader avec la tendance » (qui, lui, ne généralise pas → REJETE). |
| P3 | **Sizing de base 1 %/flux + cap portefeuille agrégé** (`EnablePortfolioCap`) | DD contenu < 20 % ; PF **invariant au risque** (le risque scale le rendement ET le DD, pas le PF) | `portfolio_risk_scale.py` : 1 %→DD 18 %, 2 %→DD 34 %, 10 %→DD 93 %, **ruine à 20 %**. Confirme que le levier de croissance = compounding, **pas** monter le risque | « +50 % en semaines » = ruine attendue. Le risque ≥10 % est en REJETE. |
| P4 | **Filtre ONNX USDJPY** (`USDJPY_filter_14.onnx`, 14 features, **sans `dist_news`**, proba≥0.52) | XGBoost walk-forward **AUC 0.601**, **p=0.000** ; triple-confirmé (XGBoost + DeepSeek-OOS +22/+15 DEV/TEST + holdout) ; PF USDJPY 1.19→1.54 | **Permutation test K=120/K=80 + Bonferroni 12 paires (p<0.0063)** : USDJPY **survit** (p=0.000). Slippage-**neutre** (sélection par features techniques, pas par timing news). AUC 0.61 **sans** `dist_news` → zéro dépendance calendrier au runtime | **CONDITIONNEL — régime-dépendant (XAI 2026-06-23).** Top features dir+rsi → BUY 64 % vs SELL 46 %, RSI haut 65 % vs bas 37 %. Le filtre est un **pari directionnel sur la grosse tendance USDJPY 2021-2026 (yen faible)**, **pas un edge intemporel**. **À RE-VALIDER sur un régime de retournement (yen fort)** avant d'y faire confiance hors de ce régime. Tient sur n≈277 avec barre d'erreur AUC large (±0.07-0.08). |
| P5 | **Exits = FIX 1R** (TP fixe 1R, pas de runner) | FIX 1R **domine** TRAIL / PARTIAL / 2R / 3R | Mesuré OOS (`exits-portfolio-findings`) : l'edge CHoCH/AGT est un edge de **timing court, pas de runner** ; laisser courir rend du R aux pertes | C'est un résultat de **rejet des alternatives** : FIX 1R gagne par défaut. La sortie ML (P-A1) cherche à le battre, pas encore prouvée. |
| P6 | **Observabilité live** : monitor cron */5 → Telegram + digest quotidien 07:00 + rapports périodiques HTML (`digest_html.sh`, daily/weekly/monthly/yearly) + Postgres `trading-pg` | Testé OK en prod sur VPS | Déployé `/opt/mt5-monitor/`, cron `/etc/cron.d/mt5-monitor`, lecture seule, `bash -n` OK | N'est pas un edge de marché — c'est l'**infrastructure de mesure** sans laquelle aucune brique ne peut être validée ni surveillée. Déployable sans risque. |

**Système déployable minimal (compte cent $10, micro-lots, spread bas)** : **EURUSD (OB, prendre tout) + USDJPY
(CHoCH + filtre ONNX)**, risque 1 % plat, **PAS de news-sizing** (mirage slippage). Or/spreads élevés = plus tard.
`AllowDemoOnly=true` par défaut ; réel seulement sur décision explicite (charte zone 2).

---

## COLONNE 2 — PROMETTEUR-EN-ATTENTE (test décisif nommé)

| # | Brique | Pari (à falsifier) | Test décisif nommé | Statut bloquant |
|---|---|---|---|---|
| P-A1 | **Exits-AI** : modèle ML qui, en cours de trade, décide « sortir maintenant » vs « tenir jusqu'au TP/SL connu » (entrées **intactes**, SL dur conservé) | Le chemin intra-trade (MFE/MAE/temps/momentum) contient un signal que l'entrée n'avait pas. **Ce pari peut être faux** → on garde FIX 1R, c'est un succès méthodo. | **Phase 1 = logging intra-barre d'abord** (2e CSV `*_Intrabar.csv`, 1 snapshot/barre/position, clé `trade_id`, **log seulement, aucune sortie modifiée**). Puis XGBoost peu profond (`max_depth≤3`), **walk-forward par paire**, split **par trade** (jamais par snapshot), jugé en **P&L net OOS vs FIX 1R ET vs la meilleure règle simple**. Promotion si marge stable sur **≥2 fenêtres + ≥1 paire indépendante**, triple-confirmation si 1 seule paire passe. | **Bloqué par l'absence de données** : les journaux ne loggent QUE entrée+clôture, le chemin intra-trade **n'existe pas**. Livrable garanti = le **dataset** (débloque toute recherche de sortie), pas un gain de PF. Spec : `reports/EXITS_AI_DESIGN.md`. |
| P-A2 | **Robustesse multi-régime de P1 et P4 via Dukascopy** | L'edge B (et surtout le filtre USDJPY directionnel) tient **hors** du régime 2021-2026. Le yen-faible n'est pas le seul état du monde. | Reconstruire l'historique **profond via Dukascopy** (tick 2003+, custom-symbol spread estimé) → re-jouer B brut **et** le filtre USDJPY sur **plusieurs régimes** (incl. crise 2008, CHF 2015, COVID 2020, périodes yen-fort). Critère : PF B reste >1.10 multi-régime ; filtre USDJPY garde AUC>0.55 **hors** régime yen-faible (sinon P4 reste CONDITIONNEL à vie). | Données seules en local ≈ 5 ans = **1 régime**. Pas de 10 ans broker propre. Dukascopy = la piste pour la profondeur. Memory : `backtest-data-depth`. |
| P-A3 | **Walk-forward multi-origines pour toutes les claims OOS** (remplacer le split unique 2025-02-01) | Un point n'est pas une distribution ; le split unique sert à la fois de juge OOS et de fenêtre de choix (le « mirage du split unique »). | 4-5 origines glissantes ; rapporter la **distribution** de PF (médiane), pas une valeur. Critère : PF médian filtré > brut. | Transverse — conditionne la confiance dans P4 et dans toute future sur-couche. Tant que non fait, P4 garde son IC large explicite. |

> Note : le **filtre ONNX USDJPY est en PROUVE (P4)** car il a passé permutation+Bonferroni — mais son CAVEAT
> régime-dépendant est précisément ce que **P-A2 doit lever**. Une brique peut être prouvée *statistiquement*
> dans un régime et néanmoins *en attente* de validation multi-régime. Les deux statuts coexistent honnêtement.

---

## COLONNE 3 — REJETE (mesuré perdant / inapplicable)

| # | Brique | Pourquoi rejetée | Preuve |
|---|---|---|---|
| R1 | **News-sizing / news→2 %** (monter le risque près des HIGH) | **Mirage de backtest tué par le slippage.** Sans slippage : +3670 % à 15 % ; avec slippage news **0.2R** (~10 pips, conservateur) → **DEV NÉGATIF** à tout niveau, DD double ; **0.5R → ruine**. Doubler le risque au pire moment de liquidité = pire endroit pour sous-estimer le slippage. | `tools/news_risk_limit.py`. Phase B (news=meilleurs trades) vraie en backtest, **fausse net de slippage**. |
| R2 | **Sizing news-aware (mult 1.3/0.9)** | Même cause que R1 ; et dépend d'un **pipeline `dist_news` live non prouvé** (révisions/retards/fuseau). « OOS-validé » offline ≠ déployable. | `regime_sizing.py` / `portfolio_sizing.py` ; red-team #3/#4 ; placebo `dist_news` non passé. |
| R3 | **« Trader avec la tendance »** (règle directionnelle transparente) | **Ne généralise pas** : aide en DEV, **échoue en TEST** sur la plupart des paires. | Banc multi-paires. (Distinct de l'OB structurel P2 qui, lui, tient.) |
| R4 | **Filtre de signaux générique / poolé** (IA/ML/news sur tout) | **AUC ≈ 0.50** poolé (783 sig.→0.475, 2208 sig.→0.498), importances plates, ne bat pas « prendre tout ». Ce n'était PAS un manque de données. Le tri est **pair-specific et RARE = 1/8** ; partout sauf USDJPY → prendre tout. | `build_dataset.py`, `train_filter.py`, `vps_choch_breadth.sh`, banc 7 majeures+Or. |
| R5 | **Filtre USDCHF** | **Faux positif de multiple-testing.** Permutation : AUC 0.549, **p=0.075 → BRUIT, JETÉ** (ne survit pas Bonferroni). Risque réel : retirer des trades gagnants → faire pire que « prendre tout ». | `permutation_test.py`. À ne PAS verrouiller (la version « B+ avec USDCHF » est caduque sur ce point). |
| R6 | **Scalping M15/M5** | **Catastrophe** : PF 1.16(H4) → 0.70(M15) → 0.54(M5), perte −65 à −91k/100k, DD 67-91 %. Les coûts noient l'edge à TF bas. | `tools/scalp_test.sh`, EA_CHOCH_INTRA. |
| R7 | **Grid / martingale** | **Ruine du compte.** | Mesuré ; charte. |
| R8 | **Risque ≥10 %** | DD 90 %+ / **ruine à 20 %** en 9 mois. PF invariant au risque → monter le risque ne crée aucun edge, seulement de la ruine. | `portfolio_risk_scale.py`. |
| R9 | **DeepSeek comme gate d'entrée (DeepSeek-trader)** | **Hasard.** Rejeu 120 signaux : ACCEPTE 56.8 % vs REFUSE 53.9 % (+2.9 pt < seuil). Le « +15 pt USDJPY » est **in-sample** et contredit XGBoost. DeepSeek a juste retrouvé le signal USDJPY déjà DANS les features. | `replay_ai.py`. Rôle IA défendable = **observation/contexte 1×/jour**, jamais gate. |
| R10 | **Vol-parité (sizing)** | **Échoue OOS** (bruit). On ne garde pas tout ce qu'on teste. | `portfolio_sizing.py`. |
| R11 | **DRL d'exécution** | **Inapplicable retail** : fills broker, micro-lots, **zéro market-impact**, pas de données tick-level. Le pari DRL n'a pas de prise sur ce matériel. | Contrainte matérielle (setup réel). |
| R12 | **Multi-agents crypto / Athena baleines / order-book HF / ISEPT stat-arb actions** | **Inapplicables** : exigent carnet d'ordres HF, flux baleines/on-chain, sentiment social, tick-level — **aucun accessible** sur ce setup. Approches « papier » hors-périmètre. | Contrainte matérielle (setup réel). |
| R13 | **Pooling inter-paires pour juger un filtre** | **Artefact** : dilue les signaux pair-specific (USDJPY 0.60 noyé dans 10 paires sans signal → 0.498). Leçon méthodo dure. | `ai-news-architecture`. → toujours tester **par paire**. |

---

## CRITÈRE DE PROMOTION — PROMETTEUR → PROUVE

Une brique passe en PROUVE **seulement si elle franchit les 4 barrières, dans l'ordre**. Échouer une seule
barrière = rester en attente (ou retomber en REJETE). Aucune exception « parce que le résultat est joli ».

1. **Walk-forward OOS PAR PAIRE (jamais poolé).** Découpe temporelle causale (train passé → predict futur),
   split **par trade entier** (jamais par snapshot/barre i.i.d.). **≥2 fenêtres** OOS qui passent, pas un holdout
   unique (un seul split = mirage). Comparer au juge économique : **P&L / PF / DD net de coûts vs la baseline**
   (B brut pour un filtre, FIX 1R **et** la meilleure règle simple pour une sortie). Le ML doit battre la
   **meilleure règle simple transparente**, pas seulement la baseline triviale.

2. **Permutation + Bonferroni.** Re-entraîner le pipeline sur ≥80-120 shuffles du label sous H0 ; le p-value
   réel doit **survivre la correction multi-paires** (ex. Bonferroni p<0.0063 pour 8 paires). Si « 2/12 bonnes »
   arrive souvent par hasard → bruit. **Triple-confirmation** (≥3 angles indépendants) exigée si une seule
   paire/fenêtre passe. (C'est exactement ce qui a séparé USDJPY p=0.000 PROUVE de USDCHF p=0.075 REJETE.)

3. **Slippage modélisé AVANT de croire un edge de timing.** Tout edge qui dépend du **moment** (news, liquidité,
   exécution) doit être re-simulé avec slippage réaliste (**≥0.2R / ~10 pips** sur les trades concernés ; tester
   aussi 0.5R). Si l'avantage **ne survit pas** au slippage → REJETE (c'est ce qui a tué news→2 % et le
   sizing news-aware). Un edge de **sélection par features techniques** (comme le filtre USDJPY) est slippage-neutre
   et passe cette barrière par construction — mais doit le **démontrer**, pas le supposer.

4. **Robustesse multi-régime.** L'edge doit tenir sur **>1 régime macro**. 5 ans 2021-2026 = **un seul régime**
   (yen faible, resserrement Fed, zéro crise). Exiger une re-validation sur Dukascopy (2008 / CHF-2015 / COVID-2020
   / yen-fort). Un edge **directionnel régime-dépendant** (le filtre USDJPY le reconnaît via la XAI) reste
   **CONDITIONNEL** tant que cette barrière n'est pas franchie — déployable dans son régime, jamais présenté comme
   intemporel.

**Garde-fou transverse (s'applique aux 4)** : ne JAMAIS pooler des paires hétérogènes ; un seul split = mirage ;
le slippage doit être modélisé là où le backtest ment le plus ; « ça ne marche pas » est un résultat **acceptable
et fréquent** — on l'écrit et on garde la baseline, on ne fabrique pas l'edge. Aucun modèle non prouvé n'entre dans
l'`.ex5` (surajustement coulé dans le binaire = pire que pas de modèle).
