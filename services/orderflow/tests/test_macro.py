"""Tests du feed macro DXY + son branchement soft dans la synergie."""
from orderflow.strategy import macro, synergy


def _write_dxy(tmp_path, closes):
    lines = ["ts;open;high;low;close;volume"]
    for i, c in enumerate(closes):
        lines.append(f"{i * 14400000};{c};{c + 0.1};{c - 0.1};{c};1")
    (tmp_path / "BARS_DXY_H4.csv").write_text("\n".join(lines), encoding="utf-8")
    return str(tmp_path)


def test_dxy_absent_is_neutral(tmp_path):
    st = macro.dxy_state(str(tmp_path))          # aucun fichier
    assert st["dir"] == 0 and st["strength"] == 0.0


def test_dxy_rising_is_strong_dollar(tmp_path):
    d = _write_dxy(tmp_path, [100 + i for i in range(60)])   # dollar qui monte
    st = macro.dxy_state(d)
    assert st["dir"] == 1
    assert st["strength"] > 0


def test_dxy_falling_is_weak_dollar(tmp_path):
    d = _write_dxy(tmp_path, [160 - i for i in range(60)])   # dollar qui baisse
    assert macro.dxy_state(d)["dir"] == -1


def test_symbol_macro_mapping():
    dxy = {"dir": 1, "strength": 0.5}            # dollar fort
    assert macro.symbol_macro("USDJPYm", dxy) == 0.5     # USD base → poussé à la hausse
    assert macro.symbol_macro("EURUSDm", dxy) == -0.5    # USD quote → poussé à la baisse
    assert macro.symbol_macro("XAUUSDm", dxy) == -0.5    # or ↓ quand dollar fort
    assert macro.symbol_macro("USTEC", dxy) is None      # indice → pas de lien
    assert macro.symbol_macro("EURUSDm", {"dir": 0, "strength": 0}) is None  # DXY neutre


def test_synergy_macro_soft_boost_no_veto():
    # macro aligné → boost de confiance, jamais de veto
    v = synergy.synergy_verdict(1, {"macro": 0.5})
    assert v["veto"] is False and v["confidence"] >= 0.15
    assert "macro DXY aligné" in v["context"]
    # macro contra → annotation seulement, toujours pas de veto
    v2 = synergy.synergy_verdict(1, {"macro": -0.5})
    assert v2["veto"] is False
    assert "contra" in v2["context"] and "pas de veto" in v2["context"]
