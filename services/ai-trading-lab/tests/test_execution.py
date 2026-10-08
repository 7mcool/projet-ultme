from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ai_trading_lab.domain import Bar, Direction, Regime, TradePlan
from ai_trading_lab.execution import MT5DemoBroker, PaperBroker
from ai_trading_lab.memory import MemoryStore


def _plan() -> TradePlan:
    return TradePlan(
        decision_id="decision-123",
        symbol="TEST",
        direction=Direction.LONG,
        hypothesis_id="trend-test",
        regime=Regime.TREND_UP,
        confidence=0.8,
        entry=100.0,
        stop_loss=99.0,
        take_profit=102.0,
        volume=0.01,
        risk_amount=0.10,
        risk_pct=0.05,
        rationale="test",
        created_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
    )


def test_paper_broker_counts_stop_first_when_bar_touches_both(settings):
    memory = MemoryStore(settings.database_path)
    broker = PaperBroker(memory)
    receipt = broker.place(_plan())
    assert receipt.accepted
    bar = Bar(
        time=_plan().created_at + timedelta(minutes=15),
        open=100.0,
        high=103.0,
        low=98.0,
        close=101.0,
    )
    broker.process_bar("TEST", bar)
    assert not memory.open_trades("paper")
    assert memory.realized_pnl_total("paper") == -0.10


class _Account:
    login = 123
    is_demo = True
    trade_allowed = True
    terminal_trade_allowed = True


class _Session:
    def account_snapshot(self):
        return _Account()

    def foreign_exposure(self):
        return [{"ticket": 1}]


def test_demo_preflight_rejects_foreign_exposure(settings):
    settings.arm_file.write_text("DEMO_AUTO:123\n", encoding="ascii")
    broker = MT5DemoBroker(
        _Session(), settings, MemoryStore(settings.database_path)  # type: ignore[arg-type]
    )
    ready, reason = broker.preflight()
    assert not ready
    assert reason == "foreign_exposure_present:1"

