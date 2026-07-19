# PROPOSITION_V4A_STRUCTURE — justifiée par l'autopsie

Condition posée : proposer V4A **uniquement si elle corrige les causes réelles** des pertes
(cf `RAPPORT_AUTOPSIE_EDGE.md`). Les causes : **(1) précision directionnelle des entrées ~35 %**
(binding) et **(2) sessions à faible edge** (amplificateur). V4A est légitime car elle attaque
**les deux** — et rien d'autre (pas d'indicateurs retardés en plus, prouvés inutiles).

## Correspondance cause → correctif (pas de fonctionnalité gratuite)

| Cause réelle (autopsie) | Correctif V4A | Pourquoi ça peut marcher |
|-------------------------|---------------|--------------------------|
| (1) Entrées ~35 % win, edge directionnel ~nul | **Entrée sur structure de marché** : BOS/CHoCH + retour dans un order block / FVG frais, avec bougie de rejet | Source de signal **différente** des indicateurs retardés (niveaux où la liquidité réagit), pas une N-ième moyenne mobile |
| (2) Asie / NY-seul / hors-session saignent | **Filtre session** : trader Londres + Overlap Londres/NY uniquement | Effet **robuste 12m ET 3 ans** (38 % vs 26–33 %) ; gain quasi gratuit |
| (déjà OK) Gestion du risque, R réalisé, garde-fous | **Conservés tels quels** | L'autopsie montre que ce n'est pas le problème |

## Spec V4A (minimal, testable)
- **Structure** : swings (réutiliser `FindLastTwoSwingHighs/Lows`, `IsSwingHigh/Low` de EA_V1A). BOS =
  cassure du dernier swing dans le sens de la tendance ; CHoCH = cassure inverse (retournement).
- **Zone d'entrée** : dernier *order block* (dernière bougie opposée avant l'impulsion) ou FVG (gap 3 bougies)
  laissé par l'impulsion qui a fait le BOS. Entrée sur **retour** dans la zone + bougie de rejet.
- **Sens** : uniquement dans le sens du dernier BOS (continuation). Pas de contre-tendance en V4A.
- **Session** : entrées autorisées seulement Londres + Overlap (heures serveur ~7–16). Sinon, pas d'entrée.
- **Sortie** : SL au-delà de l'invalidation (autre côté de l'OB / swing) ; TP au prochain swing de liquidité
  ou 1,5–2R ; option trailing après 1R. Risque adaptatif + garde-fous V1A inchangés.
- **Réutilise** toute l'infra (journal CSV, sessions, lot, sécurité, OnTradeTransaction).

## Critère de réussite (kill-switch, anti-illusion)
V4A n'est gardée que si, **hors-optimisation** :
1. **Win rate > seuil de rentabilité** (≥ ~42 % pour R 1,5) sur 12 mois ET 3 ans ;
2. **Net positif** sur ≥ 2 majeures et stable sur les deux horizons ;
3. Drawdown < 15 %.
Sinon : rejet, sans optimisation pour « forcer » le résultat (on ne sur-ajuste pas du bruit).

## Étapes proposées
1. **(Cheap, 1 build) Confirmer la cause n°2** : EA_AG + filtre session (Londres/Overlap only) → mesurer
   le gain réel. Valide le levier session avant d'investir dans la structure.
2. **Construire V4A_STRUCTURE** (cause n°1) avec le spec ci-dessus + filtre session intégré.
3. Backtest 12 mois → 3 ans → validation hors-optimisation. Décision selon le kill-switch.

## Honnêteté
Même la meilleure session (Londres/Overlap) n'est qu'au **point mort** : le filtre session seul ne crée
pas d'edge, il réduit les pertes. **C'est l'entrée structure qui doit faire le vrai travail sur le win
rate** — et rien ne garantit qu'elle y arrive. V4A est le bon **prochain essai** (il vise les vraies
causes), pas une promesse de réussite. On mesure, on décide.
