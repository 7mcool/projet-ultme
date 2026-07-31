"""⚖️ Le juge de la mesure côté bot : lecture du fichier de verdicts (contrat G1), rendu de la
vue, convocation à la demande (contrat G2) et bornes des deux réglages (contrat G3).

Tests PURS (aucun import aiogram) : tout ce qui lit/décide/rend vit dans bot/gate_view.py ;
les handlers ne font qu'afficher. Aucun test n'écrit dans les vrais dossiers du pont.
"""
import json

import pytest

from bot import gate_view, modules_report, overrides, settings_ui

NOW = 1784600000.0

FULL = {
    "updated": int(NOW) - 7200,                    # jugé il y a 2 h
    "min_n": 30,
    "verdicts": {
        # en mesure, presque au bout (avancement 23/30)
        "FVG|A@intraday": {"brique": "FVG repli", "horizon": "intraday", "n": 23, "pf": 0.94,
                           "exp": -0.043, "enabled": True,
                           "reason": "échantillon insuffisant (n=23<30)", "restant": 7},
        # jugé et rétrogradé (n au-delà du seuil)
        "OB|B@day": {"brique": "Order Block cassure", "horizon": "day", "n": 41, "pf": 0.82,
                     "exp": -0.11, "enabled": False,
                     "reason": "mesuré perdant (PF=0.82) — passe en shadow", "restant": 0},
        # jugé et valide
        "OB|A@swing": {"brique": "Order Block repli", "horizon": "swing", "n": 55, "pf": 1.34,
                       "exp": 0.09, "enabled": True, "reason": "mesuré porteur", "restant": 0},
        # tout début de procès
        "FVG|B@swing": {"brique": "FVG cassure", "horizon": "swing", "n": 3, "pf": 1.5,
                        "exp": 0.2, "enabled": True, "reason": "", "restant": 27},
        # moteur shadow pur : mesuré, jamais armé
        "RANGE_SHADOW|A@day": {"brique": "Moteur RANGE", "horizon": "day", "n": 31, "pf": 1.2,
                               "exp": 0.05, "enabled": True, "reason": "", "restant": 0},
        # horizon D1 = shadow pur lui aussi
        "OB|A@longterm": {"brique": "Order Block D1", "horizon": "longterm", "n": 12,
                          "pf": 1.1, "exp": 0.03, "enabled": True, "reason": "", "restant": 18},
    },
}


@pytest.fixture
def bridge(tmp_path, monkeypatch):
    """Les DEUX dossiers du pont redirigés : lecture (mt5_files_dir) et écriture (mt5_cmd_dir)."""
    read_dir = tmp_path / "common"
    write_dir = tmp_path / "cmd"
    read_dir.mkdir()
    write_dir.mkdir()
    monkeypatch.setattr(gate_view.settings, "mt5_files_dir", str(read_dir))
    monkeypatch.setattr(gate_view.settings, "mt5_cmd_dir", str(write_dir))
    return read_dir, write_dir


def _write(bridge, payload) -> None:
    read_dir, _ = bridge
    text = payload if isinstance(payload, str) else json.dumps(payload)
    (read_dir / gate_view.FILENAME).write_text(text, encoding="utf-8")


def _write_health(bridge, text: str) -> None:
    read_dir, _ = bridge
    (read_dir / gate_view.HEALTH_FILENAME).write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- lecture tolérante

def test_fichier_absent_ne_leve_pas(bridge):
    assert gate_view.load() == {}
    assert gate_view.rows() == []
    assert gate_view.updated_ts() == 0


def test_json_casse_ne_leve_pas(bridge):
    _write(bridge, '{"updated": 178460, "verdicts": {"FVG|A@sw')
    assert gate_view.load() == {}
    assert gate_view.rows() == []


def test_formes_inattendues_ecartees_sans_casser_le_reste(bridge):
    _write(bridge, json.dumps([1, 2, 3]))
    assert gate_view.load() == {}
    _write(bridge, json.dumps({"updated": 5, "min_n": 30, "verdicts": "pas-un-dict"}))
    data = gate_view.load()
    assert data["verdicts"] == {} and data["updated"] == 5
    # une entrée cassée est écartée, les bonnes restent — jamais de ligne devinée
    _write(bridge, json.dumps({"updated": 5, "min_n": 30, "verdicts": {
        "FVG|A@swing": "cassé",
        "OB|A@swing": {"n": 4, "pf": None, "exp": None, "enabled": True},
    }}))
    assert set(gate_view.load()["verdicts"]) == {"OB|A@swing"}


def test_lecture_complete_normalise_chaque_champ(bridge):
    _write(bridge, FULL)
    data = gate_view.load()
    assert data["updated"] == int(NOW) - 7200
    assert data["min_n"] == 30
    assert len(data["verdicts"]) == 6
    row = data["verdicts"]["FVG|A@intraday"]
    assert (row["kind"], row["scenario"], row["horizon"]) == ("FVG", "A", "intraday")
    assert (row["n"], row["pf"], row["exp"], row["enabled"], row["restant"]) == \
        (23, 0.94, -0.043, True, 7)
    assert row["min_n"] == 30


def test_min_n_absent_ou_absurde_retombe_sur_le_defaut(bridge):
    _write(bridge, {"updated": 1, "verdicts": {"OB|A@swing": {"n": 5}}})
    assert gate_view.load()["min_n"] == gate_view.DEFAULT_MIN_N
    _write(bridge, {"updated": 1, "min_n": 0, "verdicts": {"OB|A@swing": {"n": 5}}})
    assert gate_view.load()["min_n"] == gate_view.DEFAULT_MIN_N


def test_split_key_tolerant():
    assert gate_view.split_key("FVG|A@intraday") == ("FVG", "A", "intraday")
    assert gate_view.split_key("OB|B") == ("OB", "B", "")
    assert gate_view.split_key("bizarre") == ("bizarre", "", "")
    assert gate_view.split_key(None) == ("", "", "")


def test_chiffres_illisibles_deviennent_absents_pas_zero(bridge):
    _write(bridge, {"updated": 1, "min_n": 30, "verdicts": {
        "OB|A@swing": {"n": "douze", "pf": "NaN", "exp": "?", "enabled": True}}})
    row = gate_view.load()["verdicts"]["OB|A@swing"]
    assert row["n"] == 0 and row["pf"] is None and row["exp"] is None
    assert "PF non calculé" in gate_view.stats_fr(row)
    assert "espérance" not in gate_view.stats_fr(row)


# ---------------------------------------------------------------- tri / comptes / rendu

def test_tri_du_plus_avance_au_moins_avance(bridge):
    _write(bridge, FULL)
    keys = [r["key"] for r in gate_view.rows()]
    assert keys == ["OB|A@swing", "OB|B@day", "RANGE_SHADOW|A@day",
                    "FVG|A@intraday", "OB|A@longterm", "FVG|B@swing"]


def test_une_ligne_par_panier_et_aucune_invention(bridge):
    _write(bridge, FULL)
    out = gate_view.render_verdicts(now=NOW)
    assert out.count("• ") == 6                       # exactement les 6 paniers du fichier
    assert out.count("→ ") == 6
    for label in ("FVG repli", "Order Block cassure", "Order Block repli", "Moteur RANGE"):
        assert label in out
    assert "23/30 résolus · PF 0.94 · espérance -0.043 R" in out
    assert "41/30 résolus · PF 0.82 · espérance -0.110 R" in out
    assert "il y a 2 h" in out


def test_verdicts_en_francais_et_distance_au_jugement(bridge):
    _write(bridge, FULL)
    out = gate_view.render_verdicts(now=NOW)
    assert "EN MESURE : encore 7 trades avant le verdict" in out
    assert "EN MESURE : encore 27 trades avant le verdict" in out
    assert "RÉTROGRADÉ : ne pilote plus d'ordre, la mesure continue" in out
    assert "VALIDE : la brique garde le droit de piloter un ordre" in out


def test_runtime_normal_demo_est_affiche_sans_ambiguite(bridge):
    _write(bridge, FULL)
    _write_health(
        bridge,
        "ts=1784600000|zone_live=1|proof_required=0|h4_arm=0|range_arm=0|scenario_b_arm=0\n",
    )
    out = gate_view.render_verdicts(now=NOW)
    assert "Exécution Zone : ACTIVE sur le compte démo" in out
    assert "autorisées en démo, sauf famille déjà rétrogradée" in out
    assert "peut piloter un ordre démo pendant la mesure" in out
    assert "H4 Shadow · Range Shadow · cassure B Shadow" in out


def test_runtime_preuve_obligatoire_est_affiche(bridge):
    _write(bridge, FULL)
    _write_health(bridge, "ts=1784600000|zone_live=0|proof_required=1\n")
    out = gate_view.render_verdicts(now=NOW)
    assert "Exécution Zone : ARRÊTÉE, Shadow continue" in out
    assert "aucun ordre avant le verdict" in out


def test_runtime_perime_ne_se_presente_jamais_comme_actuel(bridge):
    _write(bridge, FULL)
    _write_health(bridge, "ts=1784599000|zone_live=1|proof_required=0\n")
    out = gate_view.render_verdicts(now=NOW)
    assert "ÉTAT INCONNU" in out
    assert "ACTIVE sur le compte démo" not in out


def test_horizons_dits_en_clair(bridge):
    _write(bridge, FULL)
    out = gate_view.render_verdicts(now=NOW)
    for label in gate_view.HORIZON_FR.values():
        assert label in out


def test_un_seul_trade_restant_se_dit_au_singulier():
    row = {"n": 29, "min_n": 30, "restant": 1, "enabled": True}
    assert gate_view.verdict_fr(row) == "EN MESURE : encore 1 trade avant le verdict"


def test_restant_absent_est_deduit_du_seuil():
    assert gate_view.remaining({"n": 10, "min_n": 30, "restant": None}) == 20
    assert gate_view.remaining({"n": 40, "min_n": 30, "restant": None}) == 0
    assert gate_view.remaining({"n": 10, "min_n": 30, "restant": 7}) == 7   # le cerveau fait foi


def test_un_panier_shadow_ne_se_dit_jamais_armé():
    """« VALIDE : garde le droit de piloter » serait un mensonge pour un moteur shadow pur."""
    porteur = {"kind": "RANGE_SHADOW", "horizon": "day", "n": 40, "min_n": 30, "restant": 0,
               "enabled": True}
    assert "ne pilote aucun ordre" in gate_view.verdict_fr(porteur)
    assert "droit de piloter" not in gate_view.verdict_fr(porteur)
    perdant = dict(porteur, enabled=False)
    assert "ne pilotait déjà aucun ordre" in gate_view.verdict_fr(perdant)


def test_les_moteurs_shadow_purs_sont_regroupes_a_part(bridge):
    _write(bridge, FULL)
    out = gate_view.render_verdicts(now=NOW)
    head = out.index(gate_view._SHADOW_TITLE)
    assert "Moteur RANGE" in out[head:] and "Order Block D1" in out[head:]
    # les paniers armés restent AVANT le titre shadow : on ne lit jamais « validé » = « armé »
    assert "FVG repli" in out[:head] and "Order Block cassure" in out[:head]
    assert "ne pilotent AUCUN ordre" in out


def test_shadow_detecte_par_le_nom_ou_par_l_horizon():
    assert gate_view.is_shadow({"kind": "RANGE_SHADOW", "horizon": "day"}) is True
    assert gate_view.is_shadow({"kind": "AUTRE_SHADOW", "horizon": "day"}) is True
    assert gate_view.is_shadow({"kind": "OB", "horizon": "longterm"}) is True
    assert gate_view.is_shadow({"kind": "OB", "horizon": "swing"}) is False


def test_rendu_aere_entre_les_lignes(bridge):
    _write(bridge, FULL)
    out = gate_view.render_verdicts(now=NOW)
    idx = out.index(gate_view._TITLE)
    assert out[idx:].split("\n", 1)[1].startswith("\n")      # ligne vide après le titre
    assert "\n\n• " in out                                    # entrées séparées par du vide


def test_fichier_absent_le_dit_honnetement(bridge):
    out = gate_view.render_verdicts(now=NOW)
    assert "Le juge n'a pas encore rendu de verdict" in out
    assert "chaque matin" in out and "à la demande" in out
    assert "• " not in out                                    # aucune ligne inventée


def test_fichier_present_mais_vide_le_dit_aussi(bridge):
    _write(bridge, {"updated": int(NOW) - 60, "min_n": 30, "verdicts": {}})
    out = gate_view.render_verdicts(now=NOW)
    assert "Le juge n'a pas encore rendu de verdict" in out
    assert "aucun panier n'a encore de trade résolu" in out


def test_seuls_des_shadows_le_dit_sans_mentir(bridge):
    _write(bridge, {"updated": int(NOW), "min_n": 30, "verdicts": {
        "RANGE_SHADOW|A@day": {"brique": "Moteur RANGE", "n": 5, "pf": 1.0, "exp": 0.0,
                               "enabled": True}}})
    out = gate_view.render_verdicts(now=NOW)
    assert "aucun panier armé n'a encore de trade résolu" in out
    assert "Moteur RANGE" in out


def test_cle_et_libelle_prefixes_du_cerveau_sont_lisibles(bridge):
    """Le cerveau préfixe les paniers shadow (« RANGE_SHADOW:OB|A@day ») : la vue le traduit
    et le range du bon côté, sans jamais perdre l'information."""
    _write(bridge, {"updated": int(NOW), "min_n": 30, "verdicts": {
        "RANGE_SHADOW:OB|A@day": {"brique": "RANGE_SHADOW OB repli", "horizon": "day",
                                  "n": 33, "pf": 1.1, "exp": 0.02, "enabled": True,
                                  "reason": "", "restant": 0},
        "V1_CHOCH_SHADOW:OB|B@swing": {"horizon": "swing", "n": 9, "pf": 0.9, "exp": -0.02,
                                       "enabled": True, "reason": "", "restant": 21},
    }})
    out = gate_view.render_verdicts(now=NOW)
    assert "Moteur RANGE (retour à la moyenne) · OB repli" in out
    assert "Ancienne v1 (CHoCH H4 + sweep) · Order Block · cassure confirmée (entrée stop)" in out
    head = out.index(gate_view._SHADOW_TITLE)
    assert "aucun panier armé n'a encore de trade résolu" in out[:head]
    assert out[head:].count("• ") == 2
    assert "ne pilote aucun ordre" in out                 # jamais présenté comme armé


def test_libelle_reconstruit_quand_le_cerveau_n_en_donne_pas(bridge):
    _write(bridge, {"updated": 1, "min_n": 30, "verdicts": {
        "FVG|B@swing": {"n": 2, "pf": 1.0, "exp": 0.0, "enabled": True}}})
    out = gate_view.render_verdicts(now=NOW)
    assert "FVG (déséquilibre) · cassure confirmée (entrée stop)" in out


def test_ages_lisibles():
    assert gate_view.human_since(0) == ""
    assert gate_view.human_since(NOW - 10, NOW) == "à l'instant"
    assert gate_view.human_since(NOW - 600, NOW) == "il y a 10 min"
    assert gate_view.human_since(NOW - 3 * 3600, NOW) == "il y a 3 h"
    assert gate_view.human_since(NOW - 3 * 86400, NOW) == "il y a 3 j"


def test_resume_une_ligne(bridge):
    assert "n'a pas encore tourné" in gate_view.summary_line()
    _write(bridge, FULL)
    line = gate_view.summary_line(now=NOW)
    assert "6 panier(s)" in line and "1 rétrogradé(s)" in line and "il y a 2 h" in line


# ---------------------------------------------------------------- intégration 🧪 Modules

def _snap():
    return {"days": 90, "engines": [], "variants": [], "confluences": [], "gate": []}


def test_la_vue_modules_porte_les_verdicts(bridge):
    _write(bridge, FULL)
    out = modules_report.render_modules(_snap())
    assert gate_view._TITLE in out
    assert "FVG repli" in out and "encore 7 trades" in out
    assert gate_view._SHADOW_TITLE in out
    idx = out.index(gate_view._TITLE)
    assert out[:idx].endswith("\n\n")                        # section aérée comme les autres


def test_la_vue_modules_tient_sans_fichier(bridge):
    out = modules_report.render_modules(_snap())
    assert "Le juge n'a pas encore rendu de verdict" in out
    assert "n≥30 requis" in out                              # seuil par défaut, pas d'invention


def test_la_vue_modules_annonce_le_seuil_reellement_applique(bridge):
    """Le seuil est réglable : le texte doit dire CELUI-LÀ, pas un « 30 » gravé."""
    _write(bridge, {"updated": int(NOW), "min_n": 50, "verdicts": {
        "OB|A@swing": {"brique": "Order Block repli", "n": 12, "pf": 1.0, "exp": 0.0,
                       "enabled": True}}})
    out = modules_report.render_modules(_snap())
    assert "n≥50 requis" in out and "n≥30" not in out
    assert "12/50 résolus" in out
    assert "encore 38 trades avant le verdict" in out


# ---------------------------------------------------------------- convocation (contrat G2)

def test_le_drapeau_est_ecrit_avec_l_epoch(bridge):
    _, write_dir = bridge
    ok, msg = gate_view.request_gate_now(now=NOW)
    assert ok is True
    assert "demande envoyée" in msg.lower()
    assert "le verdict tombe dans la minute" in msg.lower()
    flag = write_dir / gate_view.FLAG_FILENAME
    assert flag.read_text(encoding="ascii").strip() == str(int(NOW))
    assert not (write_dir / (gate_view.FLAG_FILENAME + ".tmp")).exists()   # écriture atomique


def test_le_drapeau_est_reecrit_sans_erreur(bridge):
    _, write_dir = bridge
    gate_view.request_gate_now(now=NOW)
    ok, _ = gate_view.request_gate_now(now=NOW + 120)
    assert ok is True
    assert (write_dir / gate_view.FLAG_FILENAME).read_text(encoding="ascii").strip() == \
        str(int(NOW + 120))


def test_dossier_inaccessible_ne_leve_jamais(tmp_path, monkeypatch):
    monkeypatch.setattr(gate_view.settings, "mt5_cmd_dir", str(tmp_path / "absent"))
    ok, msg = gate_view.request_gate_now(now=NOW)
    assert ok is False
    assert "Rien n'a été demandé" in msg
    assert not (tmp_path / "absent").exists()


def test_le_chemin_du_drapeau_est_dans_la_zone_inscriptible(bridge):
    _, write_dir = bridge
    assert gate_view.flag_path() == str(write_dir / gate_view.FLAG_FILENAME)
    assert gate_view.path() == str(bridge[0] / gate_view.FILENAME)


# ---------------------------------------------------------------- réglages (contrat G3)

@pytest.fixture
def stores(tmp_path, monkeypatch):
    monkeypatch.setattr(overrides, "_BOT_PATH", str(tmp_path / "bot_overrides.json"))
    monkeypatch.setattr(overrides, "_brain_path", lambda: str(tmp_path / "BRAIN_OVERRIDES.json"))
    return tmp_path


def test_bornes_du_contrat():
    assert overrides.BRAIN_BOUNDS["strategy_gate_hour_utc"] == (-1, 23)
    assert overrides.BRAIN_BOUNDS["strategy_gate_min_n"] == (10, 200)
    assert settings_ui.default_of("strategy_gate_hour_utc") == 6
    assert settings_ui.default_of("strategy_gate_min_n") == 30


@pytest.mark.parametrize("key,raw,expected", [
    ("strategy_gate_hour_utc", "-1", -1),
    ("strategy_gate_hour_utc", "0", 0),
    ("strategy_gate_hour_utc", "6", 6),
    ("strategy_gate_hour_utc", " 23 ", 23),
    ("strategy_gate_min_n", "10", 10),
    ("strategy_gate_min_n", "200", 200),
    ("strategy_gate_min_n", "30", 30),
])
def test_valeurs_acceptees(key, raw, expected):
    assert settings_ui.parse(key, raw) == expected


@pytest.mark.parametrize("key,raw", [
    ("strategy_gate_hour_utc", "-2"),
    ("strategy_gate_hour_utc", "24"),
    ("strategy_gate_hour_utc", "6.5"),
    ("strategy_gate_hour_utc", "matin"),
    ("strategy_gate_hour_utc", ""),
    ("strategy_gate_min_n", "9"),
    ("strategy_gate_min_n", "201"),
    ("strategy_gate_min_n", "30.5"),
    ("strategy_gate_min_n", "beaucoup"),
])
def test_valeurs_refusees(key, raw):
    with pytest.raises(ValueError):
        settings_ui.parse(key, raw)


def test_les_bornes_sont_dites_et_le_sens_de_moins_un_aussi():
    label = settings_ui.bounds_label("strategy_gate_hour_utc")
    assert "entre -1 et 23" in label and "à la demande" in label
    assert settings_ui.bounds_label("strategy_gate_min_n") == \
        "un nombre entier entre 10 et 200"


def test_ecriture_dans_le_fichier_du_cerveau(stores):
    settings_ui.set_from_text("strategy_gate_hour_utc", "22")
    settings_ui.set_from_text("strategy_gate_min_n", "50")
    raw = json.loads((stores / "BRAIN_OVERRIDES.json").read_text(encoding="utf-8"))
    assert raw["strategy_gate_hour_utc"] == 22 and raw["strategy_gate_min_n"] == 50
    assert settings_ui.current("strategy_gate_hour_utc") == 22
    assert settings_ui.current("strategy_gate_min_n") == 50


def test_valeur_refusee_n_ecrit_rien(stores):
    settings_ui.set_from_text("strategy_gate_min_n", "50")
    with pytest.raises(ValueError):
        settings_ui.set_from_text("strategy_gate_min_n", "999")
    assert settings_ui.current("strategy_gate_min_n") == 50


def test_valeur_cassee_dans_le_fichier_montre_le_defaut(stores):
    (stores / "BRAIN_OVERRIDES.json").write_text('{"strategy_gate_hour_utc": 99}',
                                                 encoding="utf-8")
    assert settings_ui.current("strategy_gate_hour_utc") == 6


def test_l_heure_s_affiche_en_clair(stores):
    assert settings_ui.format_value("strategy_gate_hour_utc") == "6 — passage à 06:20 UTC"
    settings_ui.set_from_text("strategy_gate_hour_utc", "-1")
    assert settings_ui.format_value("strategy_gate_hour_utc") == \
        "-1 — jamais tout seul (à la demande)"


def test_l_ecran_du_juge_dit_tout(stores):
    txt = settings_ui.render_group("gate")
    for key in ("strategy_gate_hour_utc", "strategy_gate_min_n"):
        spec = settings_ui.SPECS[key]
        assert spec.label in txt and spec.effect in txt
        assert settings_ui.bounds_label(key) in txt
        assert settings_ui.format_value(key) in txt
    assert "Saisir ma valeur" in txt
    assert "rétrogradé" in txt and "en mesure" in txt
