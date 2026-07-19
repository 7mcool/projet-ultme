# INVENTAIRE_V1.md

Inventaire technique des ressources MQL5 disponibles. Source d'origine :
`C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5`
Copies de sauvegarde : `backups/originals/`.

Volumétrie brute du dossier d'origine : 174 `.mq5`, 160 `.ex5`, 251 `.mqh`, 43 `.set`.
La majorité sont les **exemples/inclusions standard MetaQuotes** (dossiers `Examples`, `Include`,
`Free Robots`, `Free Indicators`) — non listés ici. Cet inventaire couvre les **fichiers personnalisés**.

---

## A. EXPERT ADVISORS personnalisés (rôle : entrée + exécution + risque)

### A1. Famille `EA_MT5_V1_Tendance_Structure_ATR` — TENDANCE (base V1)
Stratégie commune : **EMA 200 (tendance) + structure swings 2/2 + ATR (volatilité)**, entrée par
**score pondéré /100** (EMA 40 + Structure 35 + ATR 25, seuil 70), **SL = 1.5×ATR**, **TP = 1.5R**,
risque % equity, **max 3 trades/jour**, **une seule position**, limites perte journalière + drawdown,
**journal CSV complet**, compte réel bloqué. Pas de martingale/grid. TF conseillé H1. Symboles universels.
Lisibilité : bonne à très bonne.

| Version | Lignes | Apport | Capital de risque | Maturité | Potentiel V1 |
|--------|-------|--------|-------------------|----------|--------------|
| `...ATR.mq5` (v1.00) | 937 | Base EMA+Structure+ATR, SL/TP, journal CSV | ReferenceCapital=10 (const) | 80 % | MOYEN |
| `...ATR_v105.mq5` | 937 | + `OnTester()` (nb trades) pour optimiseur | ReferenceCapital=5000 (const) | 85 % | MOYEN |
| `...ATR_v106_DEPOT_TESTEUR.mq5` | 956 | Risque basé sur **balance réelle du testeur** | balance testeur | 90 % | MOYEN→FORT |
| `...ATR_v107_DIAGNOSTIC.mq5` | 1060 | Mode `DiagnosticOnly` (aucun ordre) + **logs lot/risque/spread ultra-détaillés** | balance testeur | 95 % | **TRÈS FORT** |

Différence clé : v1.00/v105 utilisent un capital constant (10 puis 5000) ; v106/v107 suivent la balance
réelle du testeur. v107 ajoute le mode diagnostic et journalise `RequiredBalanceForMinLot`,
`LotCalculated`, `SLDistancePoints`, etc. → idéal pour comprendre pourquoi un trade est pris ou non.
**C'est la base retenue pour V1A.**

### A2. EA basés sur les indicateurs AlphaGo (rôle : entrée via `iCustom` + gestion trade)
| Fichier | Lignes | Logique | SL | TP | Trail/BE | Multi-position / Pyramidage | Journal | TF | Potentiel V1 |
|--------|-------|--------|----|----|----------|------------------------------|---------|----|--------------|
| `AlphaGo_v11_EA.mq5` | 533 | Lit AlphaGo_v11 (M15) + confirm H4, sortie partielle 1R + trail | ligne v11 / ATR×3 | partiel 1R | OUI | **OUI (pyramidage opt.)** | non | M15+H4 | FAIBLE |
| `AlphaGo_v2_EA.mq5` | 403 | AlphaGo_v2 + 3 couches (signal/contexte/risque), 19 inputs | ATR×2 | ATR×3 | OUI | non (1 pos) | console | multi-TF | FAIBLE→MOYEN |
| `AlphaGo_v7_EA.mq5` | 297 | AlphaGo_v7 + confirm MACD/EMA HTF, trail ligne v7 | ligne v7 | trail | OUI | non | console | H1-H4 | FAIBLE |
| `AlphaGo_v7_EA_v2.mq5` | 252 | v7 + Buffett (whitelist) + Livermore (pyramidage, plafond marge) | ligne v7 | trail | OUI | **OUI (pyramidage opt.)** | console | H4+ | FAIBLE |

Hors cadre V1 strict (M15/H4, pyramidage, multi-symbole). Réservés au backlog / versions futures.

### A3. Autres EA personnalisés
| Fichier | Lignes | Logique | TF | Risque | Position | Potentiel V1 |
|--------|-------|--------|----|--------|----------|--------------|
| `Diversified_Trend_EA.mq5` | 120 | Cassure Donchian + trail ATR×3 (Turtle diversifié) | D1 | 0,3 % + plafond marge 15 % | 1/symbole | FAIBLE (conçu multi-paires D1) |
| `Livermore_Forex_EA.mq5` | 147 | Cassure Donchian W1 + **pyramidage agressif** sur gagnants | W1 | 1 % + plafond marge 30 % | multi (base+4 ajouts) | FAIBLE (W1, agressif) |
| `EMAcross_3Markets_FINAL-1.mq5` | 1000+ | Croisement EMA + RSI sur EURUSD/GBPJPY/XAUUSD | M1 | $ fixe ($30, $1.5/trade) | 1/symbole | TRÈS FAIBLE (scalp M1) |
| `jorel.mq5` | 0 | **fichier vide** | — | — | — | NUL (à supprimer) |

---

## B. INDICATEURS personnalisés — famille `AlphaGo` (reproduction/amélioration GainzAlgo)

Buffers exploitables par un EA via `iCustom` indiqués entre crochets.

| Fichier | Lignes | Type | Logique de signal | Filtre tendance | Repaint | Buffers EA | Potentiel comme source EA |
|--------|-------|------|-------------------|-----------------|---------|-----------|----------------------------|
| `AlphaGo_Gainz.mq5` | 124 | signal price-action | bougie forte (corps≥0.8×moy) cassant high/low précédent | non | non | SigBuf[2] | MOYEN (pas de filtre directionnel) |
| `AlphaGo_DTP.mq5` | 177 | tendance Ichimoku | 4 conditions Ichimoku + cassure Kijun, sortie auto Kijun | OUI (multi-TF) | non | SigBuf[1], KijunLine[0] | FORT |
| `AlphaGo_MR.mq5` | 159 | mean-reversion | RSI(2) Connors + filtre SMA200, sortie SMA5 | OUI (SMA200) | non | SigBuf[2], DirBuf[3], StopBuf[5] | MOYEN (anti-tendance) |
| `AlphaGo_v2_Indicator.mq5` | 247 | composite pondéré | ZLEMA+Supertrend+RSI+MACD+EMA multi-TF, ADX régime | OUI | faible | BuyArrow[0], SellArrow[1], ForceBuf[2] | FORT |
| `AlphaGo_Signals_v1.mq5` | 177 | signal + niveaux | bougie stable + EMA50 pente + RSI, fournit TP/SL | OUI (EMA50) | non | SigBuf[4], TpBuf[2], SlBuf[3] | FORT |
| `AlphaGo_Signals_v5.mq5` | 249 | tendance + trail | EMA21/50 + ADX + Choppiness, pullback/breakout, trail ATR×3 | OUI | non | SigBuf[2], TrailBuf[4], ExitBuf[5] | FORT |
| `AlphaGo_Signals_v9.mq5` | 281 | tendance + squeeze | EMA+ADX+Chop+Ichimoku opt, squeeze BB/Keltner, cercles R | OUI | non | SigBuf[2], TrailBuf[4], ExitBuf[5], SqzBuf[6] | FORT |
| `AlphaGo_v10.mq5` | 276 | tendance (HTF obligatoire) | v9 + filtre H4 obligatoire + patience compression + anti-épuisement | OUI ++ | non | SigBuf[2], TrailBuf[4], ExitBuf[5] | FORT+ |
| `AlphaGo_v11.mq5` | 291 | tendance + RSI dip | v10 + filtre RSI court (creux vérifié) = meilleures entrées | OUI + | non | SigBuf[2], TrailBuf[4], ExitBuf[5] | **FORT++ (le plus abouti)** |
| `AlphaGo_v11_Panel.mq5` | 106 | panel d'affichage | lit v11 (Dir/Trail) et affiche compte + état | N/A | non | aucun (lecteur) | non (dashboard) |
| `AlphaGo_Signals_v2/v3/v4/v6/v7/v8` | 11k–17k o | itérations intermédiaires | évolutions vers v9/v10/v11 | OUI | non | SigBuf/TrailBuf/ExitBuf | référence |

**Filtre tendance réutilisable** : `HtfTrend()` dans AlphaGo_v10/v11 (prix vs EMA d'une TF supérieure → +1/-1/0).
**Pour V1 / V1B** : si on veut une confirmation de signal, AlphaGo_v11 est le meilleur candidat
(buffers propres, pas de repaint, filtres tendance/régime intégrés).

---

## C. INDICATEURS natifs MT5 utilisés / utiles
- **EMA** (`iMA`, MODE_EMA) — tendance. Utilisé par la base V1A (EMA 200).
- **ATR** (`iATR`) — volatilité, dimensionnement SL/TP. Utilisé par V1A.
- Disponibles pour la suite : ADX (`iADX`), RSI (`iRSI`), Bollinger (`iBands`), Ichimoku (`iIchimoku`), MACD.

## D. Indicateurs "Free Indicators" (canaux) présents (non custom, utiles plus tard)
Camarilla, DeMark, Donchian, Fibonacci, Keltner, MurreyMath, NRTR, Parabolic, Pivot, Woodie Channel ;
MarketProfile (+ Canvas). Rôle potentiel : zones/structure pour SL/TP stratégiques (backlog).

## E. Fichiers `.set` personnalisés sauvegardés
Sets associés à la famille V1_Tendance (`...ATR.set`, `_v105`, `_v106_DEPOT_TESTEUR`, `_v107_DIAGNOSTIC`),
`EA_V1_TEST_REFERENCE_5000.set`, et toute la série AlphaGo (`AlphaGo_*.set`), `Diversified_Trend_EA.set`,
`EMAcross_3Markets_FINAL-1.set`, `Livermore_Forex_EA.set`. Tous copiés dans `backups/originals/Sets/`.

## F. Classement par rôle (synthèse)
- **Entrée / tendance** : EA_MT5_V1_Tendance (EMA+structure), AlphaGo_v11/v10/v9/DTP, AlphaGo_Signals_v1.
- **Filtre / régime** : ADX + Choppiness (AlphaGo_v5/v9/v10), HtfTrend H4 (v10/v11).
- **Volatilité** : ATR (partout), Bollinger/Keltner (squeeze v9/v10).
- **Sortie** : SL/TP fixes (V1_Tendance), trail ATR (AlphaGo trend, Diversified, Livermore), Kijun (DTP).
- **Money management** : risque % equity (V1_Tendance, AlphaGo_v2), plafond marge (v7_v2, Diversified, Livermore).
- **Journalisation** : **seule la famille V1_Tendance a un vrai journal CSV exploitable** — atout majeur pour V1.

## Conclusion
La base la plus alignée avec le cadre V1 (tendance, H1, une position, 3 trades/jour, SL/TP, journal CSV,
compte réel bloqué) est **sans ambiguïté la famille `EA_MT5_V1_Tendance_Structure_ATR`**, dont la v107 est
la plus instrumentée. Les indicateurs AlphaGo (surtout v11) sont d'excellentes briques de confirmation pour
les versions futures, mais sortent du périmètre minimaliste de la V1.
