"""Tests du flux EXÉCUTÉ : notifs ordre placé / non-dimensionné / trade clôturé / digest + result_r + persist placed."""
import asyncio

from orderflow.config import settings
from orderflow.strategy import notify
from orderflow.strategy import runner


class _Resp:
    def __init__(self, status_code):
        self.status_code = status_code
        self.text = "Bad Request" if status_code != 200 else "ok"


class _FakeClient:
    """Client httpx factice : enregistre chaque POST ; statut piloté par la sequence de classe."""
    calls: list = []
    statuses: list = [200]

    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, data=None):
        _FakeClient.calls.append(data)
        i = len(_FakeClient.calls) - 1
        return _Resp(_FakeClient.statuses[i] if i < len(_FakeClient.statuses) else 200)


def _arm(monkeypatch, statuses):
    monkeypatch.setattr(settings, "strategy_telegram_bot_token", "TESTTOKEN")
    monkeypatch.setattr(settings, "strategy_telegram_chat_ids", "123")
    _FakeClient.calls = []
    _FakeClient.statuses = statuses
    monkeypatch.setattr(notify.httpx, "AsyncClient", _FakeClient)


def test_send_falls_back_to_plain_text_on_400(monkeypatch):
    # HTML malforme → Telegram 400 : le message ne doit PAS etre perdu, mais renvoye SANS parse_mode.
    _arm(monkeypatch, [400, 200])
    asyncio.run(notify.send("<b>mauvais & html"))
    assert len(_FakeClient.calls) == 2
    assert _FakeClient.calls[0].get("parse_mode") == "HTML"
    assert "parse_mode" not in _FakeClient.calls[1]        # repli = texte brut


def test_send_no_retry_on_success(monkeypatch):
    _arm(monkeypatch, [200])
    asyncio.run(notify.send("<b>ok</b>"))
    assert len(_FakeClient.calls) == 1                      # 200 → un seul envoi, pas de repli


def test_order_unsized_transparency():
    m = notify.format_order_unsized("XAUUSDm")
    assert "NON PLACÉ" in m and "XAUUSDm" in m and "lot minimum" in m


def test_placed_notified_persist_roundtrip(tmp_path):
    p = str(tmp_path / "placed_notified.json")
    assert runner._load_placed(p) == set()                 # absent → vide
    runner._save_placed(p, {"BTCUSDm:H4:OB:demand:1:2", "ETHUSDm:H4:FVG:demand:3:4"})
    got = runner._load_placed(p)
    assert got == {"BTCUSDm:H4:OB:demand:1:2", "ETHUSDm:H4:FVG:demand:3:4"}


def test_order_placed_types():
    row = {"symbol": "ETHUSDm", "entry": 1790.98, "sl": 1769.68, "tp": 1812.28, "lot": 0.1}
    for otype, needle in [("BUY_LIMIT", "LIMITE d'achat"), ("BUY_STOP", "STOP d'achat"),
                          ("SELL_LIMIT", "LIMITE de vente"), ("SELL_STOP", "STOP de vente")]:
        m = notify.format_order_placed(row, otype)
        assert "ORDRE PLACÉ" in m and needle in m and "1790.98" in m


def test_trade_closed_win_loss():
    assert "GAGNÉ" in notify.format_trade_closed("BTCUSDm", "long", 1.0, 12.5)
    assert "+1.00R" in notify.format_trade_closed("BTCUSDm", "long", 1.0, 12.5)
    assert "PERDU" in notify.format_trade_closed("BTCUSDm", "short", -1.0, -8.0)
    assert "clôturé" in notify.format_trade_closed("BTCUSDm", "long", None)  # résultat inconnu


def test_digest_empty_and_filled():
    assert "Aucun trade" in notify.format_digest({"n": 0}, 1)
    st = {"n": 10, "wins": 6, "avg_r": 0.2, "total_r": 2.0, "gross_win": 6.0, "gross_loss": 4.0, "profit": 150.0}
    m = notify.format_digest(st, 7)
    assert "60.0%" in m and "1.5" in m  # win% et PF (6/4=1.5)


def _result_r(entry, sl, exit_):
    """Réplique la formule SQL : (exit-entry)/(entry-sl) — doit valoir +1/-1 pour TP/SL, long ET short."""
    return (exit_ - entry) / (entry - sl)


def test_result_r_formula_long_and_short():
    # LONG : entry 100, sl 95 (risque 5), tp 105. TP → +1R, SL → -1R
    assert abs(_result_r(100, 95, 105) - 1.0) < 1e-9
    assert abs(_result_r(100, 95, 95) - (-1.0)) < 1e-9
    # SHORT : entry 100, sl 105 (risque 5), tp 95. TP(95) → +1R, SL(105) → -1R
    assert abs(_result_r(100, 105, 95) - 1.0) < 1e-9
    assert abs(_result_r(100, 105, 105) - (-1.0)) < 1e-9
    # sortie partielle long à +0.5R
    assert abs(_result_r(100, 95, 102.5) - 0.5) < 1e-9
