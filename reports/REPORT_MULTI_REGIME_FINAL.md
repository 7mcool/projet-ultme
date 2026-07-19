# REPORT_MULTI_REGIME_FINAL — Phase multi-regime (V7)

`src/EA_V7_MULTI_REGIME_LAB.mq5` (+ `src/EA_V7_LIQ.mq5` = liquidite isolee). Compile 0 erreur. Routeur de
regime -> un module par regime (Trend / Range / Liquidite / Breakout) + DANGER = no trade ; ablation par
module ; risque FIXE 1 % ; sorties simples SL + TP 2R ; H1 ; 5 paires ; 12 mois + 3 ans ; depot 1000 $.

## 1) V7 FULL (tous modules) : negatif partout
| Paire | 12 mois Net% | 3 ans Net% |
|-------|-------------:|-----------:|
| USDJPYm | -6.52 | -5.29 |
| GBPUSDm | -6.88 | -7.29 |
| XAUUSDm | -0.69 | -12.44 |
| EURJPYm | -11.59 | -3.52 |
| GBPJPYm | -11.32 | -7.61 |

Aucune paire positive. Le blend complet perd partout.

## 2) Decomposition PAR REGIME (trades etiquetes, aggrege sur 5 paires)
| Regime | Trades | PF 12m | PF 3 ans | Lecture |
|--------|------:|-------:|---------:|---------|
| **BREAKOUT** | 322 | 0.77 | **0.57** | **destructeur** (cassure+volume = perd lourd) |
| **LIQUIDITE** | 378 | 0.95 | **1.16** | seul a porter un signal positif (mince) |
| TREND | 20 | 0.92 | 0.23 | echantillon negligeable, negatif |
| RANGE | 0 | - | - | **n'a jamais declenche** (conditions trop strictes) |

-> **Reponse "quel regime a un edge" : aucun de maniere robuste ; seul LIQUIDITE a un biais positif faible.
Le BREAKOUT detruit le resultat. TREND/RANGE n'apportent rien.** Le multi-regime, en melangeant, **dilue le
seul signal utile (liquidite) avec du bruit destructeur (breakout)**.

## 3) LIQUIDITE isolee (build propre EA_V7_LIQ) — le meilleur cas possible
| Paire | 12m Net/PF/DD | 3 ans Net/PF/DD | Positif 12m ET 3 ans ? |
|-------|--------------:|----------------:|:----------------------:|
| **USDJPYm** | +1.77 / **1.02** / 12.4 % | +25.23 / **1.12** / 14.1 % | OUI mais PF < 1.15 |
| EURJPYm | -11.10 / 0.51 / 11.1 % | +18.58 / 1.10 / 14.3 % | NON (12m negatif) |
| GBPUSDm | -7.77 / 0.84 | -6.88 / 0.80 | NON |
| GBPJPYm | -9.49 / 0.91 | -9.01 / 0.61 | NON |
| XAUUSDm | -13.69 / 0 (4 tr) | -11.06 / 0.61 | NON |

- **Un seul marche positif sur 12 mois ET 3 ans = USDJPY**, mais **PF 1.02 / 1.12 < 1.15** (sous le seuil) et
  **DD ~14 %** (au bord de la limite 15 %).
- EURJPY explose sur 3 ans (+18.6 %) mais est **negatif sur 12 mois** (-11 %) -> pas robuste.
- **ZERO marche** ne remplit « positif 12m ET 3 ans **avec PF > 1.15** ». Le critere GARDER n'est pas atteint.

## VERDICT PHASE MULTI-REGIME : **REJETER**
Le multi-regime ne sauve pas la piste. Decomposition : seul le module **Liquidite** a un biais positif, mais
isole et propre il ne donne **qu'un seul marche (USDJPY) positif sur les deux periodes, avec un PF < 1.15** et
un DD frolant 15 %. **C'est, encore, le phenomene mono-paire** (USDJPY ici, EURJPY/USDCHF ailleurs) — jamais
>= 2 marches solides. Breakout = destructeur, Trend/Range = sans valeur.

## Reponses aux questions de la phase
1. **Quel regime a un edge ?** Aucun de robuste. Liquidite = seul biais positif (PF 1.16 agg 3 ans), mais
   non generalisable (1 paire en propre).
2. **Quel regime detruit ?** **Breakout** (PF 0.57 sur 3 ans), nettement.
3. **Multi-regime > strategie unique ?** Non : melanger ajoute le bruit destructeur du breakout au signal
   liquidite. La liquidite **seule** fait mieux que le blend — mais reste mono-paire.
4. **Forex vs Gold ?** XAU : negatif partout, peu de trades -> pas de module gold viable ici.

## Conclusion combinee (Phase C + Multi-regime)
Les **deux** phases finales ont echoue. Conformement a la regle (« si les deux echouent, arreter cette piste
technique et recommander une nouvelle approche ») -> voir `FINAL_DECISION.md` et `ROADMAP_AFTER_DECISION.md`.
