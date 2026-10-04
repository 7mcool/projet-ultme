from __future__ import annotations

from ai_trading_lab.domain import Hypothesis, ResearchVerdict
from ai_trading_lab.research import ResearchAgent, simulate_hypothesis


def test_simulation_enters_on_next_bar_and_finds_trades(trending_bars, symbol_spec):
    hypothesis = Hypothesis(
        "trend",
        {
            "fast": 10,
            "slow": 40,
            "stop_atr": 1.5,
            "reward_risk": 1.2,
            "max_hold": 40,
        },
    )
    trades = simulate_hypothesis(
        trending_bars, symbol_spec, hypothesis, 120, len(trending_bars) - 2
    )
    assert len(trades) > 50
    assert all(trade.entry_index > 120 for trade in trades)
    assert sum(trade.result_r for trade in trades) > 0


def test_research_uses_a_held_out_window(trending_bars, symbol_spec):
    hypothesis = Hypothesis(
        "trend",
        {
            "fast": 10,
            "slow": 40,
            "stop_atr": 1.5,
            "reward_risk": 1.2,
            "max_hold": 40,
        },
    )
    report = ResearchAgent([hypothesis]).run(
        "TEST", "M15", trending_bars, symbol_spec
    )
    assert report.best is not None
    assert report.best.discovery.trades > 0
    assert report.best.validation.trades > 0
    assert report.best.holdout.trades > 0
    assert report.verdict in {ResearchVerdict.APPROVED, ResearchVerdict.EXPLORE}


def test_short_history_is_rejected(trending_bars, symbol_spec):
    report = ResearchAgent().run("TEST", "M15", trending_bars[:300], symbol_spec)
    assert report.best is None
    assert report.verdict is ResearchVerdict.REJECTED

