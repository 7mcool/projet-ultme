# Outils offline COOL (audit long terme) — 7 outils

Mesure honnête du **long terme** à partir de trades réels (CSV), fidèle à CLAUDE.md : ces outils
**mesurent**, ils ne décident rien et ne changent aucun réel. Toute la mathématique long terme vient
d'une **source unique de vérité** — le socle pur, testé, `services/orderflow/orderflow/strategy/longterm.py`
(le même qu'importe le digest live). Les outils ne sont que le câblage CSV → socle → rapport markdown.

## Contrat d'entrée
CSV de trades avec au moins une colonne de R par trade parmi `R_net` / `result_r` / `R` (auto-sélection
de la colonne la **mieux couverte** ; égalité → nette d'abord). Colonnes utilisées selon l'outil :
`symbol`, `entry`, `sl`, `tp`, un prix ou une raison de sortie (`exit_price` / `exit_reasons`),
`entry_time` / `exit_time`. Aucune ligne n'est inventée ; les lignes non exploitables sont sautées.

## Les 7 outils

| # | Outil | Chantier / brèche | Mesure |
|---|-------|-------------------|--------|
| 1 | `decorrelation_b.py` | B6 — flux décorrélés | matrice de corrélation par paire + DD combiné observé vs stress comonotone (corr→1) |
| 2 | `fetch_news_cal.py` | kill-switch news | producteur `NEWS_CAL.csv` (calendrier éco par devise) pour le lecteur `news.py` |
| 3 | `compounding_curve.py` | levier — compounding | balance-FIXE vs equity-COURANTE (fixed-fractional composé), rendement total + DD |
| 4 | `drawdown_report.py` | survie — drawdown | DD max **en R** (additif) et **en %** (équité composée) + pire série de pertes |
| 5 | `cagr_report.py` | objectif — CAGR | taux de croissance annuel composé, rapporté au **temps calendaire réel** des trades |
| 6 | `kelly_sizing.py` | risque dosé | fraction `f*` qui maximise g(f) (Kelly) + demi/quart-Kelly vs le dosage 0.5–1 % de la charte |
| 7 | `closure_discipline.py` | discipline TP/SL | répartition TARGET / STOP / OTHER (via `longterm.classify_close` si prix de sortie, sinon `exit_reasons`) |

Outils 1–2 déjà présents ; 3–7 ajoutés par ce lot (wrappers sur `longterm.py`).

## Usage (exemples)
```bash
python tools/compounding_curve.py reports/smc_bt_trades.csv reports/COMPOUNDING_COOL.md --risk 0.01
python tools/drawdown_report.py   reports/smc_bt_trades.csv reports/DRAWDOWN_COOL.md
python tools/cagr_report.py       reports/smc_bt_trades.csv reports/CAGR_COOL.md
python tools/kelly_sizing.py      reports/smc_bt_trades.csv reports/KELLY_COOL.md --charte 0.01
python tools/closure_discipline.py reports/smc_bt_trades.csv reports/CLOSURE_COOL.md
```
Chaque outil écrit un rapport markdown (défaut : `reports/*_COOL.md`) et une ligne de résumé sur stdout.
Ils importent le socle via `services/orderflow` ajouté au `sys.path` (aucune installation requise).
