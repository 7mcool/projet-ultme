# CLAUDE_SAFE_FINAL.md — Charte de sécurité finale (fait autorité)

Document de référence qui fige le projet après le verdict final. En cas de conflit avec une consigne
ponctuelle, **cette charte prime** (sécurité = priorité absolue).

## 1. Pourquoi cette charte
La phase de recherche est terminée. Verdict : **aucune base technique robuste validée** (V1 → V7 rejetées,
détail `reports/PROJECT_CLOSURE_REPORT.md`). Dans ce contexte, autoriser l'exécution d'ordres réels
reviendrait à risquer du capital sur un système dont on a **prouvé** l'absence d'edge. C'est refusé.

## 2. Compte réel — ce qui est permis / interdit

| Action sur compte RÉEL | Statut |
|------------------------|--------|
| Lire prix / spread / conditions broker | ✅ autorisé (lecture seule) |
| Lire les positions existantes | ✅ autorisé (lecture seule) |
| Journaliser des signaux *théoriques* (sans ordre) | ✅ autorisé |
| Comparer backtest / démo / réel | ✅ autorisé |
| `OrderSend` / `Buy` / `Sell` | ⛔ INTERDIT |
| `PositionModify` / `PositionClose` / `PositionClosePartial` | ⛔ INTERDIT |
| Ouvrir / modifier / fermer un ordre réel | ⛔ INTERDIT |
| Désactiver `AllowDemoOnly` ou tout garde-fou | ⛔ INTERDIT |

**Règle technique absolue** : si `ACCOUNT_TRADE_MODE_REAL` est détecté → l'EA ne fait que journaliser ;
`AllowDemoOnly=true` reste compilé dans tous les EA. Le réel sert **uniquement à observer** (comparer
exécution/spread/slippage réels vs backtest), jamais à trader.

## 3. Backtest & démo
- **Backtest** : autorisé, c'est le cœur du laboratoire (chaîne automatisée validée).
- **Démo** : autorisée pour **observation** (forward-test, comparaison), pas comme preuve de rentabilité.
- Risque jugé **toujours en mode fixe** (l'adaptatif gonfle/masque les résultats — leçon V6B).

## 4. Interdits durs (inchangés)
- Pas de trading réel (cf. section 2). Pas de martingale / grid / moyenne à la baisse.
- Une seule position à la fois. Max 3 trades/jour.
- Ne jamais écraser un fichier dans `backups/originals`.
- **Pas de nouveau trader (V8) maintenant** : on ne code plus de robot tant qu'une nouvelle hypothèse n'a
  pas d'abord été *mesurée* (voir `docs/NEXT_EDGE_RESEARCH.md`).

## 5. Critères de validation (la barre avant toute idée de réel)
Une piste n'est « validée » que si **tout** est vrai :
- net positif **et** PF > 1.15 sur **≥ 2 marchés** ;
- positif sur **12 mois ET 3 ans** (idéalement OOS DEV/TEST) ;
- drawdown < 15 % ; nombre de trades suffisant (≥ ~30/période/paire) ;
- **non dépendant du risque élevé** ni d'une **seule paire**.
À ce jour : **aucune piste ne passe.** Donc : démo d'observation au mieux, jamais de réel.

## 6. Ce qui reste vivant (le laboratoire)
- Chaîne backtest auto (`tools/*.ps1`), parsing CSV, classements.
- `EA_V5_RESEARCH` (mesure de setups, ne trade jamais).
- Briques propres (structure/sessions/risque+marge/sorties/journal/OnTester robuste).
- Méthode anti-illusion (OOS strict, ablation, risque fixe).

Ces acquis servent à **tester proprement la prochaine hypothèse** — pas à déployer.
