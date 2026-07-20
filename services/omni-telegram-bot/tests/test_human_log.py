"""Trace des décisions humaines : format EXACT du contrat, append-only, fail-safe."""
import json

from bot import human_log

ORIG = {"entry": 1790.98, "sl": 1775.67, "tp": 1806.29}
PLAN = {"entry": 1790.0, "sl": 1775.0, "tp": 1806.0, "risk": 0.5}


def _use(tmp_path, monkeypatch):
    monkeypatch.setattr(human_log.settings, "mt5_cmd_dir", str(tmp_path))


def _lines(tmp_path):
    return [json.loads(l) for l in
            (tmp_path / human_log.FILENAME).read_text(encoding="utf-8").splitlines() if l.strip()]


def test_taken_line_matches_contract(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    assert human_log.record(8641117832, "ab12cd34ef", "ETHUSDm:H4:FVG:demand:1791.86:1790.98",
                            "ETHUSDm", "TAKEN", plan=PLAN, orig=ORIG, result="OK limite posée")
    row = _lines(tmp_path)[0]
    assert set(row) == {"ts", "uid", "token", "zone_id", "symbol",
                        "decision", "plan", "orig", "result"}
    assert isinstance(row["ts"], int) and row["uid"] == 8641117832
    assert row["token"] == "ab12cd34ef" and row["symbol"] == "ETHUSDm"
    assert row["zone_id"] == "ETHUSDm:H4:FVG:demand:1791.86:1790.98"
    assert row["decision"] == "TAKEN"
    assert row["plan"] == PLAN and row["orig"] == ORIG
    assert row["result"] == "OK limite posée"


def test_ignored_has_null_plan_and_result(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    human_log.record(1, "tok0000000", "z", "XAUUSDm", "IGNORED", plan=PLAN, result="ignoré")
    row = _lines(tmp_path)[0]
    assert row["decision"] == "IGNORED"
    assert row["plan"] is None and row["result"] is None    # contrat : null pour les deux


def test_appends_never_truncates(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    human_log.record(1, "a", "z1", "EURUSDm", "TAKEN", plan=PLAN, orig=ORIG, result="OK")
    human_log.record(1, "b", "z2", "EURUSDm", "MODIFIED", plan=PLAN, orig=ORIG, result="OK")
    human_log.record(1, "c", "z3", "EURUSDm", "IGNORED")
    rows = _lines(tmp_path)
    assert [r["decision"] for r in rows] == ["TAKEN", "MODIFIED", "IGNORED"]
    assert [r["token"] for r in rows] == ["a", "b", "c"]


def test_values_are_numbers_even_if_given_as_text(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    human_log.record(1, "t", "z", "BTCUSDm", "MODIFIED",
                     plan={"entry": "106245,5", "sl": "105000", "tp": 0, "risk": "0.25"},
                     orig=ORIG, result="OK")
    row = _lines(tmp_path)[0]
    assert row["plan"]["entry"] == 106245.5      # virgule décimale acceptée
    assert row["plan"]["risk"] == 0.25 and row["plan"]["tp"] == 0.0


def test_unknown_decision_is_refused_without_writing(tmp_path, monkeypatch):
    _use(tmp_path, monkeypatch)
    assert human_log.record(1, "t", "z", "EURUSDm", "N_IMPORTE_QUOI") is False
    assert not (tmp_path / human_log.FILENAME).exists()


def test_write_failure_never_raises(tmp_path, monkeypatch):
    """Une trace perdue ne doit JAMAIS casser l'interaction utilisateur."""
    _use(tmp_path, monkeypatch)

    def boom(*a, **k):
        raise OSError("montage tg_bridge absent")

    monkeypatch.setattr(human_log, "open", boom, raising=False)
    monkeypatch.setattr("builtins.open", boom)
    assert human_log.record(1, "t", "z", "EURUSDm", "TAKEN", plan=PLAN, orig=ORIG) is False


def test_build_line_is_pure_and_stable():
    row = human_log.build_line(7, "tok", "zone", "USDJPYm", "TAKEN",
                               plan=PLAN, orig=ORIG, result="OK", ts=1784530000)
    assert row["ts"] == 1784530000
    assert json.loads(json.dumps(row)) == row
