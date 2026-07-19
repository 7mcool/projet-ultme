"""Tests du moteur RANGE en shadow (détection régime, contrefactuels, bilan trend/range)."""
from orderflow.strategy import range_engine as re
from orderflow.strategy.instruments import get
from orderflow.strategy.regime_report import format_bilan
from tests._bars import UPTREND, mkbar


def _range_series():
    rows = [(10, 20, 10, 18), (18, 20, 12, 12), (12, 20, 11, 19), (19, 20, 12, 13),
            (13, 21, 11, 20), (20, 21, 13, 14), (14, 20, 10, 19), (19, 20, 12, 12),
            (12, 20, 11, 19), (19, 20, 10, 13), (13, 20, 11, 19), (19, 20, 12, 13)]
    return [mkbar(o, h, l, c, i) for i, (o, h, l, c) in enumerate(rows)]


def test_detect_regime_trend_vs_range():
    assert re.detect_regime(UPTREND, UPTREND) == "trend"
    assert re.detect_regime(_range_series(), _range_series()) == "range"


def test_range_setups_only_in_range():
    ins = get("EURUSDm")
    assert re.range_setups(ins, UPTREND, UPTREND) == []          # trend → moteur range muet


def test_range_setups_geometry_and_tag():
    ins = get("EURUSDm")
    rng = _range_series()
    ss = re.range_setups(ins, rng, rng)
    assert len(ss) == 2
    lo = next(s for s in ss if s.direction == "long")
    sh = next(s for s in ss if s.direction == "short")
    # long : achat bord bas, SL SOUS l'entrée, TP AU-DESSUS, TP = 1R exact
    assert lo.sl < lo.entry < lo.tp
    assert abs((lo.tp - lo.entry) - (lo.entry - lo.sl)) < 1e-6
    assert lo.pd_side == "discount" and lo.tag == "RANGE_SHADOW" and lo.kind == "RANGE"
    # short : vente bord haut, miroir
    assert sh.tp < sh.entry < sh.sl
    assert sh.pd_side == "premium" and sh.meta["engine"] == "range" and sh.meta["shadow_only"] is True


def test_format_bilan_with_data():
    st = {"hours": 48,
          "engines": {"trend": {"n": 10, "wins": 6, "win_pct": 60.0, "expectancy_r": 0.12, "pf": 1.3, "total_r": 1.2},
                      "range": {"n": 4, "wins": 1, "win_pct": 25.0, "expectancy_r": -0.30, "pf": 0.5, "total_r": -1.2}},
          "pending": {"range_pending": 3, "trend_pending": 2}}
    msg = format_bilan(st)
    assert "TREND" in msg and "RANGE" in msg
    assert "MOINS BIEN" in msg                    # range -0.30 < trend +0.12
    assert "range=3" in msg


def test_format_bilan_empty_and_schema_error():
    assert "aucun setup résolu" in format_bilan({"hours": 48, "engines": {}, "pending": {}})
    assert "schéma Postgres dégradé" in format_bilan({"schema_error": True})
