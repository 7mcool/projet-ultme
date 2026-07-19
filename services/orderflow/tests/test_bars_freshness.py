import time

from orderflow.strategy import bars


def _write(path, ts_ms):
    path.write_text(
        "ts;open;high;low;close;volume\n"
        f"{ts_ms};1;2;0.5;1.5;10\n",
        encoding="utf-8",
    )


def test_d1_is_fresh_during_the_following_day(tmp_path, monkeypatch):
    now = 2_000_000_000.0
    last_open = now - 20 * 3600 - 86400
    _write(tmp_path / "BARS_EURUSDm_D1.csv", int(last_open * 1000))
    monkeypatch.setattr(time, "time", lambda: now)

    status = bars.file_status(str(tmp_path), "EURUSDm", "D1", 900)
    assert status["status"] == "OK"
    assert status["age_s"] == 20 * 3600


def test_h4_stale_only_after_close_plus_grace(tmp_path, monkeypatch):
    now = 2_000_000_000.0
    last_open = now - 9 * 3600
    _write(tmp_path / "BARS_EURUSDm_H4.csv", int(last_open * 1000))
    monkeypatch.setattr(time, "time", lambda: now)

    assert bars.file_status(str(tmp_path), "EURUSDm", "H4", 3700)["status"] == "OK"
    assert bars.file_status(str(tmp_path), "EURUSDm", "H4", 3500)["status"] == "STALE"


def test_missing_and_invalid_bar_files_are_distinct(tmp_path):
    assert bars.file_status(str(tmp_path), "BTCUSDm", "M15", 900)["status"] == "MISSING"
    (tmp_path / "BARS_BTCUSDm_M15.csv").write_text("broken\n", encoding="utf-8")
    assert bars.file_status(str(tmp_path), "BTCUSDm", "M15", 900)["status"] == "INVALID"
