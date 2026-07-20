"""Registre SIGNALS_INDEX.json (contrat cerveau → bot) : token stable, écriture atomique, purge 48 h."""
import hashlib
import json
import os

from orderflow.strategy import signals_index as si
from orderflow.strategy.types import Setup


def _setup(zid="ETHUSDm:H4:FVG:demand:1791.86:1790.98"):
    return Setup(symbol="ETHUSDm", instrument_class="crypto", tf="H4", kind="FVG", side="demand",
                 direction="long", zone_id=zid, entry=1790.98, sl=1775.67, tp=1806.29, rr=1.0,
                 atr=8.0, risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount",
                 fib_pos=0.3, swept=False, confirm_mode="order_flow", confirm_score=0.5,
                 meta={"stars": 2, "score100": 44})


def test_token_stable_et_conforme_a_la_formule_partagee():
    zid = "ETHUSDm:H4:FVG:demand:1791.86:1790.98"
    tok = si.build_token(zid)
    assert tok == hashlib.sha1(zid.encode()).hexdigest()[:10]
    assert len(tok) == 10 and si.build_token(zid) == tok          # déterministe (le bot recalcule le même)


def test_entree_respecte_le_contrat():
    tok, e = si.entry_from_setup(_setup(), auto=True, created_ts=1784491212)
    assert tok == si.build_token(_setup().zone_id)
    # LOT 4 : le contrat porte AUSSI le scénario et le type d'ordre (A limite / B stop) — sans quoi
    # un « prendre ce plan » sur un plan de cassure partirait en ordre limite du mauvais côté.
    assert e == {"zone_id": "ETHUSDm:H4:FVG:demand:1791.86:1790.98", "symbol": "ETHUSDm",
                 "dir": "long", "side": "BUY", "entry": 1790.98, "sl": 1775.67, "tp": 1806.29,
                 "tf": "H4", "kind": "FVG", "stars": 2, "score100": 44,
                 "scenario": "A", "order_kind": "limit", "trigger": 0.0,
                 "created_ts": 1784491212, "auto": True}
    s = _setup()
    s.direction = "short"
    assert si.entry_from_setup(s)[1]["side"] == "SELL"


def test_ecriture_atomique_et_relecture(tmp_path):
    tok, e = si.entry_from_setup(_setup(), auto=False, created_ts=1784491212)
    si.write_index(str(tmp_path), {tok: e})
    raw = json.loads((tmp_path / si.INDEX_NAME).read_text(encoding="utf-8"))
    assert isinstance(raw["updated"], int) and raw["signals"][tok]["auto"] is False
    assert not os.path.exists(str(tmp_path / (si.INDEX_NAME + ".tmp")))   # pas de résidu temporaire
    assert si.load_index(str(tmp_path))[tok]["entry"] == 1790.98
    assert si.load_index(str(tmp_path / "nulle_part")) == {}              # absent = vide, pas d'exception


def test_purge_48h():
    now = 1_000_000.0
    entries = {"vieux": {"created_ts": now - 49 * 3600},
               "recent": {"created_ts": now - 47 * 3600},
               "sans_ts": {"zone_id": "Z"}}
    kept = si.purge(entries, now_ts=now)
    assert "vieux" not in kept                       # au-delà de 48 h → oublié
    assert "recent" in kept and "sans_ts" in kept    # sans date lisible on garde (bouton mort = pire)


def test_ecriture_ne_leve_jamais_sur_repertoire_absent(tmp_path):
    si.write_index(str(tmp_path / "inexistant"), {"a": {"created_ts": 1}})   # ne doit pas lever
    si.write_index("", {"a": {}})
