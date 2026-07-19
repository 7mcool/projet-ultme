from orderflow.strategy import bias as bs
from orderflow.strategy import structure as st
from tests._bars import UPTREND, mkbar


def _downtrend(K=50.0):
    # miroir prix de UPTREND (p -> K-p, high<->low) → tendance baissière propre (LH/LL)
    out = []
    for i, b in enumerate(UPTREND):
        out.append(mkbar(K - b.open, K - b.low, K - b.high, K - b.close, i))
    return out


def test_downtrend_fixture_is_short():
    assert st.market_bias(st.find_swings(_downtrend(), lb=2)) == "short"


def test_bias_long_when_d1_and_h4_long():
    b = bs.compute_bias("BTCUSDm", UPTREND, UPTREND)
    assert b.direction == "long" and b.veto is False


def test_bias_veto_when_h4_opposes_d1():
    b = bs.compute_bias("BTCUSDm", UPTREND, _downtrend())
    assert b.direction == "none" and b.veto is True


def test_bias_veto_when_d1_range():
    flat = [mkbar(10, 10.5, 9.5, 10, i) for i in range(12)]
    b = bs.compute_bias("BTCUSDm", flat, UPTREND)
    assert b.veto is True
