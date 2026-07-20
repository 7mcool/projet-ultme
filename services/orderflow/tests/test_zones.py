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


def _bar(ts, o, h, l, c):
    from orderflow.strategy.types import Bar
    return Bar(ts=ts, open=o, high=h, low=l, close=c, volume=1.0)


def test_manipulation_ne_tue_pas_la_zone():
    """COURS (SMC §2) : « une casse AVEC LE CORPS dont la bougie suivante RÉINTÈGRE immédiatement
    équivaut à une casse-mèche → à éviter aussi ». Le sweep de liquidité est ATTENDU par la méthode :
    il ne doit pas invalider la zone. Seule une casse CONFIRMÉE la tue."""
    from orderflow.strategy.types import Zone
    from orderflow.strategy.zones import refresh_zone_status

    def zone():
        return Zone(symbol="EURUSDm", tf="H4", kind="OB", side="demand", proximal=1.1000,
                    distal=1.0950, impulse_hi=1.1100, impulse_lo=1.0950, created_ts=100,
                    formed_ts=100)

    # 1) Sweep : clôture sous le distal PUIS réintégration → la zone SURVIT.
    z = refresh_zone_status(zone(), [_bar(200, 1.098, 1.099, 1.0900, 1.0930),
                                     _bar(300, 1.093, 1.1020, 1.0925, 1.1000)])
    assert z.status != "invalidated"

    # 2) Casse CONFIRMÉE : deux clôtures sous le distal, sans retour → zone morte.
    z = refresh_zone_status(zone(), [_bar(200, 1.098, 1.099, 1.0900, 1.0930),
                                     _bar(300, 1.093, 1.0935, 1.0880, 1.0900)])
    assert z.status == "invalidated"

    # 3) Mèche seule (clôture DANS la zone) → jamais une casse.
    z = refresh_zone_status(zone(), [_bar(200, 1.100, 1.1005, 1.0900, 1.0990),
                                     _bar(300, 1.099, 1.1010, 1.0985, 1.1005)])
    assert z.status != "invalidated"

    # 4) Vente (supply) : symétrique — sweep au-dessus puis réintégration → survit.
    zs = Zone(symbol="EURUSDm", tf="H4", kind="OB", side="supply", proximal=1.1000,
              distal=1.1050, impulse_hi=1.1050, impulse_lo=1.0900, created_ts=100, formed_ts=100)
    zs = refresh_zone_status(zs, [_bar(200, 1.102, 1.1100, 1.1015, 1.1070),
                                  _bar(300, 1.107, 1.1075, 1.0980, 1.1000)])
    assert zs.status != "invalidated"
