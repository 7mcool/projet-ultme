# FORWARD_TEST_DEMO.md — Protocole de forward-test démo (CHoCH H4)

But : vérifier que l'edge **mesuré en backtest** se retrouve **en démo temps réel** (spread, exécution, cadence,
win%, PF), AVANT toute idée de réel. Backtest/démo uniquement, garde-fous intacts, aucun ordre réel.

## 1. Mise en place (à faire dans MT5)
1. **Vider le journal résiduel** : supprimer
   `C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EA_CHOCH_H4_Journal.csv`
   (il contient les lignes des backtests — on veut un journal démo propre).
2. **Balance démo ≥ 1000** (sinon piège des 10 $ : marge insuffisante → 0 trade).
3. Attacher **`EA_CHOCH_H4`** sur **EURUSDm H4** et **USDJPYm H4** (le périmètre validé),
   preset **`EA_CHOCH_H4_validated.set`** (baseline, OB off). AlgoTrading **ON**. PC + MT5 allumés.
4. (Option) Pour tester le filtre OB sur EURUSD en parallèle : 2ᵉ instance EURUSDm avec
   `EA_CHOCH_H4_OB.set` (MagicNumber différent conseillé pour séparer les journaux).

## 2. Benchmark backtest (ce que la démo doit approcher)
| Paire | Win% | PF | DD% | Cadence | Spread modélisé |
|-------|-----:|---:|----:|---------|-----------------|
| EURUSDm | ~56 % | ~1.30 | < 6 | ~1 trade / semaine | testeur (à comparer au réel) |
| USDJPYm | ~58 % | ~1.24 | < 6 | ~1 trade / semaine | testeur (à comparer au réel) |

(Source : `reports/REPORT_CHOCH_H4_COSTED.md`. ~51 trades/an/paire sur 3 ans.)

## 3. Quoi comparer, et QUAND (durée réaliste)
- **Jours 1-3 — spread & exécution** (vérifiable vite, chaque signal logge le spread) :
  le **spread réel Exness** est-il proche du spread modélisé ? Slippage à l'exécution raisonnable ?
  → si le spread réel est nettement plus large, l'edge (déjà étroit) peut être mangé.
- **Semaines 1-3 — cadence** : ~1 signal/semaine/paire attendu. Beaucoup plus/moins = écart de détection.
- **2-3 mois — win% / PF / E[R]** : il faut **N ≥ 20-30 trades/paire** pour comparer sérieusement
  (1 trade/sem → ~12 trades en 3 mois/paire ; patience obligatoire, ne pas conclure sur 3 trades).

## 4. Critères (figés)
- **Cohérent** (la démo confirme le backtest) si : spread réel ≈ modélisé, cadence ≈ benchmark,
  win%/PF dans l'intervalle plausible du backtest (compte tenu du petit N), DD < 15 %.
- **À réviser / NE PAS avancer** si : spread réel ≫ modélisé, ou win%/PF s'effondre nettement,
  ou slippage/exécution dégrade fortement le résultat. → retour mesure, pas de réel.

## 5. Suivi
Lancer à tout moment : `bash tools/forward_demo_stats.sh` → stats live (trades, win%, PF, spread moyen,
sessions, derniers signaux) + rappel du benchmark backtest. Journaliser un point hebdomadaire.

## 6. Sécurité (rappel non négociable)
Démo uniquement. `AllowDemoOnly=true`. Aucun ordre réel. Pas de martingale/grid. Une position, max 3/jour.
Aucun passage VPS/réel avant une démo concluante (cf `CLAUDE.md`, `docs/CLAUDE_SAFE_FINAL.md`).
