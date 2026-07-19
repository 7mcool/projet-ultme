"""Tests du feed macro DXY + son branchement soft dans la synergie."""
from orderflow.strategy import macro, synergy
import datetime as dt
import os
import time


def _write_dxy(tmp_path, closes):
    # Ancre la DERNIÈRE bougie ≈ maintenant : dxy_state applique désormais une garde de fraîcheur
    # (max_age_hours) — des ts epoch-0 (1970) seraient jugés périmés → neutre. Timestamps frais = robuste
    # que la garde reste ou soit retirée (dans les deux cas la tendance est lue correctement).
    import time
    now = int(time.time() * 1000)
    n = len(closes)
    lines = ["ts;open;high;low;close;volume"]
    for i, c in enumerate(closes):
        ts = now - (n - 1 - i) * 14400000
        lines.append(f"{ts};{c};{c + 0.1};{c - 0.1};{c};1")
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


def test_stale_tc_is_neutralized_before_verdict(tmp_path):
    p = tmp_path / "AI_TC_EURUSD.txt"
    p.write_text("-0.9\n", encoding="utf-8")
    old = time.time() - 48 * 3600
    os.utime(p, (old, old))
    syn = synergy.read_synergy(str(tmp_path), "EURUSDm")
    assert syn["tc"] is None
    assert syn["source_status"]["tc"]["status"] == "STALE"
    assert synergy.synergy_verdict(1, syn)["veto"] is False


def test_fresh_tc_can_veto(tmp_path):
    (tmp_path / "AI_TC_EURUSD.txt").write_text("-0.9\n", encoding="utf-8")
    (tmp_path / "AI_TC_DETAIL_EURUSD.txt").write_text(
        "published_age_h=1.0|freshness=fresh|bias=-0.900|score_action=STRONG",
        encoding="utf-8",
    )
    syn = synergy.read_synergy(str(tmp_path), "EURUSDm")
    assert syn["tc"] == -0.9
    assert synergy.synergy_verdict(1, syn)["veto"] is True


def test_recent_file_with_old_tc_publication_is_neutralized(tmp_path):
    (tmp_path / "AI_TC_EURUSD.txt").write_text("0.9\n", encoding="utf-8")
    (tmp_path / "AI_TC_DETAIL_EURUSD.txt").write_text(
        "published_age_h=14.0|freshness=old|bias=0.900|score_action=STRONG",
        encoding="utf-8",
    )
    syn = synergy.read_synergy(str(tmp_path), "EURUSDm")
    assert syn["tc"] is None
    assert syn["source_status"]["tc"]["status"] == "PUBLISHED_STALE"


def test_tc_publication_age_is_recomputed_instead_of_trusting_snapshot(tmp_path):
    published = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=30)).isoformat()
    (tmp_path / "AI_TC_EURUSD.txt").write_text("0.9\n", encoding="utf-8")
    (tmp_path / "AI_TC_DETAIL_EURUSD.txt").write_text(
        f"published={published}|published_age_h=1.0|freshness=fresh|"
        "bias=0.900|score_action=STRONG",
        encoding="utf-8",
    )

    syn = synergy.read_synergy(str(tmp_path), "EURUSDm")

    assert syn["tc"] is None
    assert syn["source_status"]["tc"]["status"] == "PUBLISHED_STALE"
    assert syn["source_status"]["tc"]["published_age_h"] >= 29.9
