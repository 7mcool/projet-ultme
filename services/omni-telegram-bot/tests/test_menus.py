from aiogram.types import InlineKeyboardMarkup

from bot import keyboards


def _all_callbacks(markup: InlineKeyboardMarkup) -> list[str]:
    return [btn.callback_data for row in markup.inline_keyboard for btn in row]


def test_main_menu_admin_button_visibility():
    admin = keyboards.main_menu(is_admin=True)
    user = keyboards.main_menu(is_admin=False)
    assert isinstance(admin, InlineKeyboardMarkup)
    assert "menu:admin" in _all_callbacks(admin)
    assert "menu:admin" not in _all_callbacks(user)
    # le coeur du produit est present
    assert "menu:chat" in _all_callbacks(user)
    assert "view:dashboard" in _all_callbacks(user)
    assert "view:voice" in _all_callbacks(user)
    # enrichissement 2026-07-19 : bilan shadow + santé des sources accessibles au doigt
    assert "view:shadow" in _all_callbacks(user)
    assert "view:sources" in _all_callbacks(user)


def test_shadow_menu_exposes_verdicts_and_all_measurements():
    callbacks = _all_callbacks(keyboards.shadow_menu())
    assert "view:verdicts" in callbacks
    assert "view:modules" in callbacks


def test_chat_menu_has_back():
    cbs = _all_callbacks(keyboards.chat_menu())
    assert "menu:main" in cbs
    assert "chat:new" in cbs


def test_choice_menu_builds_values():
    m = keyboards.choice_menu("setv:lang", [("Français", "fr"), ("English", "en")])
    cbs = _all_callbacks(m)
    assert "setv:lang:fr" in cbs and "setv:lang:en" in cbs
