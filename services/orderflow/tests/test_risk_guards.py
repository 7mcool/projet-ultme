"""Garde-fous de compte (module PUR, sécurité). Fige le comportement conforme à la charte
(−2 %/j, +1 %/j → halt, 3 pertes, cluster cap, news) pour empêcher toute régression silencieuse."""
from orderflow.strategy import risk_guards as rg


def _st(equity=10000.0, day_start=10000.0, losses=0, open_pos=0, cluster=0, news=False):
    return rg.AcctState(equity=equity, day_start_equity=day_start, consec_losses=losses,
                        open_positions=open_pos, cluster_positions_hour=cluster, news_active=news)


def test_ok_when_healthy():
    blocked, reason = rg.evaluate(_st())
    assert blocked is False and reason == ""


def test_daily_loss_stop_at_minus_2pct():
    # −2 % exactement → bloqué (borne incluse)
    blocked, reason = rg.evaluate(_st(equity=9800.0, day_start=10000.0))
    assert blocked is True and reason == "BLOCK_DAILY_LOSS"
    # −1.99 % → pas encore
    assert rg.evaluate(_st(equity=9801.0, day_start=10000.0)) == (False, "")


def test_daily_target_halt_at_plus_1pct():
    blocked, reason = rg.evaluate(_st(equity=10100.0, day_start=10000.0))
    assert blocked is True and reason == "BLOCK_DAILY_TARGET"
    # +0.99 % → pas de halt
    assert rg.evaluate(_st(equity=10099.0, day_start=10000.0)) == (False, "")


def test_loss_streak_stop_at_3():
    assert rg.evaluate(_st(losses=3))[1] == "BLOCK_LOSS_STREAK"
    assert rg.evaluate(_st(losses=2)) == (False, "")


def test_news_kill_switch():
    assert rg.evaluate(_st(news=True))[1] == "BLOCK_NEWS"


def test_cluster_cap():
    assert rg.evaluate(_st(cluster=2))[1] == "BLOCK_CLUSTER"
    assert rg.evaluate(_st(cluster=1)) == (False, "")


def test_pnl_guards_take_precedence_over_streak():
    # perte jour ET streak : la perte jour (évaluée en premier) l'emporte
    assert rg.evaluate(_st(equity=9700.0, day_start=10000.0, losses=5))[1] == "BLOCK_DAILY_LOSS"


def test_no_pct_guard_when_day_start_unknown():
    # day_start_equity <= 0 : on n'évalue pas les % (pas de division), les autres gardes restent actives
    assert rg.evaluate(_st(equity=9000.0, day_start=0.0)) == (False, "")
    assert rg.evaluate(_st(equity=9000.0, day_start=0.0, news=True))[1] == "BLOCK_NEWS"


def test_custom_thresholds():
    # seuils paramétrables (l'appelant peut resserrer)
    assert rg.evaluate(_st(equity=9900.0, day_start=10000.0), daily_stop_pct=1.0)[1] == "BLOCK_DAILY_LOSS"
    assert rg.evaluate(_st(losses=2), loss_streak_max=2)[1] == "BLOCK_LOSS_STREAK"


def test_suggested_risk_pct_reduces_after_winstreak():
    # jamais à la HAUSSE ; réduit par paliers après série gagnante (charte)
    assert rg.suggested_risk_pct(1.0, 0) == 1.0
    assert rg.suggested_risk_pct(1.0, 1) == 1.0
    assert rg.suggested_risk_pct(1.0, 2) == 0.5
    assert rg.suggested_risk_pct(1.0, 3) == 0.5
    assert rg.suggested_risk_pct(1.0, 4) == 0.25
    assert rg.suggested_risk_pct(1.0, 10) == 0.25
