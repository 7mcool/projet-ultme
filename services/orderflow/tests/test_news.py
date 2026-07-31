"""Tests du kill-switch news avancé (par devise, fenêtré)."""
import datetime as dt

from orderflow.strategy import news

NOW = dt.datetime(2026, 7, 20, 12, 0, 0, tzinfo=dt.timezone.utc)


def _ev(minutes_from_now, impact, ccy):
    return (NOW + dt.timedelta(minutes=minutes_from_now), impact, ccy)


def test_no_events_no_block():
    r = news.symbol_news([], "EURUSDm", NOW)
    assert r["block"] is False and r["label"] == ""


def test_high_event_in_window_blocks_relevant_ccy():
    events = [_ev(15, "HIGH", "USD")]              # USD HIGH dans 15 min
    r = news.symbol_news(events, "EURUSDm", NOW, window_min=30)
    assert r["block"] is True and r["ccy"] == "USD"
    assert "HORS trade" in r["label"]


def test_high_event_irrelevant_ccy_ignored():
    events = [_ev(10, "HIGH", "JPY")]              # JPY HIGH, mais EURUSD ne dépend pas du JPY
    r = news.symbol_news(events, "EURUSDm", NOW, window_min=30)
    assert r["block"] is False and r["ccy"] is None


def test_high_event_outside_window_warns_not_block():
    events = [_ev(120, "HIGH", "EUR")]            # dans 2h : on prévient, on ne bloque pas
    r = news.symbol_news(events, "EURUSDm", NOW, window_min=30, warn_min=180)
    assert r["block"] is False
    assert "news HIGH EUR dans 120min" in r["label"]


def test_low_impact_ignored():
    events = [_ev(5, "LOW", "USD"), _ev(5, "MEDIUM", "USD")]
    assert news.symbol_news(events, "EURUSDm", NOW)["block"] is False


def test_jpy_pair_blocks_on_jpy_or_usd():
    assert news.symbol_news([_ev(10, "HIGH", "JPY")], "USDJPYm", NOW)["block"] is True
    assert news.symbol_news([_ev(10, "HIGH", "USD")], "USDJPYm", NOW)["block"] is True


def test_load_calendar_parses_and_caches(tmp_path):
    p = tmp_path / "NEWS_CAL.csv"
    p.write_text("iso_utc;impact;currency\n2026-07-20T12:30:00+00:00;HIGH;USD\n"
                 "2026-07-20T14:00:00+00:00;LOW;EUR\n", encoding="utf-8")
    ev = news.load_calendar(str(tmp_path))
    assert len(ev) == 2 and ev[0][1] == "HIGH" and ev[0][2] == "USD"


# --- 21/07 : le fail-open USOILm (aucune devise -> aucune protection news) -------------------

def test_usoil_est_protege_par_les_news_usd():
    """USOILm etait le SEUL des 16 instruments sans kill-switch news : _SYM_CCY l'ignorait."""
    assert news.symbol_news([_ev(10, "HIGH", "USD")], "USOILm", NOW)["block"] is True


def test_nouvelles_energies_sont_protegees_par_les_news_usd():
    events = [_ev(10, "HIGH", "USD")]
    assert news.symbol_news(events, "UKOILm", NOW)["block"] is True
    assert news.symbol_news(events, "XNGUSDm", NOW)["block"] is True


def test_usdsgd_retire_du_mapping():
    """Instrument plus suivi depuis le 20/07 : il ne doit plus trainer dans la table."""
    assert "USDSGDm" not in news._SYM_CCY


def test_tous_les_instruments_suivis_ont_une_devise():
    """Garde anti-regression : un instrument suivi sans devise = porte ouverte silencieuse."""
    from orderflow.strategy.instruments import INSTRUMENTS
    symbols = [getattr(i, "symbol", i) for i in
               (INSTRUMENTS.values() if isinstance(INSTRUMENTS, dict) else INSTRUMENTS)]
    assert news.missing_news_mapping(symbols) == []


def test_missing_news_mapping_signale_un_inconnu():
    assert news.missing_news_mapping(["EURUSDm", "PLATINEm"]) == ["PLATINEm"]
