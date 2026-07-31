"""Le juge de mesure a enfin un EFFET : regroupement réel, verdicts persistés, armement gouverné.

Ce que ces tests verrouillent (les trois morts constatées) :
  1. le juge DISTINGUE : paniers par brique+horizon, moteurs shadow purs à part ;
  2. le juge PERSISTE : GATE_VERDICTS.json atomique, relu tolérant (absent/cassé => TOUT ACTIF) ;
  3. le juge AGIT : une brique rétrogradée ne produit plus d'ordre — mais reste mesurée.
"""
import json
import os

import pytest

from orderflow.strategy import gate as gate_mod
from orderflow.strategy import gate_state as gs
from orderflow.strategy import runner
from orderflow.strategy.types import Setup


def _row(kind="FVG", tf="M15", scenario="A", tag="SHADOW démo — non prouvé", r=1.0,
         zone_id="Z", engine="main"):
    return {"kind": kind, "tf": tf, "scenario": scenario, "tag": tag, "zone_id": zone_id,
            "engine": engine, "result_r": r}


def _setup(kind="FVG", tf="M15", zone_id="BTCUSDm:M15:FVG:demand:1:2", scenario="A",
           direction="long"):
    return Setup(symbol="BTCUSDm", instrument_class="crypto", tf=tf, kind=kind, side="demand",
                 direction=direction, zone_id=zone_id, entry=100.0, sl=90.0, tp=110.0, rr=1.0,
                 atr=2.0, risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount",
                 fib_pos=0.3, swept=False, confirm_mode="order_flow", confirm_score=0.5,
                 meta={"scenario": scenario})


# ───────────────────────────── T2 : le juge DISTINGUE ─────────────────────────────

def test_regroupement_par_brique_et_par_horizon():
    """Le tag est identique pour 100 % du moteur principal : ce qui distingue, c'est kind+scénario
    et l'horizon. FVG|A en M15 et FVG|A en H1 sont DEUX populations, jamais un seul panier."""
    rows = [_row(r=-1.0), _row(r=1.0), _row(tf="H1", r=2.0),
            _row(kind="OB", scenario="B", r=0.5)]
    g = gs.group_by_brick(rows)
    assert g[("FVG|A", "intraday")] == [-1.0, 1.0]
    assert g[("FVG|A", "day")] == [2.0]
    assert g[("OB|B", "intraday")] == [0.5]


def test_scenario_deduit_du_zone_id_quand_la_colonne_manque():
    """Lignes anciennes : shadow->>'scenario' vide → repli sur le suffixe ':B', jamais une invention."""
    g = gs.group_by_brick([_row(scenario="", zone_id="BTCUSDm:M15:FVG:demand:1:2:B", r=1.0),
                           _row(scenario="", zone_id="BTCUSDm:M15:FVG:demand:1:2", r=1.0)])
    assert set(g) == {("FVG|B", "intraday"), ("FVG|A", "intraday")}


def test_moteurs_shadow_purs_ont_leurs_propres_paniers():
    """Un moteur JAMAIS armé ne doit ni sauver ni noircir le moteur qui trade réellement."""
    rows = [_row(r=1.0)] * 3 + [_row(tag=t, r=-1.0) for t in gs.SHADOW_ENGINE_TAGS]
    g = gs.group_by_brick(rows)
    assert g[("FVG|A", "intraday")] == [1.0, 1.0, 1.0]
    for tag in gs.SHADOW_ENGINE_TAGS:
        assert g[(f"{tag}:FVG|A", "intraday")] == [-1.0]
    assert len(g) == 1 + len(gs.SHADOW_ENGINE_TAGS)


def test_moteurs_executes_experimentaux_ont_leurs_propres_paniers():
    rows = [_row(r=1.0), _row(engine="h4_only_armed", r=-1.0),
            _row(kind="RANGE", engine="range_cours_armed", r=-1.0)]
    g = gs.group_by_brick(rows)
    assert g[("FVG|A", "intraday")] == [1.0]
    assert g[("H4_ONLY_ARMED:FVG|A", "intraday")] == [-1.0]
    assert g[("RANGE_COURS_ARMED:RANGE|A", "intraday")] == [-1.0]


def test_ligne_sans_resultat_mesure_est_ignoree_pas_comptee_zero():
    """Un trade non mesuré n'est PAS un trade à l'équilibre : on ne le compte pas du tout."""
    assert gs.group_by_brick([_row(r=None), _row(r="?"), _row(r=1.0)]) == {
        ("FVG|A", "intraday"): [1.0]}


# ───────────────────────────── verdicts : mesurer avant de retirer ─────────────────────────────

def test_verdict_echantillon_insuffisant_on_mesure_toujours():
    v = gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): [-1.0] * 23}, min_n=30)
    d = v["FVG|A@intraday"]
    assert d.enabled is True and d.n == 23 and "insuffisant" in d.reason   # aucun retrait a priori


def test_verdict_perdant_a_n_suffisant_retrograde_la_brique():
    outs = [-1.0] * 25 + [1.0] * 15                    # n=40, PF=0.6
    v = gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): outs}, min_n=30)
    assert v["FVG|A@intraday"].enabled is False


def test_un_horizon_perdant_ne_condamne_pas_un_horizon_porteur():
    v = gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): [-1.0] * 25 + [1.0] * 15,
                                      ("FVG|A", "swing"): [1.0] * 25 + [-1.0] * 15}, min_n=30)
    assert v["FVG|A@intraday"].enabled is False and v["FVG|A@swing"].enabled is True


# ───────────────────────────── T3 : persistance (contrat G1) ─────────────────────────────

def test_persistance_atomique_et_structure_du_contrat_g1(tmp_path):
    v = gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): [-1.0] * 23,
                                      ("OB|B", "swing"): [-1.0] * 25 + [1.0] * 15}, min_n=30)
    gs.write_verdicts(str(tmp_path), v, min_n=30, now_ts=1784600000.7)

    files = os.listdir(tmp_path)
    assert files == [gs.VERDICTS_NAME]                 # écriture atomique : aucun .tmp résiduel
    raw = json.loads((tmp_path / gs.VERDICTS_NAME).read_text(encoding="utf-8"))
    assert raw["updated"] == 1784600000 and raw["min_n"] == 30
    e = raw["verdicts"]["FVG|A@intraday"]
    assert set(e) == {"brique", "horizon", "n", "pf", "exp", "enabled", "reason", "restant"}
    assert e["brique"] == "FVG repli" and e["horizon"] == "intraday"
    assert e["n"] == 23 and e["restant"] == 7 and e["enabled"] is True
    assert raw["verdicts"]["OB|B@swing"]["enabled"] is False
    assert raw["verdicts"]["OB|B@swing"]["restant"] == 0          # n>=min_n → plus rien à attendre


def test_pf_infini_ecrit_sans_casser_le_json(tmp_path):
    """Aucune perte encaissée = PF « ∞ » : on écrit None plutôt qu'un `Infinity` illisible pour le
    bot — et surtout plutôt qu'un chiffre de rêve affiché comme une preuve."""
    v = gate_mod.gate_map_by_horizon({("FVG|A", "swing"): [1.0] * 35}, min_n=30)
    gs.write_verdicts(str(tmp_path), v, min_n=30)
    raw = json.loads((tmp_path / gs.VERDICTS_NAME).read_text(encoding="utf-8"))
    assert raw["verdicts"]["FVG|A@swing"]["pf"] is None
    assert raw["verdicts"]["FVG|A@swing"]["enabled"] is True


def test_lecture_toleranteure_absent_ou_casse_laisse_tout_actif(tmp_path):
    assert gs.load_verdicts(str(tmp_path)) == {}                  # fichier absent
    assert gs.load_verdicts("") == {}                             # pont non configuré
    (tmp_path / gs.VERDICTS_NAME).write_text("{ceci n'est pas du json", encoding="utf-8")
    assert gs.load_verdicts(str(tmp_path)) == {}                  # fichier tronqué/cassé
    # …et une information manquante ne bloque JAMAIS une brique.
    assert gs.brick_enabled(gs.load_verdicts(str(tmp_path)), "FVG", "A", "M15") is True
    (tmp_path / gs.VERDICTS_NAME).write_text('{"verdicts": 12}', encoding="utf-8")
    assert gs.load_verdicts(str(tmp_path)) == {}                  # structure inattendue


def test_brick_enabled_lit_la_bonne_cle(tmp_path):
    v = gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): [-1.0] * 25 + [1.0] * 15}, min_n=30)
    gs.write_verdicts(str(tmp_path), v, min_n=30)
    loaded = gs.load_verdicts(str(tmp_path))
    assert gs.brick_enabled(loaded, "FVG", "A", "M15") is False   # brique + horizon exacts
    assert gs.brick_enabled(loaded, "FVG", "A", "H4") is True     # autre horizon = autre population
    assert gs.brick_enabled(loaded, "FVG", "B", "M15") is True    # autre scénario = autre brique
    assert gs.brick_enabled(loaded, "OB", "A", "M15") is True     # jamais jugée = active


def test_mode_live_exige_une_preuve_sans_supprimer_la_mesure():
    verdicts = gs.build_payload(
        gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): [1.0] * 12}, min_n=30),
        min_n=30)
    assert gs.brick_enabled(
        verdicts, "FVG", "A", "M15", require_proof=True, min_n=30) is False
    assert gs.brick_enabled(
        verdicts, "FVG", "A", "M15", require_proof=False, min_n=30) is True
    assert gs.brick_enabled(
        {}, "OB", "A", "H4", require_proof=True, min_n=30) is False


def test_gate_live_distingue_le_moteur_experimental():
    verdicts = {
        "FVG|A@intraday": {"enabled": True, "n": 40},
        "H4_ONLY_ARMED:FVG|A@intraday": {"enabled": False, "n": 40},
    }
    assert gs.brick_enabled(
        verdicts, "FVG", "A", "M15", engine="main",
        require_proof=True, min_n=30) is True
    assert gs.brick_enabled(
        verdicts, "FVG", "A", "M15", engine="h4_only_armed",
        require_proof=True, min_n=30) is False


def test_changement_d_etat_annonce_avec_les_chiffres_et_la_phrase_honnete():
    old = gs.build_payload(gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): [1.0] * 5}, min_n=30))
    new = gs.build_payload(gate_mod.gate_map_by_horizon(
        {("FVG|A", "intraday"): [-1.0] * 25 + [1.0] * 15}, min_n=30), min_n=30)
    ch = gs.state_changes(old, new)
    assert [c["key"] for c in ch] == ["FVG|A@intraday"] and ch[0]["enabled"] is False
    msg = gs.format_changes(ch)
    assert "n=40" in msg and "PF 0.60" in msg and "espérance" in msg
    assert "continue d'être mesurée" in msg
    # Une brique qui reste dans le même état ne redéclenche AUCUN message (pas de rappel quotidien).
    assert gs.state_changes(new, new) == []
    # Première apparition ACTIVE = pas un événement ; première apparition RÉTROGRADÉE = événement.
    assert gs.state_changes({}, old) == []
    assert len(gs.state_changes({}, new)) == 1


# ───────────────────────────── T3 : EFFET à l'armement ─────────────────────────────

def test_brique_retrogradee_ne_produit_plus_d_ordre_mais_reste_mesuree(tmp_path):
    v = gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): [-1.0] * 25 + [1.0] * 15}, min_n=30)
    verdicts = gs.build_payload(v, min_n=30)
    perdante = _setup(kind="FVG", tf="M15")
    saine = _setup(kind="OB", tf="M15", zone_id="BTCUSDm:M15:OB:demand:1:2")
    candidats = [perdante, saine]

    armables = runner._gate_armable(candidats, verdicts, min_n=30)

    assert armables == [saine]                              # la rétrogradée sort du feed…
    assert candidats == [perdante, saine]                   # …mais reste cartographiée/persistée
    assert perdante.meta["gate_enabled"] is False
    assert perdante.meta["feed_selection"] == "gate_disabled"
    assert "RÉTROGRADÉE" in perdante.meta["gate_note"]
    assert "continue d'être mesurée" in perdante.meta["gate_note"]
    assert saine.meta["gate_enabled"] is True
    # Le feed EA ne voit QUE les armables : aucun ordre sur la brique rétrogradée.
    feed = runner._select_feed_setups(armables, {}, 0.0)
    assert [s.zone_id for s in feed] == [saine.zone_id]


def test_sans_verdict_connu_rien_n_est_retire():
    """Règle d'or : l'absence de mesure ne retire RIEN (le pont peut être vide au démarrage)."""
    setups = [_setup(), _setup(kind="OB", zone_id="Z2")]
    assert runner._gate_armable(setups, {}, min_n=30) == setups
    assert all(s.meta["gate_enabled"] is True for s in setups)


def test_sans_preuve_le_live_reste_ferme_mais_le_setup_reste_mesure():
    setup = _setup()
    candidats = [setup]
    assert runner._gate_armable(
        candidats, {}, min_n=30, require_proof=True) == []
    assert candidats == [setup]
    assert setup.meta["gate_enabled"] is False
    assert setup.meta["feed_selection"] == "gate_unproven"
    assert "0/30" in setup.meta["gate_note"]


# ───────────────────────────── T4 : la ligne du message d'étude ─────────────────────────────

def test_ligne_courte_du_message_detaille(tmp_path):
    v = gate_mod.gate_map_by_horizon({("FVG|A", "intraday"): [1.0, -1.0, 1.0]}, min_n=30)
    verdicts = gs.build_payload(v, min_n=30)
    note = gs.brick_note(verdicts, "FVG", "A", "M15", min_n=30)
    assert note.startswith("📏") and "3/30" in note and note.count("\n") == 0
    assert gs.brick_note(verdicts, "OB", "A", "M15") == ""     # jamais jugée → on ne dit rien

    from orderflow.strategy import notify as notify_mod
    s = _setup()
    s.meta["gate_note"] = note
    assert note in notify_mod.format_signal_detail(s)


# ───────────────────────────── T1/G2 : le drapeau GATE_NOW ─────────────────────────────

def test_drapeau_gate_now_consomme_une_seule_fois(tmp_path):
    d = tmp_path / gs.FLAG_SUBDIR
    d.mkdir()
    assert gs.consume_flag(str(tmp_path)) is False              # pas de demande
    (d / gs.FLAG_NAME).write_text("1784600000", encoding="utf-8")
    assert gs.consume_flag(str(tmp_path)) is True               # demande vue…
    assert not (d / gs.FLAG_NAME).exists()                      # …drapeau supprimé (contrat G2)
    assert gs.consume_flag(str(tmp_path)) is False              # et jamais rejouée


def test_drapeau_non_supprimable_ne_rejoue_pas_le_juge(tmp_path, monkeypatch):
    """Si la suppression échoue (droits/verrou), le juge ne doit PAS tourner à chaque cycle :
    il faudra un drapeau PLUS RÉCENT pour rejouer."""
    d = tmp_path / gs.FLAG_SUBDIR
    d.mkdir()
    flag = d / gs.FLAG_NAME
    flag.write_text("1", encoding="utf-8")
    monkeypatch.setattr(gs.os, "remove", lambda p: (_ for _ in ()).throw(OSError("verrou")))
    assert gs.consume_flag(str(tmp_path)) is True
    assert gs.consume_flag(str(tmp_path)) is False              # même drapeau → pas de rejeu
    os.utime(flag, (2e9, 2e9))                                  # drapeau réécrit (plus récent)
    assert gs.consume_flag(str(tmp_path)) is True


# ───────────────────────────── T1 : le juge TOURNE (bout en bout) ─────────────────────────────

class _FakeStorage:
    """Postgres simulé : juste ce que le juge lui demande."""

    def __init__(self, by_brick, pool=True, schema_ok=True):
        self.pool, self.schema_ok, self._by_brick = pool, schema_ok, by_brick

    async def resolved_outcomes_by_brick(self, days=90):
        return dict(self._by_brick)

    async def stop_audit_rows(self, days=90):
        return []

    async def regime_shadow_stats(self, hours=48):
        return {"hours": hours, "engines": {}, "pending": {}}


def test_le_juge_ecrit_ses_verdicts_et_annonce_le_changement(tmp_path, monkeypatch):
    import asyncio
    envois = []
    monkeypatch.setattr(runner.notify_mod, "send", lambda t, **k: _async(envois.append(t)))
    st = _FakeStorage({("FVG|A", "intraday"): [-1.0] * 25 + [1.0] * 15,
                       ("OB|A", "swing"): [1.0] * 5})
    asyncio.run(runner._run_gate(st, str(tmp_path), 30))

    verdicts = gs.load_verdicts(str(tmp_path))
    assert verdicts["FVG|A@intraday"]["enabled"] is False       # mesuré perdant → rétrogradé
    assert verdicts["OB|A@swing"]["enabled"] is True            # n=5 → on mesure encore
    assert len(envois) == 1 and "RÉTROGRADÉE" in envois[0]
    # Le juge repassé sans changement d'état ne réannonce RIEN.
    asyncio.run(runner._run_gate(st, str(tmp_path), 30))
    assert len(envois) == 1
    # …et l'armement obéit immédiatement (cache invalidé par le juge).
    monkeypatch.setattr(runner.settings, "crypto_bridge_dir", str(tmp_path))
    runner._gate_cache["ts"] = 0.0
    assert runner._gate_armable([_setup(kind="FVG", tf="M15")], runner._verdicts(), 30) == []
    runner._gate_cache["ts"], runner._gate_cache["data"] = 0.0, {}


def test_postgres_indisponible_ne_reecrit_pas_les_verdicts(tmp_path):
    """Une panne n'est pas une mesure : on ne remet pas en service une brique perdante par défaut."""
    import asyncio
    asyncio.run(runner._run_gate(_FakeStorage({("FVG|A", "intraday"): [-1.0] * 40}), str(tmp_path), 30))
    avant = gs.load_verdicts(str(tmp_path))
    assert avant["FVG|A@intraday"]["enabled"] is False
    asyncio.run(runner._run_gate(_FakeStorage({}, pool=None), str(tmp_path), 30))
    assert gs.load_verdicts(str(tmp_path)) == avant             # fichier intact


async def _async(value=None):
    return value


# ───────────────────────────── réglages ─────────────────────────────

def test_reglages_du_juge_actifs_par_defaut_et_bornes_par_le_bot():
    from orderflow.config import settings
    assert settings.strategy_gate_hour_utc == 6 and settings.strategy_gate_min_n == 30
    # Le juge ne dépend PLUS de l'heure du digest (restée à -1 sur le VPS = jamais).
    assert settings.strategy_digest_hour_utc == -1
    assert runner._gate_settings() == {"hour": 6, "min_n": 30}


@pytest.mark.parametrize("raw,attendu", [
    ({"strategy_gate_hour_utc": 23, "strategy_gate_min_n": 200}, {"hour": 23, "min_n": 200}),
    ({"strategy_gate_hour_utc": -1, "strategy_gate_min_n": 10}, {"hour": -1, "min_n": 10}),
    ({"strategy_gate_hour_utc": 99, "strategy_gate_min_n": 3}, {"hour": 6, "min_n": 30}),
    ({"strategy_gate_hour_utc": True, "strategy_gate_min_n": "30"}, {"hour": 6, "min_n": 30}),
])
def test_overrides_du_bot_bornes_strictes(tmp_path, monkeypatch, raw, attendu):
    from orderflow.config import settings
    (tmp_path / "tg_bridge").mkdir()
    (tmp_path / "tg_bridge" / "BRAIN_OVERRIDES.json").write_text(json.dumps(raw), encoding="utf-8")
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    runner._brain_ov_cache["ts"] = 0.0
    try:
        assert runner._gate_settings() == attendu
    finally:
        runner._brain_ov_cache["ts"] = 0.0
        runner._brain_ov_cache["data"] = {}
