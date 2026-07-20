"""Pont MT5, action LIMIT : p3 = « sl:entry:tp » (nouveau) ET « sl:entry » (compatibilité).

Le TP absent ou ≤ 0 laisse l'EA sur son TP 1R fixe : le bot ne devine jamais un objectif.
"""
import pytest

from bot import mt5_bridge


def _p3_of(line: str) -> str:
    # payload : v1;id;ts;uid;action;symbol;p1;p2;p3;signature
    return line.split(";")[8]


def test_limit_accepts_three_fields_with_tp():
    _id, line = mt5_bridge.build_command(7, "LIMIT", "ETHUSDm", "BUY", "0.5",
                                         "1775.67:1790.98:1806.29")
    assert _p3_of(line) == "1775.67:1790.98:1806.29"
    assert ";LIMIT;ETHUSDm;BUY;0.5;" in line


def test_limit_still_accepts_the_old_two_fields_form():
    _id, line = mt5_bridge.build_command(7, "LIMIT", "ETHUSDm", "BUY", "0.5", "1775.67:1790.98")
    assert _p3_of(line) == "1775.67:1790.98"


def test_limit_accepts_tp_zero_meaning_ea_keeps_1r():
    _id, line = mt5_bridge.build_command(7, "LIMIT", "ETHUSDm", "SELL", "0.25",
                                         "1806.29:1790.98:0")
    assert _p3_of(line).endswith(":0")


@pytest.mark.parametrize("p3", [
    "1775.67",                       # un seul champ
    "1775.67:1790.98:1806.29:99",    # quatre champs
    "abc:1790.98:1806.29",           # SL non numérique
    "1795.00:1790.98:1806.29",       # SL du mauvais côté (achat)
    "1775.67:1790.98:1780.00",       # TP du mauvais côté (achat)
])
def test_limit_refuses_broken_plans(p3):
    with pytest.raises(mt5_bridge.BridgeError):
        mt5_bridge.build_command(7, "LIMIT", "ETHUSDm", "BUY", "0.5", p3)


def test_limit_refuses_risk_over_the_cap():
    with pytest.raises(mt5_bridge.BridgeError):
        mt5_bridge.build_command(7, "LIMIT", "ETHUSDm", "BUY",
                                 str(mt5_bridge.MAX_RISK_PCT + 0.5), "1775.67:1790.98:1806.29")


def test_sell_plan_is_valid_when_sides_are_right():
    _id, line = mt5_bridge.build_command(7, "LIMIT", "BTCUSDm", "SELL", "1.0",
                                         "107000:106245.5:105500")
    assert _p3_of(line) == "107000:106245.5:105500"
