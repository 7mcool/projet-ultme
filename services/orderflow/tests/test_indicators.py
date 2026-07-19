from orderflow.indicators import (
    big_trade_threshold,
    ob_imbalance,
    percentile,
    pressure_score,
    score_label,
    trade_delta,
    volume_profile,
)
from orderflow.normalize import AggressorSide, NormalizedTrade


def mk(price, qty, side, ts=0):
    return NormalizedTrade("binance", "BTCUSDT", ts, price, qty, price * qty, side)


def test_trade_delta():
    d = trade_delta([mk(100, 1, AggressorSide.BUY), mk(100, 0.5, AggressorSide.SELL), mk(101, 1, AggressorSide.BUY)])
    assert abs(d["buy"] - 201) < 1e-6
    assert abs(d["sell"] - 50) < 1e-6
    assert abs(d["delta"] - 151) < 1e-6
    assert d["delta_norm"] > 0


def test_ob_imbalance():
    assert abs(ob_imbalance([[100, 3], [99, 2]], [[101, 1], [102, 1]], 2) - (3 / 7)) < 1e-6
    assert ob_imbalance([], [], 5) == 0.0


def test_percentile():
    assert percentile([1, 2, 3, 4, 5], 50) == 3
    assert percentile([], 50) == 0.0


def test_big_trade_threshold_uses_percentile_not_fixed():
    trades = [mk(100, 1, AggressorSide.BUY) for _ in range(20)]  # quote_volume=100 chacun
    assert big_trade_threshold(trades, 99, 50) >= 100 - 1e-6      # percentile domine le plancher
    assert big_trade_threshold([], 99, 50) == 50                  # repli plancher si vide


def test_volume_profile_poc():
    vp = volume_profile([mk(100, 2, AggressorSide.BUY), mk(100, 1, AggressorSide.SELL), mk(105, 1, AggressorSide.BUY)], 1.0)
    assert vp["poc"] == 100


def test_pressure_score_bounds():
    w = {"delta": 0.5, "ob": 0.5}
    assert pressure_score({"delta": 1, "ob": 1}, w) == 100
    assert pressure_score({"delta": -1, "ob": -1}, w) == -100
    assert pressure_score({"delta": 0, "ob": 0}, w) == 0


def test_score_label():
    assert "acheteuse" in score_label(80)
    assert "vendeuse" in score_label(-80)
    assert "equilibree" in score_label(0)
