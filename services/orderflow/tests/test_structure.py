from orderflow.strategy import structure as st
from tests._bars import UPTREND, mkbar


def test_find_swings_detects_highs_and_lows():
    sw = st.find_swings(UPTREND, lb=2)
    highs = sorted(s.price for s in sw if s.kind == "high")
    lows = sorted(s.price for s in sw if s.kind == "low")
    assert 20 in highs and 26 in highs and 32 in highs
    assert 11 in lows and 15 in lows


def test_market_bias_long_on_uptrend():
    assert st.market_bias(st.find_swings(UPTREND, lb=2)) == "long"


def test_market_bias_range_when_flat():
    flat = [mkbar(10, 10.5, 9.5, 10, i) for i in range(10)]
    assert st.market_bias(st.find_swings(flat, lb=2)) == "range"


def test_detect_bos_up():
    sw = st.find_swings(UPTREND, lb=2)
    idx = st.detect_bos(UPTREND, sw, direction=1, min_disp=0.5)
    assert idx == 14


def test_displacement_ratio_body_vs_wick():
    # clôture bien au-dessus du niveau → displacement fort
    strong = mkbar(29, 36, 30, 35)
    assert st.displacement_ratio(strong, 32, 1) >= 0.4
    # mèche au-dessus mais clôture en dessous → displacement négatif (piège)
    wicky = mkbar(31, 36, 30, 31)
    assert st.displacement_ratio(wicky, 32, 1) < 0


def test_outside_bar_single_pivot():
    # bougie "outside bar" (high domine + low domine) ne doit émettre QU'UN pivot (sens de la bougie)
    bars = [
        mkbar(10, 12, 8, 10, 0), mkbar(10, 13, 9, 11, 1),
        mkbar(11, 20, 2, 5, 2),                 # outside bar baissière (close<open) → doit être un LOW seul
        mkbar(6, 9, 4, 7, 3), mkbar(7, 10, 5, 8, 4),
    ]
    sw = st.find_swings(bars, lb=2)
    at2 = [s.kind for s in sw if s.idx == 2]
    assert at2 == ["low"]                        # pas ["high","low"]


def test_detect_choch_opposite():
    # sur une tendance longue, un CHoCH baissier = cassure d'un creux valide : ici pas de cassure → None
    sw = st.find_swings(UPTREND, lb=2)
    assert st.detect_choch(UPTREND, sw, direction=1, min_disp=0.5) is None
