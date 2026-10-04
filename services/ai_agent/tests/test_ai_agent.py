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
from ai_agent.memory import Memory, utc_iso  # noqa: E402
from ai_agent.mt5_bridge import (check_levels, is_duplicate, min_distance_refusal, modify_refusal,  # noqa: E402
                                 size_volume, trading_refusal)
from ai_agent.report import build  # noqa: E402
from ai_agent.tools import TOOL_NAMES, Toolbox, _bars_csv, structure_report  # noqa: E402

LOGIN = 436506275


class FakeBridge:
    def __init__(self, equity=10_000.0, positions=None, orders=None, deals=None, order_raises=False):
        self.equity = equity
        self.positions = positions or []
        self.orders = orders or []
        self.deals = deals or []
        self.order_raises = order_raises
        self.calls = []

    def acct(self):
        return {"ok": True, "account": {"login": LOGIN, "trade_mode": 0, "equity": self.equity,
                                        "server": "Exness-MT5Trial9", "currency": "USD"},
                "positions": list(self.positions), "orders": list(self.orders), "foreign_positions": 3}

    def call(self, cmd, **args):
        self.calls.append((cmd, args))
        if cmd == "account":
            return self.acct()
        if cmd == "history":
            return {"ok": True, "deals": self.deals}
        if cmd == "order":
            ticket = 1000 + len([c for c in self.calls if c[0] == "order"])
            if self.order_raises:                       # le pont « meurt » mais l'ordre est passé chez le broker
                self.orders.append({"ticket": ticket, "symbol": args["symbol"], "side": args["side"],
                                    "price": args["entry_price"], "sl": args["stop_loss"]})
                raise RuntimeError("TimeoutExpired")
            return {"ok": True, "retcode": 10009, "order": ticket, "volume_sent": 0.1, "risk_usd": 50.0,
                    "entry": args.get("entry_price") or 1.1}
        if cmd == "bars":
            rows, p = [], 1.10
            for i in range(args["count"]):
                p += 0.001 if (i // 7) % 2 == 0 else -0.0006
                rows.append({"time": 1_790_000_000 + i * 3600, "open": p, "high": p + 0.0008, "low": p - 0.0008,
                             "close": p + 0.0002, "volume": 100, "spread": 10})
            return {"ok": True, "bars": rows}
        if cmd in ("close", "cancel"):
            t = args["ticket"]
            self.positions = [p for p in self.positions if p["ticket"] != t]
            self.orders = [o for o in self.orders if o["ticket"] != t]
        return {"ok": True}


@pytest.fixture
def env(tmp_path):
    s = replace(Settings(), data_dir=tmp_path / "data", common_files=str(tmp_path / "common"),
                telegram_token="", telegram_chat_id="")
    Path(s.common_files).mkdir(parents=True)
    return s, Memory(s.data_dir)


def _close_all(s):
    (Path(s.common_files) / "CLOSE_ALL.txt").write_text("1")


ORDER = {"symbol": "EURUSDm", "side": "buy", "order_type": "limit", "entry_price": 1.095, "stop_loss": 1.09,
         "take_profit": 1.1, "risk_pct": 0.5, "thesis": "FVG H1 en discount", "invalidation": "clôture < 1.09"}


# --------------------------------------------------------------- pont MT5 (règles que l'agent ne contourne pas)

def test_volume_sizing_never_exceeds_hard_cap():
    assert size_volume(100.0, 100.0, 333.0, 0.01, 100, 0.01) == 0.3        # 0.3003 → arrondi AU-DESSOUS
    assert size_volume(10.0, 10.0, 1500.0, 0.01, 200, 0.01) is None        # lot min = 15 $ > plafond 10 $
    assert size_volume(5.0, 20.0, 1500.0, 0.01, 200, 0.01) == 0.01         # lot min 15 $ ≤ plafond 20 $
    assert size_volume(100.0, 100.0, 125.0, 0.25, 100, 0.25) == 0.75       # pas de 0.25 respecté
    assert size_volume(float("nan"), 100.0, 125.0, 0.01, 100, 0.01) is None


def test_stop_inside_the_spread_is_refused():
    assert "trop proche" in min_distance_refusal(1.09900, 1.09897, 0.00010, 0.0)
    assert min_distance_refusal(1.09900, 1.09700, 0.00010, 0.0) == ""


def test_stop_can_never_be_removed_or_widened_past_the_cap():
    assert "retirer" in modify_refusal("buy", 0.0, 1.10, 1.1001, 0.0, 0.0, 100.0)
    assert "plafond" in modify_refusal("buy", 1.05, 1.10, 1.1001, 0.0, 450.0, 100.0)
    assert "sous le bid" in modify_refusal("buy", 1.101, 1.10, 1.1001, 0.0, 0.0, 100.0)
    assert modify_refusal("sell", 1.12, 1.10, 1.1001, 0.0, 80.0, 100.0) == ""
    # position déjà au-delà du plafond (equity en baisse) : resserrer reste permis, élargir non
    assert modify_refusal("buy", 1.0967, 1.0990, 1.0991, 0.0, 99.6, 99.5, cur_loss_usd=99.9) == ""
    assert "plafond" in modify_refusal("buy", 1.0960, 1.0990, 1.0991, 0.0, 120.0, 99.5, cur_loss_usd=99.9)


def test_levels_must_be_coherent():
    assert check_levels("buy", "market", 1.10, 1.10, None, 1.12) == "stop_loss obligatoire"
    assert check_levels("buy", "market", 1.10, 1.10, float("nan"), 1.12) == "stop_loss obligatoire"
    assert "sous l'entrée" in check_levels("buy", "market", 1.10, 1.10, 1.11, 1.12)
    assert "SOUS le prix" in check_levels("buy", "limit", 1.10, 1.11, 1.09, 1.12)
    assert check_levels("sell", "limit", 1.10, 1.11, 1.12, 1.09) == ""


def test_real_or_foreign_account_refused():
    demo = {"login": LOGIN, "trade_mode": 0}
    assert trading_refusal(demo, LOGIN, False) == ""
    assert "≠" in trading_refusal({"login": 1, "trade_mode": 0}, LOGIN, False)
    assert "RÉEL" in trading_refusal({"login": LOGIN, "trade_mode": 2}, LOGIN, False)


# --------------------------------------------------------------- garde-fous

def test_guards_use_agent_pnl_and_latch_for_the_day(env):
    s, mem = env
    br = FakeBridge()
    assert entry_block(s, mem, br.acct(), "h") == ""                       # jour calé à 10 000
    br.equity = 9_500.0                                                    # l'EA perd, pas l'agent
    assert entry_block(s, mem, br.acct(), "h") == ""
    mem.record_order(1, symbol="EURUSDm", risk_usd=100.0)
    t = mem.trades()
    t["1"].update(status="closed", closed_at=utc_iso(), pnl_usd=-210.0)    # l'agent perd 2.1 %
    mem.save_trades(t)
    assert entry_block(s, mem, br.acct(), "h") == "BLOCK_DAILY_LOSS"
    t["1"]["pnl_usd"] = 0.0
    mem.save_trades(t)
    assert entry_block(s, mem, br.acct(), "h").startswith("BLOCK_DAILY_LOSS")   # verrouillé jusqu'à demain


def test_daily_halt_beats_max_open_and_ignores_yesterdays_floating(env):
    s, mem = env
    br = FakeBridge(positions=[{"ticket": 1, "symbol": "EURUSDm", "profit": 110.0, "swap": 0.0}],
                    orders=[{"ticket": 2, "symbol": "EURUSDm"}])
    assert entry_block(s, mem, br.acct(), "h").startswith("BLOCK_MAX_OPEN")   # +110 $ d'hier : pas un objectif
    br.positions[0]["profit"] = -100.0                                        # −210 $ aujourd'hui = −2.1 %
    assert entry_block(s, mem, br.acct(), "h") == "BLOCK_DAILY_LOSS"         # l'arrêt passe avant le plafond


def test_new_day_with_inherited_floating_does_not_halt(env):
    s, mem = env
    st = mem.state()
    st.update(day="2000-01-01")                                           # hier
    mem.save_state(st)
    mem.record_order(88, symbol="EURUSDm")
    br = FakeBridge(equity=10_150.0, positions=[{"ticket": 1, "symbol": "EURUSDm", "profit": 150.0, "swap": 0.0}],
                    orders=[{"ticket": 88, "symbol": "EURUSDm"}])
    agent.housekeeping(s, br, mem, notify=lambda t: None)
    st = mem.state()
    assert st["day_start_floating"] == 150.0 and not st.get("halted_reason")
    assert ("cancel", {"ticket": 88}) not in br.calls                     # rien gagné aujourd'hui : pas d'arrêt
    br.positions[0]["profit"] = -60.0                                     # −210 $ AUJOURD'HUI = −2.07 %
    assert entry_block(s, mem, br.acct(), "h") == "BLOCK_DAILY_LOSS"


def test_order_gone_after_its_expiry_is_labelled_expired(env):
    _, mem = env
    mem.record_order(9, symbol="EURUSDm", expiry_ts=time.time() - 10)
    mem.record_order(10, symbol="EURUSDm", expiry_ts=time.time() + 3600)
    t = mem.trades()
    for k in ("9", "10"):
        t[k]["placed_ts"] = time.time() - 7200
    mem.save_trades(t)
    mem.mark_vanished(set())
    assert mem.trades()["9"]["status"] == "expired" and mem.trades()["10"]["status"] == "vanished"


def test_closed_trades_are_announced_even_if_mt5_fails_mid_housekeeping(env):
    s, mem = env
    mem.record_order(555, symbol="EURUSDm", side="buy", risk_usd=50.0)
    now = int(time.time())
    deals = [{"position_id": 555, "entry": 0, "time": now, "price": 1.1, "volume": 0.1, "profit": 0.0,
              "commission": 0.0, "swap": 0.0, "reason": 3, "symbol": "EURUSDm"},
             {"position_id": 555, "entry": 1, "time": now, "price": 1.09, "volume": 0.1, "profit": -50.0,
              "commission": 0.0, "swap": 0.0, "reason": 4, "symbol": "EURUSDm"}]

    class Flaky(FakeBridge):
        def call(self, cmd, **args):
            if cmd == "account":
                raise RuntimeError("pont MT5 sans réponse")
            return super().call(cmd, **args)
    sent = []
    out = agent.run_cycle("trade", s, Flaky(deals=deals), mem, chat=lambda m, t: {}, notify=sent.append)
    assert out["stop"].startswith("erreur MT5") and any("Trade clôturé" in m for m in sent)


def test_stop_and_close_all_block_even_without_guards(env):
    s, mem = env
    s2 = replace(s, guards=False)
    assert entry_block(s2, mem, FakeBridge(equity=1.0).acct(), "h") == ""
    _close_all(s)
    assert entry_block(s2, mem, FakeBridge().acct(), "h").startswith("CLOSE_ALL")


def test_empty_env_flag_keeps_guards_on(monkeypatch):
    monkeypatch.setenv("AI_AGENT_GUARDS", "")
    monkeypatch.setenv("AI_AGENT_LOGIN", "")
    s = Settings()
    assert s.guards is True and s.expected_login == LOGIN


# --------------------------------------------------------------- mémoire : résultats réels

def test_deals_close_trade_keep_entry_cost_and_handle_manual_close(env):
    _, mem = env
    mem.record_order(555, symbol="EURUSDm", side="buy", risk_usd=50.0, thesis="t")
    now = int(time.time())
    entry = {"position_id": 555, "entry": 0, "time": now, "price": 1.1, "volume": 0.1, "profit": 0.0,
             "commission": -0.5, "swap": 0.0, "reason": 3, "symbol": "EURUSDm"}
    assert mem.apply_deals([entry]) == [] and mem.trades()["555"]["status"] == "open"
    exit_manual = {"position_id": 555, "entry": 1, "time": now + 60, "price": 1.105, "volume": 0.1, "profit": 50.5,
                   "commission": -0.5, "swap": 0.0, "reason": 1, "symbol": "EURUSDm"}   # fermé depuis le mobile
    closed = mem.apply_deals([exit_manual])                    # le deal d'entrée est sorti de la fenêtre
    assert closed[0]["pnl_usd"] == 49.5 and closed[0]["r_multiple"] == 0.99
    assert closed[0]["exit_reason"] == "manuel/agent"
    assert mem.apply_deals([entry, exit_manual]) == []         # idempotent


# --------------------------------------------------------------- outils

def test_toolbox_whitelists_tools_and_bad_args(env):
    s, mem = env
    tb = Toolbox(s, FakeBridge(), mem)
    text, err = tb.run("bridge", {})
    assert err and "outil inconnu" in text
    assert tb.run(["x"], {})[1]
    text, err = tb.run("get_journal", "pas un dict")
    assert not err and json.loads(text)["stats"]["closed"] == 0
    assert "place_order" in TOOL_NAMES and "mem" not in TOOL_NAMES


def test_place_order_records_thesis(env):
    s, mem = env
    br = FakeBridge()
    tb = Toolbox(s, br, mem)
    text, err = tb.run("place_order", {**ORDER, "entry_price": "1.0950", "thesis": {"zone": "OB"}})
    assert not err, text
    rec = mem.trades()["1001"]
    assert "OB" in rec["thesis"] and rec["expiry_ts"] > time.time()
    assert [a for c, a in br.calls if c == "order"][0]["entry_price"] == 1.095


def test_duplicates_detected_after_broker_rounding():
    live = [{"ticket": 5, "symbol": "EURUSDm", "side": "buy", "sl": 1.08544, "price_open_pending": 1.09500}]
    assert is_duplicate(live, "EURUSDm", "buy", 1.08544, 1.09500, 0.00001) == 5
    assert is_duplicate(live, "EURUSDm", "buy", 1.08600, 1.09500, 0.00001) is None
    assert is_duplicate(live, "EURUSDm", "sell", 1.08544, 1.09500, 0.00001) is None


def test_place_order_blocked_by_close_all(env):
    s, mem = env
    _close_all(s)
    br = FakeBridge()
    text, err = Toolbox(s, br, mem).run("place_order", ORDER)
    assert err and "CLOSE_ALL" in text and not any(c == "order" for c, _ in br.calls)


def test_unknown_order_outcome_is_reconciled_and_blocks_retries(env):
    s, mem = env
    br = FakeBridge(order_raises=True)
    tb = Toolbox(s, br, mem)
    text, err = tb.run("place_order", ORDER)
    assert not err and "bien passé" in text and "1001" in mem.trades()
    text, err = tb.run("place_order", {**ORDER, "symbol": "GBPUSDm"})
    assert err and "issue inconnue" in text


def test_modify_zero_stop_means_unchanged_not_removed(env):
    s, mem = env
    br = FakeBridge()
    _, err = Toolbox(s, br, mem).run("modify_position", {"ticket": 7, "stop_loss": 0, "take_profit": 1.2,
                                                         "reason": "tp"})
    assert not err
    assert [a for c, a in br.calls if c == "modify"][0] == {"ticket": 7, "stop_loss": None, "take_profit": 1.2}


def test_bars_keep_the_most_recent_rows():
    rows = FakeBridge().call("bars", count=300)["bars"]
    csv = _bars_csv(rows, max_chars=3000)
    assert csv.splitlines()[-1].startswith("2026") and str(rows[-1]["close"]) in csv.splitlines()[-1]
    assert csv.startswith("# ") and "omises" in csv.splitlines()[0]


def test_symbols_as_text_are_split(env):
    s, mem = env
    br = FakeBridge()
    Toolbox(s, br, mem).run("get_quotes", {"symbols": "EURUSDm, XAUUSDm"})
    assert br.calls[-1] == ("quotes", {"symbols": ["EURUSDm", "XAUUSDm"]})


def test_structure_report_reports_ob_status():
    rows = FakeBridge().call("bars", count=200)["bars"]
    rep = structure_report(rows, "EURUSDm", "H1")
    assert rep["bias"] in ("long", "short", "range") and rep["price"] == rows[-1]["close"]
    for ob in rep.get("order_blocks", []):
        assert "status" in ob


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


def test_cycle_accepts_text_tool_calls_with_string_args_and_unthinking_models(env):
    s, mem = env
    calls = {"n": 0}

    def chat(messages, think):
        calls["n"] += 1
        if think:
            raise agent.OllamaError('HTTP 400 : {"error":"model does not support thinking"}')
        if calls["n"] == 2:
            return {"message": {"content": '<tool_call>{"name": "get_journal", "arguments": "{\\"limit\\": 3}"}'
                                           '</tool_call>'}}
        return {"message": {"content": "Rien à faire : pas de zone valide."}}
    out = agent.run_cycle("trade", s, FakeBridge(), mem, chat=chat, notify=lambda t: None)
    assert out["stop"] == "fin" and "pas de zone" in out["summary"]


def test_close_all_cleans_up_and_skips_the_model(env):
    s, mem = env
    _close_all(s)
    br = FakeBridge(positions=[{"ticket": 7, "symbol": "EURUSDm"}], orders=[{"ticket": 8, "symbol": "EURUSDm"}])

    def chat(messages, think):
        raise AssertionError("le modèle ne doit pas être appelé sous CLOSE_ALL")
    out = agent.run_cycle("trade", s, br, mem, chat=chat, notify=lambda t: None)
    assert out["stop"] == "close_all"
    assert ("close", {"ticket": 7}) in br.calls and ("cancel", {"ticket": 8}) in br.calls


def test_stop_file_cancels_pending_orders(env):
    s, mem = env
    s.stop_file.parent.mkdir(parents=True, exist_ok=True)
    s.stop_file.write_text("")
    mem.record_order(8, symbol="EURUSDm")
    br = FakeBridge(orders=[{"ticket": 8, "symbol": "EURUSDm"}])
    agent.housekeeping(s, br, mem, notify=lambda t: None)
    assert ("cancel", {"ticket": 8}) in br.calls and mem.trades()["8"]["status"] == "cancelled"


def test_fit_context_trims_old_tool_results_first():
    msgs = [{"role": "system", "content": "S" * 100}, {"role": "user", "content": "U"}]
    for _ in range(5):
        msgs += [{"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "get_bars"}}]},
                 {"role": "tool", "tool_name": "get_bars", "content": "1" * 6_000}]
    agent.fit_context(msgs, 16384)
    assert msgs[0]["content"] == "S" * 100
    assert msgs[3]["content"].startswith("(ancien résultat effacé") and msgs[-1]["content"] == "1" * 6_000
    agent.fit_context(msgs, 4096)                      # même le tour en cours finit raccourci si nécessaire
    assert len(msgs[-1]["content"]) < 6_000 and msgs[0]["content"] == "S" * 100


def test_last_resort_trim_keeps_the_most_recent_bars():
    csv = _bars_csv(FakeBridge().call("bars", count=120)["bars"], max_chars=100_000)
    msgs = [{"role": "system", "content": "S" * 200}, {"role": "user", "content": "U"},
            {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "get_bars"}}]},
            {"role": "tool", "tool_name": "get_bars", "content": csv}]
    agent.fit_context(msgs, 4096)
    assert msgs[-1]["content"].splitlines()[-1] == csv.splitlines()[-1]
    assert "time,open" in msgs[-1]["content"] and len(msgs[-1]["content"]) < len(csv)


def test_truncated_reply_is_retried_not_taken_as_final(env):
    s, mem = env
    chat = _scripted({"done_reason": "length", "message": {"content": "", "thinking": "long…"}},
                     {"message": {"content": "Résumé : rien à faire."}})
    out = agent.run_cycle("trade", s, FakeBridge(), mem, chat=chat, notify=lambda t: None)
    assert out["stop"] == "fin" and "Résumé" in out["summary"]
    assert chat.seen[1][-1]["role"] == "user" and "coupée" in chat.seen[1][-1]["content"]


def test_orphan_order_is_adopted_with_expiry(env):
    s, mem = env
    sent = []
    br = FakeBridge(orders=[{"ticket": 42, "symbol": "EURUSDm", "side": "buy", "type": "limit", "sl": 1.09}])
    agent.housekeeping(s, br, mem, notify=sent.append)
    rec = mem.trades()["42"]
    assert rec["adopted"] and rec["expiry_ts"] > time.time() and any("42" in m for m in sent)


def test_digits_count_as_tokens():
    assert agent.estimate_tokens("1.09234,1.09251") >= 12


def test_report_survives_a_truncated_journal_line(env):
    _, mem = env
    mem.log("cycle", cycle_kind="trade", stop="fin", summary="ok")
    with mem.journal_path.open("a") as f:
        f.write('{"kind": "cyc')
    assert "Dernier cycle" in build(mem)

