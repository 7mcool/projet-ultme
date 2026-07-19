# ROADMAP_NEXT — feuille de route priorisée et honnête (2026-06-23)

> Synthèse à partir de : `PORTFOLIO_B_LOCKED.md`, `REDTEAM_FINDINGS.md`, `ONNX_FILTER_INTEGRATION.md`,
> `EXITS_AI_DESIGN.md`, les scripts `tools/digest_periodic.sh` + `tools/reports_cron.txt`, et la memory.
> Règle de lecture : **ce qui est déployable = l'edge mécanique + l'observabilité. Ce qui claironne PF 1.31
> reste à re-prouver.** On ne bascule rien en réel tant que la démo n'a pas confirmé (zone 2, contrôle conscient).

---

## Vérité de cadrage (à relire avant chaque décision)

- L'edge **réel et non contredit** : portefeuille **B brut** = EURUSD(OB) + USDJPY + XAU(AlphaGo), **PF ~1.16,
  DD réel 18.3 %, +39.9 %/5 ans costé, flux décorrélés, risque 1 % plat**. C'est robuste et déjà mesuré OOS.
- Les **sur-couches** (filtre ONNX par paire, sizing news-aware, news→2 %) portent le headline « PF 1.31 / +64 % »
  mais le red-team les juge **FRAGILE / À RE-TESTER** : le gain est concentré dans la fenêtre TEST (16 mois,
  PF 2.10) alors que **DEV ne fait que PF 1.10**. « 1.31 » est une moyenne 1.10 + 2.10, pas un edge stable à 1.31.
- Conséquence : **on déploie B brut + observabilité MAINTENANT** ; **on traite les sur-couches comme R&D à valider**,
  pas comme acquis.
- Croissance = **compounding × risque dosé au bon moment × flux décorrélés**, jamais un PF rêvé ni un coup de poker.

---

## 1) PRÊT À DÉPLOYER (mesuré, robuste, démo d'abord)

Ces éléments tiennent au standard de rigueur de la session. Aucun ne dépend des claims fragiles.

| # | Item | Statut | Note |
|---|---|---|---|
| 1.1 | **Portefeuille B brut — entrées mécaniques** : EURUSD(`RequireOBContext=true`) + USDJPY + XAU(AlphaGo, FIX 1R), risque 1 %/flux, `MaxTradesPerDay=3` | Mesuré OOS, PF 1.16 / DD 18.3 % | Base déployable. `AllowDemoOnly=true` par défaut. |
| 1.2 | **Sizing de base 1 %/flux + cap portefeuille agrégé** (`EnablePortfolioCap`) | Mesuré | Levier de croissance = compounding, pas PF. |
| 1.3 | **Rapports périodiques** : `tools/digest_periodic.sh` (weekly/monthly/yearly) + `tools/reports_cron.txt` | Écrit, `bash -n` OK, lecture seule | Déployer dans `/opt/mt5-monitor/`, `chmod +x`. À confirmer côté VPS : user cron (`root`?), colonnes `ai_verdict`/`news_flag`. |
| 1.4 | **Monitor + digest quotidien existants** (cron */5 + 07:00) | En prod, inchangé | Ne pas toucher. Les rapports périodiques s'ajoutent à côté. |

**Action immédiate (zone 1, démo)** : lancer/continuer le **forward-test démo de B brut** sur le conteneur
`metatrader-5-8haa-mt5-1` (NE JAMAIS tuer son terminal), comparer démo vs backtest. C'est le verrou de la zone 2.

---

## 2) DEMANDE UN BUILD (code/spec prêts, pas encore intégré)

Livrables d'ingénierie. **Aucun ne doit gater une entrée seul** ; tous restent log-only / démo avant tout réel.

| # | Item | Spec | Effort | Dépendance |
|---|---|---|---|---|
| 2.1 | **Filtre ONNX dans l'EA** (USDJPY/USDCHF, proba≥0.52, modèle `USDJPY_filter_14.onnx` sans `dist_news`) | `ONNX_FILTER_INTEGRATION.md` | Moyen | **Bloqué par le re-test #3.1** (ne builder pour le réel qu'après permutation test). Build technique OK pour la démo. |
| 2.2 | **EXITS-AI — logging intra-barre (Phase 1)** : 2e flux CSV `*_Intrabar.csv`, 1 snapshot/barre/position, hook 1 ligne dans `OnTick` | `EXITS_AI_DESIGN.md` | Faible-moyen | **Aucune sortie modifiée, entrées intactes.** Livrable garanti = le dataset (manquant aujourd'hui), pas un gain de PF. |
| 2.3 | **Pipeline `dist_news` live** (calendrier ecocal → `dist_news` au runtime, avec retards/révisions) | À spécifier | Moyen | **Prérequis du sizing news-aware** (#2.4 / red-team #4) ; non prouvé en live aujourd'hui. |
| 2.4 | **Sizing news-aware dans l'EA** (mult unique à fixer : 1.3/0.9 **OU** 2.0/1.0 — incohérence à trancher) | `portfolio_sizing.py` | Faible | **Bloqué par re-test #3.3 + #3.4 + pipeline 2.3.** Unifier la paramétrisation d'abord. |

---

## 3) À RE-TESTER AVANT D'Y CROIRE (verdicts red-team)

Tant que ces tests ne sont pas passés, **les claims PF 1.31 / +64 % / news→2× restent non prouvés** et ne
justifient **aucun** déploiement réel ni aucune annonce de performance. Ordre par ratio décisif/coût.

| # | Test | Tranche quel claim | Coût | Critère de réussite |
|---|---|---|---|---|
| 3.1 | **Tableau B brut vs B+ en DEV ET TEST séparés** | #2 (PF 1.31) | Trivial (scripts sortent déjà DEV/TEST) | B+ doit **battre B brut DANS DEV**. Sinon le 1.31 est un artefact d'agrégation → tomber les sur-couches. |
| 3.2 | **Permutation / multiple-comparison test** (200 shuffles de `win`, compter combien de 2/12 atteignent AUC≥0.60 sous H0) | #1 (filtre par paire) | Faible | Si 2/12 arrive souvent par hasard → bruit. USDJPY triple-confirmé = défendable ; **USDCHF en quarantaine**. |
| 3.3 | **Sweep seuil news {30..180} × mult {1.25..2.5}, surface DEV/TEST** | #3 + #4 | Faible-moyen | **Plateau** autour de l'optimum = edge ; **pic isolé** = surajustement. Même région en DEV et TEST. |
| 3.4 | **Re-sim slippage news** (+0.5–1.0 pip sur `dist_news≤90`) | #3 + #4 | Faible | L'avantage doit survivre. Doubler le risque au pire moment de liquidité est la règle la plus dangereuse. |
| 3.5 | **Walk-forward multi-origines** (4-5 splits glissants) au lieu du split unique 2025-02-01 | #1 + #2 (toutes claims OOS) | Moyen | Rapporter la **distribution** de PF, pas un point. PF médian filtré > brut = solide. |
| 3.6 | **Placebo `dist_news` permuté** + simulation du `dist_news` tel que dispo en live | #4 (sizing) | Faible | L'avantage doit **disparaître** sous placebo et **survivre** sous `dist_news` live réaliste. |
| 3.7 | **Honnêteté du headline** : reporter dans `PORTFOLIO_B_LOCKED.md` les caveats déjà en memory (multiple-testing, mirage du split unique, DD plancher optimiste) | transverse | Trivial | Le rapport sur-vend vs la note interne. À aligner. |

---

## 4) ORDRE RECOMMANDÉ

**Vague A — maintenant, zéro risque épistémique (déploie le solide + tranche le décisif)**
1. Déployer **B brut** en forward-test démo (1.1) + **rapports périodiques** (1.3). [zone 1]
2. **3.1** (B brut vs B+ DEV/TEST) — trivial et décisif. Verdict avant toute survalorisation.
3. **3.7** (aligner le headline sur la rigueur interne).

**Vague B — re-tests qui décident des sur-couches (faible coût, fort tri)**
4. **3.2** permutation test → garder USDJPY filtré ?, **USDCHF en quarantaine** par défaut.
5. **3.3 + 3.4** sweep + slippage news → garder/jeter news→2× et sizing news-aware.
6. **3.5** walk-forward multi-origines sur ce qui a survécu.
7. **3.6** placebo + `dist_news` live réaliste (avant tout sizing news-aware en EA).

**Vague C — builds R&D (en parallèle, log-only, démo)**
8. **2.2 EXITS-AI logging** (Phase 1) — indépendant, livre le dataset intra-trade manquant. À faire tôt car
   il débloque toute la recherche de sortie ; aucun risque (log seulement).
9. **2.1 filtre ONNX** dans l'EA, **uniquement si 3.1+3.2 passent** ; sinon rester sur B brut.
10. **2.3 pipeline `dist_news` live** puis **2.4 sizing news-aware**, **uniquement si 3.3+3.4+3.6 passent** et après unification du multiplicateur.

**Vague D — zone 2 (réel), seulement sur décision explicite de l'utilisateur**
11. Passer en réel **une config déjà confirmée en démo**, plafonds de risque choisis par l'utilisateur,
    `AllowDemoOnly=false` mis en conscience. Claude dit toujours l'espérance mesurée avant l'action.

---

## 5) RAPPEL HONNÊTE

- **L'edge est réel mais modeste : PF ~1.16 prouvé ; PF 1.31 non encore prouvé** (porté par 16 mois de TEST).
- Le moteur de croissance n'est **pas** un PF plus haut — c'est **compounding × risque dosé au bon moment ×
  flux décorrélés**. L'Or décorrèle le FX, c'est ça le vrai levier de portefeuille.
- Ce qui est **mesuré perdant et fermé** : scalping (PF 0.54–0.71), grid/martingale (ruine), DeepSeek-trader,
  risque ≥10 % (DD 90 %+ / ruine), filtre IA/news poolé (AUC ≈ 0.50). On n'y revient pas.
- L'IA reste : **filtre ONNX transparent (par paire, jamais gate seul)** + **sizing/risque contextuel** +
  **DeepSeek = observation/contexte 1×/jour**. Jamais un LLM dans la boucle d'entrée live.
- Discipline non négociable : **démo confirme avant réel** ; **un split unique n'est jamais un juge OOS** ;
  **battre la meilleure règle simple**, pas seulement FIX1R ; **ne pas se convaincre d'avoir franchi 1.3** en
  relâchant la rigueur. Le coût d'un faux PF 1.31 est épistémique avant d'être monétaire.

> Statut global : **B brut = déployable en démo maintenant. PF 1.31 = hypothèse à falsifier (vague B avant d'y croire).**
> Aucun réel sans décision explicite de l'utilisateur sur une config confirmée en démo.
