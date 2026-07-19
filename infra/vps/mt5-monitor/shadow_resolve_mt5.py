#!/usr/bin/env python3
"""Resolve OMNI shadow signals with broker OHLC from MetaTrader 5.

Input CSV: exported shadow_outcomes rows (optionally with plan B/C columns
           b_entry,b_sl,b_tp,b_status,c_entry,c_sl,c_tp,c_status,plan_exp).
Output CSV: signal_id,status,status_reason,hit,hit_dt,bars_to_hit,result_r,
            mfe_r,mae_r,observed_bars,resolver_tf,last_close,close_r,
            per-horizon columns, then b_status,b_fill_dt,b_bars_to_fill,
            b_result_r,b_mfe_r,b_mae_r and the same c_* columns (always
            present, empty when the signal carries no plan).

The script is intentionally dependency-light because it runs under the Windows
Python embedded in the MT5/Wine container.
"""

import csv
import datetime as dt
import math
import sys
from collections import defaultdict

try:
    import MetaTrader5 as mt5
except ImportError:
    # Import tolerant : permet d'importer la logique pure (resolve_pending_plan)
    # dans un test offline sans MetaTrader5. En prod (conteneur MT5) le module
    # est present et le comportement est strictement identique.
    mt5 = None

if mt5 is not None:
    TIMEFRAMES = [
        ("M1", mt5.TIMEFRAME_M1, 1),
        ("M5", mt5.TIMEFRAME_M5, 5),
        ("M15", mt5.TIMEFRAME_M15, 15),
        ("H1", mt5.TIMEFRAME_H1, 60),
    ]
else:
    TIMEFRAMES = [
        ("M1", None, 1),
        ("M5", None, 5),
        ("M15", None, 15),
        ("H1", None, 60),
    ]

# Plans d'entree alternatifs (limit orders B/C) — voir contrat A/B/C.
PLAN_PREFIXES = ("b", "c", "d")
# v2.14 : b/c = ordres LIMIT (pullback), d = ordre STOP (cassure, fill inverse).
PLAN_ORDER_KIND = {"b": "limit", "c": "limit", "d": "stop"}
PLAN_RESULT_KEYS = ("status", "fill_dt", "bars_to_fill", "result_r", "mfe_r", "mae_r")
# Statuts pour lesquels le resolveur (re)simule un plan ; tout statut final est laisse tel quel.
PLAN_RESOLVABLE_STATUSES = ("", "PENDING_FILL", "PENDING_MORE_BARS")

HORIZONS = [
    ("1h", 60),
    ("3h", 180),
    ("6h", 360),
    ("12h", 720),
    ("24h", 1440),
]


def parse_float(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def parse_dt(value):
    # EA/DB formats. Preserve seconds when the database export provides them:
    # truncating 14:26:59 to 14:26 could otherwise admit a pre-signal M1 bar.
    for fmt in ("%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M"):
        try:
            return dt.datetime.strptime(value, fmt).replace(tzinfo=dt.timezone.utc)
        except ValueError:
            pass
    raise ValueError(f"unsupported datetime: {value!r}")


def fmt_dt(ts):
    return dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).strftime("%Y.%m.%d %H:%M")


def round_num(value, digits=6):
    if value is None:
        return ""
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return ""
    return f"{value:.{digits}f}"


def scan_window(direction, entry, sl, tp, risk, window):
    if not window:
        return {
            "hit": "NO_DATA",
            "r": "",
            "mfe": "",
            "mae": "",
            "close": "",
            "bars": "0",
        }

    target_r = abs(tp - entry) / risk
    if direction == "BUY":
        mfe = max((float(r["high"]) - entry) / risk for r in window)
        mae = max((entry - float(r["low"])) / risk for r in window)
        close_r = (float(window[-1]["close"]) - entry) / risk
    else:
        mfe = max((entry - float(r["low"])) / risk for r in window)
        mae = max((float(r["high"]) - entry) / risk for r in window)
        close_r = (entry - float(window[-1]["close"])) / risk

    out = {
        "hit": "NONE",
        "r": round_num(close_r, 4),
        "mfe": round_num(mfe, 4),
        "mae": round_num(mae, 4),
        "close": round_num(close_r, 4),
        "bars": str(len(window)),
    }
    for r in window:
        high = float(r["high"])
        low = float(r["low"])
        if direction == "BUY":
            tp_hit = high >= tp
            sl_hit = low <= sl
        else:
            tp_hit = low <= tp
            sl_hit = high >= sl
        if tp_hit and sl_hit:
            out["hit"] = "BOTH"
            out["r"] = ""
            return out
        if tp_hit:
            out["hit"] = "TP"
            out["r"] = round_num(target_r, 4)
            return out
        if sl_hit:
            out["hit"] = "SL"
            out["r"] = "-1.0000"
            return out
    return out


def resolve_pending_plan(bars, entry, sl, tp, direction, max_fill_bars, window_complete, order_kind="limit"):
    """Simule un ordre limite, stop ou marché sur des bougies déjà filtrées.

    order_kind : "limit" (fill quand le prix REVIENT sur entry : BUY low<=entry),
                 "stop"  (fill quand le prix FRANCHIT entry : BUY high>=entry), ou
                 "market" (position ouverte au prix snapshot avant la première bougie).
                 NOTE (pre-enregistre, honnete) : le fill stop est simule AU prix entry —
                 legerement optimiste en cas de gap (le reel glisserait au-dela), symetrique
                 de l'optimisme du limit qui obtient toujours exactement entry.

    Fonction PURE (aucune dependance MetaTrader5) pour rester testable offline.

    bars           : bougies triees, STRICTEMENT posterieures a signal_dt (anti-lookahead :
                     l'ordre est pose au close du signal, aucune bougie <= signal_dt ne peut
                     le remplir), et limitees a la fenetre horizon du plan A.
                     Chaque bougie expose "time", "high", "low", "close" (dict ou np record).
    entry/sl/tp    : niveaux du plan ; direction : "BUY" ou "SELL".
    max_fill_bars  : nb de bougies OBSERVEES (temps de marche, week-ends exclus de fait)
                     dans lesquelles le fill doit arriver (plan_exp*60 en M1), sinon CANCELLED.
    window_complete: True si la fenetre horizon du plan A est complete (assez de bougies
                     imprimees) -> fin d'horizon sans touche = EXPIRED, sinon PENDING_MORE_BARS.

    Retourne un dict :
      status       : PENDING_MORE_BARS | PENDING_FILL | CANCELLED | AMBIGUOUS_FILL_BAR |
                     TP_HIT | SL_HIT | EXPIRED
      fill_ts      : epoch (int) de la bougie de fill, ou None
      bars_to_fill : nb de bougies apres le signal jusqu'au fill (1-based), ou None
      result_r     : +|tp-entry|/|entry-sl| si TP, -1.0 si SL, close_r si EXPIRED,
                     None sinon (CANCELLED/pending/ambigu -> NULL, jamais 0)
      mfe_r, mae_r : extremes en R depuis le fill (bougie de fill incluse), ou None
    """
    out = {
        "status": "PENDING_MORE_BARS",
        "fill_ts": None,
        "bars_to_fill": None,
        "result_r": None,
        "mfe_r": None,
        "mae_r": None,
        "mark_r": None,
        "observed_bars": len(bars),
    }
    if not bars:
        # Aucune bougie observee apres le signal : on attend le prochain cycle.
        return out

    risk = abs(entry - sl)
    if risk <= 0:
        return out

    # --- Phase FILL : premiere bougie qui atteint le niveau limite ---
    fill_idx = 0 if order_kind == "market" else None
    if order_kind != "market":
        fill_scan = bars if len(bars) <= max_fill_bars else bars[:max_fill_bars]
        for idx, r in enumerate(fill_scan):
            low = float(r["low"])
            high = float(r["high"])
            if order_kind == "stop":
                filled = (high >= entry) if direction == "BUY" else (low <= entry)
            else:
                filled = (low <= entry) if direction == "BUY" else (high >= entry)
            if filled:
                fill_idx = idx
                break

    if fill_idx is None:
        if len(bars) >= max_fill_bars or window_complete:
            # Fenetre de fill (ou horizon) entierement observee sans fill.
            out["status"] = "CANCELLED"
        else:
            out["status"] = "PENDING_FILL"
        return out

    fill_bar = bars[fill_idx]
    out["fill_ts"] = int(fill_bar["time"])
    out["bars_to_fill"] = fill_idx + 1
    target_r = abs(tp - entry) / risk

    # --- MFE/MAE en R depuis le fill (bougie de fill incluse) ---
    post = bars[fill_idx:]
    if direction == "BUY":
        out["mfe_r"] = max((float(r["high"]) - entry) / risk for r in post)
        out["mae_r"] = max((entry - float(r["low"])) / risk for r in post)
        close_r = (float(post[-1]["close"]) - entry) / risk
    else:
        out["mfe_r"] = max((entry - float(r["low"])) / risk for r in post)
        out["mae_r"] = max((float(r["high"]) - entry) / risk for r in post)
        close_r = (entry - float(post[-1]["close"])) / risk
    out["mark_r"] = close_r

    # --- Bougie de fill : SL et/ou TP touches dans la MEME bougie ---
    fh = float(fill_bar["high"])
    fl = float(fill_bar["low"])
    if direction == "BUY":
        fill_bar_sl = fl <= sl
        fill_bar_tp = fh >= tp
    else:
        fill_bar_sl = fh >= sl
        fill_bar_tp = fl <= tp
    if fill_bar_sl and fill_bar_tp:
        out["status"] = "AMBIGUOUS_FILL_BAR"
        return out
    if fill_bar_sl:
        # Conservateur : SL touche sur la bougie de fill = perte.
        out["status"] = "SL_HIT"
        out["result_r"] = -1.0
        return out
    if order_kind == "market" and fill_bar_tp:
        # Le prix marché est capturé avant cette première bougie. Contrairement
        # à un ordre conditionnel, le TP seul est donc nécessairement post-fill.
        out["status"] = "TP_HIT"
        out["result_r"] = target_r
        return out
    # TP seul sur la bougie de fill : ordre fill/TP inconnu -> on ne credite PAS le TP
    # (conservateur), la simulation continue sur les bougies suivantes.

    # --- Apres fill : premier-touche TP/SL (meme logique que le plan A) ---
    for r in bars[fill_idx + 1:]:
        high = float(r["high"])
        low = float(r["low"])
        if direction == "BUY":
            tp_hit = high >= tp
            sl_hit = low <= sl
        else:
            tp_hit = low <= tp
            sl_hit = high >= sl
        if tp_hit and sl_hit:
            # TP et SL dans la meme bougie apres le fill : conservateur = SL.
            out["status"] = "SL_HIT"
            out["result_r"] = -1.0
            return out
        if tp_hit:
            out["status"] = "TP_HIT"
            out["result_r"] = target_r
            return out
        if sl_hit:
            out["status"] = "SL_HIT"
            out["result_r"] = -1.0
            return out

    # --- Fin des bougies sans touche ---
    if window_complete:
        out["status"] = "EXPIRED"
        out["result_r"] = close_r
    else:
        out["status"] = "PENDING_MORE_BARS"
    return out


def fmt_iso_dt(ts):
    # ISO pour cast direct en timestamptz cote Postgres (b_fill_dt/c_fill_dt).
    return dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00")


def empty_plan_outputs():
    out = {}
    for prefix in PLAN_PREFIXES:
        for key in PLAN_RESULT_KEYS:
            out[prefix + "_" + key] = ""
    return out


def resolve_plans(row, tf_label, tf_minutes, rates):
    """Resout les plans B/C d'un signal, SANS toucher a la logique du plan A.

    Compat descendante : si les colonnes b_entry/... sont absentes du CSV
    (export ancien / signal pre-2.12) ou vides, les sorties restent vides et
    l'UPDATE SQL n'ecrase rien.
    """
    out = empty_plan_outputs()

    direction = (row.get("dir") or "").upper()
    if direction not in ("BUY", "SELL"):
        return out
    try:
        sig_dt = parse_dt(row["signal_dt"])
    except Exception:
        return out

    plan_exp = int(parse_float(row.get("plan_exp")) or 6)
    horizon_bars = int(parse_float(row.get("horizon_bars")) or 24)
    start_ts = int(sig_dt.timestamp())

    # Meme fenetre horizon que le plan A (resolve_one), puis filtrage anti-lookahead
    # STRICT (> signal_dt) : l'ordre limite est pose au close du signal.
    horizon_units = max(1, int(math.ceil((horizon_bars * 60.0) / max(1, tf_minutes))))
    usable = [r for r in rates if int(r["time"]) >= start_ts]
    plan_bars = [r for r in usable[:horizon_units] if int(r["time"]) > start_ts]
    window_complete = len(usable) >= horizon_units
    # plan_exp bougies H1 sans fill -> annulation ; en unites du TF resolveur.
    max_fill_bars = max(1, int(math.ceil((plan_exp * 60.0) / max(1, tf_minutes))))

    for prefix in PLAN_PREFIXES:
        status_in = (row.get(prefix + "_status") or "").strip().upper()
        entry = parse_float(row.get(prefix + "_entry"))
        sl = parse_float(row.get(prefix + "_sl"))
        tp = parse_float(row.get(prefix + "_tp"))
        if entry is None or sl is None or tp is None:
            continue  # pas de plan : sorties vides
        if status_in not in PLAN_RESOLVABLE_STATUSES:
            continue  # statut final deja en base : on ne recalcule pas
        if abs(entry - sl) <= 0:
            continue
        if not rates:
            out[prefix + "_status"] = "NO_PRICE_DATA"
            continue
        res = resolve_pending_plan(
            plan_bars, entry, sl, tp, direction, max_fill_bars, window_complete,
            order_kind=PLAN_ORDER_KIND.get(prefix, "limit")
        )
        out[prefix + "_status"] = res["status"]
        out[prefix + "_fill_dt"] = fmt_iso_dt(res["fill_ts"]) if res["fill_ts"] is not None else ""
        out[prefix + "_bars_to_fill"] = "" if res["bars_to_fill"] is None else str(res["bars_to_fill"])
        out[prefix + "_result_r"] = round_num(res["result_r"], 4)
        out[prefix + "_mfe_r"] = round_num(res["mfe_r"], 4)
        out[prefix + "_mae_r"] = round_num(res["mae_r"], 4)
    return out


def load_signals(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by_symbol = defaultdict(list)
    for row in rows:
        by_symbol[row["symbol"]].append(row)
    return rows, by_symbol


def fetch_rates(symbol, rows):
    starts = []
    for row in rows:
        try:
            starts.append(parse_dt(row["signal_dt"]))
        except Exception:
            pass
    if not starts:
        return "", []

    start = min(starts) - dt.timedelta(minutes=10)
    # Use now instead of max+N days so Friday Forex signals remain pending until the market prints more bars.
    end = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)

    mt5.symbol_select(symbol, True)
    for label, tf, minutes in TIMEFRAMES:
        data = mt5.copy_rates_range(symbol, tf, start, end)
        if data is not None and len(data) > 0:
            return label, list(data)
    return "", []


def resolve_one(row, tf_label, tf_minutes, rates):
    signal_id = row["signal_id"]
    symbol = row["symbol"]
    direction = (row.get("dir") or "").upper()
    entry = parse_float(row.get("entry"))
    sl = parse_float(row.get("sl"))
    tp = parse_float(row.get("tp"))
    horizon_bars = int(parse_float(row.get("horizon_bars")) or 24)

    base = {
        "signal_id": signal_id,
        "status": "ERROR",
        "status_reason": "",
        "hit": "",
        "hit_dt": "",
        "bars_to_hit": "",
        "result_r": "",
        "mfe_r": "",
        "mae_r": "",
        "observed_bars": "0",
        "resolver_tf": tf_label,
        "last_close": "",
        "close_r": "",
    }
    for suffix, _minutes in HORIZONS:
        base[f"hit_{suffix}"] = ""
        base[f"r_{suffix}"] = ""
        base[f"mfe_{suffix}"] = ""
        base[f"mae_{suffix}"] = ""
        base[f"close_{suffix}"] = ""
        base[f"bars_{suffix}"] = ""

    if direction not in ("BUY", "SELL") or entry is None or sl is None or tp is None:
        base["status"] = "PLAN_INCOMPLETE"
        base["status_reason"] = "direction/entry/sl/tp manquant"
        return base

    risk = abs(entry - sl)
    if risk <= 0:
        base["status"] = "PLAN_INCOMPLETE"
        base["status_reason"] = "risque nul: entry=sl"
        return base

    try:
        sig_dt = parse_dt(row["signal_dt"])
    except Exception:
        base["status"] = "ERROR"
        base["status_reason"] = "signal_dt illisible"
        return base

    start_ts = int(sig_dt.timestamp())
    usable = [r for r in rates if int(r["time"]) >= start_ts]
    if not usable:
        base["status"] = "NO_PRICE_DATA"
        base["status_reason"] = f"aucune bougie {tf_label} apres {row.get('signal_dt')} pour {symbol}"
        return base

    horizon_units = max(1, int(math.ceil((horizon_bars * 60.0) / max(1, tf_minutes))))
    scan = usable[:horizon_units]
    base["observed_bars"] = str(len(scan))
    base["last_close"] = round_num(float(scan[-1]["close"]), 6)

    if direction == "BUY":
        mfe = max((float(r["high"]) - entry) / risk for r in scan)
        mae = max((entry - float(r["low"])) / risk for r in scan)
        close_r = (float(scan[-1]["close"]) - entry) / risk
        target_r = abs(tp - entry) / risk
    else:
        mfe = max((entry - float(r["low"])) / risk for r in scan)
        mae = max((float(r["high"]) - entry) / risk for r in scan)
        close_r = (entry - float(scan[-1]["close"])) / risk
        target_r = abs(entry - tp) / risk

    base["mfe_r"] = round_num(mfe, 4)
    base["mae_r"] = round_num(mae, 4)
    base["close_r"] = round_num(close_r, 4)

    for suffix, minutes in HORIZONS:
        units = max(1, int(math.ceil(minutes / max(1, tf_minutes))))
        window = usable[:units]
        metrics = scan_window(direction, entry, sl, tp, risk, window)
        if len(window) < units:
            metrics["hit"] = "PENDING" if metrics["hit"] == "NONE" else metrics["hit"]
        base[f"hit_{suffix}"] = metrics["hit"]
        base[f"r_{suffix}"] = metrics["r"]
        base[f"mfe_{suffix}"] = metrics["mfe"]
        base[f"mae_{suffix}"] = metrics["mae"]
        base[f"close_{suffix}"] = metrics["close"]
        base[f"bars_{suffix}"] = metrics["bars"]

    for idx, r in enumerate(scan, start=1):
        high = float(r["high"])
        low = float(r["low"])
        if direction == "BUY":
            tp_hit = high >= tp
            sl_hit = low <= sl
        else:
            tp_hit = low <= tp
            sl_hit = high >= sl

        if tp_hit and sl_hit:
            base["status"] = "BOTH_HIT_SAME_BAR"
            base["status_reason"] = f"TP et SL touches dans la meme bougie {tf_label}; ordre exact inconnu"
            base["hit"] = "BOTH"
            base["hit_dt"] = fmt_dt(r["time"])
            base["bars_to_hit"] = str(idx)
            base["result_r"] = ""
            return base
        if tp_hit:
            base["status"] = "TP_HIT"
            base["status_reason"] = f"TP touche en premier sur {tf_label}"
            base["hit"] = "TP"
            base["hit_dt"] = fmt_dt(r["time"])
            base["bars_to_hit"] = str(idx)
            base["result_r"] = round_num(target_r, 4)
            return base
        if sl_hit:
            base["status"] = "SL_HIT"
            base["status_reason"] = f"SL touche en premier sur {tf_label}"
            base["hit"] = "SL"
            base["hit_dt"] = fmt_dt(r["time"])
            base["bars_to_hit"] = str(idx)
            base["result_r"] = "-1.0000"
            return base

    if len(scan) >= horizon_units:
        base["status"] = "EXPIRED"
        base["status_reason"] = f"ni TP ni SL apres {horizon_bars} bougies H1 equivalentes"
        base["hit"] = "NONE"
        base["result_r"] = round_num(close_r, 4)
    else:
        base["status"] = "PENDING_MORE_BARS"
        base["status_reason"] = f"{len(scan)}/{horizon_units} bougies {tf_label} disponibles; marche ferme ou historique incomplet"
        base["hit"] = "NONE"
        base["result_r"] = round_num(close_r, 4)
    return base


def main():
    if len(sys.argv) != 3:
        print("usage: shadow_resolve_mt5.py signals.csv results.csv", file=sys.stderr)
        return 2

    signals_path, results_path = sys.argv[1], sys.argv[2]
    rows, by_symbol = load_signals(signals_path)

    if mt5 is None:
        print("MetaTrader5 module indisponible (execution hors conteneur MT5)", file=sys.stderr)
        return 4

    ok = mt5.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe")
    if not ok:
        print(f"MT5 initialize failed: {mt5.last_error()}", file=sys.stderr)
        return 3

    results = []
    try:
        rate_cache = {}
        for symbol, symbol_rows in by_symbol.items():
            tf_label, rates = fetch_rates(symbol, symbol_rows)
            tf_minutes = next((m for label, _, m in TIMEFRAMES if label == tf_label), 1)
            rate_cache[symbol] = (tf_label, tf_minutes, rates)
            print(f"[shadow_resolve] {symbol}: {len(rates)} bars {tf_label or 'NO_DATA'}")

        for row in rows:
            tf_label, tf_minutes, rates = rate_cache.get(row["symbol"], ("", 1, []))
            result = resolve_one(row, tf_label, tf_minutes, rates)
            # Plans B/C : logique separee, le plan A ci-dessus reste inchange.
            result.update(resolve_plans(row, tf_label, tf_minutes, rates))
            results.append(result)
    finally:
        mt5.shutdown()

    fields = [
        "signal_id",
        "status",
        "status_reason",
        "hit",
        "hit_dt",
        "bars_to_hit",
        "result_r",
        "mfe_r",
        "mae_r",
        "observed_bars",
        "resolver_tf",
        "last_close",
        "close_r",
    ]
    for suffix, _minutes in HORIZONS:
        fields += [
            f"hit_{suffix}",
            f"r_{suffix}",
            f"mfe_{suffix}",
            f"mae_{suffix}",
            f"close_{suffix}",
            f"bars_{suffix}",
        ]
    # Colonnes plans B/C — TOUJOURS presentes dans le CSV de sortie (vides si pas
    # de plan) ; l'ordre doit correspondre a la table d'import de shadow_resolve.sh.
    for prefix in PLAN_PREFIXES:
        for key in PLAN_RESULT_KEYS:
            fields.append(prefix + "_" + key)
    with open(results_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    counts = defaultdict(int)
    for row in results:
        counts[row["status"]] += 1
    print("[shadow_resolve] done " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
