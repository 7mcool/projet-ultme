"""Contexte marché du brief : parseurs purs (calendrier éco + compte) et phrases sans chiffres."""
import datetime as dt

from bot.market_context import (
    account_story_fr,
    parse_acct,
    parse_news_cal,
    summarize_events_fr,
)
from bot.voice import build_narrative, has_digits

NOW = dt.datetime(2026, 7, 19, 12, 0, tzinfo=dt.timezone.utc)

CAL = (
    "iso_utc;impact;currency\n"
    "2026-07-19T22:45:00+00:00;MEDIUM;NZD\n"
    "2026-07-19T22:45:00+00:00;MEDIUM;NZD\n"          # doublon volontaire (répété dans le vrai fichier)
    "2026-07-20T12:30:00+00:00;HIGH;USD\n"
    "2026-07-25T08:00:00+00:00;HIGH;EUR\n"            # hors horizon 48 h
    "garbage;line;;\n"
)

ACCT = ("equity=10000.19|balance=10005.00|day_loss_pct=0.00|day_profit_pct=0.00|positions=16"
        "|streak=0|zday_loss=0.00|zday_profit=0.00|zstreak=0|zpos=0|zpending=2|zrisk=0.5750|zdd=0.00")


def test_parse_news_cal_dedupes_and_bounds_horizon():
    events = parse_news_cal(CAL, NOW, horizon_hours=48)
    assert len(events) == 2                             # doublon fusionné, EUR hors horizon exclu
    assert events[0]["currency"] == "NZD" and events[0]["day_fr"] == "dimanche"
    assert events[1]["currency"] == "USD" and events[1]["impact"] == "HIGH"
    assert events[1]["currency_fr"] == "le dollar américain"


def test_summarize_events_fr_is_qualitative_and_digit_free():
    lines = summarize_events_fr(parse_news_cal(CAL, NOW))
    assert any("fort impact" in l and "dollar américain" in l for l in lines)
    assert all(not has_digits(l) for l in lines)


def test_parse_acct_and_story_without_digits():
    acct = parse_acct(ACCT)
    assert acct["equity"] == "10000.19" and acct["zpending"] == "2"
    story = account_story_fr(acct)
    assert story and not has_digits(story)
    assert "ordres limite attendent" in story           # zpending>0 raconté sans chiffre


def test_narrative_with_market_context_still_digit_free():
    ctx = {"events": parse_news_cal(CAL, NOW), "acct": parse_acct(ACCT)}
    text = build_narrative({"waiting_entry": 6, "observing": 7, "final": 0,
                            "cancelled": 0, "new_24h": 7}, ctx)
    assert not has_digits(text), text
    assert "agenda économique" in text
    assert "dollar américain" in text


def test_narrative_without_context_files_is_robust():
    text = build_narrative({"waiting_entry": 1, "observing": 0, "final": 0,
                            "cancelled": 0}, {"events": [], "acct": {}})
    assert not has_digits(text)
