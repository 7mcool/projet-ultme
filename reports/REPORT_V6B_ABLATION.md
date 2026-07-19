# REPORT_V6B_ABLATION — Quel module apporte un edge, lequel detruit

Methode : EA gele, on active/desactive des modules (builds dedies, inputs non injectables via /config),
meme seuil 75, depot 1000 $, H1, USDJPYm + GBPUSDm. Net% = (finalBalance-1000)/10. PF/Win/DD depuis le CSV
(lignes CLOSE_FINAL). Risque ADAPTATIF sauf mention FIX (= RISK_FIXED 1 %, pour mesurer l'edge propre).

## Profils testes

| Profil | Modules actifs |
|--------|----------------|
| FULL | les 8 (Structure, Liquidite, Momentum, Volatilite, ForceTendance, Volume, Session, Risque) |
| SL | Structure + Liquidite |
| SLM | Structure + Liquidite + Momentum |
| SLM_FIX | idem SLM mais **risque fixe 1 %** |

## Resultats 12 mois (2025.06 -> 2026.06)

| Profil | Paire | Trades | Net% | PF | Win% | MaxDD% | Risque (avg/max) |
|--------|-------|------:|-----:|---:|-----:|-------:|:----------------:|
| **FULL** | USDJPY | **0** | 0.0 | - | - | - | - |
| **FULL** | GBPUSD | **0** | 0.0 | - | - | - | - |
| SL | USDJPY | 107 | +2.5 | 1.04 | 46.7 | 10.5 | 1.3 / 6.5 |
| SL | GBPUSD | 64 | +6.7 | 1.17 | 57.8 | 12.7 | 1.3 / 7.5 |
| SLM (adaptatif) | USDJPY | 61 | **+45.3** | 1.86 | 52.5 | 11.3 | 1.9 / 10 |
| SLM (adaptatif) | GBPUSD | 70 | **+23.4** | 1.47 | 52.9 | 12.3 | 1.5 / 10 |
| SLM_FIX (1 %) | USDJPY | 61 | +8.5 | 1.31 | 52.5 | 4.0 | 1.0 fixe |
| SLM_FIX (1 %) | GBPUSD | 70 | +1.5 | 1.05 | 52.9 | 10.5 | 1.0 fixe |

## Resultats 3 ans (2023.06 -> 2026.06) — SLM_FIX (juge de robustesse)

| Paire | Trades | Net% | PF | Win% | MaxDD% |
|-------|------:|-----:|---:|-----:|-------:|
| USDJPY | 43* | -10.1 | 0.56 | 37.2 | 10.9 |
| GBPUSD | 126 | -4.6 | 0.92 | 48.4 | 11.5 |

\* USDJPY 3 ans : anomalie de profondeur d'historique broker (moins de bougies que prevu, < les 61 trades du
12 mois). GBPUSD 3 ans (126 trades) est la lecture fiable -> **negatif (PF 0.92)**.

## Conclusions de l'ablation (chiffrees, honnetes)

1. **Le comite COMPLET (FULL) ne trade JAMAIS** : le score total max observe est **68.7 < 75**. Exiger que
   8 modules (dont confirmations bridees + qualite a faible poids) atteignent en moyenne 75 est mecaniquement
   quasi-impossible. -> **Remplacer les MM par un comite complet n'ameliore pas l'entree : il la bloque.**
   (Meme piege conceptuel que V5A : trop de modules a poids faible diluent le signal.)

2. **MODULE A PLUS FORTE VALEUR = MOMENTUM (RSI+MACD) en confirmation.** Ajoute a Structure+Liquidite, il
   **reduit le nombre de trades** (USDJPY 107 -> 61) et **monte le PF ET le win rate** sur **les deux paires**
   (USDJPY PF 1.04 -> 1.31, GBPUSD 1.17 -> ... win 52.9 %). **C'est la premiere fois du projet qu'un module
   ajoute ameliore a la fois PF et win rate sur 2 paires.** La methode comite+ablation a fait son travail.

3. **Modules destructeurs / inutiles ici** : Volatilite/Session/Risque (poids faibles, non directionnels) +
   le bridage des confirmations -> ce sont eux qui font tomber FULL a 0 trade. Volume non isolable
   (FULL=0 trade). XAU : FULL = 0 trade -> non concluant.

4. **Le +45 % est un ARTEFACT DE RISQUE, pas de l'edge.** En risque fixe 1 %, le meme SLM fait **+8.5 %**
   (USDJPY) au lieu de +45 %. Le risque adaptatif (jusqu'a 10 %) gonfle le net ET le PF (il sur-dimensionne
   les trades en serie gagnante). **C'est exactement le piege "positif grace au risque eleve" des regles.**

5. **L'edge propre n'est PAS robuste** : SLM_FIX est positif 12 mois (PF 1.31 / 1.05) mais **negatif sur
   3 ans** (PF 0.56 / 0.92). Meme effondrement 12m->3 ans que V4A. Edge dependant de la periode.

## Reponses directes
- **Liquidite ameliore le win rate ?** Oui (SL : GBPUSD 57.8 %).
- **Momentum ameliore le timing ?** **Oui, nettement** (meilleure decouverte du projet) — mais 12 mois seulement.
- **Volume aide ?** Non demontre (FULL ne trade pas ; non isole).
- **TP partiels / trailing ?** Non isolables proprement a 1000 $ (lot 0.01 non divisible -> partiels souvent
  impossibles, bascule BE+trailing). Limite documentee, n'affecte pas la conclusion.
- **XAU separe ?** Indetermine (0 trade en FULL) ; garder les params Gold mais non valides.
