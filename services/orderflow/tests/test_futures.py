"""Tests des parsers PURS de l'observation futures (liquidations, mark price/funding)."""
from orderflow.futures_observe import FuturesObserver, parse_liquidation, parse_markprice


def test_parse_liquidation_force_order():
    msg = {"e": "forceOrder", "E": 1700000000000,
           "o": {"s": "BTCUSDT", "S": "SELL", "q": "1.5", "p": "60000", "ap": "59950", "T": 1700000000123}}
    d = parse_liquidation(msg)
    assert d == {"symbol": "BTCUSDT", "side": "SELL", "qty": 1.5, "price": 59950.0, "ts": 1700000000123}


def test_parse_markprice():
    msg = {"e": "markPriceUpdate", "E": 1700000001000, "s": "ETHUSDT",
           "p": "3000.5", "r": "0.0001", "T": 1700000400000}
    d = parse_markprice(msg)
    assert d["symbol"] == "ETHUSDT" and d["mark"] == 3000.5
    assert d["funding"] == 0.0001 and d["next_funding_ts"] == 1700000400000


def test_observer_apply_tallies_liquidations():
    obs = FuturesObserver(["BTCUSDT"], storage=None)
    obs._apply({"e": "forceOrder", "o": {"s": "BTCUSDT", "S": "SELL", "q": "2", "p": "60000", "T": 1}})
    obs._apply({"e": "forceOrder", "o": {"s": "BTCUSDT", "S": "BUY", "q": "1", "p": "61000", "T": 2}})
    obs._apply({"e": "markPriceUpdate", "s": "BTCUSDT", "p": "60500", "r": "0.0002", "T": 99})
    st = obs.state["BTCUSDT"]
    assert st["liq_sell_qty"] == 2.0 and st["liq_buy_qty"] == 1.0
    assert st["last_liq_side"] == "BUY" and st["mark"] == 60500.0 and st["funding"] == 0.0002


def test_observer_ignores_unknown_symbol():
    obs = FuturesObserver(["BTCUSDT"], storage=None)
    obs._apply({"e": "forceOrder", "o": {"s": "DOGEUSDT", "S": "SELL", "q": "9", "p": "1", "T": 1}})
    assert obs.state["BTCUSDT"]["liq_sell_qty"] == 0.0   # symbole non suivi ignoré
