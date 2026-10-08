"""Probe broker symbols from the Python interpreter connected to MetaTrader 5."""

from __future__ import annotations

import json
import sys

import MetaTrader5 as mt5


def main() -> int:
    symbols = sys.argv[1:] or ["UKOILm", "XNGUSDm", "USOILm"]
    if not mt5.initialize():
        print(json.dumps({"ok": False, "error": str(mt5.last_error())}))
        return 2

    try:
        rows = []
        for symbol in symbols:
            selected = mt5.symbol_select(symbol, True)
            info = mt5.symbol_info(symbol)
            rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 3)
            rows.append(
                {
                    "symbol": symbol,
                    "known": info is not None,
                    "selected": bool(selected),
                    "visible": bool(info.visible) if info else False,
                    "digits": int(info.digits) if info else None,
                    "point": float(info.point) if info else None,
                    "h1_bars": 0 if rates is None else len(rates),
                    "error": list(mt5.last_error()),
                }
            )
        print(json.dumps({"ok": True, "symbols": rows}, separators=(",", ":")))
        return 0
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
