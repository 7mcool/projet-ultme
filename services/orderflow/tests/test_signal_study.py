"""Le message doit être un SIGNAL D'ÉTUDE : qualité MESURÉE, date, nature de zone, confluences,
sources — et AUCUN discours d'exécution EA (décision utilisateur 20/07). Une seule ligne discrète dit
que le robot travaille aussi la zone, et uniquement dans ce cas.

23/07 : les étoiles ont été retirées de l'affichage (mesurées NON prédictives) et remplacées par la
qualité mesurée. Ces tests suivent le nouveau contrat et VERROUILLENT l'absence d'étoiles."""
import re

from orderflow.strategy import notify
from orderflow.strategy.types import Setup


def _setup(**over):
    meta = {
        "score100": 44, "stars": 2, "order_kind": "limit", "cur_price": 1.0912,
        "dist_atr": 1.2, "status": "APPROCHE", "horizon": "📅 swing (quelques jours)",
        "adr": 0.008, "adr_tp_ok": True, "pd_range_fib": 0.28,
        "tp_scenarios": [{"name": "TP1", "price": 1.095, "kind": "R1", "r": 1.6}],
        "fusion": {"count": 2, "labels": ["OTE ✅ (entrée optimale 62–79 %)", "semaine W1 long alignée"]},
        "liquidity": {"pools": 2, "side": "equal_highs_above", "nearest": 1.096, "beyond_tp": True},
        "shadow": {"killzone": "london_kz", "session": "london"},
        "source_status": {"tc": {"status": "OK", "age_h": 1}, "tv": {"status": "STALE", "age_h": 9}},
        "news": {"label": "News : rien de majeur en vue"},
        "execution_mode": "demo_requested",
    }
    meta.update(over.pop("meta", {}))
    base = dict(symbol="EURUSDm", instrument_class="forex", tf="H4", kind="FVG", side="demand",
                direction="long", zone_id="EURUSDm:H4:FVG:demand:1.1:1.09", entry=1.09, sl=1.085,
                tp=1.095, rr=1.0, atr=0.004, risk_pct=1.0, bias_d1="long", bias_h4="long",
                pd_side="discount", fib_pos=0.28, swept=True, confirm_mode="price_action",
                confirm_score=0.8, meta=meta)
    base.update(over)
    return Setup(**base)


def test_signal_detude_contient_qualite_date_zone_confluences_sources():
    m = notify.format_signal(_setup())
    assert "SIGNAL D'ÉTUDE" in m
    assert re.search(r"\d{2}/\d{2} \d{2}:\d{2}", m)                # date/heure locale lisible
    # 23/07 : les étoiles ont été remplacées par la QUALITÉ MESURÉE (voir
    # test_signal_messages.test_court_naffiche_jamais_detoile pour le verrou).
    assert "◽ Qualité mesurée : standard (1/3) · confirmé" in m
    assert "44/100" in m                                           # bande /100 conservée
    assert "EURUSDm" in m and "ACHAT" in m and "H4" in m
    assert "FVG" in m and "discount" in m                          # nature de zone en clair
    assert "Entrée" in m and "1.09" in m and "Stop" in m
    assert "TP1" in m
    assert "OTE" in m                                              # confluences fusion rebranchées
    assert "ADR" in m and "Liquidité" in m and "session Londres" in m
    assert "En mesure" in m and "shadow" in m                      # bloc mesure honnête
    assert "Sources externes" in m and "TC OK" in m


def test_signal_detude_ne_parle_jamais_dexecution():
    """Aucun discours d'exécution, même quand un garde-fou bloque l'EA : le message décrit un PLAN."""
    s = _setup(guard_reason="BLOCK_MARKET_CLOSED",
               meta={"execution_mode": "blocked", "guard_reason": "BLOCK_MARKET_CLOSED"})
    m = notify.format_signal(s)
    for interdit in ("Exécution démo", "Exécution bloquée", "Mode Shadow", "aucun ordre demandé",
                     "TP de l'ordre", "marché fermé", "l'EA"):
        assert interdit not in m, interdit
    assert "OMNI a aussi un ordre" not in m                        # auto_taken absent → pas de ligne


def test_ligne_discrete_seulement_si_le_robot_a_lordre():
    assert "🤖 OMNI a aussi un ordre sur cette zone." in notify.format_signal(_setup(), auto_taken=True)
    assert "OMNI a aussi un ordre" not in notify.format_signal(_setup(), auto_taken=False)


def test_qualite_standard_reste_affichee_et_jamais_detoile():
    """Un signal sans facteur mesuré porteur reste ANNONCÉ comme standard — on ne le déguise pas en
    bon signal par omission. Et le détail non plus n'affiche jamais d'étoile (contrat du 23/07)."""
    for n in (0, 2, 5):
        m = notify.format_signal(_setup(meta={"stars": n}))
        assert "Qualité mesurée : standard" in m, n
        assert "⭐" not in m and "/5" not in m and "étoile" not in m, n


def test_bloc_en_mesure_nomme_le_moteur():
    assert "tendance top-down" in notify.format_signal(_setup())
    v1 = notify.format_signal(_setup(meta={"engine": "v1_choch"}))
    assert "V1 CHoCH" in v1


def test_clavier_respecte_le_contrat_du_bot():
    kb = notify.signal_keyboard(_setup())
    rows = kb["inline_keyboard"]
    assert [r[0]["text"] for r in rows] == ["✋ Prendre tel quel", "✏️ Modifier & prendre", "🚫 Ignorer"]
    token = notify.build_token("EURUSDm:H4:FVG:demand:1.1:1.09")
    assert [r[0]["callback_data"] for r in rows] == [f"sg:{token}:take", f"sg:{token}:edit",
                                                     f"sg:{token}:skip"]
    for r in rows:                                                 # budget Telegram
        assert len(r[0]["callback_data"].encode()) <= 64
