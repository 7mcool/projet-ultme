"""Registre des signaux d'étude : lecture SEULE, tolérante (absent / cassé → rien, jamais d'erreur)."""
import hashlib
import json

from bot import signals_index

ZONE_ID = "ETHUSDm:H4:FVG:demand:1791.86:1790.98"
TOKEN = hashlib.sha1(ZONE_ID.encode("utf-8")).hexdigest()[:10]

SIGNAL = {
    "zone_id": ZONE_ID, "symbol": "ETHUSDm", "dir": "long", "side": "BUY",
    "entry": 1790.98, "sl": 1775.67, "tp": 1806.29, "tf": "H4", "kind": "FVG",
    "stars": 2, "score100": 44, "created_ts": 1784491212, "auto": True,
}


def _write(tmp_path, payload, monkeypatch):
    (tmp_path / signals_index.FILENAME).write_text(payload, encoding="utf-8")
    monkeypatch.setattr(signals_index.settings, "mt5_files_dir", str(tmp_path))


def test_token_formula_matches_contract():
    # sha1(zone_id)[:10] — MÊME formule des deux côtés (cerveau et bot)
    assert signals_index.token_of(ZONE_ID) == TOKEN
    assert len(TOKEN) == 10


def test_missing_file_is_empty_not_an_exception(tmp_path, monkeypatch):
    monkeypatch.setattr(signals_index.settings, "mt5_files_dir", str(tmp_path / "nowhere"))
    assert signals_index.load() == {}
    assert signals_index.get_signal(TOKEN) is None
    assert signals_index.updated_ts() == 0


def test_corrupted_json_is_empty_not_an_exception(tmp_path, monkeypatch):
    _write(tmp_path, '{"updated": 1784530000, "signals": {"ab', monkeypatch)   # écriture coupée
    assert signals_index.load() == {}
    assert signals_index.get_signal(TOKEN) is None


def test_unexpected_shape_is_ignored(tmp_path, monkeypatch):
    _write(tmp_path, json.dumps({"signals": ["pas", "un", "dict"]}), monkeypatch)
    assert signals_index.load() == {}
    _write(tmp_path, json.dumps([1, 2, 3]), monkeypatch)
    assert signals_index.load() == {}


def test_reads_and_normalizes_a_signal(tmp_path, monkeypatch):
    _write(tmp_path, json.dumps({"updated": 1784530000, "signals": {TOKEN: SIGNAL}}), monkeypatch)
    assert signals_index.updated_ts() == 1784530000
    sig = signals_index.get_signal(TOKEN)
    assert sig is not None
    assert sig["symbol"] == "ETHUSDm" and sig["side"] == "BUY" and sig["auto"] is True
    assert (sig["entry"], sig["sl"], sig["tp"]) == (1790.98, 1775.67, 1806.29)
    assert sig["token"] == TOKEN and sig["zone_id"] == ZONE_ID
    assert signals_index.get_signal("inconnu000") is None
    assert signals_index.get_signal("") is None


def test_side_fallback_and_tp_absent(tmp_path, monkeypatch):
    raw = dict(SIGNAL, side="", dir="short", tp=0)
    _write(tmp_path, json.dumps({"signals": {TOKEN: raw}}), monkeypatch)
    sig = signals_index.get_signal(TOKEN)
    assert sig["side"] == "SELL"          # repli sur dir quand side manque
    assert sig["tp"] == 0.0               # tp absent/0 = TP 1R de l'EA


def test_incomplete_signal_is_refused(tmp_path, monkeypatch):
    for broken in ({"symbol": "", "entry": 1, "sl": 2, "tp": 3},
                   dict(SIGNAL, entry="pas-un-prix"),
                   dict(SIGNAL, sl=0),
                   dict(SIGNAL, symbol="ETH:USD")):
        _write(tmp_path, json.dumps({"signals": {TOKEN: broken}}), monkeypatch)
        assert signals_index.get_signal(TOKEN) is None, broken
