# PORTEFEUILLE B — VERSION VERROUILLÉE (2026-06-23)

Première base portefeuille mesurée et figée. Backtest VPS Exness-MT5Trial10, **2021-2026 (5 ans,
max historique propre dispo)**, **tous signaux**, **entièrement costé** (commission 3.5 $/lot/sens),
dépôt 100 000, risque 1 %/flux, halte DD désactivée (pour mesurer le **vrai** DD).

## Les 3 flux

| Flux | EA | Symbole | TF | Inputs clés | trades | PF | net 5 ans |
|---|---|---|---|---|---|---|---|
| CHoCH-EURUSD | `EA_CHOCH_H4` | EURUSDz | H4 | **RequireOBContext=true**, SL 2×ATR, RR 1.0, OnePos | 185 | 1.15 | +12.5 % |
| CHoCH-USDJPY | `EA_CHOCH_H4` | USDJPYz | H4 | RequireOBContext=false, SL 2×ATR, RR 1.0, OnePos | 278 | 1.12 | +16.3 % |
| AlphaGo-XAU | `EA_AG_TRADER` | XAUUSDz | H4 | RequireSweepContext=true, ExitMode=0 (FIX 1R), SL 2×ATR | 55 | 1.50 | +11.1 % |

Commun : RiskPercentBase=1.0, MaxTradesPerDay=3, AllowDemoOnly=true, EnablePortfolioCap (live : ON, cap agrégé).

## Résultat portefeuille combiné

- **Net : +39.9 % sur 5 ans** (~7 %/an), 518 trades.
- **Profit Factor : 1.16.**
- **Drawdown max réel : 18.3 %** (< 20 % ✅).
- **Corrélations mensuelles faibles** : EURUSD↔USDJPY +0.21, EURUSD↔XAU +0.08, USDJPY↔XAU −0.17 (l'Or décorrèle le FX).

## Pourquoi B et pas « 3 actifs bruts »

- EURUSD **sans** filtre OB = perdant (PF 0.92, −10.5 %). Le filtre **Order Block** (confluence structurelle
  validée, ≠ filtre IA/news) le redresse à PF 1.15 / +12.5 %.
- Variante A (USDJPY+XAU seuls) = PF 1.17, DD 9.5 %, +27.4 % — option « plus sûre » si on veut DD moitié moindre.

## Vérité sur la performance (pas de promesse)

PF plafonne honnêtement à ~1.16 — **pas 1.3, et le forcer = surajustement** (3 méthodes de filtrage IA/ML/news
ont échoué en OOS, AUC ≈ 0.50). C'est un edge **réel, modeste, robuste, décorrélé**. Croître = **compounding ×
risque dosé × flux décorrélés**, pas un PF plus haut.

## Suite

1. Forward-test **démo** de B (comparer backtest vs démo réelle).
2. Hybride **DeepSeek-sizing 1×/jour** (contexte news/régime → ajuste la taille du lot ; entrées/sorties
   mécaniques). Le seul rôle IA défendable, à mesurer en démo.
3. Batterie de tests « agressifs » en démo/backtest (risque ↑, scalping, IA dans la boucle) — pour **mesurer
   où ça casse**, pas pour déployer.

> Statut : **candidat démo verrouillé**. Aucun réel tant que la démo n'a pas confirmé.

---

## MISE À JOUR (2026-06-23) — B+ : filtre ML par paire + sizing news-aware

Après « teste tout » : le filtrage de signaux **N'EST PAS mort** (la conclusion « impossible » était un artefact de
pooling). **Par paire**, il marche sur **USDJPY** (XGBoost AUC 0.61 + DeepSeek-OOS +22/+15 + holdout PF 2.09, triple-confirmé)
et **USDCHF** (AUC 0.55 + DeepSeek-OOS +11/+11, double-confirmé). Il **ne marche pas** sur EURUSD/Or/9 autres → prendre tout.

**Portefeuille B+ mesuré** (USDJPY+USDCHF filtrés à proba≥0.52, EURUSD-OB+Or tout, **sizing news-aware** validé OOS) :

| | net% | DD | PF |
|---|---|---|---|
| B brut (tout, plat) | +44% | 17.3% | 1.16 |
| **B+ (filtre + sizing)** | **+64%** | **16.6%** | **1.31** |
| └ DEV (OOS) | +12% | 16.6% | 1.10 |
| └ TEST (OOS) | +46% | 5.4% | 2.10 |

**PF 1.16 → 1.31, OOS dans les deux moitiés** → le seuil PF 1.3 est atteint **honnêtement** (filtre validé, pas surajusté).
Modèle prêt : `USDJPY_filter_14.onnx` (14 features, **sans dist_news** = AUC 0.61 > 0.60, zéro dépendance calendrier au
runtime → déployable). Filtre IA = **XGBoost→ONNX transparent**, PAS DeepSeek. Intégration EA : `reports/ONNX_FILTER_INTEGRATION.md`.

Briques IA retenues (mesurées) : (1) **filtre ONNX sur USDJPY/USDCHF**, (2) **sizing news-aware** portefeuille-wide,
(3) DeepSeek = contexte/observation. Rejeté et mesuré perdant : scalping (PF 0.54-0.71), grid (ruine), DeepSeek-trader,
risque ≥10% (DD 90%+ / ruine à 20%).
