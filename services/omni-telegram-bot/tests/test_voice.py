"""Le brief vocal ne prononce JAMAIS un chiffre ; le rapport /shadow, lui, dit tout."""
from bot.config import settings
from bot.voice import build_narrative, build_shadow_report, count_phrase, has_digits

SNAPSHOT = {
    "total": 13,
    "new_24h": 7,
    "final": 3,
    "tp_hit": 1,
    "sl_hit": 1,
    "expired": 1,
    "cancelled": 2,
    "ambiguous": 1,
    "waiting_entry": 6,
    "observing": 7,
    "filled": 8,
    "resolved_24h": 4,
    "sum_r": -0.5,
    "ai_reviewed": 2,
    "resolved": 915,
    "profit_factor": 0.88,
}


def test_narrative_contains_no_digit_at_all():
    text = build_narrative(SNAPSHOT)
    assert not has_digits(text), f"chiffre trouvé dans le brief vocal: {text}"
    assert "OMNI" in text
    assert "démo" in text
    assert "promesse" in text  # ancrage honnête toujours présent


def test_narrative_no_digit_even_with_extreme_counts():
    big = dict(SNAPSHOT, waiting_entry=42, observing=0, final=0, cancelled=25)
    assert not has_digits(build_narrative(big))


def test_narrative_fallback_without_snapshot():
    text = build_narrative(None)
    assert not has_digits(text)
    assert "ne peux pas consulter" in text


def test_count_phrase_grammar():
    assert count_phrase(0, "ordre posé", "ordres posés") == "aucun ordre posé"
    assert count_phrase(1, "ordre posé", "ordres posés") == "un seul ordre posé"
    assert count_phrase(3, "ordre posé", "ordres posés") == "quelques ordres posés"
    assert count_phrase(6, "ordre posé", "ordres posés") == "plusieurs ordres posés"
    assert not has_digits(count_phrase(1234, "ordre", "ordres"))


def test_shadow_report_is_complete_and_human_readable():
    text = build_shadow_report(SNAPSHOT)
    # tous les statuts sont visibles ET expliqués en français humain (refonte 19/07)
    assert "idée de trade" in text                      # la notion est définie dans le rapport
    assert "6 attendent le prix" in text
    assert "7 sont en cours" in text
    assert "1 gagnée(s) · 1 perdue(s) · 1 expirée(s)" in text
    assert "2 annulée(s)" in text and "jamais venu" in text
    assert "1 écartée(s)" in text                       # les ambigus restent visibles
    assert "1 R = ta mise de risque" in text            # le R est expliqué
    assert "915" in text and "0.88" in text             # l'historique legacy chiffré reste là
    assert "ne promettent rien" in text


def test_shadow_report_safe_fallback():
    text = build_shadow_report(None)
    assert "n'est pas joignable" in text
    assert "Aucune action de trading" in text


def test_voice_default_is_female_french_high_quality():
    assert settings.voice_tts_voice.startswith("fr-FR-")
    # Voix féminine dernière génération (qualité supérieure demandée le 2026-07-19).
    assert "Vivienne" in settings.voice_tts_voice
