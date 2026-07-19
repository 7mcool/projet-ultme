from orderflow.strategy import premium_discount as pd
from orderflow.strategy.types import Zone


def _zone(side, proximal, distal, lo, hi):
    return Zone("BTCUSDm", "H4", "OB", side, proximal=proximal, distal=distal,
                impulse_hi=hi, impulse_lo=lo, created_ts=0)


def test_fib_position():
    assert pd.fib_position(10, 0, 100) == 0.1
    assert pd.fib_position(50, 0, 100) == 0.5
    assert pd.pd_side(0.1) == "discount"
    assert pd.pd_side(0.9) == "premium"


def test_demand_ok_only_in_discount():
    lo, hi = 9, 19          # impulsion
    z_disc = _zone("demand", 12, 9, lo, hi)       # mid 10.5 → fib 0.15 discount
    assert pd.zone_pd_ok(z_disc) is True
    assert z_disc.pd_side == "discount"
    z_prem = _zone("demand", 18, 16, lo, hi)      # mid 17 → fib 0.8 premium
    assert pd.zone_pd_ok(z_prem) is False


def test_supply_ok_only_in_premium():
    lo, hi = 0, 100
    z = _zone("supply", 80, 90, lo, hi)           # mid 85 premium
    assert pd.zone_pd_ok(z) is True
