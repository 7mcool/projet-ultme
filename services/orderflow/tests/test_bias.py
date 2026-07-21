from orderflow.strategy import bias as bs
from orderflow.strategy import structure as st
from tests._bars import UPTREND, mkbar


def _downtrend(K=50.0):
    # miroir prix de UPTREND (p -> K-p, high<->low) → tendance baissière propre (LH/LL)
    out = []
    for i, b in enumerate(UPTREND):
        out.append(mkbar(K - b.open, K - b.low, K - b.high, K - b.close, i))
    return out


def test_downtrend_fixture_is_short():
    assert st.market_bias(st.find_swings(_downtrend(), lb=2)) == "short"


def test_bias_long_when_d1_and_h4_long():
    b = bs.compute_bias("BTCUSDm", UPTREND, UPTREND)
    assert b.direction == "long" and b.veto is False


def test_bias_veto_when_h4_opposes_d1():
    b = bs.compute_bias("BTCUSDm", UPTREND, _downtrend())
    assert b.direction == "none" and b.veto is True


def test_bias_veto_when_d1_range():
    flat = [mkbar(10, 10.5, 9.5, 10, i) for i in range(12)]
    b = bs.compute_bias("BTCUSDm", flat, UPTREND)
    assert b.veto is True


# --- LE JOUR COMME CONFIRMATION (annotations mesurables, jamais un veto) -------------------------

def test_qualite_dalignement_nomme_exactement_les_cas_de_compute_bias():
    """Les noms suivent la sémantique RÉELLE : direction = D1, le H4 ne doit pas être opposé."""
    # 1) Jour et 4h dans le même sens : le cas le plus net — EXÉCUTABLE.
    a = bs.day_alignment("long", "long")
    assert a["case"] == "aligned" and a["executable"] is True
    assert a["label"] == "haussier, aligné avec le 4h"

    # 2) Jour directionnel, 4h en range : c'est la branche « H4 neutre (range) — suit D1 » —
    #    EXÉCUTABLE, et c'est ce qui tourne réellement aujourd'hui sur plusieurs symboles.
    n = bs.day_alignment("short", "range")
    assert n["case"] == "h4_neutral" and n["executable"] is True
    assert "4h neutre (range)" in n["label"] and "la direction vient du Jour" in n["label"]

    # 3) Jour en range, 4h directionnel : NON exécutable par le moteur normal — c'est exactement
    #    ce que le moteur H4_ONLY_SHADOW cartographie pour mesure.
    r = bs.day_alignment("range", "long")
    assert r["case"] == "d1_range" and r["executable"] is False
    assert r["label"] == "neutre (range) — on suit le 4h"


def test_qualite_dalignement_dit_le_cas_non_executable_des_cours():
    o = bs.day_alignment("long", "short")
    assert o["case"] == "opposed" and o["executable"] is False
    assert "règle des cours" in o["label"]
    u = bs.day_alignment("range", "range")
    assert u["case"] == "unknown" and u["executable"] is False


def _d1_avec_retournement_en_formation(vieux=False):
    """UPTREND (Jour haussier) puis une cassure du dernier creux valide PAR LE CORPS = CHoCH."""
    rows = [(b.open, b.high, b.low, b.close) for b in UPTREND]
    rows += [(35, 36, 24, 25), (24, 24, 18, 19)]              # le corps clôture sous le creux 23
    if vieux:                                                  # ... puis le temps passe (>5 bougies)
        rows += [(19, 20, 17, 18), (18, 19, 16, 17), (17, 18, 15, 16),
                 (16, 17, 14, 15), (15, 16, 13, 14), (14, 15, 12, 13)]
    return [mkbar(o, h, l, c, i) for i, (o, h, l, c) in enumerate(rows)]


def test_veille_du_jour_detecte_un_retournement_en_formation():
    w = bs.day_watch(_d1_avec_retournement_en_formation())
    assert w["flag"] is True and w["case"] == "choch"
    assert w["dir"] == "short" and w["against"] == "long"      # CHoCH CONTRE le biais du Jour
    assert w["bars_ago"] == 0 and "CHoCH baissier récent" in w["note"]


def test_veille_du_jour_se_tait_quand_il_ny_a_rien():
    assert bs.day_watch(UPTREND) == {}                          # tendance saine, aucun CHoCH
    flat = [mkbar(10, 10.5, 9.5, 10, i) for i in range(12)]
    assert bs.day_watch(flat) == {}                             # Jour en range : rien à retourner


def test_veille_du_jour_se_tait_sur_historique_trop_court_ou_cassure_ancienne():
    assert bs.day_watch(UPTREND[:5]) == {}                      # structure non lisible → on n'invente rien
    assert bs.day_watch(_d1_avec_retournement_en_formation(vieux=True)) == {}   # plus « en formation »
