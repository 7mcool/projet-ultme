import datetime as dt
import importlib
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
