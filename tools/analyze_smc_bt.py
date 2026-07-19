#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Analyseur des journaux de backtest EA_OMNI instrumentés (pilote SMC).

Usage:
    python tools/analyze_smc_bt.py [chemins_ou_globs ...]
    (defaut: logs/runs/PILOT_SMC_EURUSDm_H1_2025-2026.csv)

Format journal (17 colonnes, separateur ';', UTF-16LE ou UTF-8, sans en-tete):
    DateTime;Symbol;TF;Session;Dir;Entry;SL;TP;Lot;RiskPct;Spread;ATR;
    Reason;ExitReason;Profit;ExitPrice;Context

Particularites gerees:
    - OnePositionOnly=true -> appariement sequentiel ENTER -> CLOSE* fiable
      (tous les CLOSE entre un ENTER et le ENTER suivant appartiennent au trade).
    - UsePartialTP=true -> plusieurs CLOSE par ENTER. ATTENTION: dans les fichiers
      reels le champ Lot des lignes CLOSE vaut 0.00 ; la fraction fermee est donc
      INFEREE via Profit / (DeltaPrix * contrat * conv_devise), arrondie au pas
      0.01, avec repli = lot restant quand DeltaPrix ~ 0 (sortie breakeven).
    - TRAILING / BREAKEVEN / PARTIAL_TP = evenements de gestion (pas des fermetures).

Sorties:
    reports/SMC_BT_ANALYSIS.md   (tables markdown par dimension, groupes n>=5)
    reports/smc_bt_trades.csv    (1 trade/ligne, tous les flags + R, UTF-8)
"""

from __future__ import annotations

import argparse
import csv
import glob
import math
import os
import sys
from collections import Counter, OrderedDict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_LOG = os.path.join(ROOT, "logs", "runs", "PILOT_SMC_EURUSDm_H1_2025-2026.csv")
OUT_MD = os.path.join(ROOT, "reports", "SMC_BT_ANALYSIS.md")
OUT_CSV = os.path.join(ROOT, "reports", "smc_bt_trades.csv")

COLS = ["dt", "symbol", "tf", "session", "dir", "entry", "sl", "tp", "lot",
        "riskpct", "spread", "atr", "reason", "exitreason", "profit",
        "exitprice", "context"]

ENTER_REASONS = {"ENTER_BUY", "ENTER_SELL"}
CLOSE_REASON = "CLOSE"
MGMT_REASONS = {"TRAILING", "BREAKEVEN", "PARTIAL_TP"}
LOT_STEP = 0.01
MIN_GROUP_N = 5  # groupes plus petits -> hors tables MD (mais dans le CSV brut)


# ---------------------------------------------------------------- utilitaires

def detect_encoding(path: str) -> str:
    with open(path, "rb") as f:
        head = f.read(64)
    if head.startswith(b"\xff\xfe"):
        return "utf-16"            # UTF-16LE avec BOM
    if head.startswith(b"\xfe\xff"):
        return "utf-16"            # UTF-16BE avec BOM
    if head.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if b"\x00" in head:
        return "utf-16-le"         # UTF-16LE sans BOM
    return "utf-8"


def ffloat(s, default=None):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return default
    if math.isnan(v):
        return default
    return v


def fint(s, default=None):
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return default


def parse_dt(s: str):
    for fmt in ("%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except ValueError:
            pass
    return None


def parse_context(ctx: str) -> dict:
    """Parse robuste 'cle=valeur cle=valeur ...' (valeurs vides tolerees)."""
    out = {}
    if not ctx:
        return out
    for tok in ctx.split():
        if "=" not in tok:
            continue
        k, _, v = tok.partition("=")
        if k:
            out[k] = v
    return out


def contract_size(symbol: str) -> float:
    s = symbol.upper()
    if "XAU" in s:
        return 100.0
    if "XAG" in s:
        return 5000.0
    return 100000.0


def quote_to_usd(symbol: str, price):
    """Facteur de conversion devise de cotation -> USD (approx via prix)."""
    s = "".join(ch for ch in symbol.upper() if ch.isalpha())
    quote = s[3:6] if len(s) >= 6 else "USD"
    if "XAU" in s or "XAG" in s:
        quote = s[-3:]
    if quote == "USD":
        return 1.0
    if quote == "JPY" and price:
        return 1.0 / price
    return None  # devise croisee non convertible sans taux externe


# ------------------------------------------------------------------- parsing

def load_rows(path: str):
    enc = detect_encoding(path)
    rows = []
    bad = 0
    with open(path, "r", encoding=enc, errors="replace", newline="") as f:
        for i, line in enumerate(f, 1):
            line = line.strip("\r\n﻿")
            if not line:
                continue
            parts = line.split(";", len(COLS) - 1)  # Context = dernier champ, intact
            if len(parts) < len(COLS):
                bad += 1
                continue
            rows.append(dict(zip(COLS, parts)))
    return rows, enc, bad


# --------------------------------------------------------------- appariement

def pair_trades(rows, path, anomalies):
    """Apparie chaque ENTER avec ses CLOSE suivants (OnePositionOnly)."""
    trades = []
    cur = None  # trade en cours de construction

    def finalize(t, cause):
        if t is None:
            return
        if not t["closes"]:
            anomalies.append("[%s] ENTER %s %s sans aucun CLOSE (%s)"
                             % (t["file"], t["entry_dt_s"], t["dir"], cause))
            t["unclosed"] = True
        trades.append(t)

    fname = os.path.basename(path)
    for r in rows:
        reason = r["reason"]
        if reason in ENTER_REASONS:
            finalize(cur, "ENTER suivant")
            entry = ffloat(r["entry"])
            sl = ffloat(r["sl"])
            lot = ffloat(r["lot"], 0.0) or 0.0
            dist = abs(entry - sl) if (entry is not None and sl is not None) else None
            if not entry or not dist or lot <= 0:
                anomalies.append("[%s] ENTER invalide (entry/SL/lot) a %s : %s"
                                 % (fname, r["dt"], r["reason"]))
                cur = None
                continue
            cur = {
                "file": fname,
                "symbol": r["symbol"],
                "tf": r["tf"],
                "dir": "BUY" if reason == "ENTER_BUY" else "SELL",
                "sign": 1.0 if reason == "ENTER_BUY" else -1.0,
                "entry_dt": parse_dt(r["dt"]),
                "entry_dt_s": r["dt"],
                "entry": entry, "sl": sl, "tp": ffloat(r["tp"]),
                "lot": lot, "riskpct": ffloat(r["riskpct"]),
                "spread": ffloat(r["spread"]), "atr": ffloat(r["atr"]),
                "dist": dist,
                "ctx": parse_context(r["context"]),
                "closes": [], "remaining": lot,
                "n_mgmt": 0, "unclosed": False,
            }
        elif reason == CLOSE_REASON:
            if cur is None:
                anomalies.append("[%s] CLOSE orphelin (aucun ENTER ouvert) a %s"
                                 % (fname, r["dt"]))
                continue
            profit = ffloat(r["profit"], 0.0) or 0.0
            exitprice = ffloat(r["exitprice"])
            cur["closes"].append({
                "dt": r["dt"], "exitreason": r["exitreason"],
                "profit": profit, "exitprice": exitprice,
            })
        elif reason in MGMT_REASONS:
            if cur is not None:
                cur["n_mgmt"] += 1

    finalize(cur, "fin de fichier")
    return trades


def compute_r(t, anomalies):
    """R_total = somme sur les CLOSE de deltaP/dist * (lot_ferme/lot_entree).

    Le Lot des lignes CLOSE etant 0.00 dans les fichiers reels, lot_ferme est
    infere depuis Profit / (deltaP * contrat * conv). Repli: lot restant.
    """
    contract = contract_size(t["symbol"])
    remaining = t["lot"]
    r_total = 0.0
    profit_sum = 0.0
    lots_inferred = []
    for i, c in enumerate(t["closes"]):
        last = (i == len(t["closes"]) - 1)
        profit_sum += c["profit"]
        if c["exitprice"] is None:
            anomalies.append("[%s] CLOSE sans ExitPrice a %s" % (t["file"], c["dt"]))
            continue
        pricediff = (c["exitprice"] - t["entry"]) * t["sign"]
        q2u = quote_to_usd(t["symbol"], c["exitprice"])
        ppl = pricediff * contract * (q2u if q2u else 1.0)  # profit par lot 1.0
        lot_c = None
        if abs(ppl) > 1.0:  # > 1 unite de devise par lot entier -> inference stable
            est = c["profit"] / ppl
            est = round(est / LOT_STEP) * LOT_STEP
            if LOT_STEP / 2 < est <= remaining + LOT_STEP / 2:
                lot_c = min(est, remaining)
        if lot_c is None:
            lot_c = remaining  # repli : ce CLOSE ferme le reste (cas breakeven)
        lots_inferred.append(lot_c)
        w = lot_c / t["lot"] if t["lot"] else 0.0
        r_total += pricediff / t["dist"] * w
        remaining = max(0.0, remaining - lot_c)
        c["lot_inferred"] = lot_c

    t["remaining"] = remaining
    if t["closes"] and remaining > LOT_STEP / 2 + 1e-9:
        anomalies.append("[%s] trade %s : lot residuel %.2f apres dernier CLOSE"
                         % (t["file"], t["entry_dt_s"], remaining))
    t["R"] = r_total
    t["profit"] = profit_sum
    # R net (couts inclus) via profit en devise, quand la conversion est connue
    q2u = quote_to_usd(t["symbol"], t["entry"])
    if q2u:
        risk_ccy = t["dist"] * contract * t["lot"] * q2u
        t["R_net"] = profit_sum / risk_ccy if risk_ccy > 0 else None
    else:
        t["R_net"] = None
    # controle de coherence signe(R) vs signe(profit)
    t["coherent"] = True
    if abs(r_total) > 0.03 and abs(profit_sum) > 0.05 and \
            (r_total > 0) != (profit_sum > 0):
        t["coherent"] = False
        anomalies.append("[%s] INCOHERENCE trade %s : R=%.2f mais profit=%.2f"
                         % (t["file"], t["entry_dt_s"], r_total, profit_sum))


# ------------------------------------------------------------------- buckets

def bucket_size_atr(v):
    if v is None:
        return "-"
    if v < 0.5:
        return "<0.5"
    if v < 1.0:
        return "0.5-1"
    if v < 2.0:
        return "1-2"
    return ">=2"


def bucket_ob_age(v):
    if v is None:
        return "-"
    if v <= 3:
        return "2-3"
    if v <= 6:
        return "4-6"
    return ">6"


def ctx_get(t, key, default="-"):
    v = t["ctx"].get(key, default)
    return v if v not in ("", None) else default


def enrich_flags(t):
    """Champs derives pour les tables/CSV."""
    c = t["ctx"]
    t["fvg_size_f"] = ffloat(c.get("fvg_size_atr"))
    t["ob_age_i"] = fint(c.get("ob_age"))
    t["liq_up_f"] = ffloat(c.get("liq_up_atr"))
    t["liq_dn_f"] = ffloat(c.get("liq_dn_atr"))
    liqs = [v for v in (t["liq_up_f"], t["liq_dn_f"]) if v is not None]
    t["liq_min_f"] = min(liqs) if liqs else None
    t["fvg_size_bucket"] = bucket_size_atr(t["fvg_size_f"])
    t["ob_age_bucket"] = bucket_ob_age(t["ob_age_i"]) if ctx_get(t, "ob_ctx") == "Y" else "-"
    t["liq_bucket"] = bucket_size_atr(t["liq_min_f"])
    t["fvg_x_near"] = "%s/near=%s" % (ctx_get(t, "fvg"), ctx_get(t, "fvg_near"))


# ---------------------------------------------------------------------- stats

def agg_stats(trades):
    n = len(trades)
    if n == 0:
        return None
    rs = [t["R"] for t in trades]
    wins = sum(1 for r in rs if r > 1e-9)
    gains = sum(r for r in rs if r > 0)
    losses = sum(r for r in rs if r < 0)
    pf = (gains / abs(losses)) if losses < 0 else float("inf")
    streak = best = 0
    for r in rs:  # trades supposes en ordre chronologique
        if r <= 1e-9:
            streak += 1
            best = max(best, streak)
        else:
            streak = 0
    return {
        "n": n,
        "winrate": 100.0 * wins / n,
        "avgR": sum(rs) / n,
        "sumR": sum(rs),
        "pf": pf,
        "max_losing_streak": best,
        "profit": sum(t["profit"] for t in trades),
    }


def group_stats(trades, keyfn):
    groups = OrderedDict()
    for t in trades:
        groups.setdefault(keyfn(t), []).append(t)
    return {k: agg_stats(v) for k, v in groups.items()}


def fmt_pf(pf):
    return "inf" if math.isinf(pf) else "%.2f" % pf


def md_table(stats_by_key, min_n=MIN_GROUP_N):
    """Table markdown ; retourne (texte, groupes_omis)."""
    keys = sorted(stats_by_key, key=lambda k: -stats_by_key[k]["n"])
    lines = ["| groupe | n | winrate% | avgR | sumR | PF |",
             "|---|---:|---:|---:|---:|---:|"]
    omitted = []
    for k in keys:
        s = stats_by_key[k]
        if s["n"] < min_n:
            omitted.append("%s (n=%d)" % (k, s["n"]))
            continue
        lines.append("| %s | %d | %.0f%% | %+.2f | %+.2f | %s |"
                     % (k, s["n"], s["winrate"], s["avgR"], s["sumR"], fmt_pf(s["pf"])))
    if len(lines) == 2:
        lines.append("| _(aucun groupe n>=%d)_ | | | | | |" % min_n)
    txt = "\n".join(lines)
    if omitted:
        txt += "\n\n_Omis (n<%d) : %s_" % (min_n, ", ".join(omitted))
    return txt


DIMENSIONS = [
    ("setup_family", lambda t: ctx_get(t, "setup_family")),
    ("regime", lambda t: ctx_get(t, "regime")),
    ("session", lambda t: ctx_get(t, "session")),
    ("htf_bias", lambda t: ctx_get(t, "htf_bias")),
    ("fvg x fvg_near", lambda t: t["fvg_x_near"]),
    ("fvg_mit", lambda t: ctx_get(t, "fvg_mit")),
    ("fvg_size_atr (buckets)", lambda t: t["fvg_size_bucket"]),
    ("ob_ctx", lambda t: ctx_get(t, "ob_ctx")),
    ("ob_age (buckets)", lambda t: t["ob_age_bucket"]),
    ("ote", lambda t: ctx_get(t, "ote")),
    ("amd", lambda t: ctx_get(t, "amd")),
    ("whiplash", lambda t: ctx_get(t, "whiplash")),
    ("liq min(up,dn) (buckets)", lambda t: t["liq_bucket"]),
]


# -------------------------------------------------------------------- sorties

CORE_CSV_COLS = ["file", "symbol", "tf", "entry_time", "exit_time", "dir",
                 "entry", "sl", "tp", "lot", "dist", "spread", "atr_entry",
                 "n_closes", "n_mgmt_events", "exit_reasons", "profit", "R",
                 "R_net", "coherent", "fvg_size_bucket", "ob_age_bucket",
                 "liq_bucket", "fvg_x_near", "liq_min_atr"]


def write_trades_csv(trades, path):
    flag_keys = sorted({k for t in trades for k in t["ctx"]})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CORE_CSV_COLS + flag_keys)
        for t in trades:
            last_close = t["closes"][-1] if t["closes"] else None
            row = [
                t["file"], t["symbol"], t["tf"], t["entry_dt_s"],
                last_close["dt"] if last_close else "",
                t["dir"],
                "%.5f" % t["entry"], "%.5f" % t["sl"],
                "%.5f" % t["tp"] if t["tp"] else "",
                "%.2f" % t["lot"], "%.5f" % t["dist"],
                "%.1f" % t["spread"] if t["spread"] is not None else "",
                "%.5f" % t["atr"] if t["atr"] is not None else "",
                len(t["closes"]), t["n_mgmt"],
                "+".join(c["exitreason"] for c in t["closes"]),
                "%.2f" % t["profit"], "%.4f" % t["R"],
                "%.4f" % t["R_net"] if t["R_net"] is not None else "",
                "Y" if t["coherent"] else "N",
                t["fvg_size_bucket"], t["ob_age_bucket"], t["liq_bucket"],
                t["fvg_x_near"],
                "%.2f" % t["liq_min_f"] if t["liq_min_f"] is not None else "",
            ]
            row += [t["ctx"].get(k, "") for k in flag_keys]
            w.writerow(row)


def write_md(trades, per_file_syms, control, path):
    L = []
    L.append("# SMC backtest — analyse des journaux EA_OMNI")
    L.append("")
    L.append("_Genere par `tools/analyze_smc_bt.py` le %s._"
             % datetime.now().strftime("%Y-%m-%d %H:%M"))
    L.append("")
    L.append("## Controles")
    L.append("")
    for line in control:
        L.append("- %s" % line)
    L.append("")
    L.append("## Stats globales par fichier / symbole")
    L.append("")
    L.append("| fichier | symbole | n | winrate% | avgR | sumR | PF | max losing streak | profit (devise) |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for (fname, sym), ts in per_file_syms.items():
        s = agg_stats(ts)
        L.append("| %s | %s | %d | %.0f%% | %+.2f | %+.2f | %s | %d | %+.2f |"
                 % (fname, sym, s["n"], s["winrate"], s["avgR"], s["sumR"],
                    fmt_pf(s["pf"]), s["max_losing_streak"], s["profit"]))
    L.append("")
    L.append("_R = somme des fractions fermees ponderees (base prix, hors couts) ;"
             " PF en R = somme R gagnants / |somme R perdants|. Le R net couts"
             " (base profit devise) est dans `smc_bt_trades.csv` colonne `R_net`._")
    for name, keyfn in DIMENSIONS:
        L.append("")
        L.append("## Par %s" % name)
        L.append("")
        L.append(md_table(group_stats(trades, keyfn)))
    L.append("")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


# ----------------------------------------------------------------------- main

def main(argv=None):
    global MIN_GROUP_N
    ap = argparse.ArgumentParser(description="Analyse des journaux de backtest EA_OMNI (SMC).")
    ap.add_argument("paths", nargs="*", default=[],
                    help="fichiers CSV ou motifs glob (defaut: pilote SMC)")
    ap.add_argument("--out-md", default=OUT_MD)
    ap.add_argument("--out-csv", default=OUT_CSV)
    ap.add_argument("--min-n", type=int, default=MIN_GROUP_N)
    args = ap.parse_args(argv)
    MIN_GROUP_N = args.min_n

    patterns = args.paths or [DEFAULT_LOG]
    files = []
    for p in patterns:
        hits = sorted(glob.glob(p))
        if hits:
            files.extend(hits)
        elif os.path.isfile(p):
            files.append(p)
        else:
            print("AVERTISSEMENT: aucun fichier pour '%s'" % p, file=sys.stderr)
    files = list(dict.fromkeys(files))
    if not files:
        print("ERREUR: aucun fichier de journal a analyser.", file=sys.stderr)
        return 2

    anomalies = []
    all_trades = []
    control = []
    n_enter_total = 0
    profit_all_rows = 0.0
    reason_counter = Counter()

    for path in files:
        rows, enc, bad = load_rows(path)
        reasons = Counter(r["reason"] for r in rows)
        reason_counter.update(reasons)
        n_enter = sum(reasons[k] for k in ENTER_REASONS)
        n_enter_total += n_enter
        profit_rows = sum(ffloat(r["profit"], 0.0) or 0.0 for r in rows)
        profit_all_rows += profit_rows
        if bad:
            anomalies.append("[%s] %d ligne(s) malformee(s) (<17 colonnes) ignoree(s)"
                             % (os.path.basename(path), bad))
        trades = pair_trades(rows, path, anomalies)
        for t in trades:
            compute_r(t, anomalies)
            enrich_flags(t)
        all_trades.extend(trades)
        control.append("%s : encodage=%s, %d lignes, %d ENTER, %d CLOSE, "
                       "%d trades apparies, somme Profit lignes = %+.2f"
                       % (os.path.basename(path), enc, len(rows), n_enter,
                          reasons[CLOSE_REASON], len(trades), profit_rows))

    closed = [t for t in all_trades if not t["unclosed"]]
    unclosed = [t for t in all_trades if t["unclosed"]]
    sum_profit = sum(t["profit"] for t in closed)
    sum_r = sum(t["R"] for t in closed)
    incoherent = [t for t in closed if not t["coherent"]]

    control.append("TOTAL : %d ENTER -> %d trades apparies (%d fermes, %d sans CLOSE)"
                   % (n_enter_total, len(all_trades), len(closed), len(unclosed)))
    control.append("Somme Profit (trades fermes) = %+.2f ; somme Profit (toutes lignes) = %+.2f"
                   % (sum_profit, profit_all_rows))
    control.append("Somme R (base prix, hors couts) = %+.2f ; R net moyen (couts inclus) = %+.3f"
                   % (sum_r, (sum(t["R_net"] for t in closed if t["R_net"] is not None)
                              / max(1, sum(1 for t in closed if t["R_net"] is not None)))))
    control.append("Trades avec signe R incoherent vs profit : %d" % len(incoherent))
    if anomalies:
        control.append("Anomalies detectees : %d (voir ci-dessous)" % len(anomalies))
        control.extend("ANOMALIE — " + a for a in anomalies[:50])
        if len(anomalies) > 50:
            control.append("... (%d anomalies supplementaires)" % (len(anomalies) - 50))
    else:
        control.append("Aucune anomalie d'appariement detectee.")

    # regroupement fichier/symbole (ordre chronologique preserve)
    per_file_syms = OrderedDict()
    for t in closed:
        per_file_syms.setdefault((t["file"], t["symbol"]), []).append(t)

    write_trades_csv(all_trades, args.out_csv)
    write_md(closed, per_file_syms, control, args.out_md)

    print("=== analyze_smc_bt ===")
    for line in control:
        print(line)
    print("Reasons rencontres :", dict(reason_counter))
    print("Ecrit :", args.out_md)
    print("Ecrit :", args.out_csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
