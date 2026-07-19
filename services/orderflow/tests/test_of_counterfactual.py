"""Brèche B8 — le veto crypto n'est jamais mesuré. Test de la primitive de mesure (pure, sans mutation)."""
from types import SimpleNamespace

from orderflow.strategy.confirm.orderflow import of_counterfactual


def Z(direction):  # zone-like : dir 1 (demand/achat) ou -1 (supply/vente)
    return SimpleNamespace(dir=direction)


def test_no_of_state_would_arm():
    assert of_counterfactual(Z(1), None)["of_verdict"] == "no_of"


def test_strong_opposite_flux_is_vetoed_but_would_have_armed():
    # achat (dir=1) alors que le flux vend fort (score -60) → veto ; mais sans OF ça se serait armé
    r = of_counterfactual(Z(1), {"score": -60}, arm_min=25)
    assert r["of_verdict"] == "vetoed" and r["would_arm"] is True


def test_aligned_flux_is_armed():
    r = of_counterfactual(Z(1), {"score": 40}, arm_min=25)
    assert r["of_verdict"] == "armed"


def test_pure_no_mutation_of_zone():
    z = Z(-1)
    of_counterfactual(z, {"score": 40})     # vente, flux acheteur faible
    assert not hasattr(z, "confirm_score")  # aucune mutation (contrairement à check())
