from __future__ import annotations

from datetime import datetime, timezone
import importlib
from pathlib import Path
from typing import Any, Sequence

from .domain import AccountSnapshot, Bar, Direction, SymbolSpec


class MT5Error(RuntimeError):
    pass


class MT5Session:
    """Thin adapter around one MT5 terminal.

    The MetaTrader5 Python package has process-global connection state, so one
    service process intentionally owns one terminal/account.
    """

    def __init__(
        self,
        terminal_path: Path,
        *,
        expected_login: int | None = None,
        expected_server: str = "",
        magic: int = 26081001,
    ) -> None:
        self.terminal_path = terminal_path
        self.expected_login = expected_login
        self.expected_server = expected_server
        self.magic = magic
        self.mt5: Any = None
        self.connected = False

    def __enter__(self) -> "MT5Session":
        try:
            self.mt5 = importlib.import_module("MetaTrader5")
        except ImportError as exc:
            raise MT5Error("MetaTrader5 Python package is not installed") from exc
        if not self.terminal_path.exists():
            raise MT5Error(f"MT5 terminal not found: {self.terminal_path}")
        if not self.mt5.initialize(path=str(self.terminal_path)):
            raise MT5Error(f"MT5 initialize failed: {self.mt5.last_error()}")
        self.connected = True
        self.account_snapshot(verify_identity=True)
        return self

    def __exit__(self, *_: object) -> None:
        if self.connected and self.mt5 is not None:
            self.mt5.shutdown()
        self.connected = False

    def _require(self) -> Any:
        if not self.connected or self.mt5 is None:
            raise MT5Error("MT5 session is not connected")
        return self.mt5

    def account_snapshot(self, *, verify_identity: bool = True) -> AccountSnapshot:
        mt5 = self._require()
        account = mt5.account_info()
        terminal = mt5.terminal_info()
        if account is None or terminal is None:
            raise MT5Error(f"MT5 account unavailable: {mt5.last_error()}")
        snapshot = AccountSnapshot(
            login=int(account.login),
            server=str(account.server),
            company=str(account.company),
            is_demo=int(account.trade_mode) == int(mt5.ACCOUNT_TRADE_MODE_DEMO),
            balance=float(account.balance),
            equity=float(account.equity),
            margin_free=float(account.margin_free),
            currency=str(account.currency),
            trade_allowed=bool(account.trade_allowed and account.trade_expert),
            terminal_trade_allowed=bool(terminal.trade_allowed),
        )
        if verify_identity:
            if self.expected_login is not None and snapshot.login != self.expected_login:
                raise MT5Error(
                    f"Wrong MT5 account: expected {self.expected_login}, got {snapshot.login}"
                )
            if self.expected_server and snapshot.server != self.expected_server:
                raise MT5Error(
                    f"Wrong MT5 server: expected {self.expected_server}, got {snapshot.server}"
                )
        return snapshot

    def bars(self, symbol: str, timeframe: str, count: int) -> list[Bar]:
        mt5 = self._require()
        if not mt5.symbol_select(symbol, True):
            raise MT5Error(f"Unknown or unavailable symbol: {symbol}")
        timeframe_value = getattr(mt5, f"TIMEFRAME_{timeframe}", None)
        if timeframe_value is None:
            raise MT5Error(f"Unsupported timeframe: {timeframe}")
        rates = mt5.copy_rates_from_pos(symbol, timeframe_value, 0, count + 1)
        if rates is None or len(rates) < 2:
            raise MT5Error(f"No bars for {symbol}/{timeframe}: {mt5.last_error()}")
        # Position zero contains the currently forming candle. Research and
        # decisions use closed candles only.
        return [
            Bar(
                time=datetime.fromtimestamp(int(row["time"]), tz=timezone.utc),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                tick_volume=float(row["tick_volume"]),
                spread_points=float(row["spread"]),
            )
            for row in rates[:-1]
        ]

    def tick(self, symbol: str) -> tuple[float, float]:
        mt5 = self._require()
        tick = mt5.symbol_info_tick(symbol)
        if tick is None or float(tick.bid) <= 0 or float(tick.ask) <= 0:
            raise MT5Error(f"No live tick for {symbol}: {mt5.last_error()}")
        return float(tick.bid), float(tick.ask)

    def symbol_spec(self, symbol: str) -> SymbolSpec:
        mt5 = self._require()
        info = mt5.symbol_info(symbol)
        if info is None:
            raise MT5Error(f"Unknown symbol: {symbol}")
        tick_value = max(
            abs(float(getattr(info, "trade_tick_value_loss", 0.0))),
            abs(float(getattr(info, "trade_tick_value", 0.0))),
        )
        return SymbolSpec(
            symbol=symbol,
            digits=int(info.digits),
            point=float(info.point),
            volume_min=float(info.volume_min),
            volume_max=float(info.volume_max),
            volume_step=float(info.volume_step),
            tick_size=float(info.trade_tick_size or info.point),
            tick_value=tick_value,
            stops_level_points=int(info.trade_stops_level),
            filling_mode=int(info.filling_mode),
        )

    def symbol_path(self, symbol: str) -> str:
        info = self._require().symbol_info(symbol)
        if info is None:
            raise MT5Error(f"Unknown symbol: {symbol}")
        return str(info.path)

    def market_is_open(self, symbol: str, now: datetime | None = None) -> bool:
        """Conservative calendar gate for instruments with weekend closure.

        MT5 can keep a valid stale tick after Friday close. Crypto and SyntX are
        continuous on this broker; Forex, metals, commodities, and standard
        indices are not treated as open during the UTC weekend.
        """

        current = now or datetime.now(timezone.utc)
        path = self.symbol_path(symbol).lower()
        continuous = "crypto" in path or "synthetic" in path
        if continuous:
            return True
        if current.weekday() >= 5:
            return False
        return True

    def loss_for_one_lot(
        self, symbol: str, direction: Direction, entry: float, stop: float
    ) -> float:
        mt5 = self._require()
        order_type = mt5.ORDER_TYPE_BUY if direction is Direction.LONG else mt5.ORDER_TYPE_SELL
        result = mt5.order_calc_profit(order_type, symbol, 1.0, entry, stop)
        if result is not None and float(result) != 0:
            return abs(float(result))
        spec = self.symbol_spec(symbol)
        if spec.tick_size <= 0 or spec.tick_value <= 0:
            raise MT5Error(f"Cannot calculate stop loss value for {symbol}")
        return abs(entry - stop) / spec.tick_size * spec.tick_value

    def positions(self) -> Sequence[Any]:
        return tuple(self._require().positions_get() or ())

    def orders(self) -> Sequence[Any]:
        return tuple(self._require().orders_get() or ())

    def own_positions(self) -> list[Any]:
        return [item for item in self.positions() if int(item.magic) == self.magic]

    def own_orders(self) -> list[Any]:
        return [item for item in self.orders() if int(item.magic) == self.magic]

    def foreign_exposure(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for kind, items in (("position", self.positions()), ("order", self.orders())):
            for item in items:
                if int(item.magic) != self.magic:
                    rows.append(
                        {
                            "kind": kind,
                            "ticket": int(item.ticket),
                            "symbol": str(item.symbol),
                            "volume": float(
                                getattr(item, "volume", getattr(item, "volume_current", 0.0))
                            ),
                            "magic": int(item.magic),
                        }
                    )
        return rows

    def discover(self, contains: str = "") -> list[dict[str, Any]]:
        mt5 = self._require()
        needle = contains.lower().strip()
        output: list[dict[str, Any]] = []
        for item in mt5.symbols_get() or ():
            searchable = f"{item.name} {item.path} {item.description}".lower()
            if needle and needle not in searchable:
                continue
            output.append(
                {
                    "symbol": str(item.name),
                    "path": str(item.path),
                    "description": str(item.description),
                    "visible": bool(item.visible),
                    "trade_mode": int(item.trade_mode),
                    "volume_min": float(item.volume_min),
                    "volume_step": float(item.volume_step),
                }
            )
        return output
