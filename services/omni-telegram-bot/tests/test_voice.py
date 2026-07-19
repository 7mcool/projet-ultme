from bot.voice import build_summary


def test_voice_summary_is_shadow_and_factual():
    text = build_summary({
        "total": 13,
        "new_24h": 7,
        "final": 0,
        "waiting_entry": 6,
        "observing": 7,
        "ai_reviewed": 0,
        "resolved": 915,
        "profit_factor": 0.88,
    })

    assert "mode Shadow" in text
    assert "sans ordre automatique" in text
    assert "13 scénarios" in text
    assert "915 signaux résolus" in text
    assert "0.88" in text
    assert "promettre un gain" in text


def test_voice_summary_has_safe_fallback():
    text = build_summary(None)
    assert "ne peut pas lire" in text
    assert "Aucune action de trading" in text
