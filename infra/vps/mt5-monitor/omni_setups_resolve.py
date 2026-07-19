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
  entrée  CSV : row_id,setup_id,symbol,dir,entry,sl,tp,signal_dt
                [,horizon_bars,plan_exp,order_kind,lifecycle_closed_ts,lifecycle_reason]
  sortie  CSV : row_id,status,result_r,fill_dt,mfe_r,mae_r,bars_to_fill

Volontairement dépendance-légère (csv/datetime/math) : tourne sous le Python embarqué du
conteneur MT5/Wine, exactement comme shadow_resolve_mt5.py.
"""

import csv
import json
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
FINAL_STATUSES = {
    "TP_HIT", "SL_HIT", "EXPIRED", "CANCELLED", "AMBIGUOUS_FILL_BAR",
    "PLAN_INCOMPLETE", "ERROR",
}


def _direction_name(value):
    value = str(value or "").upper()
    if value in ("BUY", "LONG", "BULLISH"):
        return "BUY"
    if value in ("SELL", "SHORT", "BEARISH"):
        return "SELL"
    return ""


def _order_kind(entry, current_price, direction):
    if current_price is None:
        return "limit"
    if direction == "BUY":
        return "limit" if entry <= current_price else "stop"
    return "limit" if entry >= current_price else "stop"


def _float_list(value):
    if isinstance(value, list):
        raw = value
    else:
        raw = str(value or "").replace(";", ",").split(",")
    out = []
    for item in raw:
        parsed = parse_float(item)
        if parsed is not None:
            out.append(parsed)
    return out


def resolve_setup_signal(row, rates, tf_minutes: int = 1):
    """Résout UN setup (fonction pure, testable hors MT5).

    row   : dict avec dir(BUY/SELL), entry, sl, tp, signal_dt('YYYY.MM.DD HH:MM'),
            optionnels horizon_bars, plan_exp, order_kind('limit'|'stop').
    rates : bougies OHLC du symbole (dict/np record : time(epoch s), high, low, close), triées.
    Retourne un dict {status, result_r, fill_dt, mfe_r, mae_r, bars_to_fill} prêt pour l'UPDATE.
    """
    empty = {
        "status": "", "result_r": "", "fill_dt": "", "mfe_r": "",
        "mae_r": "", "mark_r": "", "bars_to_fill": "",
        "observed_bars": "0", "resolver_tf": f"M{tf_minutes}",
    }
    direction = _direction_name(row.get("dir"))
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
    horizon_minutes = parse_float(row.get("horizon_minutes"))
    plan_exp_minutes = parse_float(row.get("plan_exp_minutes"))
    if horizon_minutes is None:
        horizon_minutes = horizon_bars * 240.0
    if plan_exp_minutes is None:
        plan_exp_minutes = plan_exp * 240.0
    order_kind = (row.get("order_kind") or "limit").lower()
    lifecycle_closed_ts = parse_float(row.get("lifecycle_closed_ts"))

    # Convertit l'horizon (H4 = 240 min) en unités du TF résolveur réellement utilisé (tf_minutes).
    start_ts = int(sig_dt.timestamp())
    horizon_units = max(1, int(math.ceil(horizon_minutes / tf_minutes)))
    max_fill_bars = max(1, int(math.ceil(plan_exp_minutes / tf_minutes)))
    usable = [r for r in rates if int(r["time"]) >= start_ts]
    # anti-lookahead STRICT : l'ordre est posé au close du signal → aucune bougie <= signal_dt.
    post_signal_bars = [r for r in usable if int(r["time"]) > start_ts]
    plan_bars = post_signal_bars[:horizon_units]
    # Une bougie exactement au timestamp du signal est exclue : elle ne complète donc pas l'horizon.
    window_complete = len(plan_bars) >= horizon_units

    if lifecycle_closed_ts is not None:
        # Une bougie M1 n'est admissible au fill que si elle était entièrement clôturée avant
        # l'annulation. Une bougie à cheval sur le cutoff est volontairement exclue (conservateur).
        bar_seconds = max(1, tf_minutes) * 60
        eligible_fill_bars = sum(
            1 for r in plan_bars
            if int(r["time"]) + bar_seconds <= int(lifecycle_closed_ts)
        )
        # Après un fill admissible, les bougies suivantes restent dans plan_bars afin d'évaluer
        # normalement le trade jusqu'au SL/TP. Seule la fenêtre de REMPLISSAGE est raccourcie.
        max_fill_bars = min(max_fill_bars, eligible_fill_bars)
        if not plan_bars:
            return dict(empty, status="PENDING_MORE_BARS")
        # NE PAS forcer window_complete=True ici (bug corrigé 2026-07-19) : le cas
        # « jamais rempli avant le cutoff » est déjà tranché CANCELLED par la branche
        # len(bars) >= max_fill_bars (max_fill_bars <= len(plan_bars) par construction).
        # Le seul effet observable du forçage était de finaliser EXPIRED un trade REMPLI
        # sans touche TP/SL au close de la dernière bougie disponible À L'HEURE DU CRON
        # — un résultat final non déterministe. window_complete reste gouverné par
        # l'horizon (ligne du haut) : EXPIRED n'est marqué qu'à la fin d'horizon.

    res = resolve_pending_plan(plan_bars, entry, sl, tp, direction, max_fill_bars,
                               window_complete, order_kind=order_kind)
    return {
        "status": res["status"],
        "result_r": round_num(res["result_r"], 4),
        "fill_dt": fmt_iso_dt(res["fill_ts"]) if res["fill_ts"] is not None else "",
        "mfe_r": round_num(res["mfe_r"], 4),
        "mae_r": round_num(res["mae_r"], 4),
        "mark_r": round_num(res.get("mark_r"), 4),
        "bars_to_fill": "" if res["bars_to_fill"] is None else str(res["bars_to_fill"]),
        "observed_bars": str(res.get("observed_bars", len(plan_bars))),
        "resolver_tf": f"M{tf_minutes}",
    }


def _load_meta(row):
    try:
        value = json.loads(row.get("shadow_json") or "{}")
        return value if isinstance(value, dict) else {}
    except (TypeError, ValueError):
        return {}


def _valid_plan(entry, sl, tp, direction):
    if None in (entry, sl, tp) or abs(entry - sl) <= 0:
        return False
    if direction == "BUY":
        return sl < entry < tp
    if direction == "SELL":
        return tp < entry < sl
    return False


def _base_plan(entry, sl, reward_r, direction, current_price, kind=None):
    sign = 1 if direction == "BUY" else -1
    risk = abs(entry - sl)
    return {
        "entry": entry,
        "sl": sl,
        "tp": entry + sign * reward_r * risk,
        "planned_rr": reward_r,
        "order_kind": kind or _order_kind(entry, current_price, direction),
        "direction": direction,
        "origin": "OMNI",
    }


def _tc_plans(meta, current_price):
    """Construit des plans TC uniquement depuis le snapshot frais du signal."""
    source = meta.get("source_status") or {}
    tc_status = str((source.get("tc") or {}).get("status") or "UNKNOWN").upper()
    detail_status = str((source.get("tc_detail") or {}).get("status") or "UNKNOWN").upper()
    fields = meta.get("tc_detail") or (source.get("tc_detail") or {}).get("fields") or {}
    if tc_status != "OK" or detail_status != "OK":
        return {}, {"tc_levels": f"TC_NOT_FRESH:{tc_status}/{detail_status}"}

    direction = _direction_name(fields.get("trend"))
    entries = _float_list(fields.get("entry"))
    targets = _float_list(fields.get("targets"))
    pivot = parse_float(fields.get("pivot"))
    if not direction or not entries or not targets or pivot is None:
        return {}, {"tc_levels": "TC_LEVELS_INCOMPLETE"}

    entry = sum(entries) / len(entries)
    plans = {}
    for index, target in enumerate(targets[:3], 1):
        if not _valid_plan(entry, pivot, target, direction):
            continue
        risk = abs(entry - pivot)
        plans[f"tc_target{index}"] = {
            "entry": entry,
            "sl": pivot,
            "tp": target,
            "planned_rr": abs(target - entry) / risk,
            "order_kind": _order_kind(entry, current_price, direction),
            "direction": direction,
            "origin": "TRADING_CENTRAL",
            "horizon": fields.get("horizon") or "unknown",
            "published": fields.get("published"),
            "assessment": fields.get("assessment"),
        }
    if not plans:
        return {}, {"tc_levels": "TC_LEVELS_INCOHERENT"}
    return plans, {}


def build_resolver_plans(row):
    """Normalise les variantes v2 et reconstruit honnêtement les anciennes lignes."""
    meta = _load_meta(row)
    shadow = meta.get("shadow") or {}
    direction = _direction_name(row.get("dir"))
    entry = parse_float(row.get("entry"))
    sl = parse_float(row.get("sl"))
    tp = parse_float(row.get("tp"))
    current_price = parse_float(shadow.get("current_price"))
    if current_price is None:
        current_price = parse_float(meta.get("cur_price"))

    plans = {}
    unsupported = dict(shadow.get("unsupported") or {})
    raw_plans = shadow.get("plans") or {}
    if isinstance(raw_plans, dict):
        for name, raw in raw_plans.items():
            if not isinstance(raw, dict):
                unsupported[name] = "INVALID_PLAN_OBJECT"
                continue
            plan_direction = _direction_name(raw.get("direction")) or direction
            p_entry = parse_float(raw.get("entry"))
            p_sl = parse_float(raw.get("sl"))
            p_tp = parse_float(raw.get("tp"))
            if not _valid_plan(p_entry, p_sl, p_tp, plan_direction):
                unsupported[name] = "INCOHERENT_LEVELS"
                continue
            plans[name] = {
                "entry": p_entry, "sl": p_sl, "tp": p_tp,
                "planned_rr": abs(p_tp - p_entry) / abs(p_entry - p_sl),
                "order_kind": str(raw.get("order_kind") or
                                  _order_kind(p_entry, current_price, plan_direction)).lower(),
                "direction": plan_direction,
                "origin": str(raw.get("origin") or "OMNI"),
            }

    # Les plans de base restent reconstructibles même pour les 13 lignes legacy.
    if _valid_plan(entry, sl, tp, direction):
        primary_kind = str(row.get("order_kind") or
                           _order_kind(entry, current_price, direction)).lower()
        plans["baseline_1r"] = {
            "entry": entry, "sl": sl, "tp": tp,
            "planned_rr": abs(tp - entry) / abs(entry - sl),
            "order_kind": primary_kind, "direction": direction, "origin": "OMNI",
        }
        plans.setdefault("baseline_2r", _base_plan(
            entry, sl, 2.0, direction, current_price, primary_kind))
        plans.setdefault("baseline_3r", _base_plan(
            entry, sl, 3.0, direction, current_price, primary_kind))

        entry_035 = parse_float(shadow.get("entry_035"))
        if entry_035 is not None:
            plans.setdefault("entry_035_1r", _base_plan(
                entry_035, sl, 1.0, direction, current_price))
        if current_price is not None and _valid_plan(
                current_price, sl,
                current_price + (1 if direction == "BUY" else -1) * abs(current_price - sl),
                direction):
            plans["entry_market_1r"] = _base_plan(
                current_price, sl, 1.0, direction, current_price, "market")
            unsupported.pop("entry_market_1r", None)
        else:
            unsupported.setdefault("entry_market_1r", "CURRENT_PRICE_NOT_CAPTURED_OR_INVALID")

    # Objectifs contextuels (pivots/1R) déjà figés par OMNI.
    for index, target in enumerate(meta.get("tp_scenarios") or [], 1):
        price = parse_float((target or {}).get("price"))
        if "baseline_1r" not in plans or not _valid_plan(entry, sl, price, direction):
            continue
        name = f"context_target{index}"
        plans[name] = {
            "entry": entry, "sl": sl, "tp": price,
            "planned_rr": abs(price - entry) / abs(entry - sl),
            "order_kind": plans["baseline_1r"]["order_kind"],
            "direction": direction,
            "origin": str((target or {}).get("kind") or "CONTEXT"),
        }

    tc_plans, tc_unsupported = _tc_plans(meta, current_price)
    plans.update(tc_plans)
    unsupported.update(tc_unsupported)
    unsupported.setdefault(
        "management_be_1r",
        "RULE_NOT_PRE_REGISTERED_INTRABAR_RESULT_NOT_FABRICATED")
    unsupported.setdefault(
        "management_trailing",
        "TRAIL_DISTANCE_AND_UPDATE_RULE_NOT_PRE_REGISTERED")
    unsupported.setdefault(
        "management_partial",
        "PARTIAL_FRACTION_AND_REMAINDER_RULE_NOT_PRE_REGISTERED")
    return plans, unsupported


def _json_number(value):
    parsed = parse_float(value)
    return parsed if parsed is not None else None


def resolve_setup_variants(row, rates, tf_minutes=1):
    plans, unsupported = build_resolver_plans(row)
    results = {}
    for name, plan in sorted(plans.items()):
        variant_row = dict(row)
        variant_row.update({
            "dir": plan["direction"],
            "entry": str(plan["entry"]),
            "sl": str(plan["sl"]),
            "tp": str(plan["tp"]),
            "order_kind": plan["order_kind"],
        })
        outcome = resolve_setup_signal(variant_row, rates, tf_minutes)
        results[name] = {
            **plan,
            "status": outcome["status"],
            "result_r": _json_number(outcome["result_r"]),
            "mark_r": _json_number(outcome["mark_r"]),
            "mfe_r": _json_number(outcome["mfe_r"]),
            "mae_r": _json_number(outcome["mae_r"]),
            "fill_dt": outcome["fill_dt"] or None,
            "bars_to_fill": int(outcome["bars_to_fill"]) if outcome["bars_to_fill"] else None,
            "observed_bars": int(outcome["observed_bars"] or 0),
            "resolver_tf": outcome["resolver_tf"],
            "final": outcome["status"] in FINAL_STATUSES,
        }
    return {
        "schema_version": 1,
        "plans": results,
        "unsupported": unsupported,
    }


def _fetch_rates(symbol, rows):
    starts = []
    for row in rows:
        try:
            starts.append(parse_dt(row["signal_dt"]))
        except Exception:
            pass
    if not starts:
        # Toujours un tuple (tf_minutes, rates) : l'appelant dépaquette systématiquement.
        return 1, []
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
                out["variant_results"] = json.dumps(
                    resolve_setup_variants(row, rates, tf_min),
                    ensure_ascii=False, separators=(",", ":"))
                out["row_id"] = row["row_id"]
                results.append(out)
    finally:
        mt5.shutdown()

    fields = [
        "row_id", "status", "result_r", "fill_dt", "mfe_r", "mae_r",
        "mark_r", "bars_to_fill", "observed_bars", "resolver_tf",
        "variant_results",
    ]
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
