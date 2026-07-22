"""LOT 5 — stops plus justes + AUDIT des stops touchés.

Cours : « le stop se place JUSTE AU-DELÀ du distal, jamais collé ; la marge dépend de l'UT et de la
volatilité », « SL large plutôt que serré », « pour resserrer : AFFINER LA ZONE, pas rapprocher le
stop ». L'audit répond à la question qui suit une série de pertes : le stop était-il dans le BRUIT
(le prix repartait chercher l'objectif) ou le scénario était-il vraiment MORT ?
"""
from orderflow.strategy import entry as en
from orderflow.strategy import omni_setups_resolve as res
from orderflow.strategy import sl_audit
from orderflow.strategy.types import Zone
from tests._bars import mkbar


def _demande():
    return Zone("BTCUSDm", "H4", "OB", "demand", proximal=100.0, distal=98.0,
                impulse_hi=105.0, impulse_lo=98.0, created_ts=0)


# --- marge anti-mèche ---------------------------------------------------------------------------

def test_marge_est_proportionnelle_a_la_volatilite():
    marge, k = en.sl_buffer(atr_val=2.0, k_atr=0.15)
    assert marge == 0.30 and k == 0.15                 # 0.15 · ATR


def test_marge_est_bornee_des_deux_cotes():
    # k trop petit → plancher (jamais un stop collé au niveau)
    _, k_bas = en.sl_buffer(atr_val=1.0, k_atr=0.0)
    assert k_bas == en.SL_BUFFER_MIN_ATR
    # k délirant → plafond (jamais un stop absurde)
    _, k_haut = en.sl_buffer(atr_val=1.0, k_atr=10.0)
    assert k_haut == en.SL_BUFFER_MAX_ATR
    # ATR indisponible → aucune marge inventée
    assert en.sl_buffer(atr_val=0.0, k_atr=0.15) == (0.0, 0.0)


def test_sl_reste_structurel_au_dela_du_distal():
    z = _demande()
    r = en.build_entry(z, atr_val=0.5, deep_atr=0.70, sl_buffer_atr=0.15, min_stop_atr=0.2)
    assert r is not None
    assert r["sl"] < z.distal                          # STRUCTUREL : au-delà du distal
    assert z.distal - r["sl"] >= 0.15 * 0.5 - 1e-9     # ...et jamais collé (marge appliquée)


def test_le_plan_journalise_sa_distance_de_stop_en_atr():
    r = en.build_entry(_demande(), atr_val=1.0, sl_buffer_atr=0.15)
    assert r is not None
    assert r["sl_buffer_atr"] == 0.15
    assert abs(r["sl_atr"] - (r["entry"] - r["sl"]) / 1.0) < 1e-6
    assert r["order_kind"] == "limit" and r["scenario"] == "A"


def test_une_marge_plus_large_eloigne_le_stop():
    petite = en.build_entry(_demande(), atr_val=1.0, sl_buffer_atr=0.05, min_stop_atr=0.1)
    grande = en.build_entry(_demande(), atr_val=1.0, sl_buffer_atr=0.50, min_stop_atr=0.1)
    assert grande["sl"] < petite["sl"] and grande["sl_atr"] > petite["sl_atr"]


# --- mesure de ce qui se passe APRÈS le stop ----------------------------------------------------

def _bars(rows):
    return [mkbar(o, h, l, c, i) for i, (o, h, l, c) in enumerate(rows)]


def test_resolveur_mesure_le_gain_apres_le_stop():
    """Achat 100, SL 99, TP 101 : stop pris, puis le prix repart jusqu'à 101.5 → l'après-stop vaut
    +1.5R : le stop était dans le bruit."""
    bars = _bars([(100, 100.5, 99.8, 100.2),        # remplissage
                  (100.2, 100.3, 98.9, 99.0),       # stop touché
                  (99.0, 100.5, 98.95, 100.4),
                  (100.4, 101.5, 100.2, 101.2)])
    r = res.resolve_on_bars("long", 100.0, 99.0, 101.0, bars, horizon=10)
    assert r["status"] == "SL_HIT"
    assert r["post_sl_mfe_r"] == 1.5


def test_pas_de_bougie_apres_le_stop_donne_inconnu_pas_zero():
    bars = _bars([(100, 100.5, 99.8, 100.2), (100.2, 100.3, 98.9, 99.0)])
    r = res.resolve_on_bars("long", 100.0, 99.0, 101.0, bars, horizon=10)
    assert r["status"] == "SL_HIT" and r["post_sl_mfe_r"] is None


def test_un_tp_touche_na_pas_de_mesure_apres_stop():
    # fill puis TP sur la bougie SUIVANTE (sur la bougie de fill d'une limite, un TP est
    # indémontrable — l'ordre intra-bougie est inconnu — et n'est plus crédité, voir resolve_on_bars)
    bars = _bars([(100.5, 100.9, 99.9, 100.2), (100.2, 101.2, 100.0, 101.0)])
    r = res.resolve_on_bars("long", 100.0, 99.0, 101.0, bars, horizon=10)
    assert r["status"] == "TP_HIT" and r["post_sl_mfe_r"] is None


def test_apres_stop_en_vente_est_le_miroir():
    bars = _bars([(100, 100.2, 99.5, 99.8),         # remplissage (vente à 100)
                  (99.8, 101.1, 99.7, 101.0),       # stop 101 touché
                  (101.0, 101.2, 98.5, 98.7)])      # le prix repart : 100-98.5 = 1.5R
    r = res.resolve_on_bars("short", 100.0, 101.0, 99.0, bars, horizon=10)
    assert r["status"] == "SL_HIT" and r["post_sl_mfe_r"] == 1.5


# --- classement (fonction pure) -----------------------------------------------------------------

def test_classement_bruit_invalidation_inconnu():
    assert sl_audit.classify_stop("SL_HIT", 1.4) == sl_audit.BRUIT
    assert sl_audit.classify_stop("SL_HIT", 1.0) == sl_audit.BRUIT       # a atteint l'objectif du plan
    assert sl_audit.classify_stop("SL_HIT", 0.3) == sl_audit.INVALIDATION
    assert sl_audit.classify_stop("BOTH_HIT_SAME_BAR", 2.0) == sl_audit.BRUIT
    assert sl_audit.classify_stop("SL_HIT", None) == sl_audit.INCONNU    # non mesuré ≠ nul
    assert sl_audit.classify_stop("SL_HIT", "?") == sl_audit.INCONNU
    assert sl_audit.classify_stop("TP_HIT", 0.0) == sl_audit.HORS_SUJET
    assert sl_audit.classify_stop(None, 1.0) == sl_audit.HORS_SUJET


def test_comptage_ne_fabrique_aucun_chiffre():
    rows = [{"status": "SL_HIT", "post_sl_mfe_r": 1.2},
            {"status": "SL_HIT", "post_sl_mfe_r": 0.1},
            {"status": "SL_HIT", "post_sl_mfe_r": None},
            {"status": "TP_HIT", "post_sl_mfe_r": 3.0}]
    c = sl_audit.audit_counts(rows)
    assert c["n_stops"] == 3 and c["bruit"] == 1 and c["invalidation"] == 1 and c["inconnu"] == 1
    assert c["n_classes"] == 2 and c["part_bruit"] == 0.5
    # aucune mesure classable → aucune part inventée
    vide = sl_audit.audit_counts([{"status": "SL_HIT", "post_sl_mfe_r": None}])
    assert vide["part_bruit"] is None and vide["inconnu"] == 1
    assert sl_audit.audit_counts([])["n_stops"] == 0


def test_publication_pour_la_vue_modules(tmp_path):
    payload = sl_audit.build_payload([{"status": "SL_HIT", "post_sl_mfe_r": 1.2}], days=90,
                                     now_ts=1_784_000_000)
    sl_audit.write_audit(str(tmp_path), payload)
    relu = sl_audit.load_audit(str(tmp_path))
    assert relu["bruit"] == 1 and relu["days"] == 90 and relu["updated"] == 1_784_000_000
    assert not (tmp_path / (sl_audit.AUDIT_NAME + ".tmp")).exists()      # écriture atomique
    sl_audit.write_audit(str(tmp_path / "inexistant"), payload)          # ne doit jamais lever
    assert sl_audit.load_audit(str(tmp_path / "nulle_part")) == {}
