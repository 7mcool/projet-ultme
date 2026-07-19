# SCALP RESCUE — conditions de rentabilite (protocole anti-surajustement)

_Genere par `tools/scalp_rescue_analysis.py` — donnees : `reports/smc_bt_trades.csv` (3656 trades, 2021-07-01 -> 2026-05-29)._

## Protocole

- **Split temporel fixe** : train = entrees <= 2024-06-30 ; validation = entrees >= 2024-07-01. La validation ne sert qu'a confirmer/infirmer — jamais a selectionner.
- **Simples** : n_train >= 80 et PF_train >= 1.15. **Combos 2D** : entre dimensions qualifiees, n_train >= 60 et PF_train >= 1.25.
- **Survie** : n_valid >= 40 ET PF_valid >= 1.0 ET avgR_valid > 0.
- **Metrique** : R (base prix) ; controle R_net (couts). ATTENTION : R_net est 100 % manquant sur USDCADm, USDCHFm, XAGUSDm, XAUUSDm — la colonne `cov_net` donne la couverture.

## SCALP

Baseline SCALP : train n=875, PF=0.84, avgR=-0.081 | valid n=498, PF=0.95, avgR=-0.025 (PF_net train 0.81 / valid 0.91).

Hypotheses testees : **42 simples** (cellules avec n_train >= 80) + **0 combos** (n_train >= 60) = **42**.

### Candidates SCALP (train) -> resultat validation (TOUTES, echecs inclus)

_(aucune candidate)_

### Top-10 cellules train SCALP (contexte — train uniquement, non candidates sauf indication)

| Cellule | n_tr | PF_tr | avgR_tr | PFnet_tr |
|---|---|---|---|---|
| symbol=USDJPYm | 121 | 1.02 | 0.010 | 1.00 |
| fvg_mit=2 | 313 | 1.02 | 0.008 | 0.96 |
| symbol=BTCUSDm | 87 | 1.00 | 0.002 | - |
| ote=Y | 127 | 0.96 | -0.022 | 1.18 |
| ADX=20-30 | 396 | 0.93 | -0.032 | 0.91 |
| dir=BUY | 439 | 0.92 | -0.037 | 0.84 |
| session=Overlap_London_NewYork | 130 | 0.91 | -0.043 | 1.06 |
| htf_bias=UP | 400 | 0.90 | -0.047 | 0.95 |
| RSI=35-65 | 750 | 0.90 | -0.051 | 0.89 |
| symbol=USDCADm | 137 | 0.89 | -0.049 | - |

### Survivantes SCALP

**AUCUNE condition ne survit a la validation** (sur 0 candidates train et 42 hypotheses testees).

## TREND

Baseline TREND : train n=1057, PF=1.01, avgR=0.003 | valid n=630, PF=0.96, avgR=-0.021 (PF_net train 0.97 / valid 0.98).

Hypotheses testees : **46 simples** (cellules avec n_train >= 80) + **49 combos** (n_train >= 60) = **95**.

### Candidates TREND (train) -> resultat validation (TOUTES, echecs inclus)

| Condition | n_tr | PF_tr | avgR_tr | PFnet_tr | n_val | PF_val | avgR_val | PFnet_val | cov_net | Survit |
|---|---|---|---|---|---|---|---|---|---|---|
| session=Overlap_London_NewYork & fvg_size_atr=<0.5 | 102 | 1.33 | 0.131 | 1.44 | 49 | 1.32 | 0.127 | 1.30 | 0.80 | **OUI** |
| session=Overlap_London_NewYork | 165 | 1.23 | 0.093 | 1.15 | 78 | 1.19 | 0.078 | 1.22 | 0.69 | **OUI** |
| session=Asia_Sydney_Tokyo | 232 | 1.20 | 0.088 | 1.13 | 156 | 0.91 | -0.045 | 0.86 | 0.81 | non |
| hour=00-07 | 231 | 1.19 | 0.084 | 1.13 | 156 | 0.91 | -0.045 | 0.86 | 0.81 | non |
| amd=ACCUM | 234 | 1.18 | 0.079 | 1.12 | 159 | 0.89 | -0.053 | 0.89 | 0.80 | non |
| symbol=USDJPYm | 185 | 1.32 | 0.136 | 1.29 | 122 | 0.85 | -0.077 | 0.84 | 1.00 | non |
| symbol=USDJPYm & fvg_size_atr=<0.5 | 119 | 1.40 | 0.163 | 1.37 | 87 | 0.82 | -0.096 | 0.81 | 1.00 | non |
| symbol=USDJPYm & amd=DIST | 110 | 1.25 | 0.109 | 1.22 | 55 | 0.80 | -0.108 | 0.78 | 1.00 | non |
| symbol=USDJPYm & session=NewYork | 83 | 1.25 | 0.109 | 1.22 | 41 | 0.70 | -0.175 | 0.69 | 1.00 | non |
| symbol=USDJPYm & hour=13-17 | 64 | 1.43 | 0.176 | 1.39 | 30 | 0.66 | -0.206 | 0.64 | 1.00 | non |
| fvg_size_atr=1-2 | 91 | 1.26 | 0.108 | 1.07 | 39 | 0.61 | -0.231 | 0.43 | 0.59 | non |
| symbol=BTCUSDm | 116 | 1.41 | 0.167 | - | 6 | 0.50 | -0.333 | - | 1.00 | non |

### Top-10 cellules train TREND (contexte — train uniquement, non candidates sauf indication)

| Cellule | n_tr | PF_tr | avgR_tr | PFnet_tr |
|---|---|---|---|---|
| symbol=USDJPYm & hour=13-17 | 64 | 1.43 | 0.176 | 1.39 |
| symbol=BTCUSDm | 116 | 1.41 | 0.167 | - |
| symbol=USDJPYm & fvg_size_atr=<0.5 | 119 | 1.40 | 0.163 | 1.37 |
| session=Overlap_London_NewYork & fvg_size_atr=<0.5 | 102 | 1.33 | 0.131 | 1.44 |
| symbol=USDJPYm | 185 | 1.32 | 0.136 | 1.29 |
| fvg_size_atr=1-2 | 91 | 1.26 | 0.108 | 1.07 |
| symbol=USDJPYm & session=NewYork | 83 | 1.25 | 0.109 | 1.22 |
| symbol=USDJPYm & amd=DIST | 110 | 1.25 | 0.109 | 1.22 |
| session=Overlap_London_NewYork | 165 | 1.23 | 0.093 | 1.15 |
| session=Overlap_London_NewYork & amd=DIST | 165 | 1.23 | 0.093 | 1.15 |

### Survivantes TREND

2 survivante(s) sur 12 candidates et 95 hypotheses testees :

- `TREND uniquement si session=Overlap_London_NewYork` — n_total=243 sur ~5 ans, soit ~0.9 trade(s)/semaine attendus en shadow.
- `TREND uniquement si session=Overlap_London_NewYork et fvg_size_atr=<0.5` — n_total=151 sur ~5 ans, soit ~0.6 trade(s)/semaine attendus en shadow.

## Robustesse CHOCH / MEANREV (PF par moitie temporelle)

| Famille | n_tr | PF_tr | avgR_tr | PFnet_tr | n_val | PF_val | avgR_val | PFnet_val | Tient des 2 cotes ? |
|---|---|---|---|---|---|---|---|---|---|
| CHOCH | 327 | 1.04 | 0.017 | 1.03 | 144 | 1.20 | 0.079 | 1.09 | **OUI** |
| MEANREV | 84 | 0.96 | -0.021 | 0.92 | 41 | 1.49 | 0.175 | 1.65 | NON |

## Honnetete statistique

- **137 hypotheses testees au total** (SCALP + TREND, simples + combos). Avec des seuils de survie modestes (PF_valid >= 1.00), on s'attend a ce que **~5-10 % des hypotheses testees survivent par pur hasard** (soit ~6-14 faux positifs possibles). Survivantes observees : **2** — c'est DANS la fourchette attribuable au hasard : rien ici n'est prouve.
- **Imbrication** : `session=Overlap_London_NewYork & fvg_size_atr=<0.5` est un sous-ensemble de `session=Overlap_London_NewYork` — ce sont la MEME condition sous-jacente (1 decouverte, pas 2).
- Toute survivante est donc une **hypothese a juger en shadow live**, pas un edge prouve. Une survivante isolee dont les cousines proches echouent toutes est probablement du bruit.
- R est borne a +/-1 (sorties FIX 1R) : le PF est essentiellement un ratio de winrate ; petits n => PF tres bruite.
- R_net manquant sur 4 symboles (USDCADm, USDCHFm, XAGUSDm, XAUUSDm) : le controle couts est partiel des que ces symboles sont dans le sous-ensemble (voir `cov_net`).
- Les heures d'entree sont sur la grille H4 du serveur broker (0/4/8/12/16/20) : les buckets horaires sont grossiers et le libelle UTC est approximatif (heure serveur).
