from orderflow.strategy import structure as st
from orderflow.strategy import zones as zn
from tests._bars import OB_DEMAND, series


def test_find_order_block_demand():
    sw = st.find_swings(OB_DEMAND, lb=2)
    obs = zn.find_order_blocks(OB_DEMAND, sw, direction=1, symbol="BTCUSDm", tf="H4")
    assert len(obs) == 1
    z = obs[0]
    assert z.side == "demand" and z.kind == "OB"
    assert z.broke_opposite is True
    assert z.has_fvg is True
    assert z.status == "fresh"                    # base candle à corps fin + ≥2 ERC dans l'impulsion
    # proximal = bord du CORPS de la base candle (cours), distal = mèche extrême
    assert z.proximal == 10.2 and z.distal == 9


def test_find_fvg_bullish_gap_and_mitigation():
    # gap haussier : bougie1 high=10, bougie3 low=12 → FVG [10,12] ; une bougie postérieure touche à 11
    bars = series([
        (9, 10, 8, 9.8),       # 0
        (10, 11, 10, 11),      # 1 (milieu)
        (12, 14, 12, 13),      # 2  low 12 > high 10 → gap
        (13, 13, 11, 12),      # 3  touche le gap (low 11 <= 12)
    ])
    fvgs = zn.find_fvg(bars, direction=1)
    assert len(fvgs) == 1
    assert fvgs[0].side == "demand"
    assert fvgs[0].distal == 10 and fvgs[0].proximal == 12
    assert fvgs[0].mitigations == 1


def test_zone_mitigation_counts_touches():
    sw = st.find_swings(OB_DEMAND, lb=2)
    z = zn.find_order_blocks(OB_DEMAND, sw, direction=1)[0]
    after = series([(11, 12, 8.5, 11)])           # une bougie qui replonge dans la zone [9,12]
    assert zn.zone_mitigation(z, after) == 1
