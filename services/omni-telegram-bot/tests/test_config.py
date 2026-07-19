from bot.config import _parse_ids, settings


def test_parse_ids_mixed_separators():
    assert _parse_ids("1, 2 ;3,,") == {1, 2, 3}
    assert _parse_ids("") == set()
    assert _parse_ids("-100, abc, 42") == {-100, 42}


def test_roles():
    settings.telegram_admin_ids = "10, 20"
    settings.telegram_readonly_ids = "30"
    assert settings.admin_ids == {10, 20}
    assert settings.readonly_ids == {10, 20, 30}
    assert settings.allowed_ids == {10, 20, 30}
    assert settings.role_of(10) == "admin"
    assert settings.role_of(30) == "readonly"
    assert settings.role_of(999) == "none"
