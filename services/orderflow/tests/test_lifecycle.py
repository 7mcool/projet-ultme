"""Tests du cycle de vie des signaux (NOUVEAU → ACTIF → MAJ TP1 → CLÔTURÉ)."""
from orderflow.strategy import lifecycle
from orderflow.strategy.types import Setup


def mk(zid="Z1", direction="long", tp1=61000.0):
    return Setup(
        symbol="BTCUSDm", instrument_class="crypto", tf="H4", kind="OB", side="demand",
        direction=direction, zone_id=zid, entry=60000.0, sl=59500.0, tp=60800.0, rr=1.0,
        atr=300.0, risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount",
        fib_pos=0.3, swept=True, confirm_mode="order_flow", confirm_score=0.8,
        meta={"stars": 3, "tp_scenarios": [{"name": "TP1", "price": tp1, "kind": "PP", "r": 0.8}]},
    )


def test_new_then_active():
    state = {}
    s = mk()
    assert lifecycle.is_new(state, s) is True
    lifecycle.note_new(state, s, now_ts=1000.0)
    assert lifecycle.is_new(state, s) is False          # déjà connu → ne pas republier
    assert state[s.zone_id]["tp1"] == 61000.0


def test_tp1_update_fires_once():
    state = {}
    s = mk(tp1=61000.0)
    lifecycle.note_new(state, s, 1000.0)
    assert lifecycle.check_tp1(state, s, 60500.0) is False   # pas encore atteint
    assert lifecycle.check_tp1(state, s, 61050.0) is True    # franchi → MAJ
    assert lifecycle.check_tp1(state, s, 61200.0) is False   # une seule fois


def test_tp1_already_hit_at_creation_no_spurious_update():
    state = {}
    s = mk(tp1=61000.0)
    lifecycle.note_new(state, s, 1000.0, cur_price=61500.0)  # TP1 déjà dépassé à l'envoi
    assert state[s.zone_id]["tp1_hit"] is True               # pré-marqué → pas de MAJ parasite
    assert lifecycle.check_tp1(state, s, 61600.0) is False


def test_tp1_update_short_direction():
    state = {}
    s = mk(direction="short", tp1=59000.0)
    lifecycle.note_new(state, s, 1000.0)
    assert lifecycle.check_tp1(state, s, 59500.0) is False
    assert lifecycle.check_tp1(state, s, 58900.0) is True    # short : franchit vers le bas


NO_PX = lambda sym: None                                     # prix indisponible


def test_close_disappeared_is_invalidated():
    state = {}
    s = mk()
    lifecycle.note_new(state, s, 1000.0)
    lifecycle.touch(state, s, 1100.0)                        # revu à t=1100
    assert lifecycle.evaluate_closures(state, 1200.0, NO_PX, grace_s=300) == []      # dans la grâce
    closed = lifecycle.evaluate_closures(state, 1500.0, NO_PX, grace_s=300)          # 400s sans revue > 300
    assert len(closed) == 1 and closed[0]["reason"] == "invalidated"
    assert lifecycle.is_new(state, s) is True               # retiré → repartira à neuf


def test_price_above_tp_does_not_close():
    # buy-limit en attente de pullback : prix AU-DESSUS du TP = NORMAL, ne DOIT PAS clôturer (sinon spam)
    state = {}
    s = mk()                                                 # long, tp=60800
    lifecycle.note_new(state, s, 1000.0)
    lifecycle.touch(state, s, 1010.0)
    assert lifecycle.evaluate_closures(state, 1010.0, lambda sym: 62000.0, grace_s=9999) == []


def test_close_invalidated_on_stop():
    state = {}
    s = mk()                                                 # long, sl=59500
    lifecycle.note_new(state, s, 1000.0)
    closed = lifecycle.evaluate_closures(state, 1010.0, lambda sym: 59400.0, grace_s=9999)
    assert closed[0]["reason"] == "invalidated"


def test_close_expired_after_validity():
    state = {}
    s = mk()
    s.meta["validity_h"] = 1                                  # validité 1h
    lifecycle.note_new(state, s, 1000.0)
    # prix neutre (ni TP ni SL), mais on dépasse l'expiration (1h = 3600s)
    closed = lifecycle.evaluate_closures(state, 1000.0 + 3700, lambda sym: 60000.0, grace_s=99999)
    assert closed[0]["reason"] == "expired"


def test_refresh_seen_prevents_mass_close():
    state = {}
    s = mk()
    lifecycle.note_new(state, s, 1000.0)                     # créé à t=1000 (validité 96h, pas expiré)
    # au redémarrage à t=3000 : last_seen encore à 1000 → 2000s > grâce 300 ⇒ clôture parasite SANS refresh
    lifecycle.refresh_seen(state, now_ts=3000.0)             # redémarrage : remet last_seen=now
    assert lifecycle.evaluate_closures(state, 3000.0, NO_PX, grace_s=300) == []  # pas de clôture en masse


def test_persist_roundtrip(tmp_path):
    p = str(tmp_path / "signal_state.json")
    state = {}
    lifecycle.note_new(state, mk(), 1000.0)
    lifecycle.save(p, state)
    reloaded = lifecycle.load(p)
    assert "Z1" in reloaded and reloaded["Z1"]["symbol"] == "BTCUSDm"


def test_pas_de_signal_mort_ne_ni_de_reannonce_immediate():
    """INCIDENT 20/07 20h : 131 messages en 1 h — le même setup BTCUSD annoncé toutes les 8 s,
    invalidé aussitôt (prix sous le stop), ré-annoncé au cycle suivant."""
    from types import SimpleNamespace
    from orderflow.strategy import lifecycle as lc

    mort = SimpleNamespace(zone_id="BTCUSDm:M15:FVG:demand:65504:65456", direction="long",
                           symbol="BTCUSDm", sl=65281.45, entry=65456.65, tp=65600.0, meta={})
    assert lc.plan_already_dead(mort, 65173.97) is True      # prix SOUS le stop → rien à étudier
    assert lc.plan_already_dead(mort, 65500.0) is False      # plan encore valable
    assert lc.plan_already_dead(mort, None) is False         # prix inconnu → on n'invente pas

    vente = SimpleNamespace(zone_id="Z2", direction="short", symbol="EURUSDm",
                            sl=100.0, entry=98.0, tp=96.0, meta={})
    assert lc.plan_already_dead(vente, 101.0) is True
    assert lc.plan_already_dead(vente, 99.0) is False

    lc._recent_closed.clear()
    state = {}
    now = 1_000_000.0
    assert lc.is_new(state, mort, now) is True
    lc.note_new(state, mort, now, None)
    assert lc.is_new(state, mort, now) is False              # suivi → pas de doublon
    lc.evaluate_closures(state, now + 10, lambda s: 65173.97, 1800.0)
    assert mort.zone_id not in state
    assert lc.is_new(state, mort, now + 20) is False         # clos il y a 10 s → PAS de ré-annonce
    assert lc.is_new(state, mort, now + 10 + lc.REANNOUNCE_COOLDOWN_S + 1) is True
    lc._recent_closed.clear()


# --- 21/07 : un redémarrage n'est pas un événement de marché -----------------------------------

def test_refresh_seen_decale_au_lieu_de_tout_remettre_a_neuf():
    """Le rafraîchissement offrait 30 min de grâce NEUVES à chaque suivi au démarrage — y compris à
    ceux que la carte avait déjà abandonnés (mesuré le 21/07 : last_seen_ts = âge du conteneur).
    On répercute désormais la seule durée d'indisponibilité : la fraîcheur RELATIVE est conservée."""
    frais, vieux = 1000.0, 100.0
    state = {"frais": {"last_seen_ts": frais}, "vieux": {"last_seen_ts": vieux}}
    lifecycle.refresh_seen(state, now_ts=2000.0, downtime_s=300.0)   # 5 min de coupure

    assert state["frais"]["last_seen_ts"] == 1300.0
    assert state["vieux"]["last_seen_ts"] == 400.0
    # LE point : l'écart d'ancienneté entre les deux est PRÉSERVÉ
    assert state["frais"]["last_seen_ts"] - state["vieux"]["last_seen_ts"] == frais - vieux


def test_refresh_seen_ne_projette_jamais_dans_le_futur():
    state = {"z": {"last_seen_ts": 1900.0}}
    lifecycle.refresh_seen(state, now_ts=2000.0, downtime_s=99999.0)
    assert state["z"]["last_seen_ts"] == 2000.0


def test_refresh_seen_sans_duree_connue_garde_l_ancien_comportement():
    """1er lancement (pas de fichier d'état) : aucune régression silencieuse."""
    state = {"z": {"last_seen_ts": 10.0}}
    lifecycle.refresh_seen(state, now_ts=2000.0)
    assert state["z"]["last_seen_ts"] == 2000.0
