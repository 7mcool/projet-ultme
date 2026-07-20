"""Test de la reconstruction DXY synthétique (formule ICE hors SEK)."""
from orderflow.strategy import dxy_synth


def test_dxy_plausible_value():
    # majors typiques → DXY dans une fourchette réaliste (~95-110)
    px = {"EURUSDm": 1.08, "USDJPYm": 150.0, "GBPUSDm": 1.27, "USDCADm": 1.36, "USDCHFm": 0.88}
    v = dxy_synth._dxy(px)
    assert v is not None and 90.0 < v < 115.0


def test_dxy_direction_dollar_strength():
    # dollar plus fort (EUR/GBP plus bas, USDJPY/CAD/CHF plus hauts) → DXY plus haut
    weak = {"EURUSDm": 1.10, "USDJPYm": 145.0, "GBPUSDm": 1.30, "USDCADm": 1.33, "USDCHFm": 0.86}
    strong = {"EURUSDm": 1.05, "USDJPYm": 158.0, "GBPUSDm": 1.24, "USDCADm": 1.40, "USDCHFm": 0.92}
    assert dxy_synth._dxy(strong) > dxy_synth._dxy(weak)


def test_dxy_none_on_missing_or_zero():
    assert dxy_synth._dxy({"EURUSDm": 1.08}) is None                 # legs manquants
    assert dxy_synth._dxy({"EURUSDm": 0, "USDJPYm": 150, "GBPUSDm": 1.27,
                           "USDCADm": 1.36, "USDCHFm": 0.88}) is None  # prix nul


# --- Une major FIGÉE ne doit plus geler tout l'indice (bug 20/07 : GBPUSDm bloqué à 00:00) --------

_H4 = 4 * 3600 * 1000


def _write_major(tmp_path, sym, n=80, last_ts=None, base=1.10):
    """n bougies H4 régulières, la dernière à `last_ts` (ms)."""
    last = last_ts if last_ts is not None else 1_000_000 * _H4
    lines = ["ts;open;high;low;close;volume"]
    for i in range(n):
        ts = last - (n - 1 - i) * _H4
        px = base + 0.0001 * i
        lines.append(f"{ts};{px};{px};{px};{px};0")
    (tmp_path / f"BARS_{sym}_H4.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


_BASES = {"EURUSDm": 1.10, "USDJPYm": 150.0, "GBPUSDm": 1.27, "USDCADm": 1.36, "USDCHFm": 0.88}


def test_select_legs_ecarte_la_major_figee():
    ref = 1_000_000 * _H4
    last = {s: ref for s in _BASES}
    last["GBPUSDm"] = ref - 8 * 3600 * 1000                       # figée 8 h en arrière (2 bougies)
    kept, dropped = dxy_synth.select_legs(last, {s: 80 for s in _BASES})
    assert "GBPUSDm" not in kept and len(kept) == 4
    assert "figé" in dropped["GBPUSDm"] and "8.0 h" in dropped["GBPUSDm"]


def test_select_legs_ecarte_un_historique_trop_court():
    ref = 1_000_000 * _H4
    counts = {s: 80 for s in _BASES}
    counts["USDCHFm"] = 12
    kept, dropped = dxy_synth.select_legs({s: ref for s in _BASES}, counts)
    assert "USDCHFm" not in kept and "historique insuffisant" in dropped["USDCHFm"]


def test_build_ignore_la_major_figee_et_reste_frais(tmp_path):
    ref = 1_000_000 * _H4
    for sym, base in _BASES.items():
        _write_major(tmp_path, sym, last_ts=ref, base=base)
    _write_major(tmp_path, "GBPUSDm", last_ts=ref - 8 * 3600 * 1000, base=1.27)   # export figé

    n = dxy_synth.build(str(tmp_path))

    assert n >= 60
    assert dxy_synth.LAST_BUILD["kept"] == ["EURUSDm", "USDJPYm", "USDCADm", "USDCHFm"]
    assert "GBPUSDm" in dxy_synth.LAST_BUILD["dropped"]
    assert "GBPUSDm" in dxy_synth.last_build_detail() and "4/5 majors" in dxy_synth.last_build_detail()
    # La DERNIÈRE barre DXY doit être à l'heure des majors fraîches, pas à celle de la figée :
    # c'est exactement ce qui faisait passer tout le DXY en STALE (8 h).
    rows = (tmp_path / "BARS_DXY_H4.csv").read_text(encoding="utf-8").strip().splitlines()
    assert int(rows[-1].split(";")[0]) == ref


def test_build_refuse_de_publier_un_dxy_a_deux_majors(tmp_path):
    """Sous 3 majors l'indice ne représente plus le dollar : mieux vaut un DXY absent (donc
    visiblement MISSING) qu'un DXY faux que la macro prendrait pour argent comptant."""
    ref = 1_000_000 * _H4
    for sym, base in _BASES.items():
        _write_major(tmp_path, sym, last_ts=ref - 24 * 3600 * 1000, base=base)
    _write_major(tmp_path, "EURUSDm", last_ts=ref, base=1.10)
    _write_major(tmp_path, "USDJPYm", last_ts=ref, base=150.0)

    assert dxy_synth.build(str(tmp_path)) == 0
    assert not (tmp_path / "BARS_DXY_H4.csv").exists()
    assert len(dxy_synth.LAST_BUILD["dropped"]) == 3
