from orderflow.strategy import ichimoku as ich
from orderflow.strategy import pivots as pv
from tests._bars import mkbar


def _rising(n=60):
    out = []
    for i in range(n):
        base = 100 + i
        out.append(mkbar(base, base + 1, base - 1, base + 0.5, i))
    return out


def _falling(n=60):
    out = []
    for i in range(n):
        base = 200 - i
        out.append(mkbar(base, base + 1, base - 1, base - 0.5, i))
    return out


def test_ichimoku_bias_long_on_rising():
    st = ich.state(_rising())
    assert st["tenkan"] is not None and st["kijun"] is not None
    assert st["bias"] == "long"
    assert ich.confirms(_rising(), 1) is True
    assert ich.confirms(_rising(), -1) is False


def test_ichimoku_bias_short_on_falling():
    assert ich.state(_falling())["bias"] == "short"
    assert ich.confirms(_falling(), -1) is True


def test_ichimoku_insufficient_bars():
    assert ich.confirms([mkbar(10, 11, 9, 10, i) for i in range(5)], 1) is False


def test_pivots_classic():
    p = pv.classic(prev_high=110, prev_low=90, prev_close=100)
    assert p["PP"] == 100
    assert p["R1"] == 110 and p["S1"] == 90
    assert p["R2"] == 120 and p["S2"] == 80


def test_pivots_nearest():
    p = pv.classic(110, 90, 100)
    name, level, dist = pv.nearest(p, 101)
    assert name == "PP" and level == 100 and dist == 1
