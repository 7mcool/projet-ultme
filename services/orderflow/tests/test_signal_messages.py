"""DEUX messages par signal (contrat K2) : un COURT qui porte le clavier, un DÉTAILLÉ structuré.

Ce que ces tests protègent : la lisibilité EXIGÉE par l'utilisateur (une info par ligne dans le court,
des sections séparées par une ligne vide dans le détail) et l'exactitude des prix (plus de troncature).
"""
import re

from orderflow.strategy import notify
from orderflow.strategy.types import Setup


def _setup(**over):
    meta = {
        "score100": 82, "stars": 3, "digits": 2, "order_kind": "limit",
        "cur_price": 118900.5, "dist_atr": 0.8, "status": "APPROCHE",
        "horizon": "swing", "horizon_label": "📅 swing (~2 jours)",
        "adr": 1500.0, "adr_tp_ok": True, "pd_range_fib": 0.28,
        "pivots": {"PP": 118500.0, "R1": 119800.0, "R2": 121000.0, "R3": 122500.0,
                   "S1": 117200.0, "S2": 116000.0, "S3": 114500.0},
        "pivots_period": "pivots de la semaine du 13/07",
        "pp": {"pp": 118500.0, "side": "above", "aligned": True},
        "tp_scenarios": [{"name": "TP1", "price": 119800.0, "kind": "R1", "r": 1.3},
                         {"name": "TP2", "price": 121000.0, "kind": "R2", "r": 2.2}],
        "session_course": {"tag": "prime", "label": "08h-12h — plage privilégiée par les cours"},
        "fusion": {"count": 1, "labels": ["OTE ✅ (entrée optimale 62–79 %)"]},
        "liquidity": {"pools": 2, "side": "equal_highs_above", "nearest": 120500.0},
        "shadow": {"killzone": "london_kz", "session": "london"},
        "source_status": {"tc": {"status": "OK", "age_h": 1.0}},
        "news": {"label": "🔴 news HIGH USD dans 40min"},
    }
    meta.update(over.pop("meta", {}))
    base = dict(symbol="BTCUSDm", instrument_class="crypto", tf="H4", kind="OB", side="demand",
                direction="long", zone_id="BTCUSDm:H4:OB:demand:118234.56:117000.12",
                entry=118234.56, sl=117000.12, tp=119468.99, rr=1.0, atr=800.0, risk_pct=1.0,
                bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.28, swept=True,
                confirm_mode="order_flow", confirm_score=0.8, meta=meta)
    base.update(over)
    return Setup(**base)


# --- MESSAGE COURT ------------------------------------------------------------------------------

def test_court_contient_toutes_les_lignes_demandees():
    m = notify.format_signal_court(_setup())
    assert re.search(r"\d{2}/\d{2} \d{2}:\d{2}", m)                 # date/heure locale
    lignes = m.splitlines()
    assert "📈 <b>BTCUSDm</b>" in lignes                             # actif seul sur sa ligne
    assert "🟢 ACHAT (long)" in lignes
    # LOT 4 : le message court dit désormais QUEL scénario il décrit (repli limite / cassure stop).
    assert "💰 Entrée : <b>118234.56</b> — ordre limite (repli sur la zone)" in lignes
    assert "🛑 Stop : <b>117000.12</b>" in lignes
    assert "🎯 TP1 : 119800.00 (R1)" in lignes
    assert "🎯 TP2 : 121000.00 (R2)" in lignes
    assert any(l.startswith("⚖️ Risque/Rendement") for l in lignes)
    assert any(l.startswith("🔥") and "82/100" in l for l in lignes)
    # 23/07 : les étoiles ont été REMPLACÉES par la qualité MESURÉE (elles ne prédisaient pas
    # l'issue). Ce test suivait encore l'ancien contrat — il suit désormais le nouveau, et la
    # ligne dit POURQUOI (les facteurs mesurés présents), pas juste une note.
    assert "✅ Qualité mesurée : BONNE — segment mesuré gagnant (2/3) · confirmé + Order Block" in lignes
    assert "📅 swing (~2 jours) · H4" in lignes                      # horizon + UT (icône non doublée)
    assert "🌍 Biais Jour haussier ✅ · 4h haussier" in lignes       # ✅ car D1 aligné


def test_court_bandes_de_score():
    for score, pastille in ((95, "🟢"), (80, "🟡"), (65, "🟠"), (30, "🔴")):
        m = notify.format_signal_court(_setup(meta={"score100": score}))
        ligne = [l for l in m.splitlines() if l.startswith("🔥")][0]
        assert pastille in ligne and f"{score}/100" in ligne


def test_court_dit_quand_il_ny_a_pas_de_deuxieme_palier():
    m = notify.format_signal_court(_setup(meta={
        "tp_scenarios": [{"name": "TP1", "price": 119800.0, "kind": "R1", "r": 1.3}]}))
    assert "🎯 TP2 : aucun palier au-delà" in m.splitlines()


def test_court_naffiche_jamais_detoile():
    """CONTRAT DU 23/07 (décision utilisateur) : les étoiles sont RETIRÉES de l'affichage — mesuré,
    elles ne prédisent pas l'issue (4-5⭐ = les PIRES segments), elles perturbaient l'analyse.

    Ce test est un VERROU, pas une formalité : la note continue d'être calculée et persistée
    (annotation shadow, pour re-calibrer un jour), donc rien n'empêche un futur refactor de la
    remettre à l'écran par inadvertance. Vérifié pour stars=0 comme pour stars=5 : aucune étoile,
    aucune notation « /5 » — c'est la qualité MESURÉE qui parle."""
    for n in (0, 3, 5):
        m = notify.format_signal_court(_setup(meta={"stars": n}))
        assert "⭐" not in m and "/5" not in m and "étoile" not in m, n
        assert "Qualité mesurée" in m, n


def test_court_biais_non_aligne_na_pas_la_coche():
    m = notify.format_signal_court(_setup(bias_d1="short"))
    assert "🌍 Biais Jour baissier · 4h haussier" in m.splitlines()


def test_court_reste_court():
    """Il doit tenir sur un écran de téléphone : c'est LE message qui porte les boutons."""
    m = notify.format_signal_court(_setup())
    assert len(m.splitlines()) <= 20 and len(m) < 700


# --- MESSAGE DÉTAILLÉ ---------------------------------------------------------------------------

_SECTIONS = ("LE PLAN", "LES PALIERS", "LES CONFLUENCES", "LE CONTEXTE", "EN MESURE")


def test_detail_a_ses_cinq_sections_separees_par_une_ligne_vide():
    m = notify.format_signal_detail(_setup())
    for titre in _SECTIONS:
        assert f"<b>{titre}</b>" in m
    # chaque titre de section est précédé d'une ligne VIDE (aération demandée)
    lignes = m.splitlines()
    for titre in _SECTIONS:
        i = lignes.index(f"<b>{titre}</b>")
        assert i > 0 and lignes[i - 1] == "", titre
    # l'ordre des sections est celui du dossier : plan → paliers → confluences → contexte → mesure
    positions = [m.index(f"<b>{t}</b>") for t in _SECTIONS]
    assert positions == sorted(positions)


def test_detail_porte_le_plan_les_paliers_et_le_contexte():
    m = notify.format_signal_detail(_setup())
    assert "💰 Entrée : <b>118234.56</b>" in m and "🛑 Stop : <b>117000.12</b>" in m
    assert "TP1</b> : 119800.00 (résistance R1)" in m
    assert "pivots de la semaine du 13/07" in m                     # période ET validité des pivots
    assert "🧭 Prix au-dessus du PP" in m and "ACHATS vers R1/R2" in m
    assert "OTE" in m and "Liquidité" in m and "session Londres" in m
    assert "🕐 Séance : 08h-12h" in m
    assert "Sources externes" in m and "TC OK" in m
    assert "En mesure" in m


def test_detail_ne_met_la_legende_quune_fois():
    m = notify.format_signal_detail(_setup())
    assert m.count("repères de lecture") == 1


def test_detail_ligne_robot_seulement_si_le_robot_a_lordre():
    assert "🤖 OMNI a aussi un ordre" in notify.format_signal_detail(_setup(), auto_taken=True)
    assert "🤖 OMNI a aussi un ordre" not in notify.format_signal_detail(_setup())


def test_detail_ne_parle_jamais_dexecution():
    m = notify.format_signal_detail(_setup(guard_reason="BLOCK_MARKET_CLOSED"))
    for interdit in ("Exécution", "Mode Shadow", "l'EA", "marché fermé", "posé automatiquement"):
        assert interdit not in m, interdit


# --- LE JOUR EN CONFIRMATION : UNE ligne, trois formes, silencieuse si l'info manque ------------

def test_ligne_du_jour_quand_le_jour_est_aligne_avec_le_4h():
    m = notify.format_signal_detail(_setup(meta={
        "day_alignment": {"case": "aligned", "executable": True,
                          "label": "haussier, aligné avec le 4h"},
        "day_watch": None}))
    assert "🌍 Jour : haussier, aligné avec le 4h" in m.splitlines()


def test_ligne_du_jour_quand_le_jour_est_neutre_et_quon_suit_le_4h():
    m = notify.format_signal_detail(_setup(meta={
        "day_alignment": {"case": "d1_range", "executable": False,
                          "label": "neutre (range) — on suit le 4h"},
        "day_watch": None}))
    assert "🌍 Jour : neutre (range) — on suit le 4h" in m.splitlines()


def test_ligne_du_jour_avertit_quand_un_retournement_se_prepare():
    """La veille du Jour est une INFORMATION : le plan reste publié intégralement."""
    m = notify.format_signal_detail(_setup(meta={
        "day_alignment": {"case": "aligned", "executable": True,
                          "label": "haussier, aligné avec le 4h"},
        "day_watch": {"flag": True, "case": "choch", "dir": "short", "bars_ago": 2,
                      "note": "CHoCH baissier récent sur le Jour, il y a 2 bougies"}}))
    ligne = [l for l in m.splitlines() if l.startswith("⚠️ Jour :")]
    assert len(ligne) == 1
    assert "un retournement se prépare" in ligne[0] and "CHoCH baissier récent" in ligne[0]
    assert "🌍 Jour :" not in m                                       # UNE seule ligne, pas deux
    assert "💰 Entrée" in m and "🛑 Stop" in m                        # jamais un veto


def test_pas_de_ligne_du_jour_quand_linformation_manque():
    m = notify.format_signal_detail(_setup())                        # meta sans day_alignment
    assert "🌍 Jour :" not in m and "⚠️ Jour :" not in m
    assert "🌍 Biais : Jour haussier" in m                            # la ligne de biais, elle, reste


def test_pp_a_contre_sens_est_signale_sans_bloquer():
    m = notify.format_signal_detail(_setup(meta={
        "pp": {"pp": 118500.0, "side": "below", "aligned": False}}))
    assert "VENTES vers S1/S2" in m and "contre-sens" in m
    assert "💰 Entrée" in m                                          # le plan reste publié : jamais un veto


# --- FORMATAGE DES PRIX (bug %g) ----------------------------------------------------------------

def test_prix_affiches_aux_decimales_de_linstrument():
    assert notify._fmt(118234.56, 2) == "118234.56"                 # %g rendait 118235
    assert notify._fmt(1.161234, 5) == "1.16123"
    assert notify._fmt(1234567.89, 2) == "1234567.89"               # %g rendait 1.23457e+06
    assert notify._fmt(None, 2) == "?" and notify._fmt("n/a", 2) == "n/a"
    # sans digits connu : nombre complet, ni arrondi silencieux ni notation scientifique
    assert notify._fmt(118234.56) == "118234.56"
    assert notify._fmt(1234567.0) == "1234567"


def test_les_digits_viennent_du_registre_si_le_signal_ne_les_porte_pas():
    s = _setup(symbol="EURUSDm", entry=1.161234, meta={"digits": None})
    assert "1.16123" in notify.format_signal_court(s)               # EURUSDm = 5 décimales


def test_detail_degrade_reste_propre_sans_pivots_ni_horizon():
    """Un setup minimal (cache relu après redémarrage, moteur shadow) ne doit produire ni section
    vide, ni séparateur orphelin, ni légende sans paliers."""
    s = _setup(meta={"pivots": None, "pivots_period": "", "pp": None, "tp_scenarios": [],
                     "horizon": "", "horizon_label": ""})
    m = notify.format_signal_detail(s)
    assert "<b>LES PALIERS</b>" not in m                             # rien à lire = pas de section
    assert "repères de lecture" not in m
    assert " · \n" not in m and not m.endswith(" · ")                # pas de séparateur orphelin
    assert "<b>LE PLAN</b>" in m and "<b>EN MESURE</b>" in m
