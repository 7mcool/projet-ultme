#!/usr/bin/env python3
"""Résout les SETUPS du moteur zone (table omni_setups) avec l'OHLC broker MT5.

POURQUOI CE FICHIER (brèche B11 — intégrité de la mesure) :
  Jusqu'ici `omni_setups` était WRITE-ONLY : `runner.py` INSÉRAIT chaque setup en
  `PENDING_FILL` et AUCUN code ne le résolvait jamais (aucun UPDATE status/result_r).
  L'espérance shadow « par instrument » du moteur zone était donc REVENDIQUÉE mais
  ne se produisait jamais. Le seul résolveur qui tournait (`shadow_resolve_mt5.py`)
  opère sur une AUTRE table (`shadow_outcomes`, système legacy CHoCH-H4).

  Ce script ferme enfin la boucle : il rejoue chaque setup limite non résolu sur les
  bougies POSTÉRIEURES au signal (anti-lookahead strict) et écrit son issue
  (FILLED→TP_HIT/SL_HIT/EXPIRED, ou CANCELLED si jamais rempli).

RÉUTILISATION : la logique de fill/résolution est celle, déjà éprouvée et PURE, de
  `shadow_resolve_mt5.resolve_pending_plan` — on ne la ré-implémente pas.

Pipeline (mêmes conventions CSV que shadow_resolve.sh, pour réutiliser l'export/import psql) :
  entrée  CSV : row_id,setup_id,symbol,dir,entry,sl,tp,signal_dt[,horizon_bars,plan_exp,order_kind]
  sortie  CSV : row_id,status,result_r,fill_dt,mfe_r,mae_r,bars_to_fill

Volontairement dépendance-légère (csv/datetime/math) : tourne sous le Python embarqué du
conteneur MT5/Wine, exactement comme shadow_resolve_mt5.py.
"""

import csv
import sys

# Réutilise la logique PURE + les utilitaires du résolveur legacy (même dossier).
from shadow_resolve_mt5 import (
    HORIZONS,  # noqa: F401  (gardé pour parité d'éventuelles extensions par-horizon)
    TIMEFRAMES,
    fmt_iso_dt,
    parse_dt,
    parse_float,
    resolve_pending_plan,
    round_num,
)

try:
    import MetaTrader5 as mt5
except ImportError:
    mt5 = None

import datetime as dt
import math
from collections import defaultdict

# Défauts alignés sur le moteur zone (strategy/backtest.py : horizon 24 bougies H4 ; entrée limite).
DEFAULT_HORIZON_BARS = 24          # bougies H4 d'observation (comme backtest.run(horizon=24))
DEFAULT_PLAN_EXP_BARS = 24         # péremption du fill : si jamais rempli dans l'horizon → CANCELLED
RESOLVABLE_IN = ("", "PENDING_FILL", "PENDING_MORE_BARS")


def resolve_setup_signal(row, rates, tf_minutes: int = 1):
    """Résout UN setup (fonction pure, testable hors MT5).

    row   : dict avec dir(BUY/SELL), entry, sl, tp, signal_dt('YYYY.MM.DD HH:MM'),
            optionnels horizon_bars, plan_exp, order_kind('limit'|'stop').
    rates : bougies OHLC du symbole (dict/np record : time(epoch s), high, low, close), triées.
    Retourne un dict {status, result_r, fill_dt, mfe_r, mae_r, bars_to_fill} prêt pour l'UPDATE.
    """
    empty = {"status": "", "result_r": "", "fill_dt": "", "mfe_r": "", "mae_r": "", "bars_to_fill": ""}
    direction = (row.get("dir") or "").upper()
    if direction not in ("BUY", "SELL"):
        return dict(empty, status="PLAN_INCOMPLETE")
    entry = parse_float(row.get("entry"))
    sl = parse_float(row.get("sl"))
    tp = parse_float(row.get("tp"))
    if entry is None or sl is None or tp is None or abs(entry - sl) <= 0:
        return dict(empty, status="PLAN_INCOMPLETE")
    try:
        sig_dt = parse_dt(row["signal_dt"])
    except Exception:
        return dict(empty, status="ERROR")

    horizon_bars = int(parse_float(row.get("horizon_bars")) or DEFAULT_HORIZON_BARS)
    plan_exp = int(parse_float(row.get("plan_exp")) or DEFAULT_PLAN_EXP_BARS)
    order_kind = (row.get("order_kind") or "limit").lower()

    # Convertit l'horizon (H4 = 240 min) en unités du TF résolveur réellement utilisé (tf_minutes).
    start_ts = int(sig_dt.timestamp())
    horizon_units = max(1, int(math.ceil((horizon_bars * 240.0) / tf_minutes)))
    max_fill_bars = max(1, int(math.ceil((plan_exp * 240.0) / tf_minutes)))
    usable = [r for r in rates if int(r["time"]) >= start_ts]
    # anti-lookahead STRICT : l'ordre est posé au close du signal → aucune bougie <= signal_dt.
    plan_bars = [r for r in usable[:horizon_units] if int(r["time"]) > start_ts]
    # window_complete sur len(usable) (comme le legacy shadow_resolve_mt5:317) : plan_bars retire la
    # bougie pile au signal, donc len(plan_bars) reste < horizon_units et RIEN ne se finaliserait jamais.
    window_complete = len(usable) >= horizon_units

    res = resolve_pending_plan(plan_bars, entry, sl, tp, direction, max_fill_bars,
                               window_complete, order_kind=order_kind)
    return {
        "status": res["status"],
        "result_r": round_num(res["result_r"], 4),
        "fill_dt": fmt_iso_dt(res["fill_ts"]) if res["fill_ts"] is not None else "",
        "mfe_r": round_num(res["mfe_r"], 4),
        "mae_r": round_num(res["mae_r"], 4),
        "bars_to_fill": "" if res["bars_to_fill"] is None else str(res["bars_to_fill"]),
    }


def _fetch_rates(symbol, rows):
    starts = []
    for row in rows:
        try:
            starts.append(parse_dt(row["signal_dt"]))
        except Exception:
            pass
    if not starts:
        return []
    start = min(starts) - dt.timedelta(minutes=10)
    end = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)
    mt5.symbol_select(symbol, True)
    for _label, tf, minutes in TIMEFRAMES:
        data = mt5.copy_rates_range(symbol, tf, start, end)
        if data is not None and len(data) > 0:
            return minutes, list(data)
    return 1, []


def main():
    if len(sys.argv) != 3:
        print("usage: omni_setups_resolve.py setups.csv results.csv", file=sys.stderr)
        return 2
    signals_path, results_path = sys.argv[1], sys.argv[2]
    with open(signals_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by_symbol = defaultdict(list)
    for row in rows:
        if (row.get("status") or "") in RESOLVABLE_IN:
            by_symbol[row["symbol"]].append(row)

    if mt5 is None:
        print("MetaTrader5 indisponible (hors conteneur MT5)", file=sys.stderr)
        return 4
    if not mt5.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe"):
        print(f"MT5 initialize failed: {mt5.last_error()}", file=sys.stderr)
        return 3

    results = []
    try:
        for symbol, symbol_rows in by_symbol.items():
            tf_min, rates = _fetch_rates(symbol, symbol_rows)
            print(f"[omni_setups_resolve] {symbol}: {len(rates)} bars M{tf_min}")
            for row in symbol_rows:
                out = resolve_setup_signal(row, rates, tf_min)
                out["row_id"] = row["row_id"]
                results.append(out)
    finally:
        mt5.shutdown()

    fields = ["row_id", "status", "result_r", "fill_dt", "mfe_r", "mae_r", "bars_to_fill"]
    with open(results_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(results)
    counts = defaultdict(int)
    for r in results:
        counts[r["status"]] += 1
    print("[omni_setups_resolve] done " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
