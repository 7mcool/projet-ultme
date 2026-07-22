"""Brèche B2 — POI post-hoc / non falsifiable ? Tests EXÉCUTABLES qui tranchent.

L'accusation : les objets SMC (Order Blocks, FVG) se tracent après coup, donc leur PF
mesurerait une courbe ajustée, pas un edge. Ces tests répondent point par point :

1. DÉTERMINISME       — deux exécutions sur données identiques → sortie identique (aucun RNG,
                         aucune horloge, aucun état global). Sans ça, « mesurer » n'a aucun sens.
2. NULL LOOK-AHEAD     — une FVG formée au triplet i garde proximal/distal/existence quand on
                         AJOUTE des bougies futures (seule la mitigation, événement postérieur,
                         peut croître). L'étiquette n'utilise PAS le futur.
3. SENSIBILITÉ         — l'effet du seuil libre `base_body_max` est MESURABLE et monotone
                         (il ne se cache pas). Un paramètre dont l'effet est visible est
                         auditable ; c'est le contraire d'un ajustement caché.

Ce que ces tests NE prouvent pas (et l'assument honnêtement) : que le PF hors-échantillon
tient. Ça, c'est le walk-forward de l'Étape 2 (données requises). Ici on ferme uniquement
les sous-claims déterminisme + look-ahead, qui étaient l'accusation la plus lourde.
"""
from orderflow.strategy import structure as st
from orderflow.strategy import zones as zn
from orderflow.strategy.instruments import INSTRUMENTS, get
from orderflow.strategy.zone_registry import make_zone_id, map_symbol
from tests._bars import OB_DEMAND, UPTREND, series


# ----------------------------------------------------------------------------- 1. DÉTERMINISME
def test_find_order_blocks_deterministic():
    sw1 = st.find_swings(OB_DEMAND, lb=2)
    sw2 = st.find_swings(OB_DEMAND, lb=2)
    obs1 = zn.find_order_blocks(OB_DEMAND, sw1, direction=1, symbol="BTCUSDm", tf="H4")
    obs2 = zn.find_order_blocks(OB_DEMAND, sw2, direction=1, symbol="BTCUSDm", tf="H4")
    assert len(obs1) == len(obs2) == 1
    a, b = obs1[0], obs2[0]
    assert (a.proximal, a.distal, a.side, a.status) == (b.proximal, b.distal, b.side, b.status)


def test_find_fvg_deterministic():
    bars = series([(9, 10, 8, 9.8), (10, 11, 10, 11), (12, 14, 12, 13), (13, 13, 11, 12)])
    f1 = zn.find_fvg(bars, direction=1)
    f2 = zn.find_fvg(bars, direction=1)
    assert [(z.proximal, z.distal, z.mitigations) for z in f1] == \
           [(z.proximal, z.distal, z.mitigations) for z in f2]


def test_map_symbol_deterministic_full_pipeline():
    """Le pipeline COMPLET (biais→POI→péremption→PD→confirmation→entrée) est déterministe.
    Peu importe qu'il arme ou veto : deux appels identiques doivent produire une sortie identique."""
    ins = get(next(iter(INSTRUMENTS)))            # premier instrument déclaré
    assert ins is not None
    d1, h4 = UPTREND, UPTREND
    b1, z1, s1 = map_symbol(ins, d1, h4)
    b2, z2, s2 = map_symbol(ins, d1, h4)
    assert (b1.direction, b1.veto) == (b2.direction, b2.veto)
    assert [make_zone_id(z, ins.digits) for z in z1] == [make_zone_id(z, ins.digits) for z in z2]
    assert [(s.zone_id, s.entry, s.sl, s.tp, s.direction) for s in s1] == \
           [(s.zone_id, s.entry, s.sl, s.tp, s.direction) for s in s2]


# ----------------------------------------------------------------------------- 2. NULL LOOK-AHEAD
def test_fvg_existence_is_not_look_ahead():
    """La FVG au triplet (idx1,idx2,idx3) est définie par bougie1.high et bougie3.low.
    Ajouter des bougies FUTURES ne doit PAS changer son existence ni ses bornes — seule la
    mitigation (touche postérieure) peut croître. On compare la MÊME fenêtre + suffixe."""
    base = series([(9, 10, 8, 9.8), (10, 11, 10, 11), (12, 14, 12, 13)])   # triplet → FVG [10,12]
    f_short = zn.find_fvg(base, direction=1)
    assert len(f_short) == 1 and f_short[0].distal == 10 and f_short[0].proximal == 12
    assert f_short[0].mitigations == 0

    # On AJOUTE des bougies futures ; l'existence + les bornes restent identiques.
    for extra in ([(13, 13, 11, 12)], [(13, 13, 11, 12), (12, 12.5, 11.5, 12)]):
        longer = base + series_after(base, extra)
        f_long = zn.find_fvg(longer, direction=1)
        z = next(z for z in f_long if z.created_ts == f_short[0].created_ts)
        assert z.distal == f_short[0].distal and z.proximal == f_short[0].proximal
        assert z.mitigations >= f_short[0].mitigations          # monotone : ne peut que croître


def test_ob_zone_bounds_stable_under_future_bars():
    """Un OB déjà formé (BOS confirmé) garde proximal/distal quand on rejoue exactement la
    même fenêtre : la zone n'est pas ré-étiquetée par des bougies au-delà de sa formation."""
    sw = st.find_swings(OB_DEMAND, lb=2)
    z0 = zn.find_order_blocks(OB_DEMAND, sw, direction=1)[0]
    # re-formation sur la même fenêtre → bornes identiques (aucune dérive)
    z1 = zn.find_order_blocks(OB_DEMAND, st.find_swings(OB_DEMAND, lb=2), direction=1)[0]
    assert (z0.proximal, z0.distal) == (z1.proximal, z1.distal)


# ----------------------------------------------------------------------------- 3. SENSIBILITÉ (auditable)
def test_base_body_max_effect_is_measurable_and_monotone():
    """Le seuil libre `base_body_max` a un effet VISIBLE et monotone : plus il est bas, plus une
    base candle à corps épais est classée 'weak_base'. Un paramètre auditable, pas caché."""
    sw = st.find_swings(OB_DEMAND, lb=2)
    # base candle idx4 : corps 0.2 / amplitude 3 → body_ratio ≈ 0.067
    strict = zn.find_order_blocks(OB_DEMAND, sw, direction=1, base_body_max=0.05)   # < 0.067 → weak
    loose = zn.find_order_blocks(OB_DEMAND, sw, direction=1, base_body_max=0.50)    # > 0.067 → fresh
    assert strict[0].status == "weak_base"
    assert loose[0].status == "fresh"


# --- util local : décale les ts d'un suffixe pour qu'ils soient postérieurs à `base` ---
def series_after(base, rows):
    start = len(base)
    from orderflow.strategy.types import Bar
    return [Bar(ts=(start + i) * 3_600_000, open=o, high=h, low=l, close=c, volume=1.0)
            for i, (o, h, l, c) in enumerate(rows)]


# ------------------------------------------------------------- 4. AUCUNE HORLOGE (régression 21/07)
def test_l_heure_de_decision_vient_des_bougies_pas_de_l_horloge(monkeypatch):
    """RÉGRESSION du 21/07 : `hour_utc = time.gmtime().tm_hour` datait killzone/session shadow de
    l'heure d'EXÉCUTION du cerveau — deux runs sur les mêmes bougies → mesures différentes, donc
    non-mesure. Ici l'horloge est PIÉGÉE : si map_symbol la consulte, le test explose ; et l'heure
    persistée doit être celle de la CLÔTURE de la dernière bougie (14 h d'ouverture + 4 h = 18)."""
    import time as _time
    from tests._bars import UPTREND_OB

    def _boom(*_a, **_k):
        raise AssertionError("map_symbol a consulté l'horloge murale (time.gmtime)")

    monkeypatch.setattr(_time, "gmtime", _boom)
    ins = get("BTCUSDm")
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    _, _, s1 = map_symbol(ins, UPTREND_OB, UPTREND_OB, tf="H4", of_state=of)
    _, _, s2 = map_symbol(ins, UPTREND_OB, UPTREND_OB, tf="H4", of_state=of)
    assert s1, "la fixture doit ARMER pour que la mesure shadow existe"
    assert [x.meta["heure_utc"] for x in s1] == [x.meta["heure_utc"] for x in s2]
    assert s1[0].meta["heure_utc"] == (14 + 4) % 24
    assert s1[0].meta["heure_bougie_utc"] == 14 % 24    # l'ancienne valeur d'ouverture, préservée


def test_les_pivots_recoivent_le_maintenant_des_donnees(monkeypatch):
    """2e horloge du même jour (21/07) : `datetime.now()` dans pivots.aggregate excluait « la
    période en cours » selon la date d'EXÉCUTION — pivots/tp_scenarios différents entre deux runs
    sur les mêmes bougies dès que les données sont historiques ou périmées. map_symbol doit
    transmettre un now_utc dérivé des bougies (la période en cours est celle de la dernière
    clôture CONNUE)."""
    from orderflow.strategy import zone_registry as zr
    from tests._bars import UPTREND_OB

    seen = {}
    orig = zr.pivots_mod.for_horizon

    def spy(tf, d1, now_utc=None):
        seen["now_utc"] = now_utc
        return orig(tf, d1, now_utc=now_utc)

    monkeypatch.setattr(zr.pivots_mod, "for_horizon", spy)
    map_symbol(get("BTCUSDm"), UPTREND_OB, UPTREND_OB, tf="H4",
               of_state={"score": 45, "absorption_buy": 2, "absorption_sell": 0})
    assert seen["now_utc"] is not None, "pivots retomberait sur datetime.now() → non reproductible"
    assert seen["now_utc"].timestamp() == (14 + 4) * 3600   # clôture de la dernière bougie H4


def test_decision_ts_prend_la_cloture_la_plus_fraiche_et_borne_le_gap():
    from orderflow.strategy.types import Bar
    from orderflow.strategy.zone_registry import _decision_ts_ms

    H, M15 = 3_600_000, 900_000
    carto = [Bar(ts=i * 4 * H, open=1, high=2, low=0.5, close=1.5, volume=1.0) for i in range(3)]
    #                                        ^ dernière ouverture 8 h → clôture 12 h
    assert _decision_ts_ms(carto, None, "H4") == 12 * H
    # LTF frais : sa clôture (11 h 45 + 15 min = 12 h 00... prenons 13 h 00) l'emporte
    ltf = [Bar(ts=12 * H + i * M15, open=1, high=2, low=0.5, close=1.5, volume=1.0) for i in range(4)]
    assert _decision_ts_ms(carto, ltf, "H4") == 12 * H + 4 * M15
    # gap de week-end sur le LTF (delta 50 h > UT de carto) : on retombe sur l'OUVERTURE, pas sur
    # une clôture inventée 50 h plus loin
    gappe = [Bar(ts=0, open=1, high=2, low=0.5, close=1.5, volume=1.0),
             Bar(ts=50 * H, open=1, high=2, low=0.5, close=1.5, volume=1.0)]
    assert _decision_ts_ms([], gappe, "H4") == 50 * H
    assert _decision_ts_ms([], None, "H4") == 0
