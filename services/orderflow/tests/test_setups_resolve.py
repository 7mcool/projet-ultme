"""Tests du résolveur de setups (ferme la boucle mesure→gate). Fonction PURE resolve_on_bars."""
from orderflow.strategy.omni_setups_resolve import resolve_on_bars
from tests._bars import mkbar

# LONG de référence : entrée 100, SL 95 (risque 5), TP 105 (=1R)
L = dict(direction="long", entry=100.0, sl=95.0, tp=105.0)
# SHORT miroir : entrée 100, SL 105, TP 95
S = dict(direction="short", entry=100.0, sl=105.0, tp=95.0)


def test_long_tp_hit():
    bars = [mkbar(101, 101, 99, 100, 0),      # touche 100 → rempli
            mkbar(101, 106, 100, 105, 1)]     # atteint le TP
    r = resolve_on_bars(**L, bars=bars)
    assert r["status"] == "TP_HIT" and abs(r["result_r"] - 1.0) < 1e-9
    assert r["fill_ts"] == bars[0].ts


def test_long_sl_hit():
    bars = [mkbar(101, 101, 99, 100, 0),
            mkbar(100, 100, 94, 96, 1)]       # casse le SL
    r = resolve_on_bars(**L, bars=bars)
    assert r["status"] == "SL_HIT" and abs(r["result_r"] + 1.0) < 1e-9


def test_short_tp_hit():
    bars = [mkbar(99, 101, 99, 100, 0),       # touche 100 (high>=entry) → rempli
            mkbar(99, 99, 94, 95, 1)]         # descend au TP
    r = resolve_on_bars(**S, bars=bars)
    assert r["status"] == "TP_HIT" and abs(r["result_r"] - 1.0) < 1e-9


def test_short_sl_hit():
    bars = [mkbar(99, 101, 99, 100, 0),
            mkbar(100, 106, 100, 105, 1)]     # remonte au SL
    r = resolve_on_bars(**S, bars=bars)
    assert r["status"] == "SL_HIT" and abs(r["result_r"] + 1.0) < 1e-9


def test_both_hit_same_bar_is_conservative_loss():
    bars = [mkbar(101, 106, 94, 100, 0)]      # remplit ET touche SL et TP dans la même bougie
    r = resolve_on_bars(**L, bars=bars)
    assert r["status"] == "BOTH_HIT_SAME_BAR" and r["result_r"] < 0   # tranché en perte (pessimiste)


def test_never_filled_expires_at_zero():
    # le prix ne redescend jamais toucher 100 → aucun trade pris = 0R (ni gain ni perte)
    bars = [mkbar(110, 112, 108, 111, i) for i in range(3)]
    r = resolve_on_bars(**L, bars=bars, horizon=3)
    assert r["status"] == "EXPIRED" and r["result_r"] == 0.0


def test_filled_but_open_stays_pending():
    bars = [mkbar(101, 101, 99, 100, 0),      # rempli, ni SL ni TP ensuite
            mkbar(100, 102, 99, 101, 1)]
    r = resolve_on_bars(**L, bars=bars, horizon=10)
    assert r["status"] == "PENDING_MORE_BARS" and r["result_r"] is None


def test_mfe_mae_measured_after_fill():
    bars = [mkbar(101, 101, 99, 100, 0),      # rempli à 100
            mkbar(100, 104, 97, 103, 1),      # va jusqu'à +0.8R et -0.6R
            mkbar(103, 106, 103, 105, 2)]     # TP
    r = resolve_on_bars(**L, bars=bars)
    assert r["status"] == "TP_HIT"
    assert r["mfe_r"] >= 1.0        # a atteint au moins +1R (le TP)
    assert r["mae_r"] <= -0.6       # a creusé à -0.6R
