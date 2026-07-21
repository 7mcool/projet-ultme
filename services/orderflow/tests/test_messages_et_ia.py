"""LOT 7 — messages liés (1/2 · 2/2), silence expliqué, seuil d'appel de l'IA, avis IA aéré."""
from orderflow.strategy import ai, notify
from orderflow.strategy.types import Setup


def _setup(**over):
    meta = {"score100": 82, "stars": 3, "digits": 2, "order_kind": "limit", "scenario": "A",
            "cur_price": 118000.0, "dist_atr": 0.4, "status": "APPROCHE",
            "horizon_label": "📅 swing (~2 jours)", "source_status": {}}
    meta.update(over.pop("meta", {}))
    base = dict(symbol="BTCUSDm", instrument_class="crypto", tf="H4", kind="OB", side="demand",
                direction="long", zone_id="BTCUSDm:H4:OB:demand:118234.56:117000.12",
                entry=118234.56, sl=117000.12, tp=119468.99, rr=1.0, atr=800.0, risk_pct=1.0,
                bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.28, swept=True,
                confirm_mode="order_flow", confirm_score=0.8, meta=meta)
    base.update(over)
    return Setup(**base)


# --- les deux messages se répondent -------------------------------------------------------------

def test_les_deux_messages_sont_explicitement_lies():
    when = 1_784_000_000.0
    court = notify.format_signal_court(_setup(), when_ts=when)
    detail = notify.format_signal_detail(_setup(), when_ts=when)
    assert "1/2 — l'essentiel" in court.splitlines()[0]
    tete = detail.splitlines()[0]
    assert "2/2 — le détail du même signal" in tete
    assert "BTCUSDm" in tete
    # MÊME heure dans les deux : c'est ce qui prouve qu'ils parlent du même signal
    heure = notify._fr_when(when)
    assert heure in court and heure in tete


def test_le_message_court_dit_le_type_dordre():
    m = notify.format_signal_court(_setup(meta={"order_kind": "stop", "scenario": "B"}))
    assert "ordre stop (cassure confirmée de la zone)" in m
    assert "ordre limite (repli sur la zone)" in notify.format_signal_court(_setup())


# --- pourquoi les autres symboles sont muets -----------------------------------------------------

def test_ligne_du_silence_des_autres_symboles():
    autres = {"EURUSDm": {"d1": "range", "h4": "range", "veto": False},
              "GBPUSDm": {"d1": "range", "h4": "long", "veto": False},
              "USDJPYm": {"d1": "long", "h4": "short", "veto": True},
              "BTCUSDm": {"d1": "long", "h4": "long", "veto": False}}
    ligne = notify.format_others_line(autres, "BTCUSDm")
    # 21/07 : la ligne NOMME les actifs muets (un compteur seul n'apprend rien).
    assert "Jour en range : EURUSD, GBPUSD" in ligne
    assert "4h contraire au Jour : USDJPY" in ligne
    assert "jamais contre le 4h" in ligne
    # le symbole du signal ne se compte pas lui-même ; rien à dire = rien d'écrit
    assert notify.format_others_line({"BTCUSDm": {"d1": "range"}}, "BTCUSDm") == ""
    assert notify.format_others_line(None) == ""
    assert notify.format_others_line({"X": {"d1": "long", "veto": False}}) == ""


def test_photo_de_biais_perimee_est_ignoree():
    """Marché fermé ou export figé : on ne parle pas d'un état qu'on n'observe plus."""
    import time as _t
    vieux = {"EURUSDm": {"d1": "range", "veto": False, "ts": _t.time() - 7200}}
    frais = {"EURUSDm": {"d1": "range", "veto": False, "ts": _t.time() - 60}}
    assert notify.format_others_line(vieux) == ""
    assert "Jour en range : EURUSD" in notify.format_others_line(frais)


def test_le_detail_affiche_la_ligne_du_silence():
    autres = {"EURUSDm": {"d1": "range", "veto": False}}
    m = notify.format_signal_detail(_setup(), others=autres)
    assert "🔇 Actifs muets" in m and "Jour en range : EURUSD" in m
    assert "🔇 Actifs muets" not in notify.format_signal_detail(_setup())   # rien à dire → silence


# --- seuil d'appel de l'IA (contrat L4) ---------------------------------------------------------

def test_ia_appelee_seulement_au_dela_du_seuil():
    assert ai.should_ask(80, 0) is True                 # score suffisant
    assert ai.should_ask(40, 4) is True                 # OU rareté suffisante
    assert ai.should_ask(75, 0) is True                 # seuil inclusif
    assert ai.should_ask(74, 3) is False                # ni l'un ni l'autre → pas d'appel
    assert ai.should_ask(None, None) is False
    assert ai.should_ask("?", "?") is False             # valeurs illisibles = pas d'appel (fail-safe)


def test_raison_du_non_appel_est_courte_et_factuelle():
    assert ai.skip_reason(80, 0) == ""
    why = ai.skip_reason(44, 2)
    assert "44/100" in why and "2⭐" in why and "75/100" in why and "4⭐" in why


def test_le_detail_dit_si_lia_a_ete_sollicitee():
    m_non = notify.format_signal_detail(_setup(meta={"ai_asked": False,
                                                     "ai_skip_reason": "score 44/100 et 2⭐"}))
    assert "🤖 IA non sollicitée : score 44/100 et 2⭐." in m_non
    m_oui = notify.format_signal_detail(_setup(meta={"ai_asked": True}))
    assert "🤖 Avis IA demandé" in m_oui
    # ancien état persisté (aucune info) → on n'invente rien
    assert "IA non sollicitée" not in notify.format_signal_detail(_setup())


# --- avis IA : aéré, sectionné, échappé ---------------------------------------------------------

def test_avis_ia_est_structure_en_sections_aerees():
    result = {"status": "OK", "verdict": "ALIGNED", "confidence": 0.6, "score_10": 7.0,
              "proposed_risk_multiplier": 1.0, "data_quality": "PARTIAL",
              "thesis": "Repli attendu dans la zone de demande.",
              "confirms": ["biais D1 haussier", "zone fraîche"],
              "invalidates": ["clôture sous 117000"],
              "risks": ["news USD dans 2 h"],
              "rationale": "Structure et zone concordent.",
              "source_issues": ["tc:STALE"]}
    m = ai.format_analysis(_setup(), result)
    for titre in ("<b>LECTURE</b>", "<b>LA THÈSE</b>", "<b>CE QUI SOUTIENT LE PLAN</b>",
                  "<b>CE QUI L'INVALIDERAIT</b>", "<b>LES RISQUES</b>",
                  "<b>POURQUOI CE VERDICT</b>", "<b>QUALITÉ DES DONNÉES</b>"):
        assert titre in m
    assert "\n\n" in m                                   # sections séparées par une ligne vide
    assert "   • biais D1 haussier" in m                 # énumération en puces, pas un pavé
    assert "aucun effet sur un ordre" in m               # l'IA reste shadow, c'est dit
    assert max(len(l) for l in m.splitlines()) < 200     # aucune ligne-pavé


def test_avis_ia_echappe_le_texte_du_modele():
    result = {"status": "OK", "verdict": "NEUTRAL", "confidence": 0.1, "score_10": 3.0,
              "proposed_risk_multiplier": 1.0, "thesis": "<script>alert(1)</script>",
              "confirms": [], "invalidates": [], "risks": [], "rationale": ""}
    m = ai.format_analysis(_setup(), result)
    assert "<script>" not in m and "&lt;script&gt;" in m


def test_avis_ia_minimal_ne_produit_pas_de_sections_vides():
    result = {"status": "OK", "verdict": "INSUFFICIENT_DATA", "confidence": 0.0, "score_10": 0.0,
              "proposed_risk_multiplier": 1.0}
    m = ai.format_analysis(_setup(), result)
    assert "<b>LA THÈSE</b>" not in m and "<b>LES RISQUES</b>" not in m
    assert "données insuffisantes" in m


# --- 21/07 : le digest doit montrer le R PAR IDÉE avant le R par ligne ------------------------

def test_digest_affiche_le_r_par_idee_et_explique_l_ecart():
    """Une idée jouée en deux jambes produit deux lignes à ±1R alors qu'elle n'a risqué qu'une
    unité : le cumul par ligne la compte DOUBLE. C'est ce qui a fait lire « −2R » sur USDCHF là
    où une seule unité avait été perdue."""
    from orderflow.strategy import notify
    st = {"n": 33, "wins": 16, "avg_r": 0.019, "total_r": 0.614,
          "gross_win": 16.0, "gross_loss": 15.4, "profit": -0.54,
          "idees": 28, "positions": 33, "idees_multi_jambes": 5,
          "total_r_idee": -1.375, "pf_idee": 0.904}
    txt = notify.format_digest(st, days=7)
    assert "-1.38R" in txt or "-1.37R" in txt          # le R par idée est affiché
    assert "28 idée(s)" in txt
    assert "+0.61R" in txt                             # le R par ligne reste visible, pas caché
    assert "5 position(s) de plus que d'idées" in txt  # l'écart est EXPLIQUÉ, pas subi


def test_digest_sans_idee_multi_n_affiche_pas_l_avertissement():
    from orderflow.strategy import notify
    st = {"n": 4, "wins": 2, "avg_r": 0.0, "total_r": 0.0, "gross_win": 2.0, "gross_loss": 2.0,
          "profit": 0.0, "idees": 4, "positions": 4, "idees_multi_jambes": 0,
          "total_r_idee": 0.0, "pf_idee": 1.0}
    txt = notify.format_digest(st, days=1)
    assert "position(s) de plus" not in txt
