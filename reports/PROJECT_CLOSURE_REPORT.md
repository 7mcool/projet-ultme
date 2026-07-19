# PROJECT_CLOSURE_REPORT — Clôture de la phase de recherche

## La vérité du projet (sans enjoliver)
- **Aucune base technique robuste validée.** Objectif initial (EA tendance rentable + stable) : **non atteint**.
- **V1 à V7 rejetées** (toutes architectures, tous timeframes testés H1/H4/D1).
- **Laboratoire de test : validé** (la vraie réussite du projet — voir plus bas).
- **Aucun déploiement réel.** Compte réel resté **bloqué** tout du long (`AllowDemoOnly=true`).
- **Démo : observation seulement** (jamais une preuve de rentabilité).

## Historique des versions et verdicts
| Version | Idée | Verdict |
|---------|------|---------|
| V1A / V1B / V1A_RR3 | EMA200+structure+ATR, scoring, R:R | REJETÉ (négatif, win 33-40 %) |
| V2 | fusion 8 indicateurs | REJETÉ (négatif partout) |
| EA_TREND | H4, TP 4R, trailing | REJETÉ |
| EA_AG / +SESSION | AlphaGo porté natif (+filtre session) | REJETÉ (bon 12m, s'effondre 3 ans) |
| V4A_STRUCTURE | cassure + retest (H1) | REJETÉ (edge mono-paire USDJPY) |
| V5A_SYNERGY | scoring synergie souple | REJETÉ (pire que V4A) |
| V6B_COMMITTEE | comité 8 modules | REJETÉ (FULL=0 trade ; +momentum non robuste 3 ans) |
| V6C_SLM (H4/D1) | SLM figé, risque fixe | REJETÉ (1 marché EURJPY ; D1 non significatif) |
| V7_MULTI_REGIME | régime → module | REJETÉ (Breakout destructeur ; liquidité mono-paire) |

## Preuve finale — test toutes majeures (liquidité isolée, risque fixe 1 %, H1)
| Majeure | 12 mois | 3 ans | Positif les deux ? |
|---------|--------:|------:|:------------------:|
| USDJPYm | +1.77 % | +25.23 % | OUI (mais PF 1.02/1.12 < 1.15) |
| AUDUSDm | -10.04 % | +10.67 % | NON |
| USDCADm | -1.62 % | -5.95 % | NON |
| GBPUSDm | -7.77 % | -6.88 % | NON |
| EURUSDm | -7.32 % | -9.29 % | NON |
| USDCHFm | -8.91 % | -8.99 % | NON |
| NZDUSDm | -8.20 % | -10.79 % | NON |

**1 majeure sur 7** positive sur les deux périodes, et son PF reste sous le seuil 1.15. → **pas d'edge
généralisable** ; toujours le phénomène mono-paire. Critère de validation **non atteint**.

## Diagnostic de fond (ce qu'on a appris)
- La **précision directionnelle** des entrées techniques (~30-40 % win) ne dépasse pas durablement le seuil
  imposé par les coûts ; ni le R:R, ni les filtres, ni le momentum, ni le multi-régime ne corrigent ça de
  façon robuste sur ≥ 2 marchés et 12m+3y.
- Le seul signal qui penche positif = **liquidité/structure (sweep→retest)**, mais mono-paire et PF trop mince.
- Le module **Breakout détruit** activement les résultats ; Trend/Range n'apportent rien.
- **Pièges démasqués** : le risque adaptatif gonfle les chiffres (+8 %→+45 % sur V6B) ; un timeframe ne se
  change pas via le `.ini` du testeur (il faut un build dédié) ; 12 mois positif ≠ edge.

## Ce qui est VALIDÉ et conservé (le vrai actif du projet)
- Chaîne de backtest 100 % automatisée et honnête (`tools/*.ps1`).
- Méthode anti-illusion : OOS strict, ablation par module, jugement en risque fixe, seuils de validation.
- `EA_V5_RESEARCH` (mesure de setups, ne trade jamais).
- Briques techniques propres (structure, sessions, risque+marge, sorties, journal, OnTester robuste).

## Décisions de clôture
1. **Geler** le projet sur la charte de sécurité `docs/CLAUDE_SAFE_FINAL.md` (réel = observation/lecture seule).
2. **Aucun nouveau trader (V8)** tant qu'une hypothèse n'est pas d'abord *mesurée* puis validée.
3. Repartir **uniquement** sur les pistes de `docs/NEXT_EDGE_RESEARCH.md` (changer marché/horizon, plus
   d'historique, comprendre USDJPY/EURJPY, ou déplacer la valeur vers l'exécution/risk).
4. **Protéger le capital** : pas de réel. Le projet a livré sa vérité sans brûler d'argent — c'est le résultat
   le plus important.

## État final en une phrase
On n'a pas trouvé d'edge technique robuste, mais on a construit un **laboratoire fiable et une méthode
honnête** pour tester la prochaine vraie hypothèse — sans jamais risquer de capital réel.
