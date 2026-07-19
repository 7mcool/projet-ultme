"""Régression B11 — le résolveur omni_setups doit FINALISER (CANCELLED/TP/SL), pas rester PENDING.

Verrouille le bug critique trouvé par la vérification adversariale : `window_complete` calculé sur
len(plan_bars) (qui retire la bougie pile au signal) restait False à vie → aucun setup jamais résolu.
Le cas déclencheur : une bougie M1 exactement au timestamp du signal (close H4 aligné, ex 22:00).
"""
import math
import sys

sys.path.insert(0, r"C:\Users\hp\Documents\PROJET_ULTME\infra\vps\mt5-monitor")
from omni_setups_resolve import resolve_setup_signal  # noqa: E402


def _bars(rows, start=960, step=60, bar_at_signal=True):
    b = [{"time": start, "high": rows[0][0], "low": rows[0][1], "close": rows[0][2]}] if bar_at_signal else []
    return b + [{"time": start + (i + 1) * step, "high": h, "low": l, "close": c}
                for i, (h, l, c) in enumerate(rows)]


SIG = "1970.01.01 00:16"  # 960s


def test_never_filled_becomes_cancelled_even_with_bar_at_signal():
    # prix toujours au-dessus de 100 -> jamais rempli ; fenêtre pleine -> CANCELLED (pas PENDING_FILL)
    bars = _bars([(101.5, 100.6, 101.0)] * 600)
    row = {"row_id": "1", "dir": "BUY", "entry": "100", "sl": "99", "tp": "102",
           "signal_dt": SIG, "horizon_bars": "2", "plan_exp": "2"}
    assert resolve_setup_signal(row, bars)["status"] == "CANCELLED"


def test_tp_resolves():
    bars = _bars([(100.5, 99.8, 100.2)] + [(102.5, 100.5, 102.3)] * 5)
    row = {"row_id": "2", "dir": "BUY", "entry": "100", "sl": "99", "tp": "102",
           "signal_dt": SIG, "horizon_bars": "2", "plan_exp": "2"}
    out = resolve_setup_signal(row, bars)
    assert out["status"] == "TP_HIT" and float(out["result_r"]) == 2.0


def test_sl_resolves():
    bars = _bars([(100.5, 98.0, 98.5)] + [(99.0, 97.0, 98.0)] * 5)
    row = {"row_id": "3", "dir": "BUY", "entry": "100", "sl": "99", "tp": "102",
           "signal_dt": SIG, "horizon_bars": "2", "plan_exp": "2"}
    out = resolve_setup_signal(row, bars)
    assert out["status"] == "SL_HIT" and float(out["result_r"]) == -1.0
