# REPORT_EA_AG_SESSION_FILTER — Impact du filtre session

Objectif : tester si restreindre les entrées d'EA_AG à **Londres + Overlap Londres/NY** (cause n°2 de
`RAPPORT_AUTOPSIE_EDGE.md`) améliore vraiment et durablement les résultats. Pas d'autre changement,
pas d'optimisation. Build : `src/EA_AG_SESSION_FILTER.mq5` (input `OnlyLondonNY=true`).

## Comparatif EA_AG vs EA_AG_SESSION_FILTER (dépôt 1000 $, H1)

### 12 mois (2025-06 → 2026-06)
| Paire | EA_AG Net% / PF / Win / Tr | +Filtre Net% / PF / Win / Tr | Effet |
|-------|---------------------------:|-----------------------------:|-------|
| EURUSDm | -3.27 / 0.93 / 36.8 / 228 | -7.07 / 0.67 / 32.4 / 102 | pire |
| GBPUSDm | +0.64 / 1.01 / 38.0 / 229 | -4.67 / 0.86 / 34.2 / 152 | pire |
| USDJPYm | -3.44 / 0.93 / 38.5 / 208 | **+7.17 / 1.22 / 32.2 / 146** | mieux |
| USDCADm | -3.91 / 0.91 / 32.6 / 239 | -1.63 / 0.96 / 36.1 / 180 | un peu mieux |

### 3 ans (2023-06 → 2026-06) — le juge de robustesse
| Paire | EA_AG Net% / PF | +Filtre Net% / PF / Win / Tr | Effet |
|-------|----------------:|-----------------------------:|-------|
| EURUSDm | -8.72 / 0.86 | -8.95 / 0.84 / 37.3 / 314 | ≈ (négatif) |
| GBPUSDm | -4.44 / 0.86 | -4.54 / 0.83 / 32.3 / 133 | ≈ (négatif) |
| USDJPYm | (n/d) | -6.90 / 0.89 / 36.6 / 295 | négatif |
| USDCADm | -7.33 / 0.81 | -8.50 / 0.65 / 35.4 / 130 | pire |

### Résultat par session
Par construction, EA_AG_SESSION_FILTER ne prend des entrées que pendant **London** et **Overlap_LDN_NY**
(les autres sessions sont bloquées, raison journal `SESSION_FILTERED`). Le filtre réduit le nombre de
trades (~40–55 %) mais ne supprime pas le caractère négatif sur 3 ans.

## Lecture
- **Effet 12 mois mitigé** : aide fortement USDJPY (+7,2 %, PF 1,22) et un peu USDCAD ; **dégrade** EURUSD
  et GBPUSD. Pas un correctif universel.
- **Effondrement à 3 ans** : négatif sur **les 4 paires** (-4,5 % à -9 %), PF 0,65–0,89, **égal ou pire**
  qu'EA_AG. Le brillant USDJPY 12 mois (+7,2 %) retombe à **-6,9 %** sur 3 ans → chance de période.
- **Win rate souvent BAISSÉ** par le filtre (ex. USDJPY 38,5 → 32,2 ; EURUSD 36,8 → 32,4). Contre-intuitif
  vs l'autopsie : le signal session **agrégé sur 8 paires** était en partie un artefact de composition ;
  paire par paire, le classement des sessions diffère, et retirer l'Asie enlève aussi des gagnants.

## VERDICT
**Le filtre session ne rend PAS la stratégie positive ni robuste.** Il déplace le résultat 12 mois
(parfois mieux, parfois pire) mais reste **négatif partout sur 3 ans**. C'est une amélioration cosmétique
dépendante de la période, pas un edge.

Conformément à la règle (« s'il ne rend pas la stratégie positive et robuste, ne pas optimiser ») :
- **On n'optimise pas** (pas de réglage d'heures de session pour forcer un chiffre = surajustement).
- **On confirme la cause racine n°1** de l'autopsie : le problème est la **précision directionnelle des
  entrées** (~35 % win), que ni le R:R ni le filtre session ne corrigent.

## Suite
→ **Construire V4A_STRUCTURE** (cf `PROPOSITION_V4A_STRUCTURE.md`) : entrées sur **structure de marché /
liquidité** (BOS/CHoCH + order block/FVG + rejet) pour attaquer la vraie cause (faire monter le win rate),
testées avec le même kill-switch (positif + robuste 12 m ET 3 ans, hors-optimisation).
Leçon de méthode capitalisée : **valider une hypothèse au niveau où elle sera appliquée** (par paire),
pas seulement en agrégé.
