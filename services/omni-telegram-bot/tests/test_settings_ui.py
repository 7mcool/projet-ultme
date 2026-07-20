"""Saisie LIBRE des réglages : bornes, format des heures, écriture/lecture, rendu d'écran.

Tests PURS (aucun import aiogram) : tout ce qui décide/valide vit dans bot/settings_ui.py et
bot/overrides.py, les handlers ne font qu'afficher. Les deux magasins sont redirigés vers
tmp_path — aucun test n'écrit dans les vrais fichiers du bot ou du cerveau.
"""
import json

import pytest

from bot import overrides, settings_ui


@pytest.fixture(autouse=True)
def _isolated_stores(tmp_path, monkeypatch):
    """bot_overrides.json ET BRAIN_OVERRIDES.json redirigés vers un dossier jetable."""
    monkeypatch.setattr(overrides, "_BOT_PATH", str(tmp_path / "bot_overrides.json"))
    monkeypatch.setattr(overrides, "_brain_path", lambda: str(tmp_path / "BRAIN_OVERRIDES.json"))
    return tmp_path


# --- contrat cerveau : les 4 nouveaux réglages existent avec LEURS bornes -------------------

def test_brain_bounds_match_contract():
    assert overrides.BRAIN_BOUNDS["strategy_signal_windows"] == "hours:12"
    assert overrides.BRAIN_BOUNDS["strategy_signal_max_per_window"] == (1, 20)
    assert overrides.BRAIN_BOUNDS["strategy_signal_min_score"] == (0, 100)
    assert overrides.BRAIN_BOUNDS["strategy_signal_quiet"] == (0, 1)


def test_contract_defaults_are_the_ones_of_the_brain():
    assert settings_ui.default_of("strategy_signal_windows") == \
        "00:05,04:05,08:05,12:05,16:05,20:05"
    assert settings_ui.default_of("strategy_signal_max_per_window") == 3
    assert settings_ui.default_of("strategy_signal_min_score") == 50
    assert settings_ui.default_of("strategy_signal_quiet") == 0


def test_every_spec_has_bounds_a_code_and_a_group():
    codes = set()
    for key, spec in settings_ui.SPECS.items():
        assert settings_ui._rule(key) is not None, key
        assert spec.code and spec.code not in codes, key
        codes.add(spec.code)
        assert settings_ui.by_code(spec.code) == key
        assert spec.effect.endswith(".") and spec.label, key
        # libellé de bouton compact : au-delà, Telegram tronque et le bouton devient illisible
        assert spec.short and len(spec.short) <= 16, key
        assert key in settings_ui.GROUPS[settings_ui.group_of(key)].keys
        # un exemple qui ne passerait pas la validation serait un piège pour l'utilisateur
        settings_ui.parse(key, spec.example)
        for i, _ in enumerate(spec.presets):
            settings_ui.parse(key, settings_ui.preset(key, i))
            assert 0 < len(settings_ui.preset_label(key, i)) <= 48, (key, i)
        assert len(f"sysp:{spec.code}:9") <= 64 and len(f"sysi:{spec.code}") <= 64


# --- format des heures ----------------------------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    ("00:05,04:05,08:05,12:05,16:05,20:05", "00:05,04:05,08:05,12:05,16:05,20:05"),
    ("8:05", "08:05"),
    ("8:5", "08:05"),
    ("08:05, 12:05", "08:05,12:05"),
    ("08:05 12:05", "08:05,12:05"),
    ("12:05;08:05", "08:05,12:05"),          # ordre chronologique rétabli
    ("08:05,08:05", "08:05"),                # doublon retiré
    ("00:00,23:59", "00:00,23:59"),
])
def test_hours_normalisation(raw, expected):
    assert settings_ui.parse("strategy_signal_windows", raw) == expected


@pytest.mark.parametrize("raw", ["", "   ", "matin", "7h00", "25:00", "08:60", "08", "8:5:9",
                                 "-1:00", "08:05,zz"])
def test_hours_refused(raw):
    with pytest.raises(ValueError):
        settings_ui.parse("strategy_signal_windows", raw)


def test_hours_twelve_slots_ok_thirteen_refused():
    twelve = ",".join(f"{h:02d}:05" for h in range(0, 24, 2))
    assert len(twelve.split(",")) == 12
    assert settings_ui.parse("strategy_signal_windows", twelve) == twelve
    thirteen = twelve + ",23:05"
    with pytest.raises(ValueError):
        settings_ui.parse("strategy_signal_windows", thirteen)


def test_bot_hours_stay_capped_at_six_slots():
    """Les créneaux du bot gardent leur plafond historique (6) : rien n'a été élargi par erreur."""
    six = "01:00,02:00,03:00,04:00,05:00,06:00"
    assert settings_ui.parse("voice_brief_hours", six) == six
    with pytest.raises(ValueError):
        settings_ui.parse("voice_brief_hours", six + ",07:00")


# --- bornes numériques ----------------------------------------------------------------------

@pytest.mark.parametrize("key,raw,expected", [
    ("strategy_signal_max_per_window", "1", 1),
    ("strategy_signal_max_per_window", "20", 20),
    ("strategy_signal_max_per_window", " 3 ", 3),
    ("strategy_signal_min_score", "0", 0),
    ("strategy_signal_min_score", "100", 100),
    ("strategy_signal_quiet", "1", 1),
    ("strategy_signal_quiet", "oui", 1),
    ("strategy_signal_quiet", "non", 0),
    ("strategy_cluster_max_positions", "10", 10),
    ("strategy_max_aggregate_r", "6", 6.0),
    ("strategy_max_aggregate_r", "6,5", 6.5),          # virgule décimale française
    ("manual_risk_default", "0,25", 0.25),
    ("manual_risk_default", "1%", 1.0),
])
def test_numeric_accepted(key, raw, expected):
    assert settings_ui.parse(key, raw) == expected


@pytest.mark.parametrize("key,raw", [
    ("strategy_signal_max_per_window", "0"),
    ("strategy_signal_max_per_window", "21"),
    ("strategy_signal_max_per_window", "2.5"),         # entier attendu
    ("strategy_signal_min_score", "-1"),
    ("strategy_signal_min_score", "101"),
    ("strategy_signal_min_score", "beaucoup"),
    ("strategy_signal_quiet", "2"),
    ("strategy_signal_quiet", "peut-être"),
    ("strategy_cluster_max_positions", "0"),
    ("strategy_cluster_max_positions", "11"),
    ("strategy_max_aggregate_r", "0.5"),
    ("strategy_max_aggregate_r", "10.1"),
    ("manual_risk_default", "0"),
    ("manual_risk_default", "2"),
    ("manual_risk_default", ""),
])
def test_numeric_refused(key, raw):
    with pytest.raises(ValueError):
        settings_ui.parse(key, raw)


@pytest.mark.parametrize("key", list(settings_ui.SPECS))
def test_error_message_always_states_the_bounds(key):
    """Une valeur refusée doit DIRE les bornes — sinon l'utilisateur reste bloqué."""
    with pytest.raises(ValueError) as exc:
        settings_ui.parse(key, "n'importe quoi")
    msg = str(exc.value)
    if settings_ui.SPECS[key].kind == "hours":
        assert "HH:MM" in msg
    else:
        assert settings_ui.bounds_label(key) in msg


def test_bounds_labels_are_explicit():
    assert settings_ui.bounds_label("strategy_signal_max_per_window") == \
        "un nombre entier entre 1 et 20"
    assert settings_ui.bounds_label("strategy_signal_min_score") == \
        "un nombre entier entre 0 et 100"
    assert settings_ui.bounds_label("strategy_cluster_max_positions") == \
        "un nombre entier entre 1 et 10"
    assert settings_ui.bounds_label("strategy_max_aggregate_r") == "un nombre entre 1 et 10"
    assert settings_ui.bounds_label("manual_risk_default") == "un nombre entre 0.1 et 1"
    assert "12 créneaux" in settings_ui.bounds_label("strategy_signal_windows")
    assert "6 créneaux" in settings_ui.bounds_label("voice_brief_hours")


# --- écriture / lecture via overrides --------------------------------------------------------

def test_set_from_text_writes_the_brain_file(_isolated_stores):
    settings_ui.set_from_text("strategy_signal_windows", "8:05, 20:05")
    settings_ui.set_from_text("strategy_signal_max_per_window", "5")
    settings_ui.set_from_text("strategy_signal_min_score", "70")
    settings_ui.set_from_text("strategy_signal_quiet", "1")
    raw = json.loads((_isolated_stores / "BRAIN_OVERRIDES.json").read_text(encoding="utf-8"))
    assert raw["strategy_signal_windows"] == "08:05,20:05"
    assert raw["strategy_signal_max_per_window"] == 5
    assert raw["strategy_signal_min_score"] == 70
    assert raw["strategy_signal_quiet"] == 1
    assert settings_ui.current("strategy_signal_windows") == "08:05,20:05"
    assert settings_ui.current("strategy_signal_max_per_window") == 5
    assert settings_ui.current("strategy_signal_quiet") == 1


def test_set_from_text_writes_the_bot_file(_isolated_stores):
    settings_ui.set_from_text("voice_brief_hours", "6:30,20:00")
    settings_ui.set_from_text("manual_risk_default", "0,25")
    assert settings_ui.current("voice_brief_hours") == "06:30,20:00"
    assert settings_ui.current("manual_risk_default") == 0.25
    raw = json.loads((_isolated_stores / "bot_overrides.json").read_text(encoding="utf-8"))
    assert raw["voice_brief_hours"] == "06:30,20:00"


def test_refused_value_writes_nothing(_isolated_stores):
    settings_ui.set_from_text("strategy_signal_min_score", "70")
    with pytest.raises(ValueError):
        settings_ui.set_from_text("strategy_signal_min_score", "999")
    assert settings_ui.current("strategy_signal_min_score") == 70   # inchangé


def test_current_falls_back_to_default_when_absent_or_corrupt(_isolated_stores):
    assert settings_ui.current("strategy_signal_min_score") == 50
    assert settings_ui.is_default("strategy_signal_min_score") is True
    (_isolated_stores / "BRAIN_OVERRIDES.json").write_text(
        '{"strategy_signal_min_score": 999, "strategy_signal_windows": "99:99"}',
        encoding="utf-8")
    assert settings_ui.current("strategy_signal_min_score") == 50
    assert settings_ui.current("strategy_signal_windows") == \
        "00:05,04:05,08:05,12:05,16:05,20:05"


def test_is_default_flips_once_written(_isolated_stores):
    assert settings_ui.is_default("manual_risk_default") is True
    settings_ui.set_from_text("manual_risk_default", "0.5")
    assert settings_ui.is_default("manual_risk_default") is False


def test_brain_bounds_reject_unknown_key():
    with pytest.raises(ValueError):
        overrides.brain_set("strategy_signal_unknown", 1)


# --- rendu des écrans -------------------------------------------------------------------------

@pytest.mark.parametrize("group", list(settings_ui.GROUPS))
def test_render_group_shows_value_bounds_and_effect(group):
    txt = settings_ui.render_group(group)
    for key in settings_ui.GROUPS[group].keys:
        spec = settings_ui.SPECS[key]
        assert spec.label in txt
        assert spec.effect in txt
        assert settings_ui.bounds_label(key) in txt
        assert settings_ui.format_value(key) in txt
    assert "Saisir ma valeur" in txt


def test_signals_screen_explains_the_new_rhythm():
    txt = settings_ui.render_group("signals")
    assert "📡" in txt
    for word in ("rendez-vous fixes", "meilleurs d'abord", "résumé"):
        assert word in txt


def test_render_group_accepts_extra_block():
    txt = settings_ui.render_group("voice", "• Briefs automatiques : 🟢 activés")
    assert "• Briefs automatiques : 🟢 activés" in txt
    assert "Heures des briefs vocaux" in txt


def test_prompt_states_value_effect_bounds_and_example():
    txt = settings_ui.prompt("strategy_signal_max_per_window")
    spec = settings_ui.SPECS["strategy_signal_max_per_window"]
    assert spec.label in txt and spec.effect in txt
    assert settings_ui.bounds_label("strategy_signal_max_per_window") in txt
    assert f"<code>{spec.example}</code>" in txt
    assert settings_ui.format_value("strategy_signal_max_per_window") in txt


def test_switch_presets_are_labelled_in_plain_french():
    """« Silence : 0 » ne veut rien dire : l'interrupteur affiche ce qu'il fait."""
    assert settings_ui.preset_label("strategy_signal_quiet", 0) == "🔔 Envoyer les signaux"
    assert settings_ui.preset_label("strategy_signal_quiet", 1) == "🔕 Silence (mesure seule)"
    assert settings_ui.preset_label("strategy_signal_min_score", 2) == "Qualité min : 50"
    assert settings_ui.preset_label("strategy_max_aggregate_r", 0) == "Risque total : 4%"


def test_quiet_value_is_readable():
    assert settings_ui.format_value("strategy_signal_quiet").startswith("0 —")
    settings_ui.set_from_text("strategy_signal_quiet", "1")
    assert settings_ui.format_value("strategy_signal_quiet").startswith("1 —")


def test_static_texts_carry_no_raw_html(_isolated_stores):
    """Libellés/effets/bornes ne sont PAS échappés à l'affichage : ils doivent rester sains."""
    for key, spec in settings_ui.SPECS.items():
        for txt in (spec.label, spec.effect, bounds := settings_ui.bounds_label(key)):
            assert "<" not in txt and ">" not in txt and "&" not in txt, (key, txt, bounds)
    # une valeur bricolée à la main dans le fichier n'atteint JAMAIS l'écran : hors borne,
    # elle est ignorée (défaut affiché) — et même valide elle passerait par texts.esc.
    (_isolated_stores / "BRAIN_OVERRIDES.json").write_text(
        '{"strategy_signal_windows": "<b>08:05</b>"}', encoding="utf-8")
    line = settings_ui.setting_lines("strategy_signal_windows")
    assert "<b>08:05</b>" not in line
    assert settings_ui.default_of("strategy_signal_windows") in line


def test_unknown_key_is_refused():
    assert settings_ui.by_code("cancel") is None
    assert settings_ui.preset("strategy_signal_quiet", "99") is None
    with pytest.raises(ValueError):
        settings_ui.parse("strategy_signal_inexistant", "1")
