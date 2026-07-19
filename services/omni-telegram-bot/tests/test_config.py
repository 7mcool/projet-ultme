from bot.config import _parse_ids, settings


def test_parse_ids_mixed_separators():
    assert _parse_ids("1, 2 ;3,,") == {1, 2, 3}
    assert _parse_ids("") == set()
    assert _parse_ids("-100, abc, 42") == {-100, 42}


def test_roles():
    settings.telegram_admin_ids = "10, 20"
    settings.telegram_readonly_ids = "30"
    settings.telegram_trader_ids = "30, 40"   # fixé explicitement : l'env réel ne doit pas fuiter ici
    assert settings.admin_ids == {10, 20}
    assert settings.readonly_ids == {10, 20, 30}
    # traders = admins implicites + listés ; tous les traders sont au moins autorisés (fix revue)
    assert settings.trader_ids == {10, 20, 30, 40}
    assert settings.allowed_ids == {10, 20, 30, 40}
    assert settings.role_of(10) == "admin"
    assert settings.role_of(30) == "readonly"
    assert settings.role_of(999) == "none"
