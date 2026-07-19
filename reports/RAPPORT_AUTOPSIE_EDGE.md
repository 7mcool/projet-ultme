# RAPPORT_AUTOPSIE_EDGE — Pourquoi les pertes (analyse trade-par-trade)

Source : journaux CSV de `logs/runs/` (sorties = lignes `CLOSE` avec ProfitClosed + ExitReason + Session).
Méthode : agrégation des trades réels, pas des moyennes de surface. Dépôt 1000 $, 12 mois (+ 3 ans).

## 1. Le fait central : win rate ~35 %, structurellement sous le seuil

| EA | Trades | Win % | R réalisé (gainMoy/perteMoy) | Win seuil rentab. | Écart | Sorties |
|----|------:|------:|-----------------------------:|------------------:|------:|---------|
| V1A | 276 | 36.2 | 1.33 | 43 % | **-7 pts** | 64 % SL / 36 % TP |
| V2 (fusion) | 888 | 35.7 | 1.40 | 42 % | **-6 pts** | 64 % SL / 36 % TP |
| EA_AG (AlphaGo) | 1361 | 35.4 | 1.60 | 38.5 % | **-3 pts** | 100 % stop (trailing) |

**Le même win rate ~35–36 % revient quelle que soit la logique d'entrée** (structure, fusion
d'indicateurs, price-action AlphaGo). Le seuil de rentabilité (= 1/(1+R)) n'est jamais atteint.
→ **Cause racine n°1 : les entrées n'ont pas de pouvoir directionnel suffisant.** Elles valent à peine
mieux que l'aléatoire ; les coûts (spread × fréquence) finissent le travail.

## 2. Ce qui n'est PAS la cause (à ne pas « corriger »)
- **Gestion du risque** : R réalisé 1,3–1,6 (sain), drawdown borné ~10 % (garde-fous OK).
- **R:R / sorties** : V1A/V2 atteignent le TP dans 36 % des cas avec un gain moyen > perte moyenne ; le
  problème n'est pas « les TP trop loin » ni « les SL trop serrés ». EA_AG laisse courir (R 1,6).
- Monter le R (RR3, EA_TREND 4R) baisse encore le win rate sans gagner → confirme que le levier R est saturé.

## 3. Cause robuste n°2 : les sessions de faible qualité amplifient les pertes (EA_AG)

| Session | 12 mois (net / win) | 3 ans (net / win) |
|---------|--------------------:|------------------:|
| **Overlap Londres/NY** | -4.96 / 38 % | -30.92 / 38 % |
| **London** | -48.60 / 36 % | -13.55 / 38 % |
| NewYork (seul) | -117.08 / 33 % | -82.38 / 32 % |
| Asia | -118.52 / 32 % | -45.50 / **26 %** |
| OffSession | -59.13 / 33 % | -32.55 / 37 % |

**Robuste sur les deux horizons** : Londres + Overlap ~38 % win (le moins négatif) ; Asie + NY-seul +
hors-session concentrent l'essentiel des pertes (win 26–33 %). Filtrer ces sessions retire une grande
part de la perte — **mais Londres/Overlap reste seulement au point mort (38 % ≈ seuil)**, pas gagnant.

## 4. Conclusion de l'autopsie
Deux causes réelles, hiérarchisées :
1. **(Binding) Précision directionnelle des entrées trop faible (~35 % vs ~40 %+ requis).** C'est LE problème.
2. **(Amplificateur) Trading de sessions à faible edge** (Asie, NY-seul, hors-session) : ~la moitié des pertes.

Ce qui marche déjà et doit être conservé : gestion du risque, garde-fous, R réalisé, chaîne de test.

## 5. Critère pour qu'une V4 soit justifiée
Une nouvelle version n'est légitime que si elle **attaque la cause n°1** (faire monter le win rate
au-dessus du seuil) — et de préférence aussi la cause n°2 (filtre session). Ajouter encore des
indicateurs retardés = inutile (prouvé). Il faut une **source d'edge directionnel différente**
(structure de marché / liquidité), validée sur 12 mois ET 3 ans, hors-optimisation.
