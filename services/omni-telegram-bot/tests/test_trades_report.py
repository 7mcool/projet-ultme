"""Rappel « tes trades + ton compte » : rendu pur (avec/sans positions, photo périmée)
et validation des heures du créneau."""
import time

import pytest

from bot import overrides, trades_report
from bot.market_context import parse_acct

ACCT = ("equity=10000.19|balance=10005.00|day_loss_pct=0.00|day_profit_pct=0.00|positions=16"
        "|streak=0|zday_loss=0.00|zday_profit=0.35|zstreak=0|zpos=2|zpending=3|zrisk=0.5750|zdd=0.00")

POS = {
    "ts": int(time.time()),
    "positions": [
        {"ticket": "101", "symbol": "ETHUSDm", "dir": "BUY", "lot": "0.02", "entry": "1790.98",
         "sl": "1775.67", "tp": "1806.29", "profit": "12.30", "origin": "AUTO"},
        {"ticket": "102", "symbol": "BTCUSDm", "dir": "SELL", "lot": "0.01", "entry": "106245.5",
         "sl": "107000.0", "tp": "105500.0", "profit": "-4.05", "origin": "MANUEL"},
        {"ticket": "103", "symbol": "EURUSDm", "dir": "BUY", "lot": "0.10", "entry": "1.0850",
         "sl": "1.0800", "tp": "1.0900", "profit": "1.00", "origin": "LEGACY"},
    ],
    "pendings": [
        {"ticket": "201", "symbol": "XAUUSDm", "dir": "BUY", "type": "BUY_LIMIT", "lot": "0.05",
         "price": "3320.15", "sl": "3300.00", "tp": "3340.30"},
    ],
}


def test_render_with_positions_has_all_sections():
    txt = trades_report.render(POS, parse_acct(ACCT), fresh=True)
    for marker in ("🤖 <b>AUTO", "✋ <b>MANUEL", "🕰 <b>ANCIEN", "⏳ <b>EN ATTENTE", "💼 <b>COMPTE"):
        assert marker in txt, marker
    assert "#101 ETHUSDm 🟢 ACHAT" in txt and "#102 BTCUSDm 🔴 VENTE" in txt
    assert "106245.5" in txt                       # prix crypto NON massacré par un %g
    assert "P&L +12.30 $" in txt and "P&L -4.05 $" in txt
    assert "Total flottant : +9.25 $" in txt       # 12.30 - 4.05 + 1.00
    assert "#201 XAUUSDm BUY_LIMIT" in txt
    assert "Équité 10000.19 $" in txt and "solde 10005.00 $" in txt
    assert "+0.35% / -0.00%" in txt and "Risque engagé : 0.57%" in txt
    assert "PAS fraîche" not in txt


def test_render_without_any_position():
    txt = trades_report.render({"ts": int(time.time()), "positions": [], "pendings": []},
                               parse_acct(ACCT), fresh=True)
    assert "Aucune position ouverte, aucun ordre en attente." in txt
    assert "Aucun ordre limite en attente." in txt
    assert "💼 <b>COMPTE" in txt


def test_render_says_when_photo_is_stale():
    stale = dict(POS, ts=int(time.time()) - 3600)
    txt = trades_report.render(stale, parse_acct(ACCT))        # fraîcheur déduite du ts
    assert "Photo PAS fraîche" in txt
    # même quand il n'y a rien, le silence de l'EA doit être dit
    empty = {"ts": int(time.time()) - 3600, "positions": [], "pendings": []}
    assert "peut être un silence" in trades_report.render(empty, {}, fresh=False)


def test_render_without_account_file_is_honest():
    txt = trades_report.render(POS, {}, fresh=True)
    assert "État du compte indisponible" in txt


def test_render_with_realized_of_the_day():
    txt = trades_report.render(POS, parse_acct(ACCT), fresh=True, realized={"n": 3, "pnl": 4.2})
    assert "Réalisé du jour (journal) : 3 trade(s) fermé(s), +4.20 $" in txt


def test_render_tolerates_garbage_fields():
    junk = {"positions": [{"ticket": "9", "symbol": "??", "dir": "?", "lot": "x",
                           "entry": None, "sl": "", "tp": "n/a", "profit": "oups",
                           "origin": "MYSTERE"}], "pendings": []}
    txt = trades_report.render(junk, {}, fresh=False)          # ne doit PAS lever
    assert "ORIGINE INCONNUE" in txt and "?" in txt


def test_render_is_aerated_between_sections():
    """Demande utilisateur 20/07 : « c'est trop collé » — une ligne VIDE encadre chaque section."""
    txt = trades_report.render(POS, parse_acct(ACCT), fresh=True)
    for marker in ("🤖 <b>AUTO", "✋ <b>MANUEL", "🕰 <b>ANCIEN", "⏳ <b>EN ATTENTE", "💼 <b>COMPTE"):
        idx = txt.index(marker)
        before = txt[:idx]
        assert before.endswith("\n\n"), f"pas de ligne vide avant {marker}"
        after = txt[idx:].split("\n", 1)[1]
        assert after.startswith("\n"), f"pas de ligne vide après {marker}"
    assert not txt.endswith("\n")


# --- heures du créneau « rappel trades » ----------------------------------------------------

def test_trades_report_hours_bounds_exist():
    assert overrides.BOT_BOUNDS["trades_report_hours"] == "hours"
    assert overrides.BOT_BOUNDS["trades_report_enabled"] is None


@pytest.mark.parametrize("value", ["07:00", "06:30", "07:00,20:00", "00:00,23:59"])
def test_valid_hours_accepted(value, tmp_path, monkeypatch):
    monkeypatch.setattr(overrides, "_BOT_PATH", str(tmp_path / "bot_overrides.json"))
    overrides.bot_set("trades_report_hours", value)
    assert overrides.bot_get("trades_report_hours", "07:00") == value


@pytest.mark.parametrize("value", ["25:00", "07:61", "matin", "", "7h00",
                                   "07:00,07:10,07:20,07:30,07:40,07:50,08:00"])
def test_invalid_hours_refused(value):
    with pytest.raises(ValueError):
        overrides._check(overrides.BOT_BOUNDS, "trades_report_hours", value)


def test_invalid_stored_value_falls_back_to_default(tmp_path, monkeypatch):
    path = tmp_path / "bot_overrides.json"
    path.write_text('{"trades_report_hours": "99:99"}', encoding="utf-8")
    monkeypatch.setattr(overrides, "_BOT_PATH", str(path))
    assert overrides.bot_get("trades_report_hours", "07:00") == "07:00"
