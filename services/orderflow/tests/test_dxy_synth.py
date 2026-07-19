"""Test de la reconstruction DXY synthétique (formule ICE hors SEK)."""
from orderflow.strategy import dxy_synth


def test_dxy_plausible_value():
    # majors typiques → DXY dans une fourchette réaliste (~95-110)
    px = {"EURUSDm": 1.08, "USDJPYm": 150.0, "GBPUSDm": 1.27, "USDCADm": 1.36, "USDCHFm": 0.88}
    v = dxy_synth._dxy(px)
    assert v is not None and 90.0 < v < 115.0


def test_dxy_direction_dollar_strength():
    # dollar plus fort (EUR/GBP plus bas, USDJPY/CAD/CHF plus hauts) → DXY plus haut
    weak = {"EURUSDm": 1.10, "USDJPYm": 145.0, "GBPUSDm": 1.30, "USDCADm": 1.33, "USDCHFm": 0.86}
    strong = {"EURUSDm": 1.05, "USDJPYm": 158.0, "GBPUSDm": 1.24, "USDCADm": 1.40, "USDCHFm": 0.92}
    assert dxy_synth._dxy(strong) > dxy_synth._dxy(weak)


def test_dxy_none_on_missing_or_zero():
    assert dxy_synth._dxy({"EURUSDm": 1.08}) is None                 # legs manquants
    assert dxy_synth._dxy({"EURUSDm": 0, "USDJPYm": 150, "GBPUSDm": 1.27,
                           "USDCADm": 1.36, "USDCHFm": 0.88}) is None  # prix nul
