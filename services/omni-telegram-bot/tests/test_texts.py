from bot.texts import HELP, HORIZONS, HORIZONS_PLAIN, esc, split_message


def test_split_short_message_unchanged():
    assert split_message("bonjour") == ["bonjour"]


def test_split_long_message_respects_limit():
    text = "\n".join("ligne %d" % i for i in range(2000))
    parts = split_message(text, limit=500)
    assert len(parts) > 1
    assert all(len(p) <= 500 for p in parts)
    # rien n'est perdu (approximativement : toutes les lignes reparties)
    joined = "\n".join(parts)
    assert "ligne 0" in joined and "ligne 1999" in joined


def test_split_single_very_long_line():
    parts = split_message("x" * 9000, limit=4000)
    assert all(len(p) <= 4000 for p in parts)
    assert sum(len(p) for p in parts) == 9000


def test_esc():
    assert esc("<b>&") == "&lt;b&gt;&amp;"
    assert esc(None) == ""


def test_les_trois_horizons_sont_dans_l_aide():
    """Contrat K5 : /help doit annoncer les trois flux exécutés, chacun avec son rôle."""
    for morceau in ("Swing", "zones H4", "Day trading", "zones H1", "Intraday", "zones M15"):
        assert morceau in HELP, morceau
    assert HORIZONS in HELP
    assert len(HELP) < 4000                      # /help part en UN seul message Telegram


def test_horizons_version_texte_sans_html():
    # HORIZONS_PLAIN est injecté dans un rendu passé à esc() : aucune balise ne doit y traîner.
    assert "<" not in HORIZONS_PLAIN and ">" not in HORIZONS_PLAIN
    assert "\n\n" in HORIZONS_PLAIN              # aéré lui aussi
