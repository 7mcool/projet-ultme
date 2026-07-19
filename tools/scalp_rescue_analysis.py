#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SCALP rescue analysis — protocole strict anti-surajustement.

But : trouver les CONDITIONS sous lesquelles SCALP (et secondairement TREND)
devient rentable, avec split temporel fixe train/validation. Les conditions
survivantes deviennent des HYPOTHESES a juger en shadow live — pas des verites.

Protocole (fixe, pas d'invention en cours de route) :
  1. Split temporel : train = entrees <= 2024-06-30 ; validation >= 2024-07-01.
     La validation ne sert QU'A confirmer/infirmer — jamais a selectionner.
  2. Perimetre : setup_family = SCALP (prioritaire) puis TREND.
     Robustesse CHOCH / MEANREV : PF sur chaque moitie temporelle.
  3. Dimensions predefinies (16) : symbol, session, regime, htf_bias, amd,
     fvg, fvg_mit, fvg_near, ote, whiplash, buckets fvg_size_atr, buckets
     liq_min=min(liq_up,liq_dn), buckets ADX, buckets RSI, dir, buckets heure.
  4. Conditions simples : retenues sur train si n_train >= 80 et PF_train >= 1.15.
     Combos 2 dimensions : uniquement entre dimensions ayant au moins une
     modalite qui a passe le filtre simple ; n_train >= 60, PF_train >= 1.25.
  5. Validation : SURVIT si n_valid >= 40 ET PF_valid >= 1.00 ET avgR_valid > 0.
     TOUTES les candidates sont rapportees (echecs inclus).
  6. Honnetete : nombre total d'hypotheses testees compte et rappele ;
     ~5-10 % peuvent survivre par pur hasard. Metrique principale = R (base
     prix) ; controle = R_net (attention : R_net 100 % manquant sur USDCADm,
     USDCHFm, XAGUSDm, XAUUSDm — couverture partielle signalee).

Sortie : reports/SCALP_RESCUE.md (tables completes train -> validation).
Usage : python tools/scalp_rescue_analysis.py
"""

import os
import numpy as np
import pandas as pd

np.random.seed(42)  # seed fixe (aucun aleatoire utilise, par principe)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "reports", "smc_bt_trades.csv")
OUT_PATH = os.path.join(ROOT, "reports", "SCALP_RESCUE.md")

SPLIT_DATE = pd.Timestamp("2024-07-01")  # train <= 2024-06-30 ; valid >= 2024-07-01
WEEKS_TOTAL = 260.0  # ~5 ans de backtest -> n attendu / semaine = n_total / 260

# Seuils du protocole (fixes AVANT analyse)
SIMPLE_MIN_N_TRAIN = 80
SIMPLE_MIN_PF_TRAIN = 1.15
COMBO_MIN_N_TRAIN = 60
COMBO_MIN_PF_TRAIN = 1.25
VALID_MIN_N = 40
VALID_MIN_PF = 1.00


# ----------------------------------------------------------------------------
# Metriques
# ----------------------------------------------------------------------------

def profit_factor(r):
    """PF = somme des R gagnants / |somme des R perdants| (NaN exclus)."""
    r = pd.Series(r).dropna()
    pos = r[r > 0].sum()
    neg = -r[r < 0].sum()
    if neg == 0:
        return float("inf") if pos > 0 else float("nan")
    return float(pos / neg)


def stats_block(sub, prefix):
    """Stats d'un sous-ensemble : n, PF, avgR, winrate + controle R_net."""
    r = sub["R"]
    rn = sub["R_net"]
    n = len(sub)
    return {
        f"n_{prefix}": n,
        f"PF_{prefix}": profit_factor(r),
        f"avgR_{prefix}": float(r.mean()) if n else float("nan"),
        f"wr_{prefix}": float((r > 0).mean()) if n else float("nan"),
        f"PFnet_{prefix}": profit_factor(rn),
        f"avgRnet_{prefix}": float(rn.mean()) if rn.notna().any() else float("nan"),
        f"netcov_{prefix}": float(rn.notna().mean()) if n else float("nan"),
    }


# ----------------------------------------------------------------------------
# Chargement + dimensions predefinies
# ----------------------------------------------------------------------------

def load_data():
    df = pd.read_csv(CSV_PATH)
    df["dt"] = pd.to_datetime(df["entry_time"], format="%Y.%m.%d %H:%M")

    # Colonnes numeriques (certaines contiennent '-' ou vide -> NaN)
    for col in ["R", "R_net", "fvg_size_atr", "liq_up_atr", "liq_dn_atr",
                "ADX", "RSI"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Buckets predefinis (protocole point 3)
    df["fvg_size_b"] = pd.cut(
        df["fvg_size_atr"], [-np.inf, 0.5, 1.0, 2.0, np.inf],
        labels=["<0.5", "0.5-1", "1-2", ">=2"], right=False)
    liq_min = df[["liq_up_atr", "liq_dn_atr"]].min(axis=1)
    df["liq_min_b"] = pd.cut(
        liq_min, [-np.inf, 0.5, 1.0, 2.0, np.inf],
        labels=["<0.5", "0.5-1", "1-2", ">=2"], right=False)
    df["adx_b"] = pd.cut(df["ADX"], [-np.inf, 20, 30, np.inf],
                         labels=["<20", "20-30", ">=30"], right=False)
    df["rsi_b"] = pd.cut(df["RSI"], [-np.inf, 35, 65, np.inf],
                         labels=["<35", "35-65", ">65"], right=True)
    df["hour_b"] = pd.cut(df["dt"].dt.hour, [-1, 7, 12, 17, 23],
                          labels=["00-07", "08-12", "13-17", "18-23"])
    return df


DIMS = [
    ("symbol", "symbol"),
    ("session", "session"),
    ("regime", "regime"),
    ("htf_bias", "htf_bias"),
    ("amd", "amd"),
    ("fvg", "fvg"),
    ("fvg_mit", "fvg_mit"),
    ("fvg_near", "fvg_near"),
    ("ote", "ote"),
    ("whiplash", "whiplash"),
    ("fvg_size_atr", "fvg_size_b"),
    ("liq_min", "liq_min_b"),
    ("ADX", "adx_b"),
    ("RSI", "rsi_b"),
    ("dir", "dir"),
    ("hour", "hour_b"),
]


# ----------------------------------------------------------------------------
# Coeur : scan simples + combos, puis validation
# ----------------------------------------------------------------------------

def analyze_family(df, family):
    fam = df[df["setup_family"] == family].copy()
    tr = fam[fam["dt"] < SPLIT_DATE]
    va = fam[fam["dt"] >= SPLIT_DATE]

    baseline = {"family": family}
    baseline.update(stats_block(tr, "train"))
    baseline.update(stats_block(va, "valid"))

    rows = []            # toutes les cellules evaluees (audit)
    n_tested_simple = 0  # hypotheses simples reellement testees (n_train >= 80)
    n_tested_combo = 0   # hypotheses combos reellement testees (n_train >= 60)

    # --- Conditions simples ---
    simple_candidates = []
    passing_by_dim = {}
    for dim_name, col in DIMS:
        for mod, sub_tr in tr.groupby(col, observed=True):
            n_tr = len(sub_tr)
            if n_tr < SIMPLE_MIN_N_TRAIN:
                continue
            n_tested_simple += 1
            pf_tr = profit_factor(sub_tr["R"])
            rec = {"kind": "simple", "dim": dim_name,
                   "cond": f"{dim_name}={mod}",
                   "cols": [(col, mod)]}
            rec.update(stats_block(sub_tr, "train"))
            if pf_tr >= SIMPLE_MIN_PF_TRAIN:
                simple_candidates.append(rec)
                passing_by_dim.setdefault(dim_name, []).append(mod)
            rows.append(rec)

    # --- Combos 2 dimensions ---
    # Uniquement entre dimensions dont au moins une modalite a passe le
    # filtre simple. Toutes les paires de modalites de ces dimensions sont
    # evaluees (n_train >= 60) et comptees comme hypotheses.
    qual_dims = [(d, c) for d, c in DIMS if d in passing_by_dim]
    combo_candidates = []
    for i in range(len(qual_dims)):
        for j in range(i + 1, len(qual_dims)):
            d1, c1 = qual_dims[i]
            d2, c2 = qual_dims[j]
            for (m1, m2), sub_tr in tr.groupby([c1, c2], observed=True):
                n_tr = len(sub_tr)
                if n_tr < COMBO_MIN_N_TRAIN:
                    continue
                n_tested_combo += 1
                pf_tr = profit_factor(sub_tr["R"])
                rec = {"kind": "combo", "dim": f"{d1}x{d2}",
                       "cond": f"{d1}={m1} & {d2}={m2}",
                       "cols": [(c1, m1), (c2, m2)]}
                rec.update(stats_block(sub_tr, "train"))
                if pf_tr >= COMBO_MIN_PF_TRAIN:
                    combo_candidates.append(rec)
                rows.append(rec)

    # --- Validation des candidates (train -> valid, aucune selection ici) ---
    candidates = simple_candidates + combo_candidates
    for rec in candidates:
        mask_v = pd.Series(True, index=va.index)
        mask_f = pd.Series(True, index=fam.index)
        for col, mod in rec["cols"]:
            mask_v &= (va[col] == mod)
            mask_f &= (fam[col] == mod)
        sub_va = va[mask_v]
        rec.update(stats_block(sub_va, "valid"))
        rec["n_total"] = int(mask_f.sum())
        rec["survives"] = bool(
            rec["n_valid"] >= VALID_MIN_N
            and rec["PF_valid"] >= VALID_MIN_PF
            and rec["avgR_valid"] > 0
        )

    return {
        "family": family,
        "baseline": baseline,
        "n_tested_simple": n_tested_simple,
        "n_tested_combo": n_tested_combo,
        "simple_candidates": simple_candidates,
        "combo_candidates": combo_candidates,
        "all_cells": rows,
    }


def robustness_family(df, family):
    """PF de la famille sur chaque moitie temporelle (train / valid)."""
    fam = df[df["setup_family"] == family]
    tr = fam[fam["dt"] < SPLIT_DATE]
    va = fam[fam["dt"] >= SPLIT_DATE]
    out = {"family": family}
    out.update(stats_block(tr, "train"))
    out.update(stats_block(va, "valid"))
    out["holds_both"] = bool(
        out["PF_train"] > 1.0 and out["PF_valid"] > 1.0
        and out["avgR_train"] > 0 and out["avgR_valid"] > 0)
    return out


# ----------------------------------------------------------------------------
# Rapport
# ----------------------------------------------------------------------------

def fmt(x, nd=2):
    if x is None or (isinstance(x, float) and (np.isnan(x))):
        return "-"
    if isinstance(x, float) and np.isinf(x):
        return "inf"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def cand_table(cands):
    if not cands:
        return "_(aucune candidate)_\n"
    cands = sorted(cands, key=lambda r: (-int(r["survives"]),
                                         -(0 if np.isnan(r["PF_valid"]) else min(r["PF_valid"], 99))))
    hdr = ("| Condition | n_tr | PF_tr | avgR_tr | PFnet_tr | n_val | PF_val | "
           "avgR_val | PFnet_val | cov_net | Survit |\n"
           "|---|---|---|---|---|---|---|---|---|---|---|\n")
    lines = []
    for r in cands:
        lines.append(
            f"| {r['cond']} | {r['n_train']} | {fmt(r['PF_train'])} | "
            f"{fmt(r['avgR_train'], 3)} | {fmt(r['PFnet_train'])} | "
            f"{r['n_valid']} | {fmt(r['PF_valid'])} | {fmt(r['avgR_valid'], 3)} | "
            f"{fmt(r['PFnet_valid'])} | {fmt(r['netcov_valid'], 2)} | "
            f"{'**OUI**' if r['survives'] else 'non'} |")
    return hdr + "\n".join(lines) + "\n"


def ea_rule(rec, family):
    conds = " et ".join(f"{c}" for c in rec["cond"].split(" & "))
    per_week = rec["n_total"] / WEEKS_TOTAL
    return (f"- `{family} uniquement si {conds}` — n_total={rec['n_total']} "
            f"sur ~5 ans, soit ~{per_week:.1f} trade(s)/semaine attendus en shadow.")


def build_report(df, results, robust):
    L = []
    L.append("# SCALP RESCUE — conditions de rentabilite (protocole anti-surajustement)")
    L.append("")
    L.append(f"_Genere par `tools/scalp_rescue_analysis.py` — donnees : "
             f"`reports/smc_bt_trades.csv` ({len(df)} trades, "
             f"{df['dt'].min():%Y-%m-%d} -> {df['dt'].max():%Y-%m-%d})._")
    L.append("")
    L.append("## Protocole")
    L.append("")
    L.append("- **Split temporel fixe** : train = entrees <= 2024-06-30 ; "
             "validation = entrees >= 2024-07-01. La validation ne sert qu'a "
             "confirmer/infirmer — jamais a selectionner.")
    L.append(f"- **Simples** : n_train >= {SIMPLE_MIN_N_TRAIN} et PF_train >= "
             f"{SIMPLE_MIN_PF_TRAIN}. **Combos 2D** : entre dimensions qualifiees, "
             f"n_train >= {COMBO_MIN_N_TRAIN} et PF_train >= {COMBO_MIN_PF_TRAIN}.")
    L.append(f"- **Survie** : n_valid >= {VALID_MIN_N} ET PF_valid >= "
             f"{VALID_MIN_PF} ET avgR_valid > 0.")
    L.append("- **Metrique** : R (base prix) ; controle R_net (couts). "
             "ATTENTION : R_net est 100 % manquant sur USDCADm, USDCHFm, "
             "XAGUSDm, XAUUSDm — la colonne `cov_net` donne la couverture.")
    L.append("")

    total_tested = 0
    for res in results:
        fam = res["family"]
        b = res["baseline"]
        n_tested = res["n_tested_simple"] + res["n_tested_combo"]
        total_tested += n_tested
        survivors = [r for r in res["simple_candidates"] + res["combo_candidates"]
                     if r["survives"]]

        L.append(f"## {fam}")
        L.append("")
        L.append(f"Baseline {fam} : train n={b['n_train']}, PF={fmt(b['PF_train'])}, "
                 f"avgR={fmt(b['avgR_train'],3)} | valid n={b['n_valid']}, "
                 f"PF={fmt(b['PF_valid'])}, avgR={fmt(b['avgR_valid'],3)} "
                 f"(PF_net train {fmt(b['PFnet_train'])} / valid {fmt(b['PFnet_valid'])}).")
        L.append("")
        L.append(f"Hypotheses testees : **{res['n_tested_simple']} simples** "
                 f"(cellules avec n_train >= {SIMPLE_MIN_N_TRAIN}) + "
                 f"**{res['n_tested_combo']} combos** (n_train >= {COMBO_MIN_N_TRAIN}) "
                 f"= **{n_tested}**.")
        L.append("")
        L.append(f"### Candidates {fam} (train) -> resultat validation (TOUTES, echecs inclus)")
        L.append("")
        L.append(cand_table(res["simple_candidates"] + res["combo_candidates"]))
        # Near-misses train (info seulement — PAS des candidates, la validation
        # n'est volontairement pas regardee pour elles)
        near = sorted(res["all_cells"], key=lambda r: -r["PF_train"])[:10]
        L.append(f"### Top-10 cellules train {fam} (contexte — train uniquement, "
                 "non candidates sauf indication)")
        L.append("")
        L.append("| Cellule | n_tr | PF_tr | avgR_tr | PFnet_tr |")
        L.append("|---|---|---|---|---|")
        for r in near:
            L.append(f"| {r['cond']} | {r['n_train']} | {fmt(r['PF_train'])} | "
                     f"{fmt(r['avgR_train'],3)} | {fmt(r['PFnet_train'])} |")
        L.append("")
        L.append(f"### Survivantes {fam}")
        L.append("")
        if survivors:
            L.append(f"{len(survivors)} survivante(s) sur "
                     f"{len(res['simple_candidates']) + len(res['combo_candidates'])} "
                     f"candidates et {n_tested} hypotheses testees :")
            L.append("")
            for r in survivors:
                L.append(ea_rule(r, fam))
        else:
            L.append(f"**AUCUNE condition ne survit a la validation** "
                     f"(sur {len(res['simple_candidates']) + len(res['combo_candidates'])} "
                     f"candidates train et {n_tested} hypotheses testees).")
        L.append("")

    L.append("## Robustesse CHOCH / MEANREV (PF par moitie temporelle)")
    L.append("")
    L.append("| Famille | n_tr | PF_tr | avgR_tr | PFnet_tr | n_val | PF_val | "
             "avgR_val | PFnet_val | Tient des 2 cotes ? |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for rb in robust:
        L.append(f"| {rb['family']} | {rb['n_train']} | {fmt(rb['PF_train'])} | "
                 f"{fmt(rb['avgR_train'],3)} | {fmt(rb['PFnet_train'])} | "
                 f"{rb['n_valid']} | {fmt(rb['PF_valid'])} | {fmt(rb['avgR_valid'],3)} | "
                 f"{fmt(rb['PFnet_valid'])} | "
                 f"{'**OUI**' if rb['holds_both'] else 'NON'} |")
    L.append("")

    # Comptage survivantes + detection d'imbrication (combo incluse dans une
    # simple survivante = la meme condition sous-jacente, pas 2 decouvertes)
    all_surv = []
    for res in results:
        for r in res["simple_candidates"] + res["combo_candidates"]:
            if r["survives"]:
                all_surv.append((res["family"], r))
    nested_pairs = []
    for famA, a in all_surv:
        for famB, b in all_surv:
            if famA == famB and a is not b and a["kind"] == "simple" \
                    and b["kind"] == "combo" \
                    and set(a["cols"]).issubset(set(b["cols"])):
                nested_pairs.append((a["cond"], b["cond"]))

    L.append("## Honnetete statistique")
    L.append("")
    L.append(f"- **{total_tested} hypotheses testees au total** (SCALP + TREND, "
             f"simples + combos). Avec des seuils de survie modestes "
             f"(PF_valid >= 1.00), on s'attend a ce que **~5-10 % des hypotheses "
             f"testees survivent par pur hasard** (soit ~{int(total_tested*0.05)}-"
             f"{int(round(total_tested*0.10))} faux positifs possibles). "
             f"Survivantes observees : **{len(all_surv)}**"
             + (" — c'est DANS la fourchette attribuable au hasard : rien ici "
                "n'est prouve." if len(all_surv) <= round(total_tested*0.10)
                else " — au-dessus de la fourchette hasard, mais chaque "
                     "survivante reste une hypothese.") )
    if nested_pairs:
        for simple_c, combo_c in nested_pairs:
            L.append(f"- **Imbrication** : `{combo_c}` est un sous-ensemble de "
                     f"`{simple_c}` — ce sont la MEME condition sous-jacente "
                     f"(1 decouverte, pas 2).")
    L.append("- Toute survivante est donc une **hypothese a juger en shadow live**, "
             "pas un edge prouve. Une survivante isolee dont les cousines proches "
             "echouent toutes est probablement du bruit.")
    L.append("- R est borne a +/-1 (sorties FIX 1R) : le PF est essentiellement "
             "un ratio de winrate ; petits n => PF tres bruite.")
    L.append("- R_net manquant sur 4 symboles (USDCADm, USDCHFm, XAGUSDm, "
             "XAUUSDm) : le controle couts est partiel des que ces symboles "
             "sont dans le sous-ensemble (voir `cov_net`).")
    L.append("- Les heures d'entree sont sur la grille H4 du serveur broker "
             "(0/4/8/12/16/20) : les buckets horaires sont grossiers et le "
             "libelle UTC est approximatif (heure serveur).")
    L.append("")
    return "\n".join(L)


def main():
    df = load_data()
    results = [analyze_family(df, "SCALP"), analyze_family(df, "TREND")]
    robust = [robustness_family(df, "CHOCH"), robustness_family(df, "MEANREV")]
    report = build_report(df, results, robust)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"Rapport ecrit : {OUT_PATH}")

    # Resume console
    for res in results:
        cands = res["simple_candidates"] + res["combo_candidates"]
        surv = [r for r in cands if r["survives"]]
        print(f"{res['family']}: {res['n_tested_simple']}+{res['n_tested_combo']} "
              f"hypotheses testees, {len(cands)} candidates, {len(surv)} survivantes")
        for r in surv:
            print(f"  SURVIT: {r['cond']} | train n={r['n_train']} PF={r['PF_train']:.2f}"
                  f" | valid n={r['n_valid']} PF={r['PF_valid']:.2f}"
                  f" avgR={r['avgR_valid']:.3f}")
    for rb in robust:
        print(f"{rb['family']}: train PF={rb['PF_train']:.2f} (n={rb['n_train']}) / "
              f"valid PF={rb['PF_valid']:.2f} (n={rb['n_valid']}) -> "
              f"{'tient' if rb['holds_both'] else 'NE TIENT PAS'} des deux cotes")


if __name__ == "__main__":
    main()
