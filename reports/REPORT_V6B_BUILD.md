# REPORT_V6B_BUILD — Comite de signaux multi-familles

`src/EA_V6B_SIGNAL_COMMITTEE.mq5` — **compile 0 erreur** (ex5 ~83 Ko). Backtest/demo uniquement, compte reel
BLOQUE, pas de martingale/grid, 1 position, max 3 trades/jour. `sets/EA_V6B_default.set` (profil FULL).

## Principe : 8 modules votent (-100..+100), moyenne ponderee, seuil +/-75
**Les moyennes mobiles ne declenchent JAMAIS l'entree** : elles n'entrent que dans le module Force de
tendance comme *contexte*. L'entree nait de l'accord du comite.

| Module | Poids | Role | Plage |
|--------|------:|------|-------|
| Structure | 0.22 | BOS/CHoCH + retest + rejet | directionnel fort |
| Liquidite | 0.20 | sweep + retour + OB/FVG + rejet | directionnel fort |
| Momentum (RSI+MACD) | 0.12 | confirme (cap +/-60, ne declenche pas seul) | confirmation |
| Force de tendance (ADX+EMA contexte) | 0.13 | tendance/range, EMA = contexte | directionnel modere |
| Volume (tick volume) | 0.08 | confirme la bougie (cap +/-50) | confirmation |
| Volatilite (ATR) | 0.10 | non directionnel ; sert au regime/veto DANGER | gate |
| Session | 0.07 | qualite (London/Overlap +) dans le sens provisoire | qualite |
| Risque/Qualite | 0.08 | spread/ATR ok dans le sens provisoire | qualite |

`TotalScore = somme(poids_i x score_i) / somme(poids actifs)` (renormalise selon l'ablation).
Entree **BUY si Total >= +75**, **SELL si Total <= -75**, sinon rien. Direction provisoire = signe de la
somme des modules directionnels ; session/risque renforcent dans ce sens (ou penalisent si conditions mauvaises).

## Regime + veto DANGER
ATR vs moyenne ATR (`ATR_AnomalyMult`), grande bougie (`BigCandleATR`), spread -> **DANGER => aucun trade**.
Sinon TREND (ADX>=20) / RANGE (ADX<=18) / NEUTRAL. Le regime pilote le multiplicateur de trailing.

## Mode ABLATION (le coeur scientifique)
Inputs `UseStructure/UseLiquidity/UseMomentum/UseVolatility/UseTrendStrength/UseVolume/UseSessionScore/
UseRiskQuality`. En desactivant un module, son poids est retire et le total renormalise. Builds de test
prevus (defaults flippes, car les inputs ne sont pas injectables via /config) : FULL, NO_MOMENTUM, NO_VOLUME,
NO_LIQUIDITY, STRUCTURE_LIQUIDITY_ONLY, PRICE_ACTION_ONLY, (MOMENTUM_ONLY = diagnostic seulement).
But : **mesurer quel bloc aide et quel bloc detruit** — au lieu de deviner.

## Money management
RiskManager FIXED / ADAPTIVE / STRESS. Lot via `OrderCalcProfit` (perte/lot reelle) + **verification marge
via `OrderCalcMargin`** (refus si marge insuffisante). Respect min/max/step. `LOT_OR_MARGIN` journalise si
impossible. Or : SL plus large (`Gold_SL_ATR_Mult`) + risque reduit (`Gold_RiskFactor`). Mode STRESS = risque
fixe eleve (le sweep 1/2/5/10/20 % se fait via builds dedies, inputs non injectables).

## Sortie etagee
SL = invalidation (`SL_ATR_Multiplier` x ATR, ou Gold). TP1 1R (cloture 30 % + BE avec buffer spread),
TP2 2R (cloture 40 %), TP3 runner (trailing ATR, multiplicateur **selon regime** : Trend 3.0 / Liquidity 2.0 /
Range 1.0 / Gold 3.5). Switchs `UseStagedExit/UsePartialTP/UseBreakEven/UseTrailingATR` pour tester l'apport
de chaque mecanisme. **Limite documentee** : a petit capital le lot=0.01 n'est pas divisible -> partiels
impossibles, bascule sur BE+trailing seuls (lignes PARTIAL_TPx a profit 0, net autoritaire = balance testeur).

## Journal CSV (`EA_V6B_Journal.csv`, 44 colonnes)
Tous les scores de modules + TotalScore, regime, flags PA (BOS/CHoCH/sweep/OB/FVG/retest/rejet), indicateurs,
lot/risque reel/marge, SL/TP1/TP2/TP3, TP touches, BE/trailing, profit final, R final, exit reason. Chaque
candidat (entree OU refus avec raison) est journalise.

## Hypothese
Remplacer « une strategie forcee » par un **comite pondere** + ablation doit dire, chiffres a l'appui, quel
signal d'entree apporte un edge. On ne garde V6B que si edge reel (PF>1.15, positif 12m ET 3 ans, >=2 marches,
pas dependant du risque eleve). Phase 1 (USDJPY/GBPUSD/XAU 12 mois) decide si on continue.
