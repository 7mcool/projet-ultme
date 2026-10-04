"""Broker-truth scoreboard.

Computed only from the MT5 deal history of the account. No model tool can
write this file or the history it reads, so the autonomous agent cannot
flatter its own performance.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from .domain import utc_now


_TRADE_TYPES = {0, 1}  # DEAL_TYPE_BUY, DEAL_TYPE_SELL
_BALANCE_TYPES = {2, 3, 4, 5, 6, 7}  # balance, credit, charge, correction, bonus, commission
_EXIT_ENTRIES = {1, 2, 3}  # DEAL_ENTRY_OUT, DEAL_ENTRY_INOUT, DEAL_ENTRY_OUT_BY


def _deal_net(deal: Any) -> float:
    return (
        float(getattr(deal, "profit", 0.0))
        + float(getattr(deal, "swap", 0.0))
        + float(getattr(deal, "commission", 0.0))
        + float(getattr(deal, "fee", 0.0))
    )


def compute_scoreboard(
    deals: list[Any],
    *,
    magic: int,
    balance: float,
    equity: float,
    currency: str,
    login: int,
    open_positions: list[Any] = (),
) -> dict[str, Any]:
    deposits = 0.0
    foreign_trades = 0
    closed: dict[int, dict[str, Any]] = {}
    for deal in sorted(deals, key=lambda item: int(getattr(item, "time_msc", 0) or item.time)):
        deal_type = int(getattr(deal, "type", -1))
        if deal_type in _BALANCE_TYPES:
            deposits += float(getattr(deal, "profit", 0.0))
            continue
        if deal_type not in _TRADE_TYPES:
            continue
        if int(getattr(deal, "magic", 0)) != magic:
            if int(getattr(deal, "entry", -1)) == 0:
                foreign_trades += 1
            continue
        if int(getattr(deal, "entry", -1)) not in _EXIT_ENTRIES:
            continue
        position = int(getattr(deal, "position_id", 0) or getattr(deal, "ticket", 0))
        row = closed.setdefault(
            position,
            {
                "position": position,
                "symbol": str(getattr(deal, "symbol", "")),
                "pnl": 0.0,
                "volume": 0.0,
                "closed_at": 0,
            },
        )
        row["pnl"] += _deal_net(deal)
        row["volume"] += float(getattr(deal, "volume", 0.0))
        row["closed_at"] = max(row["closed_at"], int(deal.time))

    trades = sorted(closed.values(), key=lambda item: item["closed_at"])
    wins = [item["pnl"] for item in trades if item["pnl"] > 0]
    losses = [item["pnl"] for item in trades if item["pnl"] < 0]
    gross_win = sum(wins)
    gross_loss = -sum(losses)

    curve = deposits
    peak = deposits
    max_dd = 0.0
    max_dd_pct = 0.0
    for item in trades:
        curve += item["pnl"]
        peak = max(peak, curve)
        drop = peak - curve
        if drop > max_dd:
            max_dd = drop
            max_dd_pct = drop / peak * 100.0 if peak > 0 else 0.0

    by_symbol: dict[str, dict[str, float]] = defaultdict(
        lambda: {"trades": 0, "pnl": 0.0, "wins": 0}
    )
    for item in trades:
        stats = by_symbol[item["symbol"]]
        stats["trades"] += 1
        stats["pnl"] = round(stats["pnl"] + item["pnl"], 2)
        stats["wins"] += 1 if item["pnl"] > 0 else 0

    floating = sum(
        float(getattr(item, "profit", 0.0)) + float(getattr(item, "swap", 0.0))
        for item in open_positions
        if int(getattr(item, "magic", 0)) == magic
    )
    net = sum(item["pnl"] for item in trades)
    return {
        "source": "MT5 broker deal history (not written by the agent)",
        "computed_at": utc_now().isoformat(),
        "login": login,
        "currency": currency,
        "deposits": round(deposits, 2),
        "balance": round(balance, 2),
        "equity": round(equity, 2),
        "return_pct": round((equity - deposits) / deposits * 100.0, 2) if deposits > 0 else None,
        "closed_trades": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": round(len(wins) / len(trades) * 100.0, 1) if trades else None,
        "net_pnl_closed": round(net, 2),
        "profit_factor": round(gross_win / gross_loss, 3) if gross_loss > 0 else None,
        "avg_win": round(gross_win / len(wins), 2) if wins else None,
        "avg_loss": round(-gross_loss / len(losses), 2) if losses else None,
        "max_drawdown": round(max_dd, 2),
        "max_drawdown_pct": round(max_dd_pct, 2),
        "open_positions": sum(
            1 for item in open_positions if int(getattr(item, "magic", 0)) == magic
        ),
        "floating_pnl": round(floating, 2),
        "foreign_trades_opened": foreign_trades,
        "by_symbol": dict(sorted(by_symbol.items(), key=lambda kv: kv[1]["pnl"])),
        "last_trades": [
            {
                "symbol": item["symbol"],
                "pnl": round(item["pnl"], 2),
                "volume": item["volume"],
                "closed_at": datetime.fromtimestamp(item["closed_at"], tz=timezone.utc).isoformat(),
            }
            for item in trades[-10:]
        ],
    }


def scoreboard_from_session(session: Any, magic: int) -> dict[str, Any]:
    mt5 = session.mt5
    account = session.account_snapshot()
    deals = list(
        mt5.history_deals_get(
            datetime(2000, 1, 1, tzinfo=timezone.utc), utc_now() + timedelta(days=2)
        )
        or ()
    )
    return compute_scoreboard(
        deals,
        magic=magic,
        balance=account.balance,
        equity=account.equity,
        currency=account.currency,
        login=account.login,
        open_positions=list(session.positions()),
    )
