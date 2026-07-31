"""QUI PART AU FEED, QUI RESTE EN SHADOW — la porte qui décide si un plan touche le compte.

Elle s'est déjà trompée. Le 23/07, M15 (« intraday ») a été retiré du live parce que le scénario A
y était mesuré faible. Mais le filtre s'appliquait aux DEUX scénarios : il éteignait donc aussi
M15|B, alors que A et B sont deux PLANS DIFFÉRENTS sur la même zone (A = limite sur repli,
B = stop sur cassure). Basculer `strategy_scenario_b_enforce=True` NE SUFFISAIT PAS à remettre B en
live : le setup retombait juste après sur la règle d'horizon de A et restait bloqué en silence.

D'où deux listes indépendantes, et ces tests qui verrouillent leur indépendance.
SHADOW ne supprime rien : le setup reste bâti, persisté et résolu ; seule la POSE est retenue.
"""
from types import SimpleNamespace

from orderflow.strategy.runner import _shadow_skip_reason


def _setup(symbol="BTCUSDm", scenario="A", horizon="intraday"):
    return SimpleNamespace(symbol=symbol, meta={"scenario": scenario, "horizon": horizon})


SYMS_OFF = {"HK50m", "XPTUSDm", "USDCNHm"}
A_OFF = {"intraday"}          # M15 retiré du live pour le scénario A (mesuré faible)
B_OFF: set = set()            # aucun horizon retiré pour B


# --- 1. LE TROU DU 23/07 : B en M15 doit passer quand B est en live ------------------------------

def test_b_en_m15_part_au_feed_quand_b_est_en_live():
    """LE test. Avant le correctif, ce setup était bloqué par la règle d'horizon de A."""
    assert _shadow_skip_reason(_setup(scenario="B", horizon="intraday"),
                               SYMS_OFF, A_OFF, B_OFF, enforce_b=True) == ""


def test_a_en_m15_reste_en_shadow_au_meme_instant():
    """Remettre B en live ne remet PAS A en live : les deux listes sont indépendantes."""
    assert _shadow_skip_reason(_setup(scenario="A", horizon="intraday"),
                               SYMS_OFF, A_OFF, B_OFF, enforce_b=True) == "SHADOW_HORIZON"


def test_b_peut_etre_retire_d_un_horizon_sans_toucher_a_a():
    """L'indépendance joue dans les deux sens : on doit pouvoir brider B seul."""
    assert _shadow_skip_reason(_setup(scenario="B", horizon="intraday"),
                               SYMS_OFF, set(), {"intraday"}, enforce_b=True) == "SHADOW_HORIZON"
    assert _shadow_skip_reason(_setup(scenario="A", horizon="intraday"),
                               SYMS_OFF, set(), {"intraday"}, enforce_b=True) == ""


# --- 2. B en shadow : le drapeau prime sur tout le reste -----------------------------------------

def test_b_en_shadow_est_ecarte_quel_que_soit_son_horizon():
    for horizon in ("swing", "day", "intraday"):
        assert _shadow_skip_reason(_setup(scenario="B", horizon=horizon),
                                   SYMS_OFF, A_OFF, B_OFF, enforce_b=False) == "SHADOW_SCENARIO_B"


def test_a_n_est_jamais_touche_par_le_drapeau_b():
    assert _shadow_skip_reason(_setup(scenario="A", horizon="swing"),
                               SYMS_OFF, A_OFF, B_OFF, enforce_b=False) == ""


# --- 3. Les instruments retirés du live le restent, quel que soit le scénario --------------------

def test_un_instrument_retire_du_live_le_reste_pour_les_deux_scenarios():
    for scenario in ("A", "B"):
        assert _shadow_skip_reason(_setup(symbol="HK50m", scenario=scenario, horizon="swing"),
                                   SYMS_OFF, A_OFF, B_OFF, enforce_b=True) == "SHADOW_SYMBOL"


# --- 4. Cas nominal et robustesse ----------------------------------------------------------------

def test_un_setup_swing_ordinaire_part_au_feed():
    assert _shadow_skip_reason(_setup(scenario="A", horizon="swing"),
                               SYMS_OFF, A_OFF, B_OFF, enforce_b=True) == ""


def test_listes_vides_remettent_tout_en_live():
    assert _shadow_skip_reason(_setup(scenario="A", horizon="intraday"),
                               set(), set(), set(), enforce_b=True) == ""


def test_un_setup_sans_meta_ne_fait_pas_tomber_la_porte():
    """Robustesse : meta absent = scénario A d'horizon inconnu, donc rien à retenir."""
    nu = SimpleNamespace(symbol="BTCUSDm", meta=None)
    assert _shadow_skip_reason(nu, SYMS_OFF, A_OFF, B_OFF, enforce_b=True) == ""
    assert _shadow_skip_reason(nu, SYMS_OFF, A_OFF, B_OFF, enforce_b=False) == ""
