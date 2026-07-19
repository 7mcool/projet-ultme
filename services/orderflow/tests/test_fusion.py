"""Tests des confluences FUSION (OTE, niveaux ronds, W1, régime EMA). Fonctions pures."""
from orderflow.strategy import fusion
from orderflow.strategy.types import Bar

from tests._bars import UPTREND

DAY = 86_400_000


def d1_series(closes, start=0):
    """Bougies D1 espacées d'un jour, OHLC dérivé du close (marche pour EMA/W1/regime)."""
    out = []
    for i, c in enumerate(closes):
        o = closes[i - 1] if i else c
        hi = max(o, c) + 0.5
        lo = min(o, c) - 0.5
        out.append(Bar(ts=start + i * DAY, open=o, high=hi, low=lo, close=float(c), volume=1.0))
    return out


def test_ema_basic():
    assert fusion.ema([1, 2, 3], 5) is None                  # pas assez de points
    e = fusion.ema([1.0] * 10, 5)
    assert abs(e - 1.0) < 1e-9                                # série constante → EMA = valeur


def test_ma_regime_aligned_long():
    d1 = d1_series(list(range(1, 80)))                        # tendance montante
    reg = fusion.ma_regime(d1, direction=1, period=50)
    assert reg["regime"] == "haussier"
    assert reg["aligned"] is True                             # long dans un régime haussier = aligné
    assert fusion.ma_regime(d1, direction=-1)["aligned"] is False


def test_ma_regime_insufficient():
    reg = fusion.ma_regime(d1_series([1, 2, 3]), 1, period=50)
    assert reg["aligned"] is None                             # historique court → pas de régime


def test_weekly_resample_groups_days():
    # 70 jours → ~10 semaines ISO
    d1 = d1_series([100 + i for i in range(70)])
    wk = fusion.resample_weekly(d1)
    assert 8 <= len(wk) <= 12


def test_weekly_bias_uptrend():
    # Structure haussière connue (UPTREND, validée dans test_structure) espacée d'1 semaine par bougie
    # → resample 1:1, biais W1 = 'long'. Un ramp monotone donnerait 'range' (pas de pivot) : voulu.
    d1 = [Bar(ts=i * 7 * DAY, open=b.open, high=b.high, low=b.low, close=b.close, volume=1.0)
          for i, b in enumerate(UPTREND)]
    assert fusion.weekly_bias(d1) == "long"


def test_round_level_near_and_far():
    # EURUSD-like : figure = 0.01 ; 1.0998 est proche de 1.10 (aimant)
    r = fusion.round_level(1.0998, "fx", 5, atr=0.01)
    assert r["level"] == 1.1 and r["near"] is True
    r2 = fusion.round_level(1.1050, "fx", 5, atr=0.001)       # 50 pips loin, petit ATR → pas near
    assert r2["near"] is False


def test_ote_bands():
    assert fusion.ote(0.30, 1)["in_ote"] is True             # achat en discount profond
    assert fusion.ote(0.30, 1)["ideal_pd"] is False
    assert fusion.ote(0.20, 1)["ideal_pd"] is True
    assert fusion.ote(0.70, -1)["in_ote"] is True            # vente en premium profond
    assert fusion.ote(0.50, 1)["in_ote"] is False            # milieu = pas OTE


def test_confluences_counts_and_no_star_impact():
    d1 = d1_series([100 + i for i in range(70)])
    fus = fusion.confluences(1, d1, pd_range_fib=0.30, entry=1.0998,
                             klass="fx", digits=5, atr=0.01)
    # OTE + régime + W1 alignés + niveau rond proche → confluences présentes, count cohérent
    assert fus["count"] == len(fus["labels"])
    assert fus["ote"]["in_ote"] is True
    assert "stars" not in fus                                 # NE touche PAS aux étoiles
