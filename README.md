# PROJET_ULTME

> **Direction actuelle (2026-10-03)** : le moteur actif est
> [`services/ai-trading-lab`](services/ai-trading-lab/README.md), une IA cognitive
> locale a appels d'outils. Le modele observe MT5 et les graphiques, recherche sur
> Internet, invente et teste ses propres hypotheses, consulte des agents
> specialises et conserve des lecons durables. Le code ne choisit plus une
> strategie predefinie; il fournit les outils et les limites de risque. Le mode
> par defaut est `research`, sans ordre. Les sections ci-dessous documentent
> l'ancien laboratoire EA et sont conservees comme historique experimental.

## Ancien laboratoire EA

# MT5_AI_TRADING_V1 — Laboratoire de recherche de stratégies MT5

Point d'entrée du projet. Objectif : trouver/construire une base EA rentable et **robuste** en backtest,
à risque maîtrisé, avant toute démo. Cadre : Forex majeures + or, H1, compte démo Exness, **compte réel
bloqué**. Vision long terme : un laboratoire autonome (cf `docs/ROADMAP_VERSIONS.md`).

## État actuel (2026-06-16)
**Phase de recherche « indicateurs » terminée. Aucune base avec edge robuste trouvée** — résultat honnête
et utile (on ne déploie pas de système perdant). Le **laboratoire automatisé** est opérationnel.
→ Prochaine orientation choisie : **V4/V5 structure & liquidité** (price action réelle).

Verdict détaillé : `reports/SYNTHESE_V1_V2.md` · comparatif : `reports/REPORT_COMPARE_V1A_V1B.md` ·
classement chiffré : `reports/CLASSEMENT.md`.

## Le laboratoire (chaîne 100 % automatisée, PowerShell + MetaEditor CLI + .ini du Strategy Tester)
```powershell
# Tout : compile + suite de backtests + classement
powershell -ExecutionPolicy Bypass -File tools\auto_backtest.ps1 `
  -Symbols "EURUSDm,GBPUSDm,USDJPYm" -Deposits "1000" `
  -FromDate 2025.06.01 -ToDate 2026.06.01 -Reopen

# Briques individuelles :
tools\compile.ps1   -Source "src\EA_AG.mq5"                 # compile un EA (0 erreur attendu)
tools\run_suite.ps1 -Expert "EA_AG.ex5" -JournalName "EA_AG_Journal.csv" `
                    -Symbols "EURUSDm,GBPUSDm" -Periods "2023.06.01:2026.06.01" -Deposits "1000" -Reopen
tools\rank_results.ps1                                      # -> reports\CLASSEMENT.md + classement.csv
```
Détails & pièges : `docs/AUTOMATION_BACKTEST.md`, `docs/ENV_MT5.md`, `docs/BACKTEST_GUI_REQUIRED.md`.

### Pièges techniques clés (à connaître avant de relancer)
- **Symboles Exness suffixés `m`** : `EURUSDm`, `GBPUSDm`, `XAUUSDm`… (un mauvais nom = `symbol not exist`).
- **Inputs EA NON injectables via /config** → pour varier un paramètre, on recompile un build dédié.
- **À 10 $ : 0 trade** (marge micro-lot ≈ 11,66 $ > equity) → évaluation à dépôt 1000 $.
- **Métriques depuis le journal CSV** de l'EA (pas d'export HTML en headless). Parsing par index, UTF-16.
- **Scripts PowerShell en ASCII pur** ; listes passées en chaînes CSV (pas tableaux).
- **iCustom d'indicateurs à sous-indicateurs imbriqués = inutilisable en tester** → porter la logique en natif.

## Manifeste des builds (`src/`)
| Build | Logique | Verdict |
|-------|---------|---------|
| `EA_V1A` | EMA200 + structure swings + ATR, scoring/100 | base de référence — négatif |
| `EA_V1A_RR3` | V1A avec TP 3R | breakeven au mieux |
| `EA_V1B` | V1A + ADX + tendance H4 + trailing | pire (trailing nuit) |
| `EA_V2` | Fusion 8 indicateurs MT5 + scoring | négatif |
| `EA_TREND` | H4, TP 4R, trailing large | négatif |
| `EA_V3` / `_HTF` / `_LOOSE` / `_T` | AlphaGo via iCustom | **inutilisable** (0 trade en tester) |
| `EA_AG` | **Logique AlphaGo portée en natif** | meilleure famille, mais pas robuste (3 ans négatif) |
| `Prep_MarketWatch_V1` | Script : ajoute symboles MW + vérifie prix/bougies | utilitaire |

Indicateur : `indicators/AlphaGo_v11T.mq5` (copie tester-friendly d'AlphaGo_v11 ; l'original reste dans
`backups/originals/`). Tous les builds sont déployés+compilés dans le terminal Exness via `compile.ps1`.

## Organisation
- `src/` EA · `indicators/` indicateurs · `tools/` scripts labo · `sets/` paramètres
- `reports/` rapports & classement · `logs/runs/` journaux CSV par backtest · `docs/` documentation
- `backups/originals/` sources d'origine (NE PAS écraser)

## Pour continuer (V4/V5)
Voir `docs/ROADMAP_VERSIONS.md`. Principe : price action réelle (structure BOS/CHoCH, order blocks, FVG,
liquidité), testée avec **la même rigueur** (backtest multi-périodes + validation hors-optimisation).
Aucune brique V2-avancée/IA/n8n avant une base validée. Mesurer avant d'ajouter.
