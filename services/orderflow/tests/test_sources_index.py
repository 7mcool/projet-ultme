"""SOURCES_STATUS.json : santé, non-couverture et attente de cotation."""
import json
import os

from orderflow.strategy import sources_index as si

_ALLOWED = {"OK", "STALE", "MISSING", "N/A", "WAITING"}


def _syn(tc="OK", tv="STALE", macro="OK", news="MISSING_OR_INVALID", ai="OK", dxy="STALE"):
    return {"source_status": {
        "tc": {"status": tc, "age_h": 0.7, "value": 0.4},
        "tv": {"status": tv, "age_h": 3.0, "value": None},
        "macro_risk": {"status": macro, "age_h": 0.2, "value": 0.8},
        "news": {"status": news, "age_h": None, "value": None},
        "ai_risk": {"status": ai, "age_h": 2.0, "value": 0.71},
        "dxy": {"status": dxy, "age_h": 8.0},
    }}


def _bars(d1="OK", h4="OK", h1="MISSING", m15="OK"):
    return {"D1": {"status": d1}, "H4": {"status": h4},
            "H1": {"status": h1}, "M15": {"status": m15}}


def test_statuts_internes_ramenes_aux_trois_du_contrat():
    assert si.normalize_status("OK") == "OK"
    assert si.normalize_status("NO_COVERAGE") == "N/A"
    assert si.normalize_status("MARKET_CLOSED") == "WAITING"
    for perime in ("STALE", "DETAIL_STALE", "PUBLISHED_STALE"):
        assert si.normalize_status(perime) == "STALE"
    # Une donnée INVALIDE ou incohérente vaut une donnée ABSENTE : jamais maquillée en OK.
    for absent in ("MISSING", "MISSING_OR_INVALID", "INVALID", "DETAIL_BIAS_MISMATCH", None, ""):
        assert si.normalize_status(absent) == "MISSING"


def test_structure_du_contrat_k1():
    obs = {"EURUSDm": {"synergy": _syn(), "bars": _bars()},
           "BTCUSDm": {"synergy": _syn(tc="MISSING_OR_INVALID"), "bars": _bars(h1="OK")}}
    p = si.build_payload(obs, dxy_detail="3/5 majors · écartées : GBPUSDm (export figé)",
                         now_ts=1784536000.4)

    assert p["updated"] == 1784536000
    assert set(p["sources"]) == {"tc", "tv", "macro", "news", "dxy", "ia"}
    for name, entry in p["sources"].items():
        assert entry["status"] in _ALLOWED, name
        assert entry["age_h"] is None or isinstance(entry["age_h"], float)
    # tc/tv/dxy sont décrites par un DÉTAIL, macro/news/ia par une VALEUR (contrat).
    assert p["sources"]["tc"]["detail"] == "1 fraîches / 1 absentes (2 clés)"
    assert p["sources"]["dxy"]["detail"].startswith("3/5 majors")
    assert p["sources"]["macro"]["value"] == 0.8
    assert p["sources"]["ia"]["value"] == 0.71
    assert p["sources"]["news"]["status"] == "MISSING"
    # grille par symbole : uniquement des statuts, y compris les bougies H1 du contrat K4
    ligne = p["symbols"]["EURUSDm"]
    assert ligne == {"tc": "OK", "tv": "STALE", "bars_d1": "OK", "bars_h4": "OK",
                     "bars_h1": "MISSING", "bars_m15": "OK"}
    assert all(v in _ALLOWED for v in p["symbols"]["BTCUSDm"].values())


def test_non_coverage_tc_et_bougie_ancienne_ne_sont_pas_des_pannes():
    obs = {
        "XPTUSDm": {
            "synergy": _syn(tc="NO_COVERAGE"),
            "bars": _bars(h1="STALE"),
        }
    }

    p = si.build_payload(obs, now_ts=1.0)

    assert p["symbols"]["XPTUSDm"]["tc"] == "N/A"
    assert p["symbols"]["XPTUSDm"]["bars_h1"] == "WAITING"


def test_une_source_fraiche_quelque_part_suffit_a_dire_ok():
    """TC absent sur une clé exotique ne doit pas noircir tout le tableau — mais son âge reste le
    plus récent CONNU, pas une moyenne rassurante."""
    obs = {"A": {"synergy": _syn(tc="MISSING"), "bars": _bars()},
           "B": {"synergy": _syn(tc="OK"), "bars": _bars()}}
    p = si.build_payload(obs, now_ts=1.0)
    assert p["sources"]["tc"]["status"] == "OK"
    assert p["sources"]["tc"]["age_h"] == 0.7


def test_toutes_absentes_donne_missing():
    obs = {"A": {"synergy": _syn(tc="MISSING", tv="INVALID", macro="MISSING",
                                 news="MISSING", ai="MISSING", dxy="MISSING"),
                 "bars": _bars()}}
    p = si.build_payload(obs, now_ts=1.0)
    assert {e["status"] for e in p["sources"].values()} == {"MISSING"}


def test_ecriture_atomique_et_relecture(tmp_path):
    p = si.build_payload({"EURUSDm": {"synergy": _syn(), "bars": _bars()}}, now_ts=42.0)
    si.write_status(str(tmp_path), p)
    raw = json.loads((tmp_path / si.INDEX_NAME).read_text(encoding="utf-8"))
    assert raw["updated"] == 42 and raw["symbols"]["EURUSDm"]["bars_h1"] == "MISSING"
    assert not os.path.exists(str(tmp_path / (si.INDEX_NAME + ".tmp")))   # pas de résidu temporaire
    assert si.load_status(str(tmp_path))["sources"]["tc"]["status"] == "OK"
    assert si.load_status(str(tmp_path / "nulle_part")) == {}             # absent = vide, pas d'exception


def test_ecriture_ne_leve_jamais_sur_repertoire_absent(tmp_path):
    si.write_status(str(tmp_path / "inexistant"), {"updated": 1})         # ne doit pas lever
    si.write_status("", {"updated": 1})


def test_aucune_observation_donne_un_squelette_lisible():
    p = si.build_payload({}, now_ts=5.0)
    assert p["symbols"] == {}
    assert all(e["status"] == "MISSING" for e in p["sources"].values())
