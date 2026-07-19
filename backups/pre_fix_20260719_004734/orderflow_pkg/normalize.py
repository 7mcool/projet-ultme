"""Formats normalises communs a tous les exchanges + etats de connexion + resolution de l'agresseur."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class AggressorSide(str, Enum):
    BUY = "buy"
    SELL = "sell"
    UNKNOWN = "unknown"


class ConnState(str, Enum):
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    DEGRADED = "DEGRADED"
    RECONNECTING = "RECONNECTING"
    DESYNCHRONIZED = "DESYNCHRONIZED"
    RATE_LIMITED = "RATE_LIMITED"
    DISCONNECTED = "DISCONNECTED"
    ERROR = "ERROR"


@dataclass(slots=True)
class NormalizedTrade:
    exchange: str
    symbol: str
    timestamp: int          # ms
    price: float
    quantity: float         # en base
    quote_volume: float     # price * quantity
    aggressor_side: str      # "buy" | "sell" | "unknown"
    trade_id: str | None = None


@dataclass(slots=True)
class NormalizedOrderBook:
    exchange: str
    symbol: str
    timestamp: int
    bids: list[list[float]]   # [[price, qty], ...] tri desc
    asks: list[list[float]]   # [[price, qty], ...] tri asc
    sequence_id: int | None = None


@dataclass(slots=True)
class NormalizedCandle:
    exchange: str
    symbol: str
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(slots=True)
class NormalizedSymbol:
    id: str
    exchange: str
    exchange_symbol: str
    base_asset: str
    quote_asset: str
    market_type: str          # spot | perpetual | future
    tick_size: float
    quantity_step: float
    active: bool


@dataclass(slots=True)
class NormalizedLiquidation:
    exchange: str
    symbol: str
    timestamp: int
    side: str                 # "long" | "short"
    price: float
    quantity: float
    quote_value: float
