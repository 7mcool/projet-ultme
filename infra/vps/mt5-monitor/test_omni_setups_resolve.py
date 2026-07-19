import datetime as dt
import importlib
import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
resolver = importlib.import_module("omni_setups_resolve")


def _row(**overrides):
    row = {
        "dir": "BUY", "entry": "100", "sl": "90", "tp": "110",
        "signal_dt": "2026.07.19 00:00", "horizon_bars": "1",
        "plan_exp": "1", "order_kind": "limit",
    }
    row.update(overrides)
    return row


def test_pending_more_bars_remains_resolvable():
    assert "PENDING_MORE_BARS" in resolver.RESOLVABLE_IN


def test_signal_bar_is_not_counted_as_completed_horizon():
    start = int(dt.datetime(2026, 7, 19, tzinfo=dt.timezone.utc).timestamp())
    # La bougie au timestamp du signal est exclue. Il reste 239 M1, pas les 240 requises.
    rates = [{"time": start + i * 60, "high": 105.0, "low": 101.0, "close": 102.0}
             for i in range(240)]
    out = resolver.resolve_setup_signal(_row(), rates)
    assert out["status"] == "PENDING_FILL"


def test_fill_after_lifecycle_close_is_cancelled():
    start = int(dt.datetime(2026, 7, 19, tzinfo=dt.timezone.utc).timestamp())
    rates = [
        {"time": start, "high": 105.0, "low": 101.0, "close": 102.0},
        {"time": start + 60, "high": 104.0, "low": 101.0, "close": 102.0},
        # Cette bougie toucherait l'entrée, mais elle commence exactement après le cutoff.
        {"time": start + 120, "high": 102.0, "low": 99.0, "close": 100.0},
    ]
    out = resolver.resolve_setup_signal(
        _row(lifecycle_closed_ts=str(start + 120)), rates)
    assert out["status"] == "CANCELLED"
    assert out["fill_dt"] == ""


def test_fill_before_lifecycle_close_keeps_trade_active():
    start = int(dt.datetime(2026, 7, 19, tzinfo=dt.timezone.utc).timestamp())
    rates = [
        {"time": start, "high": 105.0, "low": 101.0, "close": 102.0},
        # Fill entièrement observé avant le cutoff.
        {"time": start + 60, "high": 101.0, "low": 99.0, "close": 100.0},
        # Le TP arrive ensuite : l'annulation du signal en attente ne ferme pas un trade déjà rempli.
        {"time": start + 120, "high": 111.0, "low": 100.0, "close": 110.0},
    ]
    out = resolver.resolve_setup_signal(
        _row(lifecycle_closed_ts=str(start + 120)), rates)
    assert out["status"] == "TP_HIT"
    assert float(out["result_r"]) == 1.0


def test_filled_trade_with_closed_lifecycle_stays_pending_until_outcome():
    """Trade rempli avant le cutoff, ni TP ni SL touché, horizon loin d'être imprimé :
    il doit rester PENDING_MORE_BARS (et continuer jusqu'à SL/TP/horizon), PAS être
    finalisé EXPIRED au close de la dernière bougie disponible à l'heure du cron
    (mesure non déterministe — bug reproduit par l'audit du 2026-07-19)."""
    start = int(dt.datetime(2026, 7, 19, tzinfo=dt.timezone.utc).timestamp())
    rates = [{"time": start, "high": 105.0, "low": 101.0, "close": 102.0},
             # Fill entièrement observé avant le cutoff.
             {"time": start + 60, "high": 101.0, "low": 99.0, "close": 100.0}]
    # Stagnation ensuite : aucune touche, horizon (240 M1) très incomplet.
    rates += [{"time": start + 120 + i * 60, "high": 103.0, "low": 101.0, "close": 102.0}
              for i in range(9)]
    out = resolver.resolve_setup_signal(
        _row(lifecycle_closed_ts=str(start + 120)), rates)
    assert out["status"] == "PENDING_MORE_BARS"
    assert out["result_r"] == ""
    # Le mark-to-market reste exposé pour le suivi, sans résultat final fabriqué.
    assert float(out["mark_r"]) == 0.2


def test_filled_trade_expiry_is_deterministic_at_horizon_end():
    """Une fois l'horizon complet sans touche, l'EXPIRED doit être marqué au close de
    la FIN D'HORIZON — des bougies supplémentaires disponibles au moment du run ne
    doivent pas changer le résultat (déterminisme de la mesure)."""
    start = int(dt.datetime(2026, 7, 19, tzinfo=dt.timezone.utc).timestamp())
    base = [{"time": start, "high": 105.0, "low": 101.0, "close": 102.0},
            {"time": start + 60, "high": 101.0, "low": 99.0, "close": 100.0},
            {"time": start + 120, "high": 103.5, "low": 101.0, "close": 103.0},
            {"time": start + 180, "high": 104.5, "low": 101.0, "close": 104.0}]
    extra = [{"time": start + 240, "high": 108.5, "low": 101.0, "close": 108.0}]
    row = _row(horizon_minutes="3", plan_exp_minutes="3",
               lifecycle_closed_ts=str(start + 130))
    out_early = resolver.resolve_setup_signal(row, base)
    out_late = resolver.resolve_setup_signal(row, base + extra)
    assert out_early["status"] == "EXPIRED"
    assert out_late["status"] == "EXPIRED"
    assert out_early["result_r"] == out_late["result_r"] == "0.4000"


def test_fetch_rates_returns_tuple_when_no_parsable_signal_dt():
    """_fetch_rates doit toujours retourner (tf_minutes, rates) — un retour de liste
    nue casserait l'unpacking de main() (ValueError) et tuerait tout le run."""
    tf_min, rates = resolver._fetch_rates("EURUSDm", [{"signal_dt": "garbage"}])
    assert tf_min == 1
    assert rates == []


def test_market_plan_is_filled_before_first_post_signal_bar():
    start = int(dt.datetime(2026, 7, 19, tzinfo=dt.timezone.utc).timestamp())
    rates = [
        {"time": start + 60, "high": 111.0, "low": 100.0, "close": 110.0},
    ]
    out = resolver.resolve_setup_signal(
        _row(order_kind="market", horizon_minutes="1", plan_exp_minutes="1"),
        rates,
    )
    assert out["status"] == "TP_HIT"
    assert float(out["result_r"]) == 1.0


def test_pending_filled_plan_exposes_mark_to_market_without_fake_final_result():
    start = int(dt.datetime(2026, 7, 19, tzinfo=dt.timezone.utc).timestamp())
    rates = [
        {"time": start + 60, "high": 105.0, "low": 99.0, "close": 102.0},
    ]
    out = resolver.resolve_setup_signal(
        _row(order_kind="market", horizon_minutes="60", plan_exp_minutes="60"),
        rates,
    )
    assert out["status"] == "PENDING_MORE_BARS"
    assert out["result_r"] == ""
    assert float(out["mark_r"]) == 0.2
    assert out["observed_bars"] == "1"


def test_legacy_meta_rebuilds_comparable_plans_and_fresh_tc_levels():
    fields = {
        "trend": "bullish", "entry": "102,104", "pivot": "98",
        "targets": "110,115", "horizon": "intraday",
        "published": "2026-07-19T00:00:00+00:00",
    }
    meta = {
        "cur_price": 103,
        "shadow": {"entry_035": 101},
        "source_status": {
            "tc": {"status": "OK"},
            "tc_detail": {"status": "OK", "fields": fields},
        },
        "tc_detail": fields,
    }
    plans, unsupported = resolver.build_resolver_plans(
        _row(shadow_json=json.dumps(meta)))
    assert set(("baseline_1r", "baseline_2r", "baseline_3r",
                "entry_035_1r", "entry_market_1r")).issubset(plans)
    assert plans["entry_market_1r"]["entry"] == 103
    assert plans["tc_target1"]["direction"] == "BUY"
    assert plans["tc_target1"]["entry"] == 103
    assert plans["tc_target1"]["sl"] == 98
    assert plans["tc_target1"]["tp"] == 110
    assert "tc_levels" not in unsupported


def test_stale_tc_is_recorded_but_never_resolved_as_fresh_plan():
    meta = {
        "cur_price": 103,
        "source_status": {
            "tc": {"status": "STALE"},
            "tc_detail": {"status": "OK", "fields": {
                "trend": "bullish", "entry": "102", "pivot": "98", "targets": "110",
            }},
        },
    }
    plans, unsupported = resolver.build_resolver_plans(
        _row(shadow_json=json.dumps(meta)))
    assert not any(name.startswith("tc_target") for name in plans)
    assert unsupported["tc_levels"].startswith("TC_NOT_FRESH")
