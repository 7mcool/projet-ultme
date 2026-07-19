"""Adaptateur Binance — donnees PUBLIQUES (aucune cle requise). Endpoints verifies le 2026-07-17 (voir endpoints.py).

MVP : marche SPOT. Trades = aggTrade ; carnet = partial book depth5/10/20 (pas de resync a gerer, cf 18.8).
Le carnet complet par diff-depth + sequence (18.8) et les flux futures (OI/funding/liquidations) = extensions.
"""
from __future__ import annotations

import asyncio
import json
import logging

import httpx
import websockets

from ..config import settings
from ..endpoints import BINANCE
from ..normalize import AggressorSide, ConnState, NormalizedOrderBook, NormalizedSymbol, NormalizedTrade
from .base import CryptoMarketDataProvider, OnBook, OnTrade

log = logging.getLogger("orderflow.binance")


class BinanceProvider(CryptoMarketDataProvider):
    name = "binance"

    def __init__(self, market: str = "spot") -> None:
        super().__init__()
        self.market = market if market in ("spot", "futures_usdt") else "spot"
        self.cfg = BINANCE[self.market]

    # ---------------- REST ----------------
    async def _get(self, path: str, params: dict | None = None) -> object:
        url = self.cfg["rest"] + path
        for attempt in range(4):
            async with httpx.AsyncClient(timeout=15) as c:
                r = await c.get(url, params=params or {})
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:      # rate limited -> backoff
                self.state = ConnState.RATE_LIMITED
                await asyncio.sleep(2.0 * (attempt + 1))
                continue
            r.raise_for_status()
        raise RuntimeError(f"Binance REST echec {path} (429 repete)")

    async def get_symbols(self) -> list[NormalizedSymbol]:
        data = await self._get(self.cfg["exchange_info"])
        out: list[NormalizedSymbol] = []
        for s in data.get("symbols", []):
            if s.get("status") != "TRADING":
                continue
            tick, step = 0.0, 0.0
            for f in s.get("filters", []):
                if f.get("filterType") == "PRICE_FILTER":
                    tick = float(f.get("tickSize", 0) or 0)
                elif f.get("filterType") in ("LOT_SIZE", "MARKET_LOT_SIZE"):
                    step = float(f.get("stepSize", 0) or 0)
            out.append(NormalizedSymbol(
                id=f"binance:{s['symbol']}", exchange="binance", exchange_symbol=s["symbol"],
                base_asset=s.get("baseAsset", ""), quote_asset=s.get("quoteAsset", ""),
                market_type="perpetual" if self.market == "futures_usdt" else "spot",
                tick_size=tick, quantity_step=step, active=True,
            ))
        return out

    async def get_orderbook_snapshot(self, symbol: str, depth: int) -> NormalizedOrderBook:
        data = await self._get(self.cfg["depth"], {"symbol": symbol.upper(), "limit": max(5, min(1000, depth))})
        return NormalizedOrderBook(
            exchange="binance", symbol=symbol.upper(), timestamp=int(data.get("lastUpdateId", 0)),
            bids=[[float(p), float(q)] for p, q in data.get("bids", [])],
            asks=[[float(p), float(q)] for p, q in data.get("asks", [])],
            sequence_id=data.get("lastUpdateId"),
        )

    async def get_recent_trades(self, symbol: str, limit: int = 500) -> list[NormalizedTrade]:
        data = await self._get(self.cfg["trades"], {"symbol": symbol.upper(), "limit": max(1, min(1000, limit))})
        out = []
        for t in data:
            price = float(t["price"]); qty = float(t["qty"])
            # isBuyerMaker=true => l'acheteur est maker => l'AGRESSEUR est le vendeur
            side = AggressorSide.SELL if t.get("isBuyerMaker") else AggressorSide.BUY
            out.append(NormalizedTrade("binance", symbol.upper(), int(t["time"]), price, qty, price * qty, side, str(t.get("id"))))
        return out

    def resolve_aggressor(self, raw: dict) -> str:
        # aggTrade : champ "m" = isBuyerMaker
        if "m" not in raw:
            return AggressorSide.UNKNOWN
        return AggressorSide.SELL if raw["m"] else AggressorSide.BUY

    # ---------------- WebSocket ----------------
    def _stream_url(self, symbols: list[str]) -> str:
        depth = self.cfg["stream_depth_partial"].format(levels=settings.crypto_orderbook_depth)
        streams = []
        for s in symbols:
            sl = s.lower()
            streams.append(sl + self.cfg["stream_aggtrade"])
            streams.append(sl + depth)
        return f"{self.cfg['ws'].rsplit('/ws', 1)[0]}/stream?streams=" + "/".join(streams)

    async def run(self, symbols: list[str], on_trade: OnTrade, on_book: OnBook) -> None:
        url = self._stream_url(symbols)
        delay = settings.crypto_reconnect_delay_ms / 1000.0
        max_delay = settings.crypto_max_reconnect_delay_ms / 1000.0
        while True:
            try:
                self.state = ConnState.CONNECTING
                async with websockets.connect(url, ping_interval=20, ping_timeout=20, max_queue=2048) as ws:
                    self.state = ConnState.CONNECTED
                    delay = settings.crypto_reconnect_delay_ms / 1000.0
                    log.info("Binance WS connecte (%d paires, %s)", len(symbols), self.market)
                    async for raw in ws:
                        await self._dispatch(raw, on_trade, on_book)
            except asyncio.CancelledError:
                raise
            except Exception as e:  # reconnexion avec backoff exponentiel
                self.state = ConnState.RECONNECTING
                log.warning("Binance WS coupe (%s) -> reconnexion dans %.1fs", type(e).__name__, delay)
                await asyncio.sleep(delay)
                delay = min(max_delay, delay * 2)

    async def _dispatch(self, raw: str, on_trade: OnTrade, on_book: OnBook) -> None:
        try:
            msg = json.loads(raw)
        except Exception:
            return
        stream = msg.get("stream", "")
        data = msg.get("data", msg)
        if stream.endswith("@aggTrade") or data.get("e") == "aggTrade":
            sym = data.get("s", "").upper()
            price = float(data["p"]); qty = float(data["q"])
            t = NormalizedTrade("binance", sym, int(data["T"]), price, qty, price * qty,
                                self.resolve_aggressor(data), str(data.get("a")))
            res = on_trade(t)
            if res is not None:
                await res
        elif "@depth" in stream or ("bids" in data and "asks" in data):
            sym = stream.split("@")[0].upper() if stream else ""
            ob = NormalizedOrderBook(
                "binance", sym, int(data.get("lastUpdateId", data.get("E", 0))),
                bids=[[float(p), float(q)] for p, q in data.get("bids", [])],
                asks=[[float(p), float(q)] for p, q in data.get("asks", [])],
                sequence_id=data.get("lastUpdateId"),
            )
            res = on_book(ob)
            if res is not None:
                await res
