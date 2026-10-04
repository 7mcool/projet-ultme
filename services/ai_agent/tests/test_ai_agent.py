"""Tests hors-ligne : faux MT5 (FakeBridge) et faux modèle (chat scripté). Aucun réseau, aucun ordre réel."""
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_agent import agent  # noqa: E402
from ai_agent.config import Settings  # noqa: E402
from ai_agent.guards import entry_block  # noqa: E402
from ai_agent.memory import Memory  # noqa: E402
from ai_agent.mt5_bridge import check_levels, size_volume, trading_refusal  # noqa: E402
from ai_agent.tools import TOOL_NAMES, Toolbox, structure_report  # noqa: E402

LOGIN = 436506275


class FakeBridge:
    def __init__(self, equity=10_000.0, positions=None, orders=None, deals=None):
        self.equity = equity
        self.positions = positions or []
        self.orders = orders or []
        self.deals = deals or []
        self.calls = []

    def call(self, cmd, **args):
        self.calls.append((cmd, args))
        if cmd == "account":
            return {"ok": True, "account": {"login": LOGIN, "trade_mode": 0, "equity": self.equity,
                                            "server": "Exness-MT5Trial9", "currency": "USD"},
                    "positions": self.positions, "orders": self.orders, "foreign_positions": 3}
        if cmd == "history":
            return {"ok": True, "deals": self.deals}
        if cmd == "order":
            ticket = 1000 + len([c for c in self.calls if c[0] == "order"])
            return {"ok": True, "retcode": 10009, "order": ticket, "volume_sent": 0.1, "risk_usd": 50.0,
                    "entry": args.get("entry_price") or 1.1}
        if cmd == "bars":
            rows, p = [], 1.10
            for i in range(args["count"]):
                p += 0.001 if (i // 7) % 2 == 0 else -0.0006
                rows.append({"time": 1_790_000_000 + i * 3600, "open": p, "high": p + 0.0008, "low": p - 0.0008,
                             "close": p + 0.0002, "volume": 100, "spread": 10})
            return {"ok": True, "bars": rows}
        return {"ok": True}


@pytest.fixture
def env(tmp_path):
    s = replace(Settings(), data_dir=tmp_path / "data", common_files=str(tmp_path / "common"),
                telegram_token="", telegram_chat_id="")
    return s, Memory(s.data_dir)


# --------------------------------------------------------------- pont MT5 (règles que l'agent ne contourne pas)

def test_volume_sizing_floors_and_refuses_oversized_minimum():
    assert size_volume(100.0, 333.0, 0.01, 100, 0.01) == 0.3          # 0.3003 → arrondi AU-DESSOUS
    assert size_volume(100.0, 50_000.0, 0.01, 100, 0.01) is None     # le lot min risquerait 500 $ > 150 $
    assert size_volume(100.0, 12_000.0, 0.01, 100, 0.01) == 0.01     # 120 $ ≤ 1.5 × risque : toléré


def test_levels_must_be_coherent():
    assert check_levels("buy", "market", 1.10, 1.10, None, 1.12) == "stop_loss obligatoire"
    assert "sous l'entrée" in check_levels("buy", "market", 1.10, 1.10, 1.11, 1.12)
    assert "SOUS le prix" in check_levels("buy", "limit", 1.10, 1.11, 1.09, 1.12)
    assert check_levels("sell", "limit", 1.10, 1.11, 1.12, 1.09) == ""


def test_real_or_foreign_account_refused():
    demo = {"login": LOGIN, "trade_mode": 0}
    assert trading_refusal(demo, LOGIN, False) == ""
    assert "≠" in trading_refusal({"login": 1, "trade_mode": 0}, LOGIN, False)
    assert "RÉEL" in trading_refusal({"login": LOGIN, "trade_mode": 2}, LOGIN, False)
    assert trading_refusal({"login": LOGIN, "trade_mode": 2}, LOGIN, True) == ""


# --------------------------------------------------------------- garde-fous

def test_guards_block_daily_loss_stop_file_and_can_be_disabled(env):
    s, mem = env
    assert entry_block(s, mem, 10_000.0, 0, "h") == ""                # jour calé à 10 000
    assert entry_block(s, mem, 9_790.0, 0, "h") == "BLOCK_DAILY_LOSS"  # −2.1 %
    assert entry_block(s, mem, 10_000.0, 2, "h").startswith("BLOCK_MAX_OPEN")
    assert entry_block(replace(s, guards=False), mem, 9_000.0, 5, "h") == ""
    s.stop_file.parent.mkdir(parents=True, exist_ok=True)
    s.stop_file.write_text("")
    assert entry_block(replace(s, guards=False), mem, 10_000.0, 0, "h").startswith("STOP")


# --------------------------------------------------------------- mémoire : résultats réels

def test_deals_close_trade_and_compute_r(env):
    _, mem = env
    mem.record_order(555, symbol="EURUSDm", side="buy", risk_usd=50.0, thesis="t")
    now = int(time.time())
    deals = [{"position_id": 555, "entry": 0, "time": now, "price": 1.1, "volume": 0.1, "profit": 0.0,
              "commission": -0.5, "swap": 0.0, "reason": 3, "symbol": "EURUSDm"},
             {"position_id": 555, "entry": 1, "time": now + 60, "price": 1.105, "volume": 0.1, "profit": 50.5,
              "commission": -0.5, "swap": 0.0, "reason": 5, "symbol": "EURUSDm"}]
    closed = mem.apply_deals(deals)
    assert len(closed) == 1 and closed[0]["exit_reason"] == "TP" and closed[0]["r_multiple"] == 0.99
    assert mem.apply_deals(deals) == []                                # idempotent


# --------------------------------------------------------------- outils

def test_toolbox_whitelists_tools_and_drops_invented_args(env):
    s, mem = env
    tb = Toolbox(s, FakeBridge(), mem)
    text, err = tb.run("bridge", {})
    assert err and "outil inconnu" in text
    text, err = tb.run("get_journal", {"limit": 5, "invented": 1})
    assert not err and json.loads(text)["stats"]["closed"] == 0
    assert "place_order" in TOOL_NAMES and "mem" not in TOOL_NAMES


def test_place_order_records_thesis_and_respects_guards(env):
    s, mem = env
    br = FakeBridge()
    tb = Toolbox(s, br, mem)
    text, err = tb.run("place_order", {"symbol": "EURUSDm", "side": "buy", "order_type": "limit",
                                       "entry_price": "1.0950", "stop_loss": 1.09, "take_profit": 1.1,
                                       "risk_pct": 0.5, "thesis": "FVG H1 en discount", "invalidation": "clôture < 1.09"})
    assert not err, text
    rec = mem.trades()["1001"]
    assert rec["thesis"] == "FVG H1 en discount" and rec["expiry_ts"] > time.time()
    order_args = [a for c, a in br.calls if c == "order"][0]
    assert order_args["entry_price"] == 1.095                          # texte du modèle converti en nombre
    _, err = tb.run("place_order", {"symbol": "EURUSDm", "side": "buy", "order_type": "market",
                                    "stop_loss": 1.09, "risk_pct": 0.5, "thesis": "", "invalidation": "x"})
    assert err                                                          # thèse vide refusée
    br2 = FakeBridge(equity=9_700.0)
    text, err = Toolbox(s, br2, mem).run("place_order", {"symbol": "EURUSDm", "side": "sell", "order_type": "market",
                                                         "stop_loss": 1.2, "risk_pct": 0.5, "thesis": "t",
                                                         "invalidation": "i"})
    assert err and "BLOCK_DAILY_LOSS" in text and not any(c == "order" for c, _ in br2.calls)


def test_structure_report_uses_closed_bars_only():
    rows = FakeBridge().call("bars", count=200)["bars"]
    rep = structure_report(rows, "EURUSDm", "H1")
    assert rep["bias"] in ("long", "short", "range") and rep["price"] == rows[-1]["close"]
    assert all(z["time"] < "2026-09-30" for z in rep["fresh_fvg"]) or rep["fresh_fvg"] == []


# --------------------------------------------------------------- cerveau (modèle scripté)

def _scripted(*responses):
    it = iter(responses)
    seen = []

    def chat(messages, think):
        seen.append(messages)
        return next(it)
    chat.seen = seen
    return chat


def test_cycle_runs_tools_places_order_and_logs(env):
    s, mem = env
    br = FakeBridge()
    chat = _scripted(
        {"message": {"role": "assistant", "content": "", "thinking": "je regarde le compte",
                     "tool_calls": [{"function": {"name": "get_account", "arguments": {}}}]}},
        {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "place_order",
         "arguments": json.dumps({"symbol": "XAUUSDm", "side": "buy", "order_type": "market", "stop_loss": 2000,
                                  "risk_pct": 0.5, "thesis": "sweep + réintégration", "invalidation": "< 2000"})}}]}},
        {"message": {"role": "assistant", "content": "<think>ok</think>Acheté l'or sur sweep. Je surveille 2000."}},
    )
    out = agent.run_cycle("trade", s, br, mem, chat=chat, notify=lambda t: None)
    assert out["stop"] == "fin" and out["summary"].startswith("Acheté l'or")
    assert out["actions"][0]["symbol"] == "XAUUSDm"
    tool_msgs = [m for m in chat.seen[-1] if m["role"] == "tool"]
    assert [m["tool_name"] for m in tool_msgs] == ["get_account", "place_order"]
    assert chat.seen[0][0]["role"] == "system" and "436506275" in chat.seen[0][0]["content"]
    assert any(json.loads(line)["kind"] == "cycle" for line in mem.journal_path.read_text().splitlines())


def test_cycle_accepts_tool_calls_written_in_text_and_unthinking_models(env):
    s, mem = env
    calls = {"n": 0}

    def chat(messages, think):
        calls["n"] += 1
        if think:
            raise agent.OllamaError('HTTP 400 : {"error":"model does not support thinking"}')
        if calls["n"] == 2:
            return {"message": {"content": '<tool_call>{"name": "get_journal", "arguments": {"limit": 3}}</tool_call>'}}
        return {"message": {"content": "Rien à faire : pas de zone valide."}}
    out = agent.run_cycle("trade", s, FakeBridge(), mem, chat=chat, notify=lambda t: None)
    assert out["stop"] == "fin" and "pas de zone" in out["summary"]


def test_close_all_file_closes_agent_positions(env):
    s, mem = env
    Path(s.common_files).mkdir(parents=True)
    (Path(s.common_files) / "CLOSE_ALL.txt").write_text("1")
    br = FakeBridge(positions=[{"ticket": 7, "symbol": "EURUSDm"}], orders=[{"ticket": 8, "symbol": "EURUSDm"}])
    agent.housekeeping(s, br, mem, notify=lambda t: None)
    assert ("close", {"ticket": 7}) in br.calls and ("cancel", {"ticket": 8}) in br.calls


def test_fit_context_trims_old_tool_results_first():
    msgs = [{"role": "system", "content": "S" * 100}, {"role": "user", "content": "U"}]
    for _ in range(5):
        msgs += [{"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "get_bars"}}]},
                 {"role": "tool", "tool_name": "get_bars", "content": "x" * 20_000}]
    agent.fit_context(msgs, 16384)
    assert msgs[0]["content"] == "S" * 100
    assert msgs[3]["content"].startswith("(ancien résultat effacé") and msgs[-1]["content"] == "x" * 20_000
    agent.fit_context(msgs, 4096)                      # même le tour en cours finit raccourci si nécessaire
    assert len(msgs[-1]["content"]) < 20_000 and msgs[0]["content"] == "S" * 100
