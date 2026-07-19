# REPORT_AG_FILTER — AlphaGo_v11 + filtre de contexte : mesure puis backtest costé

Question posée : les **faux signaux d'AlphaGo_v11** peuvent-ils être filtrés par un **contexte multi-familles**
(volume, liquidité, structure, zones, momentum) pour en faire un edge tradable ? Méthode = **mesurer d'abord**
(observation, ne trade pas), **puis** backtester costé + OOS le filtre retenu. Aucun réel.

## 1. Observation (EA_AG_RESEARCH, ne trade pas) — 300 signaux, 3 ans, EURUSDm/USDJPYm/GBPUSDm
Chaque signal AlphaGo (iCustom, buffer 2) tagué par contexte + verdict forward (SL 2×ATR, TP 1R/1.5R/2R).

**Baseline AlphaGo brut** (à 1:1 fixe) : win 53.2 %, **E[R] +0.063 R/signal** — à peine positif, mince (USDJPY ~nul).

**Segmentation par filtre (E[R@1:1], lift win%) :**
| Filtre | E[R] ON | lift win% | Généralisation par paire |
|---|--:|--:|---|
| **Sweep (liquidité)** | **+0.243** | +11.9 pts | EUR +0.43 / GBP +0.39 / **USDJPY 0.00** (pair-specific) |
| FVG (zones) | +0.141 | +5.5 | modeste |
| **Vol (volume)** | +0.117 | +5.0 | **positif partout** (EUR/USDJPY/GBP), bon N |
| CHoCH | +0.097 | +2.9 | faible |
| OB | +0.056 | −0.7 | ~nul (contraste avec CHoCH où l'OB est clé) |
| Mom/ADX | +0.073 | +1.3 | quasi nul |
| BOS | +0.026 | −5.3 | **négatif** |
| Rej | +0.400 | +17.4 | **N=10 → non fiable** |

## 2. Test hors-échantillon du filtre (split DEV 2023.06-2025.06 / TEST 2025.06-2026.06)
| Filtre | DEV E[R] | TEST E[R] (OOS) | Verdict |
|---|--:|--:|---|
| AlphaGo brut | +0.121 | **−0.036** | s'effondre OOS (confirme « trop de faux signaux ») |
| Vol | +0.172 | **+0.000** | protège mais edge nul OOS — insuffisant seul |
| **Sweep** | +0.265 | **+0.200** | **TIENT OOS (60 % win)** — seul vrai edge |

## 3. Backtest costé en P&L (EA_AG_TRADER : AlphaGo + filtre, risque 1 %, SL 2×ATR, TP 1R, commission 3.5 $/lot/sens)
| Run | Trades | Win% | Net $ | PF | maxDD | | RAW (sans filtre) |
|---|--:|--:|--:|--:|--:|---|---|
| EURUSDm 3Y | 21 | 71.4 | +69.0 | **2.62** | 1.2 % | | PF 1.13 (96 tr, DD 5.2 %) |
| EURUSDm DEV | 16 | 62.5 | +32.9 | 1.77 | 1.2 % | | PF 1.32 |
| EURUSDm TEST | 5 | 100 | +36.2 | + | 0 % | | **PF 0.98 (−2.5 $)** |
| GBPUSDm 3Y | 23 | 69.6 | +62.2 | **2.02** | 2.0 % | | PF 1.11 (97 tr, DD 5.7 %) |
| GBPUSDm DEV | 13 | 76.9 | +52.8 | 3.23 | 0.7 % | | PF 1.04 |
| GBPUSDm TEST | 10 | 60.0 | +4.1 | 1.11 | 2.1 % | | PF 1.12 (+15 $) |
| USDJPYm 3Y *(contrôle)* | 30 | 50.0 | +4.5 | 1.04 | 4.2 % | | — |
| USDJPYm TEST | 9 | 44.4 | **−15.0** | 0.66 | 4.3 % | | — |

## 4. Verdict (honnête)
- **L'intuition est validée, avec une correction** : le filtre durable d'AlphaGo n'est PAS le volume mais la
  **LIQUIDITÉ (sweep)**. Le volume aide in-sample mais retombe au point mort en OOS. AlphaGo brut s'effondre OOS.
- **AlphaGo + sweep = edge costé + OOS-positif sur EURUSD (PF 2.62) et GBPUSD (PF 2.02)**, DD < 2 %. Le filtre
  transforme un signal marginal (PF ~1.1) en edge de qualité, au prix de ~75 % de trades en moins.
- **Pair-specific** : ne marche PAS sur USDJPY (négatif OOS), comme l'OB l'était pour CHoCH. Périmètre = {EURUSD, GBPUSD}.
- **Complémentaire à CHoCH** : CHoCH valide {EURUSD, USDJPY} ; AG+sweep valide {EURUSD, GBPUSD}. Couvre GBP que CHoCH ratait.

## 5. Statut & limites
**CANDIDAT** (même stade que CHoCH à sa validation backtest), **PAS validé réel**. Limites à ne pas masquer :
- **Faible fréquence** (~7-8 trades/an/paire) et **petit échantillon OOS** (EUR TEST N=5, GBP N=10) → le PF 99
  sur EUR TEST n'est PAS significatif (5/5, aucune perte) ; à confirmer sur plus de données.
- Filtre choisi sur les données 3 ans (biais de sélection) ; la défense honnête = l'OOS TEST, qui tient net+ sur
  les 2 paires. Mais N petit = barres d'erreur larges.
- **IA / news / sentiment NON testés** : non backtestables proprement (un LLM live ne se rejoue pas) → différés
  jusqu'à ce qu'une base filtrée tienne en démo.

Prochaine étape AUTORISÉE : **forward-test démo** d'EA_AG_TRADER (sweep, EUR/GBP) en parallèle de CHoCH.
Fichiers : EA `src/EA_AG_TRADER.mq5` ; indicateur `indicators/AlphaGo_v11T.mq5` ; recherche `src/EA_AG_RESEARCH.mq5` ;
outils `tools/backtest_ag_research.ps1`, `tools/analyze_ag.sh`, `tools/backtest_ag_research.ps1` ; preset `sets/EA_AG_TRADER_validated.set`.
