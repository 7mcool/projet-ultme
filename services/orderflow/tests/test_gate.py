"""Brèche B1 — la mesure gouverne-t-elle vraiment ? Tests de la décision mesure→gate."""
from orderflow.strategy.gate import decide_brick, gate_map


def test_insufficient_sample_keeps_measuring():
    v = decide_brick("sweep", [1.0, -1.0, 1.0], min_n=30)
    assert v.enabled is True and "échantillon insuffisant" in v.reason   # jamais de retrait a priori


def test_measured_loser_is_disabled():
    outs = [-1.0] * 25 + [1.0] * 15          # n=40, PF = 15/25 = 0.6 < 1.0
    v = decide_brick("big_rr", outs, min_n=30)
    assert v.enabled is False and v.pf < 1.0


def test_measured_winner_stays_enabled():
    outs = [1.0] * 25 + [-1.0] * 15          # n=40, PF = 25/15 ≈ 1.67
    v = decide_brick("ob_repli", outs, min_n=30)
    assert v.enabled is True and v.pf > 1.0


def test_gate_map_routes_each_brick():
    m = gate_map({"win": [1.0] * 40, "lose": [-1.0] * 40}, min_n=30)
    assert m["win"].enabled is True and m["lose"].enabled is False
