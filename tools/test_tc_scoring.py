from tools.tc_scoring import rules_score


def _record(**overrides):
    rec = {
        "published_age_h": 1.0,
        "trend": "bullish",
        "rr_value": 2.2,
        "rr_assessment": "attractive",
        "pivot": 99,
        "entry_range": [100, 101],
        "targets": [104],
    }
    rec.update(overrides)
    return rec


def test_old_intraday_is_neutral_even_after_file_refresh():
    score = rules_score(_record(published_age_h=14.0), max_published_hours=12.0)
    assert score["bias"] == 0.0
    assert score["action"] == "STALE"


def test_secondary_horizon_conflict_reduces_without_flipping():
    aligned = rules_score(_record(short_term_trend="bullish", short_term_age_h=24))
    conflict = rules_score(_record(short_term_trend="bearish", short_term_age_h=24))
    assert aligned["bias"] > 0
    assert 0 < conflict["bias"] <= 0.5
    assert conflict["horizon_relation"] == "conflict"
    assert conflict["bias"] < aligned["bias"]


def test_stale_secondary_horizon_is_ignored():
    base = rules_score(_record())
    stale_secondary = rules_score(
        _record(short_term_trend="bearish", short_term_age_h=240),
    )
    assert stale_secondary["bias"] == base["bias"]


def test_tc_natural_language_trends_are_understood():
    assert rules_score(_record(short_term_trend="limited upside"))["horizon_relation"] == "aligned"
    assert rules_score(_record(short_term_trend="downside pressure"))["horizon_relation"] == "conflict"
