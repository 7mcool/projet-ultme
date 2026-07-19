# REPORT_CHOCH_H4_COSTED — Le signal CHoCH H4 survit-il aux coûts réels ?

Suite de `REPORT_HORIZON_RESEARCH.md`. La **mesure** forward avait montré que CHoCH H4 est le premier signal
du projet positif **5/5 instruments in-sample ET tenant out-of-sample** (DEV +0.094R → TEST +0.080R). Question
ici : ce +0.08R brut survit-il aux **coûts réels (spread)** une fois traduit en **trader avec P&L** ?

## Méthode
- EA `src/EA_CHOCH_H4.mq5` (compile 0 erreur). Entrée sur CHoCH en H4 (bougie clôturée, swings confirmés —
  **anti look-ahead vérifié**), **risque FIXE 1 %**, SL = 2×ATR, TP = 1R, une position, max 3/j, sortie simple SL/TP.
- Garde-fous actifs : `AllowDemoOnly=true`, `MaxDrawdownPercent=12`, `MaxDailyLossPercent=2`. Compte réel bloqué.
- Strategy Tester Exness, **spread réel**, modèle 1-min OHLC, dépôt 1000 $, 5 instruments.
- 3 fenêtres **non chevauchantes** pour l'out-of-sample : **3 ans** (2023.06→2026.06), **DEV** (2023.06→2025.06),
  **TEST/12 mois** (2025.06→2026.06, non vue en mesure). Métriques recalculées depuis le journal (`tools/rank_choch.ps1`).

## Résultats (P&L réel, risque fixe 1 %)

| Symbole | 3 ans Net% / PF / DD% | DEV 2 ans Net% / PF | TEST 12 m Net% / PF / DD% | Trades 3a | Win% 3a |
|---------|----------------------:|--------------------:|--------------------------:|----------:|--------:|
| **USDJPYm** | **+15.8 / 1.27 / 5.1** | +8.9 / 1.25 | **+6.9 / 1.35 / 4.5** | 154 | 58.4 |
| **EURUSDm** | **+19.5 / 1.36 / 5.5** | +7.5 / 1.21 | **+8.6 / 1.55 / 4.0** | 154 | 56.5 |
| GBPUSDm | +2.7 / 1.04 / 8.7 | +5.8 / 1.15 | −0.7 / 0.97 / 8.1 | 173 | 51.4 |
| EURJPYm | −10.9 / 0.46 / 10.9 *(halt)* | −10.9 / 0.46 *(halt)* | +6.7 / 1.48 / 5.1 | 43 | 32.6 |
| XAUUSDm | −2.1 / 0.96 / 12.4 *(halt)* | −2.1 / 0.96 *(halt)* | −5.1 / 0.83 / 14.2 | 53 | 50.9 |

## Lecture honnête

### 1. Le garde-fou drawdown a coupé EURJPY et XAU (et c'est voulu)
EURJPYm et XAUUSDm ont **percé la limite de drawdown 12 %** en 2024 → l'EA a **arrêté de trader** le reste de la
période (140 / 109 lignes `BLOCK_DRAWDOWN`). Leurs colonnes « 3 ans » et « DEV » sont donc **identiques** (trading
stoppé avant la fenêtre récente) et ne mesurent PAS 3 ans complets. Verdict pour ces deux : **REJETER** — ils
violent la règle de risque du projet (DD ≥ 12 %). Le garde-fou a protégé le capital comme prévu.
*Conséquence importante : la généralisation « 5/5 » de la phase de mesure (espérance forward avant coûts) ne
survit PAS comme edge P&L tradable sur ces deux instruments une fois les coûts + le risque réel appliqués.*

### 2. GBPUSD se dégrade hors-échantillon
DEV correct (PF 1.15, +5.8 %) mais **TEST négatif** (PF 0.97, −0.7 %) et 3 ans à peine positif (PF 1.04). Pas
robuste → **NEUTRE / ne pas retenir** seul.

### 3. USDJPY et EURUSD passent proprement TOUTES les barres
- **Positifs sur les 3 fenêtres** (3 ans, DEV, TEST), y compris la fenêtre **TEST jamais vue**.
- **PF > 1.15 partout** (USDJPY 1.25–1.35 ; EURUSD 1.21–1.55).
- **DD < 6 %** partout (très loin du plafond 12 %).
- Win rate stable 54–61 %, échantillon correct (154 trades/3a ; 51–60 trades/12m).
- Ce sont **exactement les 2 instruments les plus forts de la mesure** (USDJPY +0.116R, EURUSD +0.113R) et positifs
  en OOS → ce n'est PAS du cherry-picking a posteriori : ils étaient pré-désignés par la mesure indépendante.

## VERDICT

**Critère de maintien (figé) : PF > 1.15 sur ≥ 2 marchés, positif 12 m ET 3 ans, DD < 15 %, échantillon suffisant.**

➡️ **USDJPYm + EURUSDm satisfont le critère.** C'est la **PREMIÈRE FOIS du projet** qu'un trader, **coûts réels
inclus et au risque fixe**, passe la barre de maintien sur **≥ 2 marchés** avec consistance **in-sample + OOS + 3 ans**.

**CHoCH H4 = GARDER (conditionnel), périmètre = {USDJPYm, EURUSDm}.** Les 3 autres instruments sont rejetés
(EURJPY/XAU : DD ; GBPUSD : non robuste OOS).

## Ce que ça n'est PAS (limites, à ne pas oublier)
1. **2/5 seulement** survivent en P&L réel (vs 5/5 en mesure brute). L'edge est réel mais **étroit** (2 majeures),
   pas universel.
2. Modèle **1-min OHLC** (pas tick réel) : les fills SL/TP sont approximés. À confirmer en **« every tick »** sur
   USDJPY/EURUSD avant toute conclusion forte.
3. Spread modélisé par le testeur ; **commission/slippage** réels d'Exness à vérifier (le compte cent peut différer).
4. Pas encore de **walk-forward** multi-fenêtres ni de test de robustesse aux paramètres (SL_ATR, RR, swing).
5. EURJPY/XAU : le garde-fou ayant coupé le trading, leur edge P&L « plein 3 ans » reste **non mesuré** (un build
   diagnostic sans plafond DD le dirait — mais ils sont REJETÉS pour la règle de risque de toute façon).

## Confirmation EVERY-TICK (modèle tick réel, pas 1-min OHLC) — USDJPY + EURUSD

Re-test des 2 retenus en modèle **« every tick »** (fills SL/TP réalistes). Comparaison vs 1-min OHLC :

| Symbole / fenêtre | Net% tick | PF tick | (rappel PF OHLC) | DD% tick |
|-------------------|----------:|--------:|-----------------:|---------:|
| EURUSDm 3 ans | +19.5 | **1.36** | 1.36 | 5.5 |
| EURUSDm DEV | +7.5 | **1.21** | 1.21 | 5.5 |
| EURUSDm TEST 12 m | +8.6 | **1.55** | 1.55 | 4.0 |
| USDJPYm 3 ans | +12.7 | **1.22** | 1.27 | 6.6 |
| USDJPYm DEV | +4.7 | 1.12 ⚠ | 1.25 | 6.6 |
| USDJPYm TEST 12 m | +6.9 | **1.34** | 1.35 | 4.5 |

- **EURUSDm : insensible au modèle de fill** (résultats quasi identiques tick vs OHLC) → edge **robuste**.
- **USDJPYm : légèrement dégradé** en tick (sensible au spread/slippage JPY). 3 ans PF 1.22 ✓ et TEST 12 m
  PF 1.34 ✓ passent encore ; mais la fenêtre **DEV tombe à PF 1.12** (< 1.15) — caveat honnête, reste **net
  positif** sur les 3 fenêtres (+4.7 / +12.7 / +6.9 %).
- **Verdict maintenu** : sur les deux fenêtres exigées (3 ans **ET** 12 m), PF > 1.15 pour les deux symboles,
  net positif, DD < 7 %. **GARDER {USDJPYm, EURUSDm} confirmé en every-tick**, EURUSD étant le plus solide.

## Confirmation COMMISSION (Exness Raw 3,5 $/lot/sens = 7 $/lot aller-retour) — every-tick

La commission n'étant pas injectable via `/config`, elle est **modélisée dans l'EA** (`CommissionPerLotPerSide`,
déduite du P&L à chaque clôture, aller-retour). Test **conservateur** : les symboles « m » Standard d'Exness
sont souvent sans commission (spread seul), donc on stresse au-delà du coût réel probable.

| Symbole / fenêtre | Sans com. PF | **Avec com. PF** | Avec com. Net% | DD% |
|-------------------|-------------:|-----------------:|---------------:|----:|
| EURUSDm 3 ans | 1.36 | **1.32** | +17.7 | 5.7 |
| EURUSDm DEV | 1.21 | **1.17** | +6.4 | 5.7 |
| EURUSDm TEST 12 m | 1.55 | **1.51** | +8.0 | 4.1 |
| USDJPYm 3 ans | 1.22 | **1.19** | +11.2 | 6.8 |
| USDJPYm DEV | 1.12 | 1.10 ⚠ | +3.8 | 6.8 |
| USDJPYm TEST 12 m | 1.34 | **1.31** | +6.3 | 4.7 |

- **EURUSDm encaisse la commission sans casser** : PF ≥ 1.17 sur les 3 fenêtres, net positif partout → **robuste**.
- **USDJPYm tient sur les 2 fenêtres exigées** (3 ans PF 1.19, TEST 12 m PF 1.31) mais sa fenêtre DEV passe à
  **PF 1.10** (reste net positif +3.8 %). Edge réel mais **plus mince et sensible aux coûts**.
- **Verdict maintenu** : sur 3 ans **ET** 12 m, les deux symboles restent positifs avec PF > 1.15 et DD < 7 %,
  **même sous une commission Raw conservatrice**. **GARDER {USDJPYm, EURUSDm} confirmé.** EURUSD = le plus solide.

## Robustesse PARAMÈTRES (anti-surajustement) — grille 12 configs × 2 symboles, 3 ans, commission incluse

Balayage `tools/sweep_choch.ps1` via `[TesterInputs]` : SL_ATR ∈ {1.5, 2.0, 2.5} × RR ∈ {1.0, 1.5} ×
swing ∈ {2/2, 3/3}. But : vérifier que l'edge n'existe pas QUE pour le réglage par défaut.

- **EURUSDm : 12/12 configurations net positives** (PF 1.06 → 1.41). Le défaut (SL2.0/RR1.0/sw2, PF 1.32)
  est dans une zone haute, pas un pic isolé. **Edge robuste sur tout le voisinage → forte validation anti-surajustement.**
- **USDJPYm : 8/12 positives ; les 4 négatives sont TOUTES en swing 3/3.** Avec swing 2/2 (défaut), les 6 configs
  (SL/RR variés) sont positives (PF 1.02–1.30). **Robuste au SL/RR mais sensible au swing → plus fragile.**
- Conclusion : le réglage par défaut n'a pas été choisi sur un optimum fragile ; il est central et sain pour les
  deux. EURUSD est nettement le plus robuste ; USDJPY tient avec le swing par défaut.

## Prochaine étape justifiée (toujours backtest/démo, AUCUN réel)
1. ~~Re-tester en every-tick + commission Exness~~ ✅ FAIT (verdict tenu sous commission Raw conservatrice,
   cf sections ci-dessus). USDJPY reste le maillon sensible (DEV PF 1.10).
2. **Robustesse paramètres** : balayer SL_ATR_Multiplier {1.5, 2.0, 2.5}, RiskReward {1.0, 1.5}, swings {2/2, 3/3}
   sur USDJPY/EURUSD ; garder seulement si l'edge ne s'effondre pas (anti-surajustement).
3. Si ça tient → **candidat démo d'observation** (forward-test démo, comparer backtest vs démo). 
4. **Toujours : backtest/démo uniquement, compte réel en lecture seule. Garde-fous intacts.**

## Vérification USDCADm (2026-06-18) — REJETÉ

Un run « Tester Optimizator » multi-symboles (fourni par l'utilisateur) donnait USDCADm à +189 $/PF 1.31 sur
3 ans → candidat 3ᵉ paire. **Re-testé en config FIGÉE validée (SL 2.0, RR 1.0, swing 2/2) + commission 3.5**
(`tools/backtest_ob.ps1 -Symbols USDCADm`) :

| Fenêtre | Net% / PF / DD% / trades |
|---------|--------------------------|
| 3 ans | +1.6 / **1.03** / 7.0 / 145 |
| DEV    | +0.5 / **1.01** / 7.0 / 101 |
| TEST   | +0.4 / **1.02** / 5.3 / 43 |

➡️ **Breakeven (PF ≈ 1.03), pas un edge.** Le +189 $/PF 1.31 était un **artefact d'optimisation** (meilleur jeu
de paramètres choisi *par symbole*). En config figée, USDCAD est plat sur les 3 fenêtres ; le filtre OB ne le
sauve pas (DEV passe à PF 0.88). **VERDICT : REJETÉ.** Périmètre validé inchangé = **{EURUSDm, USDJPYm}**.
Leçon (rappel) : un chiffre issu d'une optimisation par symbole ≠ un edge robuste — toujours re-tester en
config figée + OOS.
