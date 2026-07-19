"""Tests des correctifs de fidélité/garde-fous câblés (multi-OB, CHoCH, dealing-range PD, liquidité,
evaluate_zone cluster/exposition, news fail-safe, round-trip NEWS_CAL)."""
import datetime as dt
import os

from orderflow.strategy import risk_guards
from orderflow.strategy import news as news_mod
from orderflow.strategy.instruments import get
from orderflow.strategy.premium_discount import zone_pd_ok
from orderflow.strategy.structure import find_swings
from orderflow.strategy.types import Zone
from orderflow.strategy.zones import find_order_blocks
from orderflow.strategy.zone_registry import _liquidity_ctx, map_symbol
from tests._bars import OB_DEMAND, UPTREND_OB


# ---- risk_guards.evaluate_zone (source unique des portes zone) ----
def test_evaluate_zone_daily_loss():
    assert risk_guards.evaluate_zone(2.0, None, 0) == (True, "BLOCK_DAILY_LOSS")
    assert risk_guards.evaluate_zone(1.9, None, 0)[0] is False


def test_evaluate_zone_daily_target():
    assert risk_guards.evaluate_zone(0.0, 1.0, 0) == (True, "BLOCK_DAILY_TARGET")


def test_evaluate_zone_loss_streak():
    assert risk_guards.evaluate_zone(0.0, 0.0, 3) == (True, "BLOCK_LOSS_STREAK")
    assert risk_guards.evaluate_zone(0.0, 0.0, 2)[0] is False


def test_evaluate_zone_cluster_off_by_default():
    # cluster_max_positions=0 → jamais de blocage cluster (décision user 14/07 : observer, pas brider)
    assert risk_guards.evaluate_zone(0.0, 0.0, 0, open_positions=99)[0] is False


def test_evaluate_zone_cluster_and_exposure_when_enabled():
    assert risk_guards.evaluate_zone(0.0, 0.0, 0, open_positions=2,
                                     cluster_max_positions=2) == (True, "BLOCK_CLUSTER")
    assert risk_guards.evaluate_zone(0.0, 0.0, 0, aggregate_r=2.5,
                                     max_aggregate_r=2.0) == (True, "BLOCK_EXPOSURE")


def test_evaluate_zone_none_metrics_skip():
    # métriques absentes (None) → portes simplement sautées, pas d'exception
    assert risk_guards.evaluate_zone(None, None, None)[0] is False


# ---- multi-OB : contrat sûr (défaut 1 = identique ; >1 ⊇ et borné, sans doublon) ----
def test_multi_ob_contract():
    sw = find_swings(OB_DEMAND, 2)
    z1 = find_order_blocks(OB_DEMAND, sw, 1, max_ob=1)
    z3 = find_order_blocks(OB_DEMAND, sw, 1, max_ob=3)
    assert len(z1) <= 1
    assert len(z1) <= len(z3) <= 3
    assert all(z.kind == "OB" and z.side == "demand" for z in z3)
    assert len({z.created_ts for z in z3}) == len(z3)   # aucun doublon


def test_multi_ob_default_is_single():
    sw = find_swings(UPTREND_OB, 2)
    assert find_order_blocks(UPTREND_OB, sw, 1) == find_order_blocks(UPTREND_OB, sw, 1, max_ob=1)


# ---- premium/discount : dealing range vs impulsion locale ----
def test_pd_dealing_range_differs_from_local():
    z = Zone("X", "H4", "OB", "demand", proximal=30.0, distal=28.0,
             impulse_hi=32.0, impulse_lo=28.0, created_ts=0)
    zone_pd_ok(z)                       # impulsion locale : mid=29 sur [28,32] → discount (<0.5)
    local_fib = z.fib_pos
    zone_pd_ok(z, 10.0, 40.0)           # dealing range H4 large : mid=29 sur [10,40] → premium (>0.5)
    assert local_fib < 0.5 < z.fib_pos  # le côté PD change selon le référentiel


# ---- liquidité (equal highs/lows) ----
def test_liquidity_ctx_long_targets_equal_highs_above():
    ctx = _liquidity_ctx(1, entry=100.0, tp=105.0, eq_highs=[104.0, 110.0], eq_lows=[])
    assert ctx["pools"] == 2 and ctx["side"] == "equal_highs_above"
    assert ctx["nearest"] == 104.0 and ctx["beyond_tp"] is False   # 104 < tp 105
    ctx2 = _liquidity_ctx(1, entry=100.0, tp=103.0, eq_highs=[104.0], eq_lows=[])
    assert ctx2["beyond_tp"] is True                                # 104 >= tp 103


def test_liquidity_ctx_short_targets_equal_lows_below():
    ctx = _liquidity_ctx(-1, entry=100.0, tp=95.0, eq_highs=[], eq_lows=[96.0, 90.0])
    assert ctx["side"] == "equal_lows_below" and ctx["nearest"] == 96.0


# ---- map_symbol : les nouveaux réglages ne cassent rien + annotent la liquidité ----
def test_map_symbol_new_params_smoke():
    ins = get("BTCUSDm")
    of_state = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    bias, zones, setups = map_symbol(ins, UPTREND_OB, UPTREND_OB, of_state=of_state,
                                     multi_ob=3, choch_perime=True, equal_tol_atr=0.10)
    assert len(setups) >= 1
    assert "liquidity" in setups[0].meta and setups[0].meta["liquidity"]["side"] == "equal_highs_above"


def test_map_symbol_pd_dealing_range_runs():
    ins = get("BTCUSDm")
    of_state = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    bias, zones, setups = map_symbol(ins, UPTREND_OB, UPTREND_OB, of_state=of_state,
                                     pd_dealing_range=True)
    assert isinstance(setups, list)     # gate fidèle actif : peut réduire le volume, jamais planter


# ---- round-trip producteur NEWS_CAL → lecteur news.py ----
def test_news_cal_roundtrip(tmp_path):
    cal = tmp_path / "NEWS_CAL.csv"
    cal.write_text("iso_utc;impact;currency\n"
                   "2026-07-20T13:30:00+0000;HIGH;USD\n"
                   "2026-07-20T08:00:00+0000;LOW;EUR\n", encoding="utf-8")
    events = news_mod.load_calendar(str(tmp_path))
    assert len(events) == 2
    now = dt.datetime(2026, 7, 20, 13, 15, tzinfo=dt.timezone.utc)   # 15 min avant l'event HIGH USD
    ctx = news_mod.symbol_news(events, "XAUUSDm", now, window_min=30)  # XAU suit USD
    assert ctx["block"] is True and ctx["ccy"] == "USD"


# ---- news fail-safe dans runner._block_reason ----
def test_block_reason_news_failsafe(tmp_path, monkeypatch):
    from orderflow.strategy import runner
    from orderflow.config import settings
    monkeypatch.setattr(settings, "strategy_news_require_feed", True, raising=False)
    # feed AI_NEWS.txt absent + feed exigé → fail-safe = BLOCK_NEWS_STALE (ne pas trader à l'aveugle)
    assert runner._block_reason(str(tmp_path)) == "BLOCK_NEWS_STALE"
    monkeypatch.setattr(settings, "strategy_news_require_feed", False, raising=False)
    # feed non exigé → pas de blocage news si absent (comportement historique préservé)
    assert runner._block_reason(str(tmp_path)) == ""


def test_block_reason_news_empty_is_stale_even_with_threshold_off(tmp_path, monkeypatch):
    from orderflow.strategy import runner
    from orderflow.config import settings

    monkeypatch.setattr(settings, "strategy_news_require_feed", True, raising=False)
    monkeypatch.setattr(settings, "strategy_news_kill_below", 0.0, raising=False)
    (tmp_path / "AI_NEWS.txt").write_text(" \n", encoding="utf-8")
    assert runner._block_reason(str(tmp_path)) == "BLOCK_NEWS_STALE"
