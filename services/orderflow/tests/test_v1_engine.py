"""Moteur V1 en SHADOW PURE : CHoCH H4 + filtre sweep de liquidité (les deux briques mesurées
porteuses de l'ancienne v1). Doit produire des setups tagués V1_CHOCH_SHADOW, jamais rien d'autre."""
from orderflow.strategy import v1_engine as v1
from orderflow.strategy.instruments import get
from tests._bars import UPTREND, mkbar, series


def _choch_series():
    """Tendance haussière (HH/HL), puis SWEEP du sommet 32 (mèche à 34, clôture 29 en dessous =
    liquidité acheteuse prise), puis CHoCH baissier : cassure du creux 15 par le CORPS."""
    return series([
        (9, 12, 8, 10), (10, 16, 10, 15), (15, 20, 16, 18), (18, 17, 13, 15),
        (15, 15, 11, 12), (12, 19, 15, 18), (18, 26, 21, 24), (24, 22, 18, 20),
        (20, 20, 15, 17), (17, 24, 20, 23), (23, 32, 27, 30), (30, 31, 26, 28),
        (28, 34, 27, 29), (29, 30, 22, 23), (23, 24, 8, 9), (9, 10, 6, 7),
    ])


def test_pas_de_signal_en_tendance_propre_sans_choch():
    assert v1.detect_v1(UPTREND, UPTREND) is None
    assert v1.v1_setups(get("EURUSDm"), UPTREND, UPTREND) == []


def test_choch_avec_sweep_produit_un_setup_shadow():
    h4 = _choch_series()
    sig = v1.detect_v1(UPTREND, h4)
    assert sig is not None and sig["dir"] == "short"       # CHoCH baissier après biais haussier
    ss = v1.v1_setups(get("EURUSDm"), UPTREND, h4)
    assert len(ss) == 1
    s = ss[0]
    assert s.tag == "V1_CHOCH_SHADOW" and s.kind == "CHOCH" and s.confirm_mode == "v1_shadow"
    assert s.meta["engine"] == "v1_choch" and s.meta["shadow_only"] is True
    # géométrie vente : SL au-dessus de l'entrée, TP en dessous, TP = 1R exact
    assert s.tp < s.entry < s.sl
    assert abs((s.entry - s.tp) - (s.sl - s.entry)) < 1e-6
    assert s.swept is True                                 # le filtre sweep est la condition d'existence


def test_sans_sweep_pas_de_setup():
    """Même CHoCH, mais aucune mèche ne balaie de liquidité (pas de réintégration) → v1 se tait."""
    h4 = series([
        (9, 12, 8, 10), (10, 16, 10, 15), (15, 20, 16, 18), (18, 17, 13, 15),
        (15, 15, 11, 12), (12, 19, 15, 18), (18, 26, 21, 24), (24, 22, 18, 20),
        (20, 20, 15, 17), (17, 24, 20, 23), (23, 32, 27, 30), (30, 31, 26, 28),
        (28, 29, 25, 26), (26, 27, 22, 23), (23, 24, 8, 9), (9, 10, 6, 7),
    ])
    assert v1.detect_v1(UPTREND, h4) is None
    assert v1.v1_setups(get("EURUSDm"), UPTREND, h4) == []


def test_historique_trop_court_est_muet():
    court = [mkbar(1, 2, 0.5, 1.5, i) for i in range(5)]
    assert v1.detect_v1(court, court) is None
