from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from ai_trading_lab.cognitive import (
    AgentLoop,
    ChatMessage,
    CognitiveTool,
    ToolCall,
    ToolRegistry,
    ToolResult,
    TradeIntent,
)
from ai_trading_lab.domain import Direction, ResearchVerdict
from ai_trading_lab.experiments import ExperimentError, run_experiment
from ai_trading_lab.memory import MemoryStore
from ai_trading_lab.risk import (
    CognitiveRiskContext,
    CognitiveRiskSupervisor,
    paper_account,
)
from ai_trading_lab.web_research import WebResearchClient, WebResearchError


class FakeToolModel:
    provider = "fake"
    model = "fake-tools"

    def __init__(self) -> None:
        self.turn = 0

    def health(self):
        return {"reachable": True, "model_available": True}

    def chat(self, messages, tools):
        self.turn += 1
        if self.turn == 1:
            return ChatMessage(
                role="assistant",
                tool_calls=(ToolCall("call-1", "echo", {"value": "observed"}),),
            )
        assert messages[-1].role == "tool"
        assert "observed" in messages[-1].content
        return ChatMessage(role="assistant", content="Conclusion fondee sur l'outil.")


def _momentum_hypothesis():
    return {
        "name": "AI invented one-bar persistence",
        "thesis": "Test whether positive one-bar persistence survives later samples.",
        "long_when": {
            "compare": {
                "left": {"field": "close"},
                "op": "gt",
                "right": {"lag": {"expr": {"field": "close"}, "bars": 1}},
            }
        },
        "short_when": None,
        "stop_atr": 1.0,
        "target_r": 1.0,
        "max_hold_bars": 5,
    }


def test_agent_loop_really_executes_model_selected_tool():
    registry = ToolRegistry()
    registry.add(
        CognitiveTool(
            "echo",
            "Return the observation",
            {
                "type": "object",
                "required": ["value"],
                "properties": {"value": {"type": "string"}},
            },
            lambda arguments: ToolResult({"echo": arguments["value"]}),
        )
    )
    run = AgentLoop(FakeToolModel(), max_rounds=3).run(
        system_prompt="Use evidence.", objective="Investigate.", tools=registry
    )
    assert run.completed
    assert run.rounds == 2
    assert run.final_text.startswith("Conclusion")
    assert run.transcript[1]["tool_calls"][0]["name"] == "echo"


def test_model_authored_hypothesis_is_executable(trending_bars, symbol_spec):
    result = run_experiment(trending_bars, symbol_spec, _momentum_hypothesis())
    assert result.hypothesis_id.startswith("cog-")
    assert result.discovery.trades > 0
    assert result.validation.trades > 0
    assert result.holdout.trades > 0
    assert result.current_direction is Direction.LONG


def test_hypothesis_dsl_rejects_unbounded_windows(trending_bars, symbol_spec):
    hypothesis = _momentum_hypothesis()
    hypothesis["long_when"] = {
        "compare": {
            "left": {
                "window": {
                    "function": "mean",
                    "expr": {"field": "close"},
                    "period": 999,
                }
            },
            "op": "gt",
            "right": {"field": "close"},
        }
    }
    with pytest.raises(ExperimentError):
        run_experiment(trending_bars, symbol_spec, hypothesis)


def test_cognitive_intent_cannot_choose_its_own_volume(settings, symbol_spec):
    intent = TradeIntent(
        symbol="TEST",
        direction="buy",
        hypothesis_id="cog-test",
        confidence=0.8,
        stop_loss=99.0,
        take_profit=102.0,
        thesis="Observed and tested persistence.",
        evidence=("chronological holdout",),
        invalidation="Price reaches 99.",
        max_holding_bars=20,
    )
    supervisor = CognitiveRiskSupervisor(
        settings, MemoryStore(settings.database_path)
    )
    result = supervisor.evaluate(
        CognitiveRiskContext(
            mode="paper",
            account=paper_account(200),
            symbol="TEST",
            timeframe="M15",
            bar_time=datetime(2025, 1, 1, tzinfo=timezone.utc),
            bid=100.0,
            ask=100.01,
            spec=symbol_spec,
            intent=intent,
            verdict=ResearchVerdict.EXPLORE,
            loss_per_lot=10.0,
            own_positions=0,
        )
    )
    assert result.approved
    assert result.plan is not None
    assert result.plan.volume == 0.01
    assert result.plan.stop_loss == 99.0
    assert result.plan.take_profit == 102.0


def test_web_reader_refuses_local_addresses():
    with pytest.raises(WebResearchError):
        WebResearchClient().fetch("https://127.0.0.1/private")


def test_growth_challenge_persists_deadline_and_has_no_upside_cap(tmp_path):
    memory = MemoryStore(tmp_path / "challenge.sqlite3")
    started = datetime(2026, 10, 3, 12, 0, tzinfo=timezone.utc)
    initial = memory.ensure_growth_challenge(
        mode="demo_auto",
        start_balance=200.0,
        target_balance=2000.0,
        days=7,
        current_equity=200.0,
        now=started,
    )
    assert initial["status"] == "active"
    assert initial["minimum_target_multiple"] == 10.0
    assert initial["required_daily_compound_pct"] == pytest.approx(
        38.949549, rel=1e-5
    )
    assert initial["upside_cap"] is None

    reached = memory.ensure_growth_challenge(
        mode="demo_auto",
        start_balance=999.0,
        target_balance=2000.0,
        days=30,
        current_equity=2300.0,
        now=started + timedelta(days=2),
    )
    assert reached["started_at"] == initial["started_at"]
    assert reached["deadline"] == initial["deadline"]
    assert reached["status"] == "minimum_reached"
    assert reached["progress_pct"] > 100.0
