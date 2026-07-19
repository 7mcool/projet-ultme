import time
import datetime as dt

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


def test_d1_stays_fresh_on_monday_after_weekend_for_closed_markets(tmp_path, monkeypatch):
    """Bug 2026-07-19 : la D1 de vendredi a 48-72 h d'âge MURAL le lundi (limite 24 h 15)
    → tous les FX/métaux/indices étaient STALE tout le lundi et leurs signaux clôturés
    en masse. En temps-marché (fermeture ven 21:00 → dim 22:00 UTC soustraite), la
    même bougie est fraîche."""
    # Dernière D1 close : bougie du vendredi 2026-07-17, close samedi 00:00 UTC.
    last_open = dt.datetime(2026, 7, 17, 0, 0, tzinfo=dt.timezone.utc).timestamp()
    now = dt.datetime(2026, 7, 20, 8, 0, tzinfo=dt.timezone.utc).timestamp()  # lundi 08:00
    _write(tmp_path / "BARS_EURUSDm_D1.csv", int(last_open * 1000))
    monkeypatch.setattr(time, "time", lambda: now)

    fx = bars.file_status(str(tmp_path), "EURUSDm", "D1", 900, weekend_open=False)
    assert fx["status"] == "OK"
    # 56 h murales − 46 h de fermeture (sam 00:00 → dim 22:00) = 10 h de temps-marché.
    assert fx["age_s"] == 10 * 3600
    # Un marché 24/7 (crypto) garde l'âge mural : la même bougie serait bien périmée.
    crypto = bars.file_status(str(tmp_path), "EURUSDm", "D1", 900, weekend_open=True)
    assert crypto["status"] == "STALE"


def test_h4_monday_early_ok_but_truly_dead_feed_still_stale(tmp_path, monkeypatch):
    """Lundi 01:00 la H4 de vendredi soir est saine (3 h de temps-marché) ; mais si le
    feed est VRAIMENT mort (toujours rien lundi 08:00), STALE doit rester STALE."""
    last_open = dt.datetime(2026, 7, 17, 20, 0, tzinfo=dt.timezone.utc).timestamp()
    _write(tmp_path / "BARS_EURUSDm_H4.csv", int(last_open * 1000))

    monkeypatch.setattr(time, "time", lambda: dt.datetime(
        2026, 7, 20, 1, 0, tzinfo=dt.timezone.utc).timestamp())
    assert bars.file_status(str(tmp_path), "EURUSDm", "H4", 900,
                            weekend_open=False)["status"] == "OK"

    monkeypatch.setattr(time, "time", lambda: dt.datetime(
        2026, 7, 20, 8, 0, tzinfo=dt.timezone.utc).timestamp())
    assert bars.file_status(str(tmp_path), "EURUSDm", "H4", 900,
                            weekend_open=False)["status"] == "STALE"


def test_missing_and_invalid_bar_files_are_distinct(tmp_path):
    assert bars.file_status(str(tmp_path), "BTCUSDm", "M15", 900)["status"] == "MISSING"
    (tmp_path / "BARS_BTCUSDm_M15.csv").write_text("broken\n", encoding="utf-8")
    assert bars.file_status(str(tmp_path), "BTCUSDm", "M15", 900)["status"] == "INVALID"
