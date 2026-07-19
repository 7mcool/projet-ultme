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
