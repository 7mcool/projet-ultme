from orderflow.strategy import shadow as sh
from orderflow.strategy.instruments import get
from orderflow.strategy.zone_registry import map_symbol
from tests._bars import UPTREND_OB


def test_killzone_session():
    assert sh.killzone_session(7)[0] == "london_kz"
    assert sh.killzone_session(13)[0] == "ny_kz"
    assert sh.killzone_session(3)[1] == "asia"
    assert sh.killzone_session(20)[0] == "none"


def test_build_variants_long():
    v = sh.build_variants(
        entry=100, sl=98, atr=1.0, direction=1, hour_utc=13,
        news_flag=1, current_price=100.7)
    assert v["tp_1r"] == 102 and v["tp_2r"] == 104 and v["tp_3r"] == 106
    assert v["entry_070"] == 100
    assert v["entry_market"] == 100.7
    assert v["plans"]["entry_market_1r"]["order_kind"] == "market"
    assert v["plans"]["baseline_3r"]["planned_rr"] == 3.0
    assert v["killzone"] == "ny_kz" and v["news_flag"] == 1
    assert v["eval_be_1r"] and v["eval_trailing"] and v["eval_partial_1r"]


def test_build_variants_short_direction():
    v = sh.build_variants(
        entry=100, sl=102, atr=1.0, direction=-1, hour_utc=8,
        current_price=99.3)
    assert v["tp_1r"] == 98 and v["tp_3r"] == 94
    assert v["entry_market"] == 99.3


def test_market_variant_is_not_fabricated_without_snapshot_price():
    v = sh.build_variants(entry=100, sl=98, atr=1.0, direction=1, hour_utc=13)
    assert "entry_market_1r" not in v["plans"]
    assert v["unsupported"]["entry_market_1r"] == "CURRENT_PRICE_NOT_CAPTURED"


def test_setup_carries_shadow_variants():
    ins = get("BTCUSDm")
    _, _, setups = map_symbol(ins, UPTREND_OB, UPTREND_OB,
                              of_state={"score": 45, "absorption_buy": 2})
    assert setups and "shadow" in setups[0].meta
    assert "tp_2r" in setups[0].meta["shadow"]
    assert "block_type" in setups[0].meta
