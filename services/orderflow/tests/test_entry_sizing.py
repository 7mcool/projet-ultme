from orderflow.strategy import entry as en
from orderflow.strategy import sizing as sz
from orderflow.strategy.types import Zone
from tests._bars import UPTREND


def _demand():
    return Zone("BTCUSDm", "H4", "OB", "demand", proximal=12, distal=9,
                impulse_hi=19, impulse_lo=9, created_ts=0)


def test_atr_positive():
    assert en.atr(UPTREND, period=14) > 0


def test_build_entry_demand_tp_is_1r():
    z = _demand()
    r = en.build_entry(z, atr_val=1.0, deep_atr=0.70, sl_buffer_atr=0.10)
    assert r is not None
    assert r["direction"] == "long"
    assert r["entry"] < z.proximal              # entrée profonde sous la proximal
    assert r["sl"] < z.distal                   # SL au-delà du distal
    # TP à 1R
    assert abs((r["tp"] - r["entry"]) - (r["entry"] - r["sl"])) < 1e-6


def test_build_entry_min_stop_floor_on_narrow_zone():
    # zone étroite (largeur 0.5) : le SL ne doit PAS s'effondrer → plancher min_stop_atr·ATR
    z = Zone("BTCUSDm", "H4", "OB", "demand", proximal=100.5, distal=100.0,
             impulse_hi=110, impulse_lo=100, created_ts=0)
    r = en.build_entry(z, atr_val=2.0, min_stop_atr=1.0)
    assert r is not None
    assert abs(r["risk_dist"] - 2.0) < 1e-6            # = min_stop (1.0·ATR), pas 0.2
    assert abs((r["tp"] - r["entry"]) - (r["entry"] - r["sl"])) < 1e-6


def test_build_entry_rejects_sl_in_fvg():
    z = _demand()
    # SL calculé ≈ 9 - 0.1 = 8.9 ; on place une FVG [8.8, 9.1] qui contient le SL → rejet
    r = en.build_entry(z, atr_val=1.0, fvg_bounds=(8.8, 9.1))
    assert r is None


def test_sizing_risk_amount_and_reference_lot():
    assert sz.risk_amount(10000, 1.0) == 100.0
    # distance 2.0, valeur 1.0/unité → lot = 100 / (2*1) = 50
    assert sz.reference_lot(10000, 1.0, entry=100, sl=98, value_per_price_unit_per_lot=1.0) == 50.0
    assert sz.clamp_risk_pct(5.0) == 1.0
    assert sz.clamp_risk_pct(0.1) == 0.5
