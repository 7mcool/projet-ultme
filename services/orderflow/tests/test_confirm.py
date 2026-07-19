from orderflow.strategy.confirm import direct as cdirect
from orderflow.strategy.confirm import orderflow as cof
from orderflow.strategy.confirm import price_action as cpa
from orderflow.strategy.zone_registry import make_zone_id
from orderflow.strategy.types import Zone
from tests._bars import series


def _demand():
    return Zone("BTCUSDm", "H4", "OB", "demand", proximal=12, distal=9,
                impulse_hi=19, impulse_lo=9, created_ts=0)


def _supply():
    return Zone("EURUSDm", "H4", "OB", "supply", proximal=90, distal=100,
                impulse_hi=100, impulse_lo=0, created_ts=0)


def test_orderflow_confirm_arms_aligned():
    c = cof.check(_demand(), {"score": 40, "absorption_buy": 2, "absorption_sell": 0})
    assert c.armed is True and c.score > 0


def test_orderflow_veto_model_arms_on_weak_score():
    # modèle veto : un score faible/neutre n'empêche PAS d'armer une zone valide
    assert cof.check(_demand(), {"score": 10, "absorption_buy": 0}).armed is True
    assert cof.check(_demand(), {"score": -21, "absorption_buy": 0}).armed is True   # pas assez opposé


def test_orderflow_veto_on_strong_opposite():
    # demand + flux FORTEMENT vendeur (score <= -25) → VETO (on n'achète pas dans la vente forte)
    assert cof.check(_demand(), {"score": -40}).armed is False
    # supply + flux fortement acheteur → veto
    assert cof.check(_supply(), {"score": 40}).armed is False


def test_orderflow_confirm_supply_aligned():
    c = cof.check(_supply(), {"score": -55, "absorption_sell": 1})
    assert c.armed is True


def test_orderflow_confirm_no_state_arms_by_default():
    c = cof.check(_demand(), None)
    assert c.armed is True and c.score == 0.0         # Shadow conservé, jamais une confirmation positive


def test_orderflow_veto_can_be_observed_without_being_enforced():
    c = cof.check(_demand(), {"score": -40, "_status": "OK"}, enforce_veto=False)
    assert c.armed is True and c.score == 0.0 and "observé" in c.note


def test_stale_orderflow_never_adds_confirmation():
    c = cof.check(_demand(), {"score": 90, "_status": "STALE"}, enforce_veto=False)
    assert c.armed is True and c.score == 0.0 and "STALE" in c.note


def test_stale_orderflow_counterfactual_is_not_interpreted_as_signal():
    result = cof.of_counterfactual(_demand(), {"score": -90, "_status": "STALE"})
    assert result == {"of_verdict": "stale", "score": 0.0, "would_arm": True}


def test_orderflow_threshold_is_configurable():
    assert cof.check(_demand(), {"score": -40}, arm_min=50).armed is True
    assert cof.check(_demand(), {"score": -50}, arm_min=50).armed is False


def test_priceaction_confirm_rejection_in_demand():
    # bougie qui plonge dans la zone [9,12] et clôture haussière au-dessus du bas de zone
    ltf = series([(11, 12, 9.2, 11.5)])
    c = cpa.check(_demand(), ltf)
    assert c.armed is True


def test_priceaction_confirm_no_touch():
    ltf = series([(20, 21, 19, 20.5)])
    assert cpa.check(_demand(), ltf).armed is False


def test_direct_confirm_always_armed():
    assert cdirect.check(_demand(), None).armed is True


def test_zone_id_deterministic():
    z1, z2 = _demand(), _demand()
    assert make_zone_id(z1, 2) == make_zone_id(z2, 2)
    assert make_zone_id(z1, 2) != make_zone_id(_supply(), 2)
