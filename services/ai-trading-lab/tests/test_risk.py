from __future__ import annotations

from datetime import datetime, timezone

from ai_trading_lab.domain import (
    Direction,
    MarketSnapshot,
    Regime,
    ResearchVerdict,
    StrategySignal,
)
from ai_trading_lab.memory import MemoryStore
from ai_trading_lab.risk import RiskAgent, RiskContext, paper_account


def _context(settings, symbol_spec, *, loss_per_lot: float) -> RiskContext:
    return RiskContext(
        mode="paper",
        account=paper_account(200),
        snapshot=MarketSnapshot(
            symbol="TEST",
            timeframe="M15",
            bar_time=datetime(2025, 1, 1, tzinfo=timezone.utc),
            bid=100.00,
            ask=100.01,
            regime=Regime.TREND_UP,
            atr=1.0,
            volatility_ratio=1.0,
            trend_strength=1.0,
        ),
        spec=symbol_spec,
        signal=StrategySignal(Direction.LONG, 0.8, 1.5, 1.5, 20, "test"),
        hypothesis_id="trend-test",
        confidence=0.8,
        verdict=ResearchVerdict.EXPLORE,
        loss_per_lot=loss_per_lot,
        own_positions=0,
    )


def test_exploration_uses_tiny_risk(settings, symbol_spec):
    agent = RiskAgent(settings, MemoryStore(settings.database_path))
    decision = agent.evaluate(_context(settings, symbol_spec, loss_per_lot=10.0))
    assert decision.approved
    assert decision.plan is not None
    assert decision.plan.volume == 0.01
    assert decision.plan.risk_pct <= settings.exploration_risk_pct + 1e-9


def test_minimum_lot_is_rejected_when_it_over_risks(settings, symbol_spec):
    agent = RiskAgent(settings, MemoryStore(settings.database_path))
    decision = agent.evaluate(_context(settings, symbol_spec, loss_per_lot=100.0))
    assert not decision.approved
    assert decision.reason.startswith("minimum_lot_over_risks")


def test_kill_switch_always_wins(settings, symbol_spec):
    settings.kill_file.write_text("1", encoding="ascii")
    agent = RiskAgent(settings, MemoryStore(settings.database_path))
    decision = agent.evaluate(_context(settings, symbol_spec, loss_per_lot=10.0))
    assert not decision.approved
    assert decision.reason == "kill_switch_active"

