"""Endpoints crypto — URLs / limites / formats en configuration (jamais inventes dans le code).

VERIFIE le 2026-07-17 contre la documentation officielle Binance. Si l'API change,
mettre a jour UNIQUEMENT ce fichier. Ne jamais coder un endpoint en dur ailleurs.
"""
from __future__ import annotations

BINANCE = {
    "verified": "2026-07-17",
    "spot": {
        "rest": "https://api.binance.com",
        "ws": "wss://stream.binance.com:9443/ws",
        "exchange_info": "/api/v3/exchangeInfo",
        "depth": "/api/v3/depth",               # snapshot carnet (?symbol=&limit=)
        "trades": "/api/v3/trades",              # transactions recentes (?symbol=&limit=)
        "klines": "/api/v3/klines",              # bougies (?symbol=&interval=&limit=)
        "ticker24h": "/api/v3/ticker/24hr",
        # streams WS (suffixes a coller au symbole en minuscules) :
        "stream_aggtrade": "@aggTrade",
        "stream_trade": "@trade",
        "stream_depth_partial": "@depth{levels}@100ms",  # partial book 5/10/20, pas de resync necessaire
        "stream_depth_diff": "@depth@100ms",             # diff depth (necessite snapshot+sequence, cf 18.8)
        "stream_bookticker": "@bookTicker",
        "stream_kline": "@kline_{interval}",
    },
    "futures_usdt": {
        "rest": "https://fapi.binance.com",
        "ws": "wss://fstream.binance.com/ws",
        "exchange_info": "/fapi/v1/exchangeInfo",
        "depth": "/fapi/v1/depth",
        "open_interest": "/fapi/v1/openInterest",        # OI courant (?symbol=)
        "funding": "/fapi/v1/premiumIndex",              # mark price + funding (?symbol=)
        "stream_aggtrade": "@aggTrade",
        "stream_force_order": "@forceOrder",             # liquidations
        "stream_markprice": "@markPrice@1s",
        "stream_depth_partial": "@depth{levels}@100ms",
    },
}

# Adaptateurs a venir (verifier la doc officielle avant de coder — cf 18.14) :
BYBIT = {"verified": None, "note": "publicTrade.{sym}, orderbook.{depth}.{sym}, allLiquidation.{sym}, tickers.{sym}"}
OKX = {"verified": None, "note": "symboles BTC-USDT / BTC-USDT-SWAP, WS public trades/books/tickers"}
