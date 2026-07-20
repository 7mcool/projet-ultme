"""LOT 3 — l'Order Block revit : le BOS ne s'oublie plus dès qu'un nouveau pivot se forme.

Mesure à l'origine du correctif : un pivot n'est validé qu'après quelques bougies ; l'impulsion qui
CASSE la structure crée elle-même un nouveau pivot encore intact. En ne regardant que le DERNIER
pivot, `detect_bos` renvoyait None et l'OB disparaissait (disponible 5,1 % des tours ; 72 % avec k=3).
La DÉFINITION du BOS est inchangée : clôture du CORPS au-delà d'un swing, displacement ≥ 0.50.
"""
from orderflow.strategy import structure as st
from orderflow.strategy import zones as zn
from tests._bars import UPTREND, mkbar, series


def _uptrend_puis_nouveau_pivot():
    """UPTREND (BOS en idx14, clôture 35 > pic 32) + une jambe qui forme un pivot haut NEUF (38)
    que le prix ne casse jamais : c'est exactement le cas où l'ancien code oubliait le BOS."""
    rows = [(b.open, b.high, b.low, b.close) for b in UPTREND]
    rows += [(35, 38, 34, 36),      # 15 : nouveau pivot haut = 38
             (36, 37, 33, 34),      # 16
             (34, 36, 32, 33),      # 17
             (33, 35, 31, 32),      # 18
             (32, 34, 30, 31)]      # 19
    return series(rows)


def test_bos_ancien_retrouve_avec_k3_et_ignore_avec_k1():
    bars = _uptrend_puis_nouveau_pivot()
    sw = st.find_swings(bars, lb=2)
    # k=1 (ancien comportement) : seul le pivot 38 est examiné, jamais cassé → BOS perdu
    assert st.detect_bos(bars, sw, direction=1, lookback_pivots=1) is None
    # k=3 : on retrouve la cassure réelle (bougie 14, clôture 35 au-dessus du pic 32)
    assert st.detect_bos(bars, sw, direction=1, lookback_pivots=3) == 14


def test_k3_retient_la_cassure_la_plus_recente():
    """Plusieurs pivots cassés parmi les k derniers → c'est la cassure la PLUS RÉCENTE qui gouverne
    (le BOS courant), pas la plus ancienne."""
    bars = _uptrend_puis_nouveau_pivot()
    sw = st.find_swings(bars, lb=2)
    idx_k3 = st.detect_bos(bars, sw, direction=1, lookback_pivots=3)
    idx_k5 = st.detect_bos(bars, sw, direction=1, lookback_pivots=5)
    assert idx_k3 == idx_k5 == 14              # élargir la fenêtre ne fait pas remonter un vieux BOS


def test_aucune_fausse_detection_sans_cassure():
    """Pas de cassure = RIEN. Élargir la recherche ne doit jamais inventer un BOS."""
    flat = [mkbar(10, 10.5, 9.5, 10, i) for i in range(20)]
    sw = st.find_swings(flat, lb=2)
    for k in (1, 3, 5):
        assert st.detect_bos(flat, sw, direction=1, lookback_pivots=k) is None
        assert st.detect_bos(flat, sw, direction=-1, lookback_pivots=k) is None


def test_meche_seule_ne_casse_toujours_pas():
    """Une mèche au-delà du pivot avec clôture EN DESSOUS n'est pas un BOS, quel que soit k."""
    rows = [(9, 12, 8, 10), (10, 16, 10, 15), (15, 20, 16, 18), (18, 17, 13, 15),
            (15, 15, 11, 12), (12, 19, 15, 18),
            (18, 25, 17, 19),      # mèche à 25 au-dessus du pic 20 mais clôture 19 < 20
            (19, 21, 17, 18), (18, 20, 16, 17)]
    bars = series(rows)
    sw = st.find_swings(bars, lb=2)
    assert st.detect_bos(bars, sw, direction=1, lookback_pivots=3) is None


def test_order_block_redevient_disponible_avec_le_lookback():
    """Conséquence concrète : l'OB de la jambe qui a cassé est de nouveau cartographié."""
    bars = _uptrend_puis_nouveau_pivot()
    sw = st.find_swings(bars, lb=2)
    assert zn.find_order_blocks(bars, sw, 1, symbol="X", tf="H4", bos_lookback_pivots=1) == []
    obs = zn.find_order_blocks(bars, sw, 1, symbol="X", tf="H4", bos_lookback_pivots=3)
    assert obs and obs[0].kind == "OB" and obs[0].side == "demand"


def test_choch_reste_sur_un_pivot_par_defaut():
    """Le CHoCH ne fait que RETIRER des zones : on ne l'élargit pas sans mesure (défaut k=1)."""
    sw = st.find_swings(UPTREND, lb=2)
    assert st.detect_choch(UPTREND, sw, direction=1) is None


def test_body_closed_beyond_exige_une_cloture():
    """Confirmation de cassure des cours : une CLÔTURE au-delà, jamais une mèche."""
    bars = series([(10, 12, 9, 11), (11, 15, 10, 12), (12, 13, 11, 12.5)])
    assert st.body_closed_beyond(bars, 11.5, 1) is True        # la bougie 2 clôture à 12.5 > 11.5
    assert st.body_closed_beyond(bars, 14.0, 1) is False       # mèche à 15 seulement → non
    assert st.body_closed_beyond(bars, 9.5, -1) is False
    # since_ts : on ne regarde que ce qui suit l'événement (formation de la zone)
    assert st.body_closed_beyond(bars, 11.5, 1, since_ts=bars[-1].ts) is False
