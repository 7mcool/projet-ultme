from orderflow.strategy.instruments import get
from orderflow.strategy.zone_registry import map_symbol
from tests._bars import UPTREND, UPTREND_OB, mkbar


def test_map_symbol_veto_blocks_setups():
    # D1 haussier mais H4 en range → aucun setup (VETO indirect via biais)
    flat = [mkbar(10, 10.5, 9.5, 10, i) for i in range(12)]
    ins = get("EURUSDm")
    bias, zones, setups = map_symbol(ins, UPTREND, flat)
    # biais suit D1 (long) mais aucune zone armée sur un H4 plat
    assert setups == []


def test_map_symbol_crypto_produces_armed_setup():
    ins = get("BTCUSDm")   # confirm_mode = order_flow
    of_state = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    bias, zones, setups = map_symbol(ins, UPTREND_OB, UPTREND_OB, of_state=of_state)
    assert bias.direction == "long" and not bias.veto
    assert any(z.kind == "OB" and z.side == "demand" for z in zones)
    assert len(setups) >= 1
    s = setups[0]
    assert s.direction == "long"
    assert s.entry < s.tp and s.sl < s.entry            # long cohérent
    assert abs((s.tp - s.entry) - (s.entry - s.sl)) < 1e-6   # TP 1R
    assert s.pd_side == "discount"


def test_shadow_keeps_tc_contradiction_for_measurement():
    ins = get("BTCUSDm")
    of_state = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    contra = {"tc": -0.9, "tv": None, "macro": None, "source_status": {}}
    _, _, setups = map_symbol(
        ins, UPTREND_OB, UPTREND_OB, of_state=of_state, synergy=contra,
    )
    assert setups
    assert setups[0].meta["synergy_veto_observed"] is True
    assert setups[0].meta["synergy_veto_enforced"] is False


def test_explicit_synergy_veto_can_block_after_shadow_validation():
    ins = get("BTCUSDm")
    of_state = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    contra = {"tc": -0.9, "tv": None, "macro": None, "source_status": {}}
    _, _, setups = map_symbol(
        ins, UPTREND_OB, UPTREND_OB, of_state=of_state,
        synergy=contra, synergy_veto=True,
    )
    assert setups == []


def test_map_symbol_forex_needs_price_action():
    ins = get("EURUSDm")   # confirm_mode = price_action
    # sans bougies LTF de réaction → pas d'armement même si la zone est valide
    bias, zones, setups = map_symbol(ins, UPTREND_OB, UPTREND_OB, ltf_bars=[])
    assert setups == []


# --- Objectifs TP techniques (décision utilisateur 2026-07-19) ---------------------------------

def test_tp_scenarios_buy_are_r1_r2_r3_in_order():
    from orderflow.strategy.zone_registry import _tp_scenarios
    pivots = {"PP": 101.0, "R1": 103.0, "R2": 105.0, "R3": 108.0,
              "S1": 99.0, "S2": 97.0, "S3": 95.0}
    # entrée 100, SL 98 (risque 2), TP ordre 1R = 102
    sc = _tp_scenarios(100.0, 102.0, 98.0, 1, pivots)
    assert [s["kind"] for s in sc] == ["R1", "R2", "R3"]
    assert [s["name"] for s in sc] == ["TP1", "TP2", "TP3"]
    assert [s["price"] for s in sc] == [103.0, 105.0, 108.0]
    # le ratio R reste une INFO par niveau, pas un objectif
    assert [s["r"] for s in sc] == [1.5, 2.5, 4.0]
    # ni le PP ni le 1R ne polluent plus l'échelle : TP3 n'est jamais R1
    assert all(s["kind"] not in ("PP", "1R") for s in sc)


def test_tp_scenarios_sell_are_s1_s2_s3():
    from orderflow.strategy.zone_registry import _tp_scenarios
    pivots = {"PP": 101.0, "R1": 103.0, "R2": 105.0, "R3": 108.0,
              "S1": 99.0, "S2": 97.0, "S3": 95.0}
    sc = _tp_scenarios(100.0, 98.0, 102.0, -1, pivots)
    assert [s["kind"] for s in sc] == ["S1", "S2", "S3"]
    assert [s["price"] for s in sc] == [99.0, 97.0, 95.0]


def test_tp_scenarios_skips_levels_already_passed():
    from orderflow.strategy.zone_registry import _tp_scenarios
    # entrée déjà AU-DESSUS de R1 → l'échelle démarre à R2 (pas d'objectif derrière le prix)
    pivots = {"R1": 99.5, "R2": 105.0, "R3": 108.0}
    sc = _tp_scenarios(100.0, 102.0, 98.0, 1, pivots)
    assert [s["kind"] for s in sc] == ["R2", "R3"]
    assert sc[0]["name"] == "TP1"


def test_tp_scenarios_fallback_to_order_tp_without_pivots():
    from orderflow.strategy.zone_registry import _tp_scenarios
    sc = _tp_scenarios(100.0, 102.0, 98.0, 1, None)
    assert len(sc) == 1 and sc[0]["kind"] == "1R" and sc[0]["price"] == 102.0


def test_notify_tp_block_shows_technical_ladder_and_real_order_tp():
    from orderflow.strategy.notify import _tp_block
    sc = [{"name": "TP1", "price": 103.0, "kind": "R1", "r": 1.5},
          {"name": "TP2", "price": 105.0, "kind": "R2", "r": 2.5},
          {"name": "TP3", "price": 108.0, "kind": "R3", "r": 4.0}]
    txt = _tp_block(sc, 102.0)
    assert "résistance R1" in txt and "résistance R3" in txt
    assert "TP de l'ordre exécuté" in txt and "1R fixe" in txt
    # le R:R est présent comme info, pas comme objectif
    assert "info" in txt
    # sans scénarios : le TP réel de l'ordre reste affiché
    txt2 = _tp_block(None, 102.0)
    assert "TP de l'ordre exécuté" in txt2
