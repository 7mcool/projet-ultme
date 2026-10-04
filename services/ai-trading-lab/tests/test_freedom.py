from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from ai_trading_lab.cognitive import ChatMessage, ToolCall
from ai_trading_lab.config import ExecutionMode
from ai_trading_lab.domain import AccountSnapshot, SymbolSpec
from ai_trading_lab.execution import MT5DemoBroker
from ai_trading_lab.freedom import FreeTrader, choose_focus
from ai_trading_lab.memory import MemoryStore
from ai_trading_lab.scoreboard import compute_scoreboard
from ai_trading_lab import web_research


MAGIC = 26081001


class FakeMT5:
    ORDER_FILLING_IOC, ORDER_FILLING_FOK, ORDER_FILLING_RETURN = 1, 0, 2
    ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
    TRADE_ACTION_DEAL, TRADE_ACTION_SLTP = 1, 6
    ORDER_TIME_GTC = 0
    TRADE_RETCODE_DONE, TRADE_RETCODE_PLACED, TRADE_RETCODE_DONE_PARTIAL = 10009, 10008, 10010

    def __init__(self) -> None:
        self.sent: list[dict] = []

    def order_check(self, request):
        return SimpleNamespace(retcode=0, comment="ok")

    def order_send(self, request):
        self.sent.append(request)
        return SimpleNamespace(
            retcode=self.TRADE_RETCODE_DONE, deal=1, order=555, volume=request.get("volume", 0),
            price=request.get("price", 0), comment="done",
        )

    def last_error(self):
        return (0, "ok")


def _account(login: int = 43310275) -> AccountSnapshot:
    return AccountSnapshot(
        login=login, server="Weltrade-Demo", company="Weltrade", is_demo=True,
        balance=200.0, equity=200.0, margin_free=200.0, currency="USD",
        trade_allowed=True, terminal_trade_allowed=True,
    )


class FakeSession:
    def __init__(self, login: int = 43310275, positions=()) -> None:
        self.mt5 = FakeMT5()
        self.login = login
        self.positions_list = list(positions)

    def account_snapshot(self, **_):
        return _account(self.login)

    def symbol_spec(self, symbol):
        return SymbolSpec(
            symbol=symbol, digits=2, point=0.01, volume_min=0.01, volume_max=50.0,
            volume_step=0.01, tick_size=0.01, tick_value=1.0, stops_level_points=0,
        )

    def tick(self, symbol):
        return 100.0, 100.1

    def loss_for_one_lot(self, symbol, direction, entry, stop):
        return abs(entry - stop) * 100

    def own_positions(self):
        return [p for p in self.positions_list if p.magic == MAGIC]

    def own_orders(self):
        return []

    def foreign_exposure(self):
        return []


@pytest.fixture
def demo_settings(settings):
    demo = replace(settings, mode=ExecutionMode.DEMO_AUTO, expected_login=43310275, freedom="absolute")
    demo.arm_file.write_text("DEMO_AUTO:43310275\n", encoding="ascii")
    return demo


def _trader(settings, session):
    memory = MemoryStore(settings.database_path)
    return FreeTrader(session, settings, memory, MT5DemoBroker(session, settings, memory))


def test_agent_chooses_volume_and_may_trade_without_stop(demo_settings):
    session = FakeSession()
    trader = _trader(demo_settings, session)
    result = trader.open_position(
        {"symbol": "XAUUSD_i", "direction": "buy", "volume": 3.337, "thesis": "test"}
    ).value
    assert result["ok"] is True
    sent = session.mt5.sent[-1]
    assert sent["volume"] == 3.33  # floored to broker step, not resized by any risk rule
    assert sent["sl"] == 0.0 and sent["tp"] == 0.0
    assert sent["magic"] == MAGIC


def test_account_lock_refuses_other_account(demo_settings):
    session = FakeSession(login=43257179)  # the owner's manual account
    trader = _trader(demo_settings, session)
    result = trader.open_position(
        {"symbol": "XAUUSD_i", "direction": "sell", "volume": 1, "thesis": "test"}
    ).value
    assert result["ok"] is False
    assert result["message"] == "demo_arm_token_mismatch"
    assert session.mt5.sent == []


def test_agent_cannot_touch_foreign_positions(demo_settings):
    foreign = SimpleNamespace(ticket=7, magic=0, symbol="SFX Vol 20", type=0, volume=5.0,
                              profit=-10.0, comment="", sl=0.0, tp=0.0)
    session = FakeSession(positions=[foreign])
    trader = _trader(demo_settings, session)
    with pytest.raises(ValueError):
        trader.close_position({"ticket": 7})
    assert session.mt5.sent == []


def test_agent_closes_own_position_partially(demo_settings):
    own = SimpleNamespace(ticket=9, magic=MAGIC, symbol="BTCUSD", type=0, volume=1.0,
                          profit=12.0, comment="ATL:abc", sl=0.0, tp=0.0)
    session = FakeSession(positions=[own])
    trader = _trader(demo_settings, session)
    result = trader.close_position({"ticket": 9, "volume": 0.4}).value
    assert result["ok"] is True
    sent = session.mt5.sent[-1]
    assert sent["position"] == 9 and sent["volume"] == 0.4
    assert sent["type"] == FakeMT5.ORDER_TYPE_SELL
    assert sent["comment"] == "ATL:abc"


def test_research_mode_never_sends(settings):
    session = FakeSession()
    trader = _trader(replace(settings, mode=ExecutionMode.RESEARCH), session)
    result = trader.open_position(
        {"symbol": "XAUUSD_i", "direction": "buy", "volume": 1, "thesis": "test"}
    ).value
    assert result["ok"] is False
    assert session.mt5.sent == []


class PickModel:
    provider, model = "fake", "fake"

    def __init__(self, symbols):
        self.symbols = symbols

    def chat(self, messages, tools):
        return ChatMessage(
            role="assistant",
            tool_calls=(ToolCall("c1", "choose_markets", {"symbols": self.symbols}),),
        )


class BrokenModel:
    provider, model = "fake", "fake"

    def chat(self, messages, tools):
        raise RuntimeError("down")


TABLE = [
    {"symbol": "BTCUSD", "chg_1h_pct": 0.1, "chg_24h_pct": 2.0, "range_24h_pct": 3, "spread_bps": 2},
    {"symbol": "XAUUSD_i", "chg_1h_pct": 0.9, "chg_24h_pct": 0.1, "range_24h_pct": 1, "spread_bps": 1},
    {"symbol": "EURUSD_i", "chg_1h_pct": 0.0, "chg_24h_pct": 0.0, "range_24h_pct": 0.2, "spread_bps": 1},
]


def test_focus_keeps_only_real_markets_and_adds_held():
    focus, how = choose_focus(
        PickModel(["XAUUSD_i", "NOT_A_MARKET"]), TABLE, limit=3, held=["NZDUSD_i"], recent=[]
    )
    assert how == "model"
    assert focus == ["XAUUSD_i", "NZDUSD_i"]


def test_focus_falls_back_when_model_fails():
    focus, how = choose_focus(BrokenModel(), TABLE, limit=2, held=[], recent=[])
    assert how == "fallback"
    assert focus == ["XAUUSD_i", "BTCUSD"]


def _deal(type_, entry, profit, magic=MAGIC, position=1, symbol="BTCUSD", time=1):
    return SimpleNamespace(type=type_, entry=entry, profit=profit, swap=0.0, commission=0.0,
                           fee=0.0, magic=magic, position_id=position, symbol=symbol,
                           volume=0.1, time=time, time_msc=time * 1000)


def test_scoreboard_comes_from_broker_deals_only():
    deals = [
        _deal(2, 0, 200.0, magic=0, time=1),             # deposit
        _deal(0, 0, 0.0, position=1, time=2),            # open
        _deal(1, 1, 10.0, position=1, time=3),           # close +10
        _deal(1, 0, 0.0, position=2, time=4),
        _deal(0, 1, -5.0, position=2, time=5),           # close -5
        _deal(0, 0, 0.0, magic=0, position=3, time=6),   # manual trade
    ]
    board = compute_scoreboard(deals, magic=MAGIC, balance=205.0, equity=205.0,
                               currency="USD", login=43310275)
    assert board["deposits"] == 200.0
    assert board["closed_trades"] == 2
    assert board["win_rate_pct"] == 50.0
    assert board["profit_factor"] == 2.0
    assert board["max_drawdown"] == 5.0
    assert board["foreign_trades_opened"] == 1
    assert board["return_pct"] == 2.5


def test_general_web_search_parses_duckduckgo(monkeypatch):
    html = (
        '<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg='
        'https%3A%2F%2Fexample.com%2Fcours&amp;rut=x">Cours <b>or</b></a>'
        '<a class="result__snippet" href="#">Un guide</a>'
    ).encode()

    class _Resp:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self, _):
            return html

    monkeypatch.setattr(web_research, "_safe_url", lambda url: url)
    client = web_research.WebResearchClient(max_searches=2)
    monkeypatch.setattr(client.opener, "open", lambda *a, **k: _Resp())
    result = client.search_general("cours trading or")
    assert result["results"] == [
        {"title": "Cours or", "url": "https://example.com/cours", "snippet": "Un guide"}
    ]
    assert "https://example.com/cours" in client.allowed_urls


def test_unattended_loop_survives_a_failed_cycle(settings):
    import json as _json

    from ai_trading_lab.cognitive_engine import CognitiveTradingEngine

    engine = CognitiveTradingEngine(settings, model=PickModel([]), fast_model=PickModel([]))

    def failing_cycle():
        settings.stop_file.write_text("1", encoding="ascii")  # end the test loop
        raise RuntimeError("MT5 initialize failed")

    engine.run_once = failing_cycle  # type: ignore[method-assign]
    engine.run_forever()  # must not raise
    beat = _json.loads(settings.heartbeat_file.read_text(encoding="utf-8"))
    assert beat["results"][0]["decision"] == "cycle_error"
    with engine.memory.connect() as db:
        events = db.execute(
            "SELECT kind FROM events WHERE kind = 'cycle_failed'"
        ).fetchall()
    assert len(events) == 1


class ScriptedTrader:
    provider, model = "fake", "fake"

    def __init__(self):
        self.turn = 0

    def chat(self, messages, tools):
        self.turn += 1
        if self.turn == 1:
            return ChatMessage(
                role="assistant",
                content="BCH casse son range, j'achete sans stop.",
                tool_calls=(ToolCall("c1", "open_position", {
                    "symbol": "BCHUSD", "direction": "buy", "volume": 0.5, "thesis": "breakout"}),),
            )
        return ChatMessage(
            role="assistant",
            tool_calls=(ToolCall("c2", "finish_cycle", {
                "summary": "achat BCH 0.5", "next_focus": "surveiller BCH"}),),
        )


def test_free_cycle_end_to_end_is_journaled(demo_settings, trending_bars):
    from ai_trading_lab.brain import CognitiveWorkspace
    from ai_trading_lab.freedom import deliberate_free

    session = FakeSession()
    session.market_is_open = lambda symbol: True
    memory = MemoryStore(demo_settings.database_path)
    trader = FreeTrader(session, demo_settings, memory, MT5DemoBroker(session, demo_settings, memory))
    workspace = CognitiveWorkspace(
        settings=demo_settings, model=PickModel([]), memory=memory, session=session,
        symbol="BCHUSD", bars=trending_bars, bid=100.0, ask=100.1,
        spec=session.symbol_spec("BCHUSD"), account=_account(), objective_state=None,
    )
    result = deliberate_free(settings=demo_settings, model=ScriptedTrader(), workspace=workspace,
                             trader=trader, memory=memory, symbol="BCHUSD")
    assert result.finished and result.next_focus == "surveiller BCH"
    assert session.mt5.sent[-1]["volume"] == 0.5 and session.mt5.sent[-1]["sl"] == 0.0
    assert [a["action"] for a in result.actions] == ["open"]
    with memory.connect() as db:
        kinds = [row["kind"] for row in db.execute("SELECT kind FROM events ORDER BY id")]
        thought = db.execute("SELECT message FROM events WHERE kind='free_thought' ORDER BY id").fetchone()
    assert kinds.count("free_step") == 2 and "free_open" in kinds
    assert "casse son range" in thought["message"]


def test_hypothesis_sent_as_json_string_is_accepted(demo_settings, trending_bars):
    import json as _json

    from ai_trading_lab.brain import CognitiveWorkspace

    session = FakeSession()
    session.market_is_open = lambda symbol: True
    workspace = CognitiveWorkspace(
        settings=demo_settings, model=PickModel([]), memory=MemoryStore(demo_settings.database_path),
        session=session, symbol="TEST", bars=trending_bars, bid=100.0, ask=100.1,
        spec=session.symbol_spec("TEST"), account=_account(), objective_state=None,
    )
    spec = {
        "name": "string sent", "thesis": "close above previous close",
        "long_when": {"compare": {"left": {"field": "close"}, "op": "gt",
                                  "right": {"lag": {"expr": {"field": "close"}, "bars": 1}}}},
        "short_when": None, "stop_atr": 1.0, "target_r": 1.0, "max_hold_bars": 5,
    }
    result = workspace._test_hypothesis({"hypothesis": _json.dumps(spec)}).value
    assert result["ok"] is True


class SlowDecider:
    provider, model = "fake", "fake"

    def __init__(self):
        self.seen_notice = False

    def chat(self, messages, tools):
        if any(m.role == "user" and "Il te reste" in m.content for m in messages):
            self.seen_notice = True
            return ChatMessage(role="assistant", tool_calls=(ToolCall("f", "finish_cycle", {"summary": "rien"}),))
        return ChatMessage(role="assistant", tool_calls=(ToolCall("l", "list_my_positions", {}),))


def test_agent_is_told_when_its_steps_run_out(demo_settings, trending_bars):
    from ai_trading_lab.brain import CognitiveWorkspace
    from ai_trading_lab.freedom import deliberate_free

    session = FakeSession()
    session.market_is_open = lambda symbol: True
    memory = MemoryStore(demo_settings.database_path)
    trader = FreeTrader(session, demo_settings, memory, MT5DemoBroker(session, demo_settings, memory))
    workspace = CognitiveWorkspace(
        settings=demo_settings, model=PickModel([]), memory=memory, session=session,
        symbol="BCHUSD", bars=trending_bars, bid=100.0, ask=100.1,
        spec=session.symbol_spec("BCHUSD"), account=_account(), objective_state=None,
    )
    model = SlowDecider()
    result = deliberate_free(settings=replace(demo_settings, llm_max_tool_rounds=5), model=model,
                             workspace=workspace, trader=trader, memory=memory, symbol="BCHUSD")
    assert model.seen_notice and result.finished and result.run.rounds == 4


def test_ollama_requests_keep_the_model_loaded(monkeypatch):
    from ai_trading_lab import llm

    sent = {}

    def fake_request(url, *, payload=None, timeout=0, **_):
        sent.update(payload or {})
        return {"message": {"role": "assistant", "content": "ok"}}

    monkeypatch.setattr(llm, "_request_json", fake_request)
    client = llm.OllamaClient("http://127.0.0.1:11434", "qwen3.5:9b", keep_alive="60m")
    client.chat([ChatMessage(role="user", content="hi")], [])
    assert sent["keep_alive"] == "60m"


def test_recall_memory_is_compact_in_free_mode(demo_settings, trending_bars):
    from ai_trading_lab.brain import CognitiveWorkspace

    memory = MemoryStore(demo_settings.database_path)
    for index in range(6):
        memory.save_cognitive_hypothesis(
            hypothesis_id=f"cog-{index}", symbol="BCHUSD", timeframe=demo_settings.timeframe,
            verdict="rejected", spec={"long_when": {"compare": {"left": {"field": "close"}, "op": "gt", "right": {"constant": index}}}, "padding": "x" * 800},
            evidence={"name": f"idea {index}", "thesis": "t" * 400, "discovery": {"trades": 99}, "validation": {"trades": 9},
                      "holdout": {"trades": 30, "win_rate": 0.266666, "expectancy_r": -0.636102, "profit_factor": 0.336157}},
        )
    session = FakeSession()
    session.market_is_open = lambda symbol: True
    workspace = CognitiveWorkspace(
        settings=demo_settings, model=PickModel([]), memory=memory, session=session,
        symbol="BCHUSD", bars=trending_bars, bid=100.0, ask=100.1,
        spec=session.symbol_spec("BCHUSD"), account=_account(), objective_state=None,
    )
    compact = workspace._recall_memory({"limit": 10}).value["hypotheses"]
    assert len(compact) == 6
    first = compact[0]
    assert set(first) == {"hypothesis_id", "verdict", "name", "thesis", "holdout"}
    assert first["holdout"] == {"trades": 30, "win_rate": 0.267, "expectancy_r": -0.636, "profit_factor": 0.336}
    assert len(first["thesis"]) == 150
    import json as _json

    workspace.settings = replace(demo_settings, freedom="guarded")
    raw = workspace._recall_memory({"limit": 10}).value["hypotheses"]
    assert len(_json.dumps(compact)) * 4 < len(_json.dumps(raw))


class TimingOutModel:
    provider, model = "fake", "fake"

    def __init__(self):
        self.turn = 0

    def chat(self, messages, tools):
        from ai_trading_lab.llm import ModelError

        self.turn += 1
        if self.turn == 1:
            return ChatMessage(role="assistant", content="je regarde mes positions",
                               tool_calls=(ToolCall("l", "list_my_positions", {}),))
        raise ModelError("model connection failed: timed out")


def test_model_timeout_keeps_the_study_instead_of_losing_it(demo_settings, trending_bars):
    from ai_trading_lab.brain import CognitiveWorkspace
    from ai_trading_lab.freedom import deliberate_free

    session = FakeSession()
    session.market_is_open = lambda symbol: True
    memory = MemoryStore(demo_settings.database_path)
    trader = FreeTrader(session, demo_settings, memory, MT5DemoBroker(session, demo_settings, memory))
    workspace = CognitiveWorkspace(
        settings=demo_settings, model=PickModel([]), memory=memory, session=session,
        symbol="BCHUSD", bars=trending_bars, bid=100.0, ask=100.1,
        spec=session.symbol_spec("BCHUSD"), account=_account(), objective_state=None,
    )
    result = deliberate_free(settings=demo_settings, model=TimingOutModel(), workspace=workspace,
                             trader=trader, memory=memory, symbol="BCHUSD")
    assert result.model_error.startswith("model_error:")
    assert any(step.get("role") == "tool" and step.get("name") == "list_my_positions"
               for step in result.run.transcript)
    with memory.connect() as db:
        assert db.execute("SELECT COUNT(*) AS n FROM events WHERE kind='free_model_error'").fetchone()["n"] == 1


def test_dead_external_context_tool_is_not_offered_in_free_mode(demo_settings, trending_bars):
    from ai_trading_lab.brain import CognitiveWorkspace
    from ai_trading_lab.freedom import deliberate_free

    offered = []

    class Recorder:
        provider, model = "fake", "fake"

        def chat(self, messages, tools):
            offered.extend(tool["function"]["name"] for tool in tools)
            return ChatMessage(role="assistant", tool_calls=(ToolCall("f", "finish_cycle", {"summary": "x"}),))

    session = FakeSession()
    session.market_is_open = lambda symbol: True
    memory = MemoryStore(demo_settings.database_path)
    trader = FreeTrader(session, demo_settings, memory, MT5DemoBroker(session, demo_settings, memory))
    workspace = CognitiveWorkspace(
        settings=demo_settings, model=PickModel([]), memory=memory, session=session,
        symbol="BCHUSD", bars=trending_bars, bid=100.0, ask=100.1,
        spec=session.symbol_spec("BCHUSD"), account=_account(), objective_state=None,
    )
    deliberate_free(settings=demo_settings, model=Recorder(), workspace=workspace,
                    trader=trader, memory=memory, symbol="BCHUSD")
    assert "get_external_context" not in offered
    assert {"search_web", "search_news", "open_position", "finish_cycle"} <= set(offered)


def test_prompt_tells_the_agent_that_trading_is_how_it_learns():
    from ai_trading_lab.freedom import FREE_PROMPT

    assert "comme un humain elle va passer des ordres sur un compte demo pour apprendre" in FREE_PROMPT
    assert "placing orders is how you learn" in FREE_PROMPT
    assert "not a requirement before trading" in FREE_PROMPT


def _spec(long_when, name="natural"):
    return {"name": name, "thesis": "test", "long_when": long_when, "short_when": None,
            "stop_atr": 1.5, "target_r": 3, "max_hold_bars": 50}


SMA20 = {"window": {"function": "mean", "expr": {"field": "close"}, "period": 20}}


@pytest.mark.parametrize(
    "natural, strict",
    [
        ({"compare": {"left": "close", "op": "gt", "right": "sma(close, 20)"}},
         {"compare": {"left": {"field": "close"}, "op": "gt", "right": SMA20}}),
        ({"compare": {"left": "close", "op": "gt", "right": 71}},
         {"compare": {"left": {"field": "close"}, "op": "gt", "right": {"constant": 71}}}),
        ({"compare": {"left": "close", "op": "gt", "right": "high(close, 10)"}},
         {"compare": {"left": {"field": "close"}, "op": "gt",
                      "right": {"window": {"function": "max", "expr": {"field": "close"}, "period": 10}}}}),
        ({"compare": {"left": "close", "op": ">", "right": {"indicator": {"name": "sma", "period": 20}}}},
         {"compare": {"left": {"field": "close"}, "op": "gt", "right": SMA20}}),
        ({"compare": {"left": {"indicator": {"name": "rsi", "period": 14}}, "op": "lt", "right": 50}},
         {"compare": {"left": {"indicator": {"name": "rsi", "period": 14}}, "op": "lt", "right": {"constant": 50}}}),
    ],
)
def test_natural_spellings_mean_the_same_strategy(natural, strict, trending_bars, symbol_spec):
    from ai_trading_lab.experiments import hypothesis_id, run_experiment, validate_hypothesis

    assert hypothesis_id(validate_hypothesis(_spec(natural))) == hypothesis_id(validate_hypothesis(_spec(strict)))
    assert run_experiment(trending_bars, symbol_spec, _spec(natural)).hypothesis_id


def test_unsupported_function_is_refused_with_a_clear_message():
    from ai_trading_lab.experiments import ExperimentError, validate_hypothesis

    with pytest.raises(ExperimentError, match="ema is not available"):
        validate_hypothesis(_spec({"compare": {"left": "close", "op": "gt", "right": "ema(close, 20)"}}))
    with pytest.raises(ExperimentError, match="Valid examples"):
        validate_hypothesis(_spec({"compare": {"left": ["close"], "op": "gt", "right": 1}}))


class BadTester:
    provider, model = "fake", "fake"

    def __init__(self):
        self.first_objective = ""
        self.turn = 0

    def chat(self, messages, tools):
        self.turn += 1
        if self.turn == 1:
            self.first_objective = messages[1].content
            return ChatMessage(role="assistant", tool_calls=(ToolCall("t", "test_hypothesis", {
                "hypothesis": _spec({"compare": {"left": "close", "op": "gt", "right": "ema(close, 20)"}})}),))
        return ChatMessage(role="assistant", tool_calls=(ToolCall("f", "finish_cycle", {"summary": "x"}),))


def test_failed_tool_calls_are_journaled_and_track_record_is_shown(demo_settings, trending_bars):
    from ai_trading_lab.brain import CognitiveWorkspace
    from ai_trading_lab.freedom import deliberate_free

    session = FakeSession()
    session.market_is_open = lambda symbol: True
    memory = MemoryStore(demo_settings.database_path)
    trader = FreeTrader(session, demo_settings, memory, MT5DemoBroker(session, demo_settings, memory))
    workspace = CognitiveWorkspace(
        settings=demo_settings, model=PickModel([]), memory=memory, session=session,
        symbol="LTCUSD", bars=trending_bars, bid=100.0, ask=100.1,
        spec=session.symbol_spec("LTCUSD"), account=_account(), objective_state=None,
    )
    model = BadTester()
    deliberate_free(settings=demo_settings, model=model, workspace=workspace,
                    trader=trader, memory=memory, symbol="LTCUSD")
    assert '"my_track_record": {"market_studies_done": 0, "order_attempts": 0, "orders_filled": 0}' in model.first_objective
    with memory.connect() as db:
        rows = [row["message"] for row in db.execute("SELECT message FROM events WHERE kind='free_step'")]
    assert any("test_hypothesis" in row and "ERROR" in row and "ema is not available" in row for row in rows)


def test_missing_name_and_thesis_get_defaults():
    from ai_trading_lab.experiments import validate_hypothesis

    spec = validate_hypothesis({"long_when": {"compare": {"left": "close", "op": "gt", "right": 1}},
                                "stop_atr": 1, "target_r": 2, "max_hold_bars": 10})
    assert spec["name"] == "unnamed hypothesis" and spec["thesis"] == "no thesis given"
