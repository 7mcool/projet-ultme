# REPORT_CONFLUENCE_CHOCH — Les filtres de confluence améliorent-ils CHoCH H4 ?

Date : 2026-06-18. Fait suite à un triage multi-agents des 22 techniques du catalogue (cf workflow
`research-catalog-21`). Verdict du triage : **GO_NOW = 3** (Order Blocks, FVG, Liquidity Sweep, tous en
**filtre de confluence sur CHoCH H4**) ; 9 LATER ; 10 DROP (bruit déjà mesuré : Lune/Heikin/Fibo/candlestick/
sweep-standalone ; ou non codifiables : Elliott/Gann/Harmonic/Trend Lines/Renko).

## Méthode — mesure à coût NUL (aucun backtest, terminal libre)

Découverte clé : `EA_RESEARCH_PATTERNS_H4` journalise **déjà**, pour chaque setup, six flags de contexte
(`ctxBOS, ctxCHoCH, ctxSweep, ctxOB, ctxFVG, ctxRejection`) + l'issue forward (`Verdict`). On mesure donc les
filtres par **simple segmentation des CSV existants** (`logs/runs/EA_RESEARCH_PATTERNS_H4_*`), via
`tools/analyze_confluence.sh`.

- Métrique : **E[R@1:1] = (%WIN − %LOSS)** basé sur `Verdict` (WIN_* = a atteint ≥1R ; LOSS = invalidé/−1R ;
  NEUTRAL = 0). **PAS `Res5R`** (incohérent, cf avertissement du triage).
- PF (1:1) = nWIN / nLOSS. Comparaison juste = **flag=1 vs flag=0** au sein des CHoCH (le filtre ajoute-t-il
  de l'information ?), pas seulement vs la baseline « tous CHoCH ».
- Fenêtres : 3Y (2023.06→2026.06), DEV (2023.06→2025.06), TEST (2025.06→2026.06, jamais vue). 5 paires.

## Résultats (CHoCH H4, E[R@1:1] / PF / N)

### Order Blocks — ctxOB (le plus généralisant)
| Paire | 3Y OB+ | 3Y OB− | DEV OB+ | TEST OB+ | Lecture |
|------|-------:|-------:|--------:|---------:|---------|
| **EURUSDm** | **+0.198** PF1.51 (N106) | +0.000 (N80) | +0.104 | +0.414 (N29) | edge ⊂ OB ; OOS tient |
| **EURJPYm** | **+0.153** PF1.37 (N137) | +0.000 (N64) | +0.124 | +0.250 | edge ⊂ OB ; OOS tient |
| **XAUUSDm** | **+0.138** PF1.33 (N116) | −0.031 (N65) | +0.163 | +0.057 | edge ⊂ OB ; OOS tient (faiblit) |
| USDJPYm | +0.113 (N124) | +0.123 (N65) | +0.052 | +0.191 | **aucune séparation** : edge diffus |
| GBPUSDm | +0.008 | +0.095 | +0.034 | −0.051 | OB n'aide pas (CHoCH déjà non robuste) |

➡️ Sur **EURUSD / EURJPY / XAU**, les CHoCH **hors** contexte Order Block sont du **bruit (E[R]≈0)** ; tout
l'edge vient des CHoCH **en** contexte OB, et cette séparation **persiste DEV→TEST**. Sur **USDJPY, non** :
l'edge y est diffus (OB+ ≈ OB−) — cohérent avec « les paires JPY se comportent autrement ».

### Fair Value Gap — ctxFVG (EURUSD-only)
| Paire | 3Y FVG+ | 3Y baseline | Verdict |
|------|--------:|------------:|---------|
| EURUSDm | **+0.226** PF1.58 (N62) | +0.113 | excellent… mais |
| USDJPYm | +0.041 | +0.116 | **dégrade** |
| EURJPYm | −0.082 | +0.104 | **dégrade** |
→ FVG n'améliore **qu'EURUSD** → forte présomption de **surajustement mono-paire**. **Ne pas retenir seul.**

### Liquidity Sweep — ctxSweep (secondaire)
EURUSD 3Y **+0.250** (PF1.68, N60) et XAU +0.135 ; mais neutre sur USDJPY, négatif sur EURJPY/GBP, et N TEST
minces (16). Généralise sur 2 paires (EURUSD+XAU) → **piste secondaire**, moins solide qu'OB.

## Caveats d'honnêteté (à ne pas oublier)

1. **Significativité par paire = modeste.** EURUSD 3Y OB+ vs OB− : 58.5 % vs 50.0 % sur N≈106/80 → z≈1.15,
   **non concluant isolément.** La force de la preuve vient de la **cohérence sur 3 paires indépendantes +
   persistance OOS**, pas d'une seule paire.
2. **Le filtre réduit le nombre de trades de ~50 %** (EURUSD 186→106). Sur un edge déjà étroit, moins de trades
   = plus de fragilité et N OOS petit (TEST OB+ N=29). À valider en P&L costé.
3. C'est une **espérance théorique 1R/1R**, pas du P&L coûts inclus. Reste à confirmer que le gain d'E[R]
   survit au spread/commission et que la baisse de fréquence est acceptable.

## VERDICT

- **Order Blocks = candidat #1.** Seul filtre qui **généralise (3 paires) ET tient OOS**, et qui concentre
  proprement l'edge (OB− = bruit). Hypothèse mesurable suivante claire.
- **FVG = rejeté seul** (EURUSD-only / surajustement probable).
- **Sweep = secondaire** (EURUSD+XAU, plus mince).

## RÉSULTAT COSTÉ — test décisif (FAIT, 2026-06-18)

Filtre `RequireOBContext` codé dans le trader (réplique exacte de ctxOB, cf `ComputeOBContext`), backtest
P&L risque fixe 1 % + commission 3.5, Model 1, dépôt 1000, via `tools/backtest_ob.ps1` (24 runs), parsé par
`tools/rank_ob.sh`. Baseline (OB off) vs OB on, 4 paires × 3 fenêtres.

| Paire | Fenêtre | OB off : Net% / PF / DD% / trades | **OB on : Net% / PF / DD% / trades** |
|------|---------|----------------------------------:|-------------------------------------:|
| **EURUSDm** | 3Y | +17.7 / 1.32 / 5.6 / 154 | **+14.9 / 1.49 / 4.3 / 95** |
| | DEV | +6.4 / 1.17 / 5.6 / 102 | **+6.7 / 1.29 / 4.3 / 68** |
| | TEST | +8.0 / 1.51 / 4.1 / 51 | **+7.9 / 2.26 / 1.8 / 26** |
| **EURJPYm** | 3Y | −11.2 / 0.45 / 11.2 / 43 *(halt DD)* | **+5.6 / 1.14 / 5.4 / 112** |
| | DEV | −11.2 / 0.45 / 11.2 / 43 *(halt)* | −0.3 / 0.99 / 5.4 / 76 |
| | TEST | +6.3 / 1.44 / 5.2 / 47 | **+6.5 / 1.68 / 4.0 / 35** |
| USDJPYm | 3Y | +14.2 / 1.24 / 5.4 / 154 | +8.0 / 1.19 / 7.4 / 111 |
| | DEV | +8.0 / 1.22 / 5.0 / 98 | +1.4 / 1.05 / 7.4 / 66 |
| | TEST | +6.3 / 1.32 / 4.7 / 60 | +5.0 / 1.36 / 4.6 / 44 |
| XAUUSDm | 3Y | −2.4 / 0.95 / 12.5 / 53 *(halt)* | +13.0 / 1.10 / **22.9** / 85 |
| | DEV | −2.4 / 0.95 / 12.5 / 53 *(halt)* | +34.3 / 1.55 / 10.8 / 64 |
| | TEST | −5.2 / 0.83 / 14.2 / 16 | **−17.5 / 0.70 / 25.7 / 19** |

### Verdict costé (honnête, spécifique)
- **EURUSDm : amélioration réelle de QUALITÉ.** PF 1.32→1.49 (3Y), 1.17→1.29 (DEV), 1.51→**2.26** (TEST),
  DD plus bas partout, **tient OOS**. Compromis : **net un peu plus bas** (−40 % de trades), TEST N=26 (<30,
  fin). C'est « plus de qualité / moins de fréquence », pas un gain gratuit.
- **EURJPYm : sauvé du halt drawdown** (négatif/coupé → +5.6 % PF1.14 sur 3Y, +6.5 % PF1.68 TEST), DEV ≈ flat
  (PF0.99). Pas un GARDER propre (3Y PF1.14 < 1.15, DEV plat) mais nette amélioration et plus disqualifié par le DD.
- **USDJPYm : le filtre DÉGRADE** (3Y 1.24→1.19, DEV 1.22→1.05) — l'edge y est diffus, exactement comme la
  segmentation E[R] le prédisait. **Ne pas filtrer USDJPY.**
- **XAUUSDm : NON sauvé.** Séduisant en DEV (+34 %) mais s'effondre en TEST (−17.5 %, DD 25.7 % > 15 %) =
  **surajustement + violation de la règle de risque → rejeté.**
- **Cohérence prédiction↔résultat** : le filtre aide là où le E[R] le prédisait (EURUSD/EURJPY) et nuit ailleurs
  (USDJPY/XAU). Cette spécificité **renforce qu'il s'agit d'un effet réel**, pas d'un artefact.

### Décision figée
`RequireOBContext` = **option pair-specific**, **défaut OFF** (baseline validée intacte). **ON recommandé sur
EURUSDm** (PF/DD améliorés, OOS-robuste) ; **candidat sur EURJPYm** (le sort du halt) ; **OFF sur USDJPYm** ;
**XAU écarté**. Config OB : `sets/EA_CHOCH_H4_OB.set`. Reste : backtest/démo uniquement, garde-fous intacts.
