# AUTOMATION_BACKTEST.md — Système de backtest automatisé MT5 Exness

Chaîne 100 % automatisée : **compiler → backtester → lire → comparer → classer**, sans clic manuel,
sans ordre réel. Tout en PowerShell + MetaEditor CLI + fichiers `.ini` du Strategy Tester.

## Scripts (dossier `tools/`)
| Script | Rôle |
|--------|------|
| `compile.ps1` | Compile `src\EA_V1A.mq5` via MetaEditor CLI, parse le log, code retour 0 si 0 erreur. |
| `run_suite.ps1` | Ferme le terminal, enchaîne les backtests headless (`/config`), isole le journal CSV de chaque run, rouvre le terminal. |
| `rank_results.ps1` | Lit les journaux CSV des runs, calcule les métriques, génère `reports\CLASSEMENT.md` + `reports\classement.csv`. |
| `auto_backtest.ps1` | Orchestrateur maître : compile → run_suite → rank. |

## Lancer tout
```powershell
powershell -ExecutionPolicy Bypass -File tools\auto_backtest.ps1 `
  -Symbols "EURUSDm,GBPUSDm,USDJPYm" -Deposits "1000,10" `
  -FromDate 2026.03.01 -ToDate 2026.06.01 -Reopen
```
Listes **séparées par virgules** (chaînes), pas de tableaux (robustesse d'appel CLI).

## Comment ça marche (faits techniques validés)
- **Symboles Exness suffixés `m`** : `EURUSDm`, `GBPUSDm`, `USDJPYm`, `XAUUSDm`. Un mauvais nom →
  `symbol not exist` (c'était la cause des premiers échecs).
- **Headless** : MT5 ignore `/config` si une instance tourne → `run_suite.ps1` ferme le terminal,
  attend la fin de chaque test (le process se termine via `ShutdownTerminal=1`), puis le rouvre.
- **Pas d'export HTML en headless** : on n'en dépend pas. Les métriques viennent du **journal CSV**
  de l'EA (`Common\Files\EA_V1A_Journal.csv`), plus riche (session, raison, risque). Le journal est
  **roté** avant chaque run et copié dans `logs\runs\<tag>.csv`.
- **Le levier du `.ini` est ignoré** par le testeur (il applique la marge réelle du symbole).
- **Paramètres EA** : non injectables via `/config` → ils restent aux valeurs compilées par défaut
  (déjà conformes au cadre). Le **dépôt**, le symbole, la période sont pilotés par `[Tester]`.

## ⚠️ Contrainte capital 10 $ (prouvée empiriquement)
À 10 $, la marge d'1 micro-lot (0,01) EURUSD ≈ **11,66 $ > equity** → `not enough money` /
`LOT_TOO_SMALL` → **0 trade**. On ne peut donc pas évaluer la stratégie à 10 $.
→ On **évalue la stratégie à un dépôt réaliste** (≥ 500–1000 $) et on garde une ligne 10 $ pour
documenter la faisabilité. (Voir `REGLES_V1.md` et `mt5-v1-constraints`.)

## Métriques produites (`reports/CLASSEMENT.md`)
Par run : Trades, Win %, Net, Net %, Profit Factor, Max Drawdown %, entrées par session, raison de
blocage dominante. Tri : rendement % ↓, puis PF ↓, puis DD ↑.

## Sécurité
- Aucun ordre réel : l'EA bloque le réel hors testeur (`AllowDemoOnly`), pas de martingale/grid.
- Le MCP `metatrader-demo` (compte démo) sert uniquement à la **lecture** (prix, bougies, symboles) ;
  aucun `place_market_order` n'est utilisé par l'automatisation.

## Étapes suivantes possibles
- Walk-forward : périodes multiples (3 mois / 12 mois / longue) via plusieurs appels `run_suite`.
- Injection des paramètres EA : passer par un build dédié ou un lecteur de `.set` interne à l'EA
  (les inputs ne sont pas réglables via `/config`).
