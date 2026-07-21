"""MOTEUR RANGE FIDÈLE AUX COURS — observation pure.

La méthode enseignée quand l'unité supérieure est en range DESCEND, elle ne monte pas :
borner le range (SMC:327) → renoncer au biais (SMC:129, « Trader SANS biais ») → attendre le prix
À UNE BORNE (SMC:331) → descendre d'UT (SMC:174, ICT:634-639) → sweep de la borne PUIS cassure de
structure avec displacement (SMC:460, ICT:175) → SL au-delà de la mèche (SMC:716), TP à
l'equilibrium (ICT:544).

Contradiction assumée : DTP:513 dit l'inverse de SMC:331 (« trader le MILIEU, éviter les bornes »).
D'où DEUX bras comparables au lieu d'un choix arbitraire.
"""
from orderflow.strategy.instruments import get
from orderflow.strategy.range_cours import (BRAS_BORNES, BRAS_OBSTACLE, RANGE_COURS_TAG,
                                            borne_atteinte, borner_range, manipulation_terminee,
                                            position_dans_range, setups_range_cours)
from orderflow.strategy.types import Bar


def _b(ts, o, h, l, c):
    return Bar(ts=ts, open=o, high=h, low=l, close=c, volume=1.0)


def _range_bars(n=40, lo=100.0, hi=110.0):
    """Oscillation franche entre deux bornes → des pivots hauts et bas nets."""
    out, t = [], 0
    for i in range(n):
        if i % 4 in (0, 1):
            out.append(_b(t, lo + 2, hi, lo + 1, hi - 1))
        else:
            out.append(_b(t, hi - 2, hi - 1, lo, lo + 1))
        t += 14400000
    return out


# --- Étape 1 : borner le range ------------------------------------------------------------------

def test_le_range_est_borne_et_decoupe_en_quartiles():
    rng = borner_range(_range_bars())
    assert rng is not None
    assert rng["lo"] == 100.0 and rng["hi"] == 110.0
    assert rng["mid"] == 105.0                     # l'equilibrium, cible des cours (ICT:544)
    assert rng["q25"] == 102.5 and rng["q75"] == 107.5   # découpage 0/25/50/75/100 (SMC:327)


def test_un_range_degenere_ne_produit_rien():
    """On refuse de fabriquer des bornes plutôt que de rendre un range faux."""
    plat = [_b(i, 100, 100, 100, 100) for i in range(30)]
    assert borner_range(plat) is None


# --- Étape 3 : attendre le prix À UNE BORNE ------------------------------------------------------

def test_seules_les_bornes_declenchent_quelque_chose():
    rng = {"lo": 100.0, "hi": 110.0, "mid": 105.0, "hauteur": 10.0, "q25": 102.5, "q75": 107.5}
    assert borne_atteinte(101.0, rng) == "bas"
    assert borne_atteinte(109.0, rng) == "haut"
    assert borne_atteinte(105.0, rng) is None      # au milieu : on attend, et c'est la méthode
    assert position_dans_range(105.0, rng) == 0.5


# --- Étapes 4+5 : sweep de la borne PUIS cassure de structure ------------------------------------

def test_un_sweep_sans_cloture_au_dela_ne_compte_pas():
    """« La clôture doit être AU-DELÀ du niveau, pas en-deçà » (ICT:446)."""
    bars = [_b(1, 101, 102, 98, 98.5)]             # traverse 100 mais clôture DESSOUS
    assert manipulation_terminee(bars, 100.0, 1)["sweep"] is False


def test_un_sweep_seul_ne_suffit_pas_il_faut_la_cassure():
    """« Ramasser la liquidité PUIS casser la structure avec le corps » (SMC:460).
    Le sweep seul laisse `complet` à False : la manipulation n'est pas constatée terminée."""
    bars = [_b(i, 101, 102, 99, 101) for i in range(1, 6)]
    bars.append(_b(6, 101, 102, 98.0, 101.5))      # sweep de 100, réintégration
    r = manipulation_terminee(bars, 100.0, 1)
    assert r["sweep"] is True
    assert r["complet"] is (r["sweep"] and r["cassure"])


def test_sans_bougies_inferieures_on_n_invente_rien():
    r = manipulation_terminee([], 100.0, 1)
    assert r == {"sweep": False, "extreme": None, "cassure": False, "complet": False}


# --- Le moteur complet --------------------------------------------------------------------------

def test_au_milieu_du_range_aucun_setup():
    """Rien à faire au milieu : c'est la méthode, pas un échec."""
    bars = _range_bars()
    bars.append(_b(999, 105, 105.2, 104.8, 105.0))       # prix à l'equilibrium
    assert setups_range_cours(get("EURUSDm"), bars, bars, bars) == []


def test_a_la_borne_basse_le_bras_obstacle_est_produit():
    bars = _range_bars()
    bars.append(_b(999, 101, 101.2, 100.5, 101.0))       # prix DANS le quartile bas
    setups = setups_range_cours(get("EURUSDm"), bars, bars, bars)
    assert setups, "à une borne, au moins le bras « sans biais » doit exister"
    bras = {s.meta["bras"] for s in setups}
    assert BRAS_OBSTACLE in bras
    for s in setups:
        assert s.tag == RANGE_COURS_TAG
        assert s.meta["shadow_only"] is True
        assert s.direction == "long"                     # borne basse → achat
        assert s.meta["tp_kind"] == "equilibrium"
        assert s.tp == 105.0                             # l'equilibrium, PAS 1R
        assert s.meta["pilotage_cours"]["breakeven"].startswith("INTERDIT")


def test_le_setup_porte_tout_ce_qu_il_faut_pour_etre_mesure():
    bars = _range_bars()
    bars.append(_b(999, 101, 101.2, 100.5, 101.0))
    s = setups_range_cours(get("EURUSDm"), bars, bars, bars)[0]
    for cle in ("bras", "borne", "niveau_borne", "pos_in_range", "sweep", "cassure_apres",
                "complet", "range_lo", "range_hi", "range_mid", "ltf"):
        assert cle in s.meta, f"colonne de mesure manquante : {cle}"


def test_les_deux_bras_sont_distincts_et_comparables():
    """Ils doivent pouvoir être agrégés séparément — sinon la contradiction SMC:331 / DTP:513
    reste indécidable."""
    assert BRAS_BORNES != BRAS_OBSTACLE


# --- La fenêtre de calcul du range : un choix ASSUMÉ, pas une règle des cours -------------------

def test_la_fenetre_borne_vraiment_le_calcul():
    """Sur 400 bougies D1 (466 jours), le « range » de XAUUSD couvrait 61,7 % du prix : ce n'est
    plus une consolidation, c'est tout l'historique, et « la position dans le range » n'y veut plus
    rien dire. Le corpus ne donne AUCUNE profondeur — c'est donc un choix, exposé et mesuré."""
    from orderflow.strategy.range_cours import FENETRE_RANGE_DEFAUT

    # l'ancienne periode doit OSCILLER, sinon elle ne produit aucun pivot et n'entre pas dans le
    # calcul : c'est le piege dans lequel ma premiere version de ce test est tombee.
    vieux = _range_bars(20, lo=5.0, hi=200.0)                 # ancienne amplitude ENORME
    recent = _range_bars(40, lo=100.0, hi=110.0)
    bars = vieux + recent

    large = borner_range(bars, fenetre=0)                      # 0 = toute la serie
    etroit = borner_range(bars, fenetre=40)                    # les 40 dernieres seulement
    assert large["hauteur"] > etroit["hauteur"] * 5
    assert etroit["lo"] == 100.0 and etroit["hi"] == 110.0     # l'ancien pic n'entre plus
    assert FENETRE_RANGE_DEFAUT == 60


def test_la_hauteur_du_range_est_annotee_en_atr():
    """Un « range » de 30 ATR n'est pas une consolidation, c'est une tendance mal étiquetée.
    On l'ANNOTE pour que la mesure puisse trancher — on ne filtre pas dessus."""
    bars = _range_bars()
    bars.append(_b(999, 101, 101.2, 100.5, 101.0))
    s = setups_range_cours(get("EURUSDm"), bars, bars, bars)[0]
    assert s.meta["range_hauteur_atr"] is not None
    assert s.meta["range_fenetre_bougies"] == 60
