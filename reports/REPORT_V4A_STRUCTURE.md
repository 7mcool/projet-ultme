# REPORT_V4A_STRUCTURE — Première version avec edge (partiel)

EA : `src/EA_V4A_STRUCTURE.mq5`. Entrée = **cassure de structure (BOS) + retest du niveau cassé + bougie
de rejet**, dans le sens de la cassure ; filtre session Londres/Overlap ; SL 2×ATR, TP 2R ; risque/journal/
garde-fous V1A inchangés. Une seule variable changée vs les versions précédentes : **la source d'entrée**.
Dépôt 1000 $, H1.

## Résultats (4 majeures, 12 mois et 3 ans)

| Paire | Période | Trades | Win % | Net % | PF | MaxDD % | Kill-switch |
|-------|---------|------:|------:|------:|---:|--------:|:-----------:|
| **USDJPYm** | 12 mois | 72 | 41.7 | **+3.82** | **1.11** | 7.1 | ✅ |
| **USDJPYm** | 3 ans | 138 | 34.8 | **+2.38** | **1.05** | 10.5 | ✅ |
| GBPUSDm | 3 ans | 296 | 35.8 | **+8.34** | 1.09 | 9.8 | ✅ |
| GBPUSDm | 12 mois | 87 | 35.6 | -2.50 | 0.90 | 8.6 | ❌ |
| EURUSDm | 12 mois | 40 | 22.5 | -8.82 | 0.44 | 9.3 | ❌ |
| EURUSDm | 3 ans | 57 | 31.6 | -2.48 | 0.89 | 9.9 | ❌ |
| USDCADm | 12 mois | 44 | 18.2 | -9.13 | 0.42 | 9.1 | ❌ |
| USDCADm | 3 ans | 221 | 32.6 | -7.78 | 0.89 | 9.3 | ❌ |

## Lecture
- **USDJPY = premier vrai edge du projet** : positif ET PF > 1 sur **12 mois ET 3 ans** (win 35–42 % pour
  un TP 2R → au-dessus du seuil 33 %), drawdown maîtrisé. Cohérent (les numéros se tiennent).
- **GBPUSD** : très positif sur 3 ans (+8,3 %, PF 1,09) mais négatif sur 12 mois → edge présent mais
  dépendant de la fenêtre.
- **EURUSD, USDCAD : échouent** (négatifs, PF < 1). L'edge structure **n'est pas universel** — il
  apparaît sur les paires plus « tendancielles/structurées » (JPY, GBP) et pas sur EUR/CAD ici.
- L'entrée structure **change réellement le comportement** (vs ~35 % win partout avant) : USDJPY 12m monte
  à 41,7 % win. C'est la cause n°1 de l'autopsie (précision directionnelle) qui bouge enfin.

## Verdict
**V4A_STRUCTURE est la première version à produire un edge robuste sur au moins une paire (USDJPY)** et un
fort résultat 3 ans sur GBPUSD. **C'est un vrai progrès** — mais **partiel** : 2 paires sur 4 échouent,
l'edge est mince (PF ~1,05–1,11) et **pair-spécifique**.

⚠️ Limite méthodo importante : 12 mois ⊂ 3 ans → ce n'est **pas encore une vraie validation hors-échantillon**
(les deux fenêtres se recouvrent). Avant de conclure « gagnant », il faut un test **out-of-sample strict**.

## Suite recommandée (validation, PAS optimisation)
Conformément à la règle (ne pas optimiser un bruit) — mais ici il y a un signal réel à **valider**, pas à
forcer :
1. **Out-of-sample strict** : développer/figer sur 2023→2025, tester sur 2025→2026 (fenêtre non vue), sur
   USDJPY + GBPUSD.
2. **Élargir aux paires de même famille** (JPY/GBP : EURJPYm, GBPJPYm, AUDJPYm…) pour voir si l'edge
   structure est **structurel** (paires tendancielles) et pas une chance sur 2 paires.
3. Si l'edge tient out-of-sample sur plusieurs paires JPY/GBP → candidat sérieux pour démo. Sinon → l'edge
   USDJPY/GBPUSD était partiellement de la chance, et on raffine la structure (order blocks/FVG, multi-TF).

Ne PAS optimiser les paramètres (BOS buffer, retest bars) pour « rattraper » EUR/CAD = surajustement.
