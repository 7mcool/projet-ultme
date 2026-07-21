"""📝 Remarques : format EXACT du contrat L3, APPEND strict, lecture tolérante, rendu aéré.

Tests PURS : `bot.remarks` n'importe pas aiogram, tout passe par tmp_path.
"""
import json

from bot import remarks

TS = 1784560000          # 20/07 15:06 UTC → 16:06 en heure locale UTC+1
UID = 8641117832


def _use(tmp_path, monkeypatch):
    monkeypatch.setattr(remarks.settings, "mt5_cmd_dir", str(tmp_path))


def _raw_lines(tmp_path):
    return [l for l in (tmp_path / remarks.FILENAME).read_text(encoding="utf-8").splitlines()
            if l.strip()]


def _rows(tmp_path):
    return [json.loads(l) for l in _raw_lines(tmp_path)]


# ------------------------------------------------------------------ contrat L3

def test_build_line_matches_contract():
    row = remarks.build_line(UID, "aère le message de signal", ts=TS)
    assert list(row) == ["ts", "uid", "texte", "statut"]          # ordre des champs préservé
    assert row == {"ts": TS, "uid": UID, "texte": "aère le message de signal",
                   "statut": "NOUVELLE"}
    assert isinstance(row["ts"], int) and isinstance(row["uid"], int)


def test_written_line_is_exactly_the_contract(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    assert remarks.record(UID, "corrige le bouton", ts=TS) is True
    line = _raw_lines(tmp_path)[0]
    assert line == ('{"ts":%d,"uid":%d,"texte":"corrige le bouton","statut":"NOUVELLE"}'
                    % (TS, UID))
    assert json.loads(line)["statut"] == remarks.STATUT_NOUVELLE


def test_statut_is_always_nouvelle_at_write_time(tmp_path, monkeypatch):
    """Le bot ne décide JAMAIS d'un autre statut : c'est l'assistant qui le fait évoluer."""
    _use(tmp_path, monkeypatch)
    remarks.record(UID, "une remarque")
    assert _rows(tmp_path)[0]["statut"] == "NOUVELLE"


# ------------------------------------------------------------------ append strict

def test_append_never_truncates_existing_content(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    target = tmp_path / remarks.FILENAME
    target.write_text('{"ts":1,"uid":7,"texte":"déjà là","statut":"TRAITEE"}\n', encoding="utf-8")
    remarks.record(UID, "deuxième")
    remarks.record(UID, "troisième")
    rows = _rows(tmp_path)
    assert [r["texte"] for r in rows] == ["déjà là", "deuxième", "troisième"]
    assert rows[0]["statut"] == "TRAITEE"          # la ligne d'origine est intacte


def test_directory_is_created_if_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(remarks.settings, "mt5_cmd_dir", str(tmp_path / "tg_bridge"))
    assert remarks.record(UID, "crée le dossier") is True
    assert len(remarks.load()) == 1


# ------------------------------------------------------------------ texte : bornes et caractères

def test_empty_text_is_refused_without_writing(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    assert remarks.record(UID, "   ") is False
    assert remarks.record(UID, None) is False
    assert not (tmp_path / remarks.FILENAME).exists()


def test_special_characters_stay_on_one_line_and_round_trip(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    texte = ('accents éàçùî · emojis 📝🚀 · "guillemets" · \'apostrophe\' · '
             'barre|verticale · anti\\slash · <b>balise</b> · {json:"piège"}\n'
             'et une DEUXIÈME ligne')
    assert remarks.record(UID, texte, ts=TS) is True
    assert len(_raw_lines(tmp_path)) == 1                  # une remarque = UNE ligne physique
    assert _rows(tmp_path)[0]["texte"] == texte            # rien n'est perdu ni censuré
    assert remarks.load()[0]["texte"] == texte


def test_windows_line_endings_are_normalized(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    remarks.record(UID, "  ligne1\r\nligne2  ")
    assert _rows(tmp_path)[0]["texte"] == "ligne1\nligne2"


def test_very_long_text_is_bounded(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    remarks.record(UID, "x" * (remarks.MAX_LEN + 500))
    texte = _rows(tmp_path)[0]["texte"]
    assert len(texte) == remarks.MAX_LEN + 1 and texte.endswith("…")


def test_write_failure_never_raises(tmp_path, monkeypatch):
    """Une remarque non écrite doit se DIRE, jamais casser l'interaction."""
    _use(tmp_path, monkeypatch)

    def boom(*a, **k):
        raise OSError("montage tg_bridge absent")

    monkeypatch.setattr("builtins.open", boom)
    assert remarks.record(UID, "ça doit rendre False") is False


# ------------------------------------------------------------------ lecture tolérante

def test_missing_file_is_empty_not_an_exception(tmp_path, monkeypatch):
    monkeypatch.setattr(remarks.settings, "mt5_cmd_dir", str(tmp_path / "nowhere"))
    assert remarks.load() == []
    assert remarks.load(UID) == []


def test_broken_lines_are_skipped_not_fatal(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    (tmp_path / remarks.FILENAME).write_text(
        '{"ts":1,"uid":1,"texte":"bonne","statut":"NOUVELLE"}\n'
        'ceci n\'est pas du json\n'
        '{"ts":2,"uid":1}\n'                       # texte manquant → ignorée
        '[]\n'
        '\n'
        '{"ts":3,"uid":1,"texte":"autre bonne","statut":"Traitée"}\n',
        encoding="utf-8")
    rows = remarks.load()
    assert [r["texte"] for r in rows] == ["autre bonne", "bonne"]      # plus récente d'abord
    assert rows[0]["statut"] == "TRAITEE"                              # accent/casse normalisés


def test_load_orders_newest_first_and_filters_by_uid(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    remarks.record(UID, "la mienne 1", ts=TS)
    remarks.record(999, "celle de l'oncle", ts=TS + 60)
    remarks.record(UID, "la mienne 2", ts=TS + 120)
    assert [r["texte"] for r in remarks.load()] == ["la mienne 2", "celle de l'oncle",
                                                    "la mienne 1"]
    assert [r["texte"] for r in remarks.load(UID)] == ["la mienne 2", "la mienne 1"]
    assert [r["texte"] for r in remarks.load(999)] == ["celle de l'oncle"]


def test_count_by_statut():
    rows = [{"statut": "NOUVELLE", "texte": "a"}, {"statut": "NOUVELLE", "texte": "b"},
            {"statut": "TRAITEE", "texte": "c"}]
    assert remarks.count_by_statut(rows) == {"NOUVELLE": 2, "TRAITEE": 1}
    assert remarks.count_by_statut(None) == {}


# ------------------------------------------------------------------ rendu

def test_local_dt_is_utc_plus_one():
    assert remarks.local_dt(TS) == "20/07 à 16:06"
    assert remarks.local_dt(TS, offset_h=0) == "20/07 à 15:06"
    assert remarks.local_dt(0) == "" and remarks.local_dt("bof") == ""


def test_render_empty_says_it_plainly():
    out = remarks.render_list([])
    assert "Mes remarques" in out
    assert "aucune remarque" in out.lower()
    assert "/remarque" in out
    assert "\n\n" in out                                   # aéré même vide


def test_render_list_is_aerated_and_shows_statuses():
    rows = [
        {"ts": TS + 120, "uid": UID, "texte": "aère les signaux", "statut": "NOUVELLE"},
        {"ts": TS, "uid": UID, "texte": "renomme le bouton", "statut": "EN COURS"},
        {"ts": TS - 3600, "uid": UID, "texte": "corrigé hier", "statut": "CORRIGEE",
         "reponse": "fait, déployé ce matin"},
    ]
    out = remarks.render_list(rows)
    for morceau in ("aère les signaux", "renomme le bouton", "corrigé hier",
                    "🆕", "🔧", "✅", "20/07 à 16:08", "fait, déployé ce matin"):
        assert morceau in out, morceau
    assert "\n\n" in out                                   # lignes vides entre les remarques
    # une ligne vide sépare bien CHAQUE remarque (3 remarques = 3 séparations minimum)
    assert out.count("\n\n") >= 3
    assert "en attente" in out and "corrigée" in out


def test_render_resume_agrees_in_number():
    une = remarks.render_list([{"ts": TS, "uid": UID, "texte": "a", "statut": "NOUVELLE"}])
    assert "🆕 1 nouvelle" in une and "nouvelles" not in une
    deux = remarks.render_list([{"ts": TS, "uid": UID, "texte": "a", "statut": "NOUVELLE"},
                                {"ts": TS, "uid": UID, "texte": "b", "statut": "CORRIGEE"}])
    assert "🆕 1 nouvelle" in deux and "✅ 1 corrigée" in deux


def test_render_escapes_html_from_the_user():
    out = remarks.render_list([{"ts": TS, "uid": UID, "statut": "NOUVELLE",
                                "texte": "<b>gras</b> & <script>alert(1)</script>"}])
    assert "<script>" not in out
    assert "&lt;b&gt;gras&lt;/b&gt; &amp;" in out


def test_render_limits_and_says_how_many_are_hidden():
    # `load()` rend déjà la plus récente en premier : `render_list` respecte cet ordre.
    rows = [{"ts": TS + i, "uid": UID, "texte": f"remarque {i}", "statut": "NOUVELLE"}
            for i in range(19, -1, -1)]
    out = remarks.render_list(rows, limit=5)
    assert "remarque 19" in out and "remarque 0" not in out
    assert "15 remarque(s) plus ancienne(s)" in out


def test_render_unknown_statut_does_not_crash():
    out = remarks.render_list([{"ts": TS, "uid": UID, "texte": "test", "statut": "REJETEE"}])
    assert "test" in out and "rejetee" in out.lower()
