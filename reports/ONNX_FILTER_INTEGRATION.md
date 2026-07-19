# Intégration du filtre ONNX dans l'EA (USDJPY, + USDCHF si confirmé)

Modèle : `USDJPY_filter.onnx` (XGBoost entraîné sur 277 signaux CHoCH USDJPY, AUC OOS 0.60, holdout PF 2.09).
Sortie : `proba(win)`. **Règle : prendre le trade seulement si proba ≥ 0.52** (sinon ignorer le signal).
**S'applique UNIQUEMENT aux paires filtrables** (USDJPY sûr ; USDCHF à confirmer). EURUSD (OB), Or, autres = pas de filtre.

## Côté MQL5 (build à faire, avec soin)

1. **Embarquer le modèle** : `#resource "\\Files\\USDJPY_filter.onnx" as uchar onnx_model[]` puis
   `long h = OnnxCreateFromBuffer(onnx_model, ONNX_DEFAULT);`. (MT5 build ≥ 3980 — à confirmer par mini-compile.)
2. **Construire le vecteur de 15 features au moment du signal**, dans CET ordre EXACT (sinon le modèle voit du bruit) :
   `dir, session, hour, dow, spread, atr_pips, sl_pips, sl_atr, rr, trend, trend_aligned, adx, rsi, dist_news, pair`
   - `dir` = +1 BUY / −1 SELL ; `session` = code (Sydney0..Off5) ; `hour`,`dow` = heure/jour serveur.
   - `spread` (points), `atr_pips` = ATR/pip, `sl_pips` = |entry−SL|/pip, `sl_atr` = |entry−SL|/ATR, `rr` = |TP−entry|/|entry−SL|.
   - `trend` = +1 HAUSSIER/−1 BAISSIER/0 ; `trend_aligned` = 1 si dir==trend ; `adx`,`rsi` = valeurs au signal.
   - `pair` = code entier (USDJPY a son code dans le dataset — à figer).
3. **Inférence** : `OnnxRun(h, ONNX_NO_CONVERSION, input, output)` → lire `proba(win)`.
4. **Gate** : `if(proba < 0.52) return;` avant `OpenTrade()`. Entrées/sorties restent 100% mécaniques sinon.

## ⚠️ Piège réel : la feature `dist_news`

`dist_news` (minutes jusqu'à la prochaine annonce HIGH des 2 devises) **exige le calendrier éco au runtime**.
En backtest c'est offline ; en démo/réel l'EA doit soit :
- **embarquer** `news_history.csv` (figé, ne couvre pas le futur) — OK backtest, KO live ;
- **lire un calendrier à jour** (FairEconomy `ff_calendar_thisweek.json`) au démarrage de journée — c'est ce que fait
  déjà le monitor live. → faire fournir `dist_news` à l'EA par le pipeline (fichier déposé), ou recoder le fetch dans l'EA.

**Conséquence** : tant que `dist_news` n'est pas fiable en live, soit (a) déployer le filtre **sans** `dist_news`
(re-entraîner XGBoost sur 14 features, re-mesurer l'AUC — probable légère baisse), soit (b) brancher le calendrier.
**À mesurer avant de déployer** : AUC du filtre USDJPY **sans dist_news** (savoir ce qu'on perd).

## Validation avant déploiement

1. Compiler l'EA filtré, backtester USDJPY 2021-2026 → **reproduire** PF ≈ 1.5 (preuve que la parité de features tient).
2. Comparer au journal Python filtré (mêmes trades gardés). Tout écart = bug de parité de features.
3. Démo forward-test, comparer backtest vs démo.

> Statut : modèle prêt (`USDJPY_filter.onnx`). Intégration EA = prochain build, **à valider par reproduction du PF**.
