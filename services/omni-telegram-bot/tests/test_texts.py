from bot.texts import esc, split_message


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
