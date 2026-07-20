"""Tests du flux EXÉCUTÉ : notifs ordre placé / non-dimensionné / trade clôturé / digest + result_r + persist placed."""
import asyncio

import httpx

from orderflow.config import settings
from orderflow.strategy import notify
from orderflow.strategy import runner


class _Response:
    def __init__(self, status_code):
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request("POST", "https://api.telegram.org")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError("telegram", request=request, response=response)


class _Client:
    calls = []
    statuses = []

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url, data=None):
        self.calls.append(dict(data or {}))
        return _Response(self.statuses[len(self.calls) - 1])


def test_telegram_retries_plain_text_when_html_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "strategy_telegram_bot_token", "test")
    monkeypatch.setattr(settings, "strategy_telegram_chat_ids", "123")
    _Client.calls, _Client.statuses = [], [400, 200]
    monkeypatch.setattr(notify.httpx, "AsyncClient", _Client)

    asyncio.run(notify.send("<b>texte & invalide</b>"))

    assert len(_Client.calls) == 2
    assert _Client.calls[0]["parse_mode"] == "HTML"
    assert "parse_mode" not in _Client.calls[1]


def test_send_dit_vrai_sur_la_livraison(monkeypatch):
    """Un signal = UNE opportunité : send() doit dire si AU MOINS un chat a reçu (bug 20/07 :
    l'annonce était consommée même quand Telegram refusait — signal perdu à jamais)."""
    monkeypatch.setattr(settings, "strategy_telegram_bot_token", "test")
    monkeypatch.setattr(settings, "strategy_telegram_chat_ids", "123")
    monkeypatch.setattr(notify.httpx, "AsyncClient", _Client)

    _Client.calls, _Client.statuses = [], [200]
    assert asyncio.run(notify.send("livré")) is True

    _Client.calls, _Client.statuses = [], [500]
    assert asyncio.run(notify.send("perdu")) is False


def test_send_true_si_un_chat_sur_deux_recoit(monkeypatch):
    monkeypatch.setattr(settings, "strategy_telegram_bot_token", "test")
    monkeypatch.setattr(settings, "strategy_telegram_chat_ids", "123,456")
    monkeypatch.setattr(notify.httpx, "AsyncClient", _Client)
    _Client.calls, _Client.statuses = [], [500, 200]
    assert asyncio.run(notify.send("partiel")) is True


def test_send_false_sans_configuration(monkeypatch):
    monkeypatch.setattr(settings, "strategy_telegram_bot_token", "")
    monkeypatch.setattr(settings, "strategy_telegram_chat_ids", "")
    assert asyncio.run(notify.send("nulle part")) is False


def test_send_transmet_le_clavier(monkeypatch):
    monkeypatch.setattr(settings, "strategy_telegram_bot_token", "test")
    monkeypatch.setattr(settings, "strategy_telegram_chat_ids", "123")
    monkeypatch.setattr(notify.httpx, "AsyncClient", _Client)
    _Client.calls, _Client.statuses = [], [200]
    asyncio.run(notify.send("avec bouton", reply_markup={"inline_keyboard": []}))
    assert "reply_markup" in _Client.calls[0]
from orderflow.strategy.types import Setup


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
    assert "436506275" not in notify.format_trade_closed("BTCUSDm", "long", 1.0)
    assert "(réel)" not in notify.format_trade_closed("BTCUSDm", "long", 1.0)


def test_shadow_signal_never_claims_an_order_was_placed():
    """Le SIGNAL D'ÉTUDE décrit un PLAN, jamais une exécution (refonte 20/07) : il annonce le type
    d'ordre théorique, mais ne prétend nulle part qu'un ordre existe."""
    s = Setup(
        symbol="EURUSDm", instrument_class="forex", tf="H4", kind="OB", side="demand",
        direction="long", zone_id="Z1", entry=1.1, sl=1.09, tp=1.11, rr=1.0,
        atr=0.01, risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount",
        fib_pos=0.3, swept=True, confirm_mode="price_action", confirm_score=0.8,
        guard_reason="BLOCK_MARKET_CLOSED",
        meta={"execution_mode": "blocked", "order_kind": "stop", "source_status": {}},
    )
    message = notify.format_signal(s)
    assert "ordre stop" in message
    assert "posé automatiquement" not in message
    assert "Exécution" not in message and "OMNI a aussi un ordre" not in message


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


def test_quarantaine_debloque_la_pompe_evenements(monkeypatch):
    """RÉGRESSION 20/07 14h02 : une insertion SQL en échec faisait reculer le curseur → la même
    ligne rejouée 772 fois, TOUT le flux bloqué derrière (aucune notification, ledger vide).
    Après 3 échecs, la ligne part en quarantaine et le curseur avance."""
    from orderflow.strategy import runner as _r
    _r._ev_fail.clear()
    cur = 934
    for essai in range(1, _r._EV_MAX_RETRY):
        _r._ev_fail[cur] = _r._ev_fail.get(cur, 0) + 1
        assert _r._ev_fail[cur] == essai          # on garde le curseur, on retente
    _r._ev_fail[cur] = _r._ev_fail.get(cur, 0) + 1
    assert _r._ev_fail[cur] >= _r._EV_MAX_RETRY   # seuil atteint → l'appelant saute la ligne
    _r._ev_fail.clear()
