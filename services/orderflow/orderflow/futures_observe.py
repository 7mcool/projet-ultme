"""Observation FUTURES Binance (USD-M) : liquidations (@forceOrder), mark price + funding (@markPrice@1s),
open interest (REST). OBSERVATION SHADOW UNIQUEMENT — ne pilote AUCUNE décision (charte : futures = observation).

Opt-in via CRYPTO_FUTURES_OBSERVE=true ET CRYPTO_MARKET=futures_usdt (ou symboles fournis). N'altère jamais
le moteur SPOT : tourne en tâche asyncio séparée, persiste dans crypto_futures_obs. Réutilise le pattern
WS reconnexion/backoff du provider spot. Endpoints déclarés dans endpoints.py (jamais inventés ici).
"""
from __future__ import annotations

import asyncio
import json
import logging
import time

import httpx
import websockets

from .config import settings
from .endpoints import BINANCE

log = logging.getLogger("orderflow.futures")


# ---- Parsers PURS (testables hors réseau) ----
def parse_liquidation(data: dict) -> dict:
    """Message @forceOrder → dict normalisé. Binance emballe l'ordre liquidé sous la clé 'o'."""
    o = data.get("o", data)
    return {
        "symbol": (o.get("s") or "").upper(),
        "side": o.get("S"),                                    # 'BUY'/'SELL' : côté de l'ordre de LIQUIDATION
        "qty": float(o.get("q") or 0),
        "price": float(o.get("ap") or o.get("p") or 0),        # avgPrice si dispo, sinon price
        "ts": int(o.get("T") or data.get("E") or 0),
    }


def parse_markprice(data: dict) -> dict:
    """Message @markPrice@1s → dict normalisé (mark price + funding rate + prochain funding)."""
    return {
        "symbol": (data.get("s") or "").upper(),
        "mark": float(data.get("p") or 0),
        "funding": float(data.get("r") or 0),
        "next_funding_ts": int(data.get("T") or 0),
        "ts": int(data.get("E") or 0),
    }


class FuturesObserver:
    """État roulant par symbole (mark/funding/OI + tallies de liquidations) → upsert périodique en base."""

    def __init__(self, symbols: list[str], storage) -> None:
        self.symbols = [s.upper() for s in symbols]
        self.storage = storage
        self.cfg = BINANCE["futures_usdt"]
        self.state: dict[str, dict] = {
            s: {"symbol": s, "liq_buy_qty": 0.0, "liq_sell_qty": 0.0} for s in self.symbols
        }

    def _stream_url(self) -> str:
        streams = []
        for s in self.symbols:
            sl = s.lower()
            streams.append(sl + self.cfg["stream_force_order"])      # @forceOrder
            streams.append(sl + self.cfg["stream_markprice"])        # @markPrice@1s
        base = self.cfg["ws"].rsplit("/ws", 1)[0]
        return f"{base}/stream?streams=" + "/".join(streams)

    def _apply(self, data: dict) -> None:
        e = data.get("e")
        if e == "forceOrder":
            liq = parse_liquidation(data)
            st = self.state.get(liq["symbol"])
            if st is not None:
                st["last_liq_side"], st["last_liq_qty"] = liq["side"], liq["qty"]
                st["last_liq_price"], st["last_liq_ts"] = liq["price"], liq["ts"]
                if liq["side"] == "BUY":
                    st["liq_buy_qty"] += liq["qty"]
                elif liq["side"] == "SELL":
                    st["liq_sell_qty"] += liq["qty"]
        elif e == "markPriceUpdate":
            mp = parse_markprice(data)
            st = self.state.get(mp["symbol"])
            if st is not None:
                st.update(mark=mp["mark"], funding=mp["funding"], next_funding_ts=mp["next_funding_ts"])

    async def _ws_loop(self) -> None:
        url = self._stream_url()
        delay = settings.crypto_reconnect_delay_ms / 1000.0
        max_delay = settings.crypto_max_reconnect_delay_ms / 1000.0
        while True:
            try:
                async with websockets.connect(url, ping_interval=20, ping_timeout=20, max_queue=2048) as ws:
                    delay = settings.crypto_reconnect_delay_ms / 1000.0
                    log.info("Futures WS observé (%d paires) — SHADOW only", len(self.symbols))
                    async for raw in ws:
                        try:
                            msg = json.loads(raw)
                        except (ValueError, TypeError):
                            continue
                        self._apply(msg.get("data", msg))
            except asyncio.CancelledError:
                raise
            except Exception as ex:  # noqa: BLE001 — reconnexion backoff, jamais fatal
                log.warning("Futures WS coupé (%s) → reconnexion %.1fs", type(ex).__name__, delay)
                await asyncio.sleep(delay)
                delay = min(max_delay, delay * 2)

    async def _oi_loop(self) -> None:
        url = self.cfg["rest"] + self.cfg["open_interest"]
        while True:
            for s in self.symbols:
                try:
                    async with httpx.AsyncClient(timeout=15) as c:
                        r = await c.get(url, params={"symbol": s})
                    if r.status_code == 200:
                        d = r.json()
                        st = self.state.get(s)
                        if st is not None:
                            st["open_interest"] = float(d.get("openInterest") or 0)
                            st["oi_ts"] = int(d.get("time") or time.time() * 1000)
                except Exception as ex:  # noqa: BLE001
                    log.debug("OI %s KO (%s)", s, type(ex).__name__)
            await asyncio.sleep(max(10, settings.crypto_oi_poll_seconds))

    async def _persist_loop(self) -> None:
        while True:
            await asyncio.sleep(15)
            for s, st in self.state.items():
                try:
                    await self.storage.upsert_futures_obs(st)
                except Exception as ex:  # noqa: BLE001
                    log.debug("persist futures %s KO (%s)", s, type(ex).__name__)

    async def run(self) -> None:
        await asyncio.gather(self._ws_loop(), self._oi_loop(), self._persist_loop())
