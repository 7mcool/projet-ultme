# REPORT_V5A_SYNERGY_BUILD — EA par synergie (contexte + signal + confirmation + sortie)

`src/EA_V5A_SYNERGY_TRADER.mq5` — **compile 0 erreur, 0 warning** (ex5 ~74 Ko deploye cote Exness).
Backtest/demo uniquement, compte reel BLOQUE, pas de martingale/grid, 1 position, max 3 trades/jour.

## Principe : chaque bloc a un role, l'entree nait de la SYNERGIE (seuil score >= 75/100)

### 1) CONTEXTE (max 30) — autorise ou refuse
- Tendance H4 (EMA200) alignee avec la direction : **+12**
- Tendance H1 (EMA50 vs EMA200 + prix) alignee : **+10**
- ADX >= `ADX_MinTrend` (20) : **+8** (evite les marches sans force)
- Choppiness optionnel (`UseChoppiness=false` par defaut) : penalite -8 si > 61.8

### 2) SIGNAL PRICE ACTION (max 40) — vraie zone d'entree
Declencheur = **RETEST de structure** (le coeur d'edge prouve sur V4A). Score additif :
- Retest (declencheur) : **+14**
- BOS ou CHoCH recent dans le sens : **+10**
- Liquidity sweep prealable dans le sens : **+6**
- Order block simple touche : **+4**
- FVG simple aligne : **+3**
- Bougie de rejet : **+3**

### 3) CONFIRMATION (max 20) — evite les mauvais signaux
- RSI non extreme (BUY si RSI < 72 ; SELL si RSI > 28) : **+8**
- MACD/momentum aligne (main-signal du bon signe) : **+8**
- ATR suffisant (>= `ATR_Min_Points`) : **+4**

### 4) QUALITE (max 10) — risque/spread/session
- Spread acceptable : **+5**
- Session London/Overlap : **+5** (NewYork +2, Asia/Off 0)

## Sortie etagee
- SL = invalidation = `SL_ATR_Multiplier` x ATR (R de reference).
- TP1 = 1R, TP2 = 2R, TP3 = 3R (runner). TP de la position = TP3.
- **TP1 atteint** : cloture partielle (1/3) si le volume est splittable + **SL au break-even**.
- **TP2 atteint** : seconde cloture partielle (1/2 du reste).
- **Runner** : trailing stop ATR (`Trail_ATR_Mult` x ATR) vers TP3, jamais sous le break-even.

### Limite documentee (cloture partielle / petit capital)
A 1000 $ et lot minimum 0.01, le lot calcule est souvent **0.01** (non divisible en 3). Dans ce cas la
cloture partielle est **impossible** (chaque morceau et le reste doivent rester >= lot min). Le code
**bascule alors proprement** : pas de partiel, mais **break-even + trailing ATR** s'activent quand meme
des TP1, et le runner unique vise TP3. Les vrais partiels n'apparaissent que quand le risque/equity permet
un lot >= 3 x lot min. Ce comportement est volontaire et journalise (lignes PARTIAL_TP1/PARTIAL_TP2).

## Journal CSV (`EA_V5A_Journal.csv`, Common\Files, 33 colonnes)
DateTime, Symbol, TF, Session, Direction, CtxH4, CtxH1, ADX, RSI, MACD, ATR, Spread, Sweep, BOS, CHoCH,
Retest, OB, FVG, Rejet, ScoreContext, ScoreSignal, ScoreConfirm, ScoreTotal, EntryReason, RefuseReason,
Lot, SL, TP1, TP2, TP3, BEon, TrailOn, ResultFinal. **Chaque candidat (entree OU refus avec raison) est
journalise**, plus les evenements de cloture (PARTIAL_TP1/TP2, EXIT_SL/TP/OTHER) avec le profit.

## Hypothese testee
V4A a montre que l'entree structure (retest) est la premiere a faire monter la precision, mais elle ne
generalisait pas (mono-paire). **V5A garde ce coeur et le filtre par la synergie** (contexte multi-TF +
force ADX + confirmation RSI/MACD + qualite session), avec une sortie qui laisse courir les gagnants.
But : faire monter le **profit factor** et **generaliser** au-dela d'USDJPY. On ne juge que sur les chiffres.
