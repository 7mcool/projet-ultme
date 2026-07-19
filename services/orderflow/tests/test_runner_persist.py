"""Tests des correctifs revue : ligne partielle ZONE_EVENTS (#3), persistance setup_cache (#1) + curseur (#4)."""
from orderflow.strategy import runner
from orderflow.strategy.types import Setup


def _mk(zid="BTCUSDm:H4:FVG:demand:1791.86:1790.98"):
    return Setup(symbol="BTCUSDm", instrument_class="crypto", tf="H4", kind="FVG", side="demand",
                 direction="long", zone_id=zid, entry=1790.98, sl=1769.68, tp=1812.28, rr=1.0, atr=8.0,
                 risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.3, swept=False,
                 confirm_mode="order_flow", confirm_score=0.33, meta={"stars": 2, "horizon": "swing"})


def test_read_zone_events_skips_incomplete_trailing_line(tmp_path):
    # 2 lignes complètes + 1 ligne partielle SANS newline final → la partielle n'est PAS consommée
    good = "d;BTCUSDm;ENTER_BUY;1;1;2;3;0.1;111\nd;BTCUSDm;EXIT_TP;1;2;0;0;5;111\n"
    (tmp_path / "ZONE_EVENTS.csv").write_text(good + "d;ETHUSDm;ENTER_B", encoding="utf-8")
    cur, ev = runner._read_zone_events(str(tmp_path), 0)
    assert len(ev) == 2 and cur == 2                        # la 3e (partielle) est laissée pour plus tard
    # une fois la ligne complétée, elle est bien relue depuis le curseur
    (tmp_path / "ZONE_EVENTS.csv").write_text(good + "d;ETHUSDm;ENTER_BUY;1;9;8;7;0.2;222\n", encoding="utf-8")
    cur2, ev2 = runner._read_zone_events(str(tmp_path), cur)
    assert len(ev2) == 1 and ev2[0]["symbol"] == "ETHUSDm" and cur2 == 3


def test_read_zone_events_extended_fields_and_truncation_recovery(tmp_path):
    p = tmp_path / "ZONE_EVENTS.csv"
    p.write_text(
        "2026.07.19 00:00:01;BTCUSDm;ENTER_BUY;1;60000;59000;61000;0.1;123;0.7500;"
        "ZL:ABCDEF01;1784419201000\n",
        encoding="utf-8",
    )
    cur, events = runner._read_zone_events(str(tmp_path), 99)
    assert cur == 1
    assert events[0]["risk_pct"] == "0.7500"
    assert events[0]["zone_key"] == "ZL:ABCDEF01"
    assert events[0]["event_ms"] == "1784419201000"


def test_setup_cache_persist_roundtrip(tmp_path):
    p = str(tmp_path / "setup_cache.json")
    cache = {"BTCUSDm": {_mk().zone_id: _mk()}}
    runner._save_cache(p, cache)
    got = runner._load_cache(p)
    s = got["BTCUSDm"][_mk().zone_id]
    assert isinstance(s, Setup) and s.entry == 1790.98 and s.direction == "long" and s.meta["stars"] == 2


def test_ev_cursor_persist(tmp_path):
    p = str(tmp_path / "ev_cursor.json")
    assert runner._load_int(p, 42) == 42                   # absent → défaut (baseline EOF)
    runner._save_int(p, 137)
    assert runner._load_int(p, 0) == 137


def test_feed_selector_keeps_one_setup_per_direction_and_oldest_active():
    old_long = _mk("BTCUSDm:H4:FVG:demand:1:0")
    new_long = _mk("BTCUSDm:H4:OB:demand:2:1")
    short = _mk("BTCUSDm:H4:FVG:supply:3:4")
    short.direction = "short"
    short.side = "supply"
    candidates = [new_long, short, old_long]
    state = {
        old_long.zone_id: {"announced_ts": 10.0},
        new_long.zone_id: {"announced_ts": 20.0},
        short.zone_id: {"announced_ts": 15.0},
    }

    selected = runner._select_feed_setups(candidates, state, now_ts=30.0)

    assert [s.zone_id for s in selected] == [short.zone_id, old_long.zone_id]
    assert old_long.meta["feed_selected"] is True
    assert old_long.meta["active_same_direction"] == 2
    assert new_long.meta["feed_selected"] is False
    assert new_long.meta["feed_selection"] == "shadow_overlap"
    assert short.meta["feed_selection"] == "only_candidate"
    assert len(candidates) == 3


def test_feed_selector_is_deterministic_for_new_candidates():
    first = _mk("BTCUSDm:H4:FVG:demand:first")
    second = _mk("BTCUSDm:H4:FVG:demand:second")

    selected = runner._select_feed_setups([first, second], {}, now_ts=30.0)

    assert [s.zone_id for s in selected] == [first.zone_id]
