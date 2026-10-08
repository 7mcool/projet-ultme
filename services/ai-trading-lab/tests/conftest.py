from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from ai_trading_lab.config import Settings
from ai_trading_lab.domain import Bar, SymbolSpec


@pytest.fixture
def symbol_spec() -> SymbolSpec:
    return SymbolSpec(
        symbol="TEST",
        digits=2,
        point=0.01,
        volume_min=0.01,
        volume_max=100.0,
        volume_step=0.01,
        tick_size=0.01,
        tick_value=1.0,
        stops_level_points=1,
    )


@pytest.fixture
def trending_bars() -> list[Bar]:
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    bars = []
    price = 100.0
    for index in range(1200):
        open_price = price
        close = open_price + 0.24 + (0.03 if index % 7 == 0 else 0.0)
        bars.append(
            Bar(
                time=start + timedelta(minutes=15 * index),
                open=open_price,
                high=close + 0.10,
                low=open_price - 0.10,
                close=close,
                tick_volume=100 + index % 30,
                spread_points=1,
            )
        )
        price = close
    return bars


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Settings:
    values = {
        "ATL_MODE": "paper",
        "ATL_DATA_DIR": str(tmp_path),
        "ATL_SYMBOLS": "TEST",
        "ATL_EXPECTED_SERVER": "Weltrade-Demo",
        "ATL_PAPER_BALANCE": "200",
        "ATL_RISK_PCT": "0.25",
        "ATL_EXPLORATION_RISK_PCT": "0.05",
        "ATL_MAX_DAILY_LOSS_PCT": "2",
        "ATL_MAX_DRAWDOWN_PCT": "8",
        "ATL_MAX_OPEN_RISK_PCT": "1",
        "ATL_MAX_SPREAD_BPS": "20",
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    return Settings.from_env()

