from __future__ import annotations

from ai_trading_lab.agents import DecisionAgent, RegimeAgent, TechnicalAgent
from ai_trading_lab.domain import Direction, Hypothesis


def test_agents_form_a_directional_decision(trending_bars):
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
    snapshot, regime = RegimeAgent().analyze(
        "TEST", "M15", trending_bars, trending_bars[-1].close, trending_bars[-1].close + 0.01
    )
    signal, technical = TechnicalAgent().analyze(hypothesis, trending_bars)
    decision = DecisionAgent().decide(
        hypothesis, snapshot, signal, (regime, technical)
    )
    assert signal.direction is Direction.LONG
    assert decision.direction is Direction.LONG
    assert decision.confidence > 0.5

