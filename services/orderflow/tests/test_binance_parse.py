import asyncio

from orderflow.normalize import AggressorSide
from orderflow.providers.binance import BinanceProvider


def test_resolve_aggressor():
    p = BinanceProvider("spot")
    # isBuyerMaker=true => acheteur maker => AGRESSEUR = vendeur
    assert p.resolve_aggressor({"m": True}) == AggressorSide.SELL
    assert p.resolve_aggressor({"m": False}) == AggressorSide.BUY
    assert p.resolve_aggressor({}) == AggressorSide.UNKNOWN


def test_dispatch_aggtrade():
    p = BinanceProvider("spot")
    got = []
    msg = '{"stream":"btcusdt@aggTrade","data":{"e":"aggTrade","s":"BTCUSDT","p":"100.5","q":"2","T":1700000000000,"m":false,"a":123}}'
    asyncio.run(p._dispatch(msg, lambda t: got.append(t), lambda ob: None))
    assert len(got) == 1
    t = got[0]
    assert t.symbol == "BTCUSDT" and t.price == 100.5 and t.quantity == 2
    assert t.aggressor_side == AggressorSide.BUY
    assert abs(t.quote_volume - 201.0) < 1e-6


def test_dispatch_depth():
    p = BinanceProvider("spot")
    books = []
    msg = '{"stream":"btcusdt@depth20@100ms","data":{"lastUpdateId":5,"bids":[["100","3"]],"asks":[["101","1"]]}}'
    asyncio.run(p._dispatch(msg, lambda t: None, lambda ob: books.append(ob)))
    assert len(books) == 1
    assert books[0].bids == [[100.0, 3.0]]
    assert books[0].asks == [[101.0, 1.0]]
