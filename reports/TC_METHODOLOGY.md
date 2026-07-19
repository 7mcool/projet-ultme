# Méthodologie Trading Central (TC) — comment le système l'interprète

Référence du modèle « Vues techniques » d'Exness/Trading Central, et **comment on l'encode** dans le fetcher
(`tools/tc_fetch_pw.py`) et l'EA (`EA_OMNI` via `AI_TC_<SYM>.txt`).

## Le modèle TC (source : doc officielle)
- **Analyse chartiste** : canaux/lignes de tendance, triangles/rectangles/biseaux/double sommet-creux, supports/résistances,
  divergences d'indicateurs, bougies japonaises, gaps, moyennes mobiles, Bollinger.
- **Processus** : (1) identifier niveaux & tendance (haussière/baissière/range) ; (2) déterminer la direction
  (confirmation par indicateurs OU renversement aux niveaux clés).
- **Point pivot = niveau technique clé ≈ STOP LOSS.** C'est le point de bascule baissier↔haussier.
  Calculé via Fibonacci (retracement/projection) ou niveaux classiques (gaps, horizontales, figures).
  **TRÈS IMPORTANT : le pivot/SL se gère à la CLÔTURE de barre** (30 min / journalier / hebdo selon le TF) —
  le prix peut percer temporairement le niveau **sans invalider** le scénario.
- **Risque/Rendement** : risque = entrée→pivot(SL) ; récompense = entrée→objectif.
  **TC ne propose un trade que si R/R ≥ 1:1.7, calculé sur le 2e objectif.** Sinon → « attendre une meilleure zone d'entrée ».
- **Horizon** : ~20 barres du TF (30 min → ~10 h ; journalier → ~20 jours). Au-delà, passer à un TF supérieur.
- **Fréquence MAJ** : FX majeures jusqu'à **9×/jour** (EURUSD/GBPUSD/USDJPY/AUDUSD/USDCAD/USDCHF) ;
  matières premières (or/argent/pétrole) **9×/jour** ; cryptos 8×/jour ; indices ~6×/jour ; actions ≥7 j (tech US intraday).

## Comment on l'encode (fetcher → biais signé)
`tools/tc_fetch_pw.py` lit le payload `fibi` (trend, pivot, support/résistance, entryRange, targetPrices,
`riskRewardRatio{value,assessment}`, horizon) et calcule un **biais signé [-1,+1]** fidèle à la méthodo :
- **direction** = `trend` (bullish=+1 / bearish=−1 / neutre=0).
- **conviction** = règle TC du **R/R ≥ 1.7** :
  - `unfavorable` OU `R/R < 1.7` → conviction **0.1** (TC = « attendre » → l'EA traite ça en **NEUTRE**, aucun effet).
  - `favorable` ET `R/R ≥ 1.7` → conviction **0.9** (vrai signal).
  - sinon → **0.5**.
- biais = direction × conviction → écrit dans `AI_TC_<SYM>.txt`.

## Comment l'EA l'utilise (`EA_OMNI`)
- `TCBias()` lit le float ; `TCConfMultiplier(dir)` : |biais|<`TCNeutralBand`(0.15) → 1.0 (neutre) ;
  TC d'accord avec le sens du trade → renfort ; TC contredit → réduction défensive.
- Cohérence native : Omni décide sur **bougie clôturée** (anti-look-ahead) — exactement la règle TC « pivot géré à la clôture ».
- **Piste future** (non câblée) : utiliser le `pivot` TC comme **référence de SL** et les `targetPrices` comme TP,
  plutôt que le SL=2×ATR / TP=1R actuel — à mesurer avant adoption.

## Honnêteté (ledger)
TC = avis d'analystes dérivés du prix (mêmes données qu'Omni). Mesuré : le conditionnement de signaux par avis externe
≈ null (AUC~0.50). Donc le biais TC est branché **mesurable** (log-only puis sizing borné), jamais comme générateur d'entrées.
