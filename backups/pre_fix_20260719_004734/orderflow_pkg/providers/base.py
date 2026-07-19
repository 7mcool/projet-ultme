"""Interface commune a tous les fournisseurs de donnees crypto (equivalent Python de CryptoMarketDataProvider).

Tous les adaptateurs renvoient les MEMES formats normalises. Ajouter un exchange = ajouter un fichier ici,
sans toucher au moteur ni a l'interface.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Awaitable, Callable

from ..normalize import ConnState, NormalizedOrderBook, NormalizedSymbol, NormalizedTrade

OnTrade = Callable[[NormalizedTrade], Awaitable[None] | None]
OnBook = Callable[[NormalizedOrderBook], Awaitable[None] | None]


class CryptoMarketDataProvider(ABC):
    name: str = "base"

    def __init__(self) -> None:
        self.state: ConnState = ConnState.DISCONNECTED

    # --- REST ---
    @abstractmethod
    async def get_symbols(self) -> list[NormalizedSymbol]:
        ...

    @abstractmethod
    async def get_orderbook_snapshot(self, symbol: str, depth: int) -> NormalizedOrderBook:
        ...

    @abstractmethod
    async def get_recent_trades(self, symbol: str, limit: int = 500) -> list[NormalizedTrade]:
        ...

    # --- WebSocket temps reel (boucle avec reconnexion) ---
    @abstractmethod
    async def run(self, symbols: list[str], on_trade: OnTrade, on_book: OnBook) -> None:
        ...

    # --- Resolution de l'agresseur (specifique a chaque exchange) ---
    @abstractmethod
    def resolve_aggressor(self, raw: dict) -> str:
        ...

    def is_connected(self) -> bool:
        return self.state == ConnState.CONNECTED
