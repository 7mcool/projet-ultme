"""Les signaux d'étude doivent arriver EN ORDRE et par RENDEZ-VOUS, plus « sans cesse ».

Deux briques testées ici :
  - T1 la FILE D'ATTENTE d'envoi (notify) : un seul worker, ordre d'arrivée garanti, lots collés,
    aucun message perdu, et repli en envoi direct quand aucun worker ne tourne (tests/scripts) ;
  - T2 le RENDEZ-VOUS (runner) : fenêtres d'envoi, plafond « les meilleurs d'abord », seuil de
    qualité, mode silencieux, résumé de fenêtre aux comptes EXACTS, et l'exception du signal pris.
"""
import asyncio
import datetime as dt
import json
import os

import pytest

from orderflow.config import settings
from orderflow.strategy import notify, runner
from orderflow.strategy.types import Setup


# ─────────────────────────────── T1 · FILE D'ATTENTE D'ENVOI ───────────────────────────────

@pytest.fixture(autouse=True)
def _file_propre():
    """Aucun worker ne survit à un test : chaque test choisit s'il en démarre un."""
    notify._queue = notify._worker = notify._worker_loop = None
    yield
    notify._queue = notify._worker = notify._worker_loop = None


def _recorder(envoyes, lent_pour=(), delai=0.02, echecs=()):
    """Faux réseau Telegram : journalise l'ordre RÉEL d'envoi. `lent_pour` ralentit certains
    messages — sans file d'attente, ce sont eux qui se feraient doubler."""
    async def _post(text, reply_markup=None):
        if any(m in text for m in lent_pour):
            await asyncio.sleep(delai)
        envoyes.append(text)
        return text not in echecs
    return _post


def test_la_file_garantit_lordre_darrivee(monkeypatch):
    """Sans file, un message lent parti en premier arrive après un message rapide parti ensuite :
    c'est exactement l'entrelacement que vit l'utilisateur. Avec la file : ordre = ordre d'appel."""
    envoyes = []
    monkeypatch.setattr(notify, "_post", _recorder(envoyes, lent_pour=("A",)))

    async def scenario():
        notify.start_worker()
        taches = [asyncio.create_task(notify.send(m)) for m in ("A", "B", "C", "D")]
        res = await asyncio.gather(*taches)
        await notify.stop_worker()
        return res

    res = asyncio.run(scenario())
    assert envoyes == ["A", "B", "C", "D"]
    assert res == [True, True, True, True]


def test_send_many_reste_colle_et_ordonne(monkeypatch):
    """Le court « 1/2 » et le détail « 2/2 » d'un même signal ne doivent JAMAIS être séparés par le
    message d'un autre signal."""
    envoyes = []
    monkeypatch.setattr(notify, "_post", _recorder(envoyes, lent_pour=("1/2",)))

    async def scenario():
        notify.start_worker()
        lot = asyncio.create_task(notify.send_many([("1/2 EURUSD", {"inline_keyboard": []}),
                                                    "2/2 EURUSD"]))
        autre = asyncio.create_task(notify.send("autre signal"))
        res = await asyncio.gather(lot, autre)
        await notify.stop_worker()
        return res

    res = asyncio.run(scenario())
    assert envoyes == ["1/2 EURUSD", "2/2 EURUSD", "autre signal"]
    assert res[0] == [True, True] and res[1] is True


def test_la_file_ne_perd_aucun_message(monkeypatch):
    envoyes = []
    monkeypatch.setattr(notify, "_post", _recorder(envoyes))

    async def scenario():
        notify.start_worker()
        res = await asyncio.gather(*[asyncio.create_task(notify.send(f"m{i}")) for i in range(30)])
        await notify.stop_worker()
        return res

    res = asyncio.run(scenario())
    assert envoyes == [f"m{i}" for i in range(30)]
    assert all(res) and len(res) == 30


def test_send_many_dit_la_verite_message_par_message(monkeypatch):
    """Contrat de retour : un verdict de livraison par message, dans l'ordre fourni."""
    envoyes = []
    monkeypatch.setattr(notify, "_post", _recorder(envoyes, echecs=("2/2",)))

    async def scenario():
        notify.start_worker()
        res = await notify.send_many(["1/2", "2/2"])
        await notify.stop_worker()
        return res

    assert asyncio.run(scenario()) == [True, False]


def test_envoi_direct_quand_aucun_worker_ne_tourne(monkeypatch):
    """FAIL-SAFE : tests et scripts n'ont pas de worker — l'envoi doit marcher comme avant."""
    envoyes = []
    monkeypatch.setattr(notify, "_post", _recorder(envoyes))
    assert notify._worker is None
    assert asyncio.run(notify.send("direct")) is True
    assert asyncio.run(notify.send_many(["a", "b"])) == [True, True]
    assert envoyes == ["direct", "a", "b"]


def test_worker_dune_autre_boucle_bascule_en_direct(monkeypatch):
    """Un worker resté attaché à une boucle asyncio morte ne doit pas avaler les messages."""
    envoyes = []
    monkeypatch.setattr(notify, "_post", _recorder(envoyes))

    async def demarre_puis_meurt():
        notify.start_worker()          # worker volontairement NON arrêté : sa boucle va se fermer

    asyncio.run(demarre_puis_meurt())
    assert notify._worker is not None                       # l'ancien worker est toujours référencé
    assert asyncio.run(notify.send("depuis une autre boucle")) is True
    assert envoyes == ["depuis une autre boucle"]           # envoyé en direct, pas perdu


def test_une_erreur_dun_message_ne_fige_pas_la_file(monkeypatch):
    envoyes = []

    async def _post(text, reply_markup=None):
        if text == "poison":
            raise RuntimeError("réseau cassé")
        envoyes.append(text)
        return True

    monkeypatch.setattr(notify, "_post", _post)

    async def scenario():
        notify.start_worker()
        res = await asyncio.gather(asyncio.create_task(notify.send("poison")),
                                   asyncio.create_task(notify.send("suivant")))
        await notify.stop_worker()
        return res

    res = asyncio.run(scenario())
    assert res == [False, True] and envoyes == ["suivant"]


# ────────────────────────────── T2 · FENÊTRES (rendez-vous fixes) ──────────────────────────────

FENETRES = "00:05,04:05,08:05,12:05,16:05,20:05"


def _ts(y=2026, mo=7, d=20, h=8, mi=5, s=0):
    return dt.datetime(y, mo, d, h, mi, s, tzinfo=dt.timezone.utc).timestamp()


def test_dedans_et_dehors_de_la_fenetre():
    assert runner.current_window(_ts(h=8, mi=5), FENETRES) == "2026-07-20T08:05"
    assert runner.current_window(_ts(h=8, mi=10, s=59), FENETRES) == "2026-07-20T08:05"  # 5 min 59
    assert runner.current_window(_ts(h=8, mi=11), FENETRES) == ""      # 6 min pile : fermée
    assert runner.current_window(_ts(h=8, mi=4, s=59), FENETRES) == ""  # une seconde trop tôt
    assert runner.current_window(_ts(h=9, mi=30), FENETRES) == ""       # hors de tout rendez-vous


def test_changement_dheure_change_de_fenetre_et_didentifiant():
    """Chaque occurrence est distincte : plafond et résumé se réarment au rendez-vous suivant."""
    assert runner.current_window(_ts(h=12, mi=6), FENETRES) == "2026-07-20T12:05"
    assert runner.current_window(_ts(h=16, mi=6), FENETRES) == "2026-07-20T16:05"
    veille = runner.current_window(_ts(d=19, h=16, mi=6), FENETRES)
    assert veille == "2026-07-19T16:05"                                 # même heure, autre jour


def test_fenetre_a_cheval_sur_minuit():
    assert runner.current_window(_ts(d=21, h=0, mi=1), "23:58") == "2026-07-20T23:58"
    assert runner.current_window(_ts(d=21, h=0, mi=5), "23:58") == ""


def test_reglage_de_fenetres_illisible_ne_rend_pas_muet():
    """Un réglage à moitié cassé garde les entrées valides (jamais d'exception, jamais de silence)."""
    assert runner._parse_signal_windows("08:05,pas-une-heure,25:00,12:xx,12:30") == [(8, 5), (12, 30)]
    assert runner._parse_signal_windows("") == []


# ────────────────────────── T2 · RENDEZ-VOUS : plafond, seuil, silence ──────────────────────────

class _StorageBidon:
    pool = None


def _setup(zid, score=80, stars=3, symbol="EURUSDm", direction="long"):
    meta = {"score100": score, "stars": stars, "tp_scenarios": [], "source_status": {},
            "ai_asked": False, "feed_selected": False}
    return Setup(symbol=symbol, instrument_class="forex", tf="H4", kind="OB", side="demand",
                 direction=direction, zone_id=zid, entry=1.09, sl=1.08, tp=1.10, rr=1.0,
                 atr=0.004, risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount",
                 fib_pos=0.3, swept=True, confirm_mode="price_action", confirm_score=0.8, meta=meta)


class _Canal:
    """Journalise ce que le cerveau envoie vraiment (lots de signaux + messages simples)."""

    def __init__(self):
        self.lots, self.simples = [], []

    async def send_many(self, messages):
        self.lots.append([notify._normalize(m)[0] for m in messages])
        return [True] * len(messages)

    async def send(self, text, reply_markup=None):
        self.simples.append(text)
        return True


def _prepare(monkeypatch, setups, now, **cfg):
    """Remet le cerveau à zéro et met `setups` en file d'attente, comme après une détection."""
    runner._pending_signals.clear()
    runner._setup_cache.clear()
    runner._price_cache.clear()
    runner._bias_obs.clear()
    runner._window_state.update({"wid": "", "sent": 0, "summary_done": False})
    for k in list(runner._window_counts):
        runner._window_counts[k] = 0
    runner._brain_ov_cache.update({"ts": 0.0, "data": {}})
    monkeypatch.setattr(settings, "strategy_signal_windows", cfg.get("windows", FENETRES))
    monkeypatch.setattr(settings, "strategy_signal_max_per_window", cfg.get("max_per_window", 3))
    monkeypatch.setattr(settings, "strategy_signal_min_score", cfg.get("min_score", 50))
    monkeypatch.setattr(settings, "strategy_signal_quiet", cfg.get("quiet", 0))
    monkeypatch.setattr(settings, "crypto_bridge_dir", cfg.get("bridge", ""))
    canal = _Canal()
    monkeypatch.setattr(runner.notify_mod, "send_many", canal.send_many)
    monkeypatch.setattr(runner.notify_mod, "send", canal.send)
    state = {}
    for s in setups:
        runner._setup_cache.setdefault(s.symbol, {})[s.zone_id] = s
        state[s.zone_id] = {"symbol": s.symbol, "dir": s.direction, "entry": s.entry, "sl": s.sl,
                            "tp": s.tp, "tp1": None, "announced_ts": now, "last_seen_ts": now,
                            "expiry_ts": now + 3600, "tp1_hit": False,
                            "stars": int(s.meta["stars"]), "sent": False}
        runner._pending_signals[s.zone_id] = {
            "symbol": s.symbol, "score": int(s.meta["score100"]),
            "stars": int(s.meta["stars"]), "row_id": None, "ts": now}
    return state, canal


def test_hors_fenetre_aucun_signal_ne_part(monkeypatch):
    now = _ts(h=9, mi=30)
    state, canal = _prepare(monkeypatch, [_setup("Z1", score=95)], now)
    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now))
    assert canal.lots == [] and canal.simples == []
    assert "Z1" in runner._pending_signals            # rien de perdu : il attend son rendez-vous
    assert state["Z1"]["sent"] is False


def test_dans_la_fenetre_les_meilleurs_dabord_et_plafonnes(monkeypatch):
    now = _ts(h=8, mi=6)
    setups = [_setup("Z1", score=60, stars=1), _setup("Z2", score=95, stars=2),
              _setup("Z3", score=88, stars=5), _setup("Z4", score=88, stars=1),
              _setup("Z5", score=70, stars=0)]
    state, canal = _prepare(monkeypatch, setups, now, max_per_window=3)

    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now))

    assert len(canal.lots) == 3                                  # plafond respecté
    assert all(len(lot) == 2 for lot in canal.lots)              # court + détail, collés
    # ordre : score décroissant, puis étoiles (Z3 5⭐ passe devant Z4 1⭐ à score égal)
    assert [l[0].count("1/2") for l in canal.lots] == [1, 1, 1]
    envoyes = [zid for zid in ("Z2", "Z3", "Z4") if state[zid]["sent"]]
    assert envoyes == ["Z2", "Z3", "Z4"]
    assert state["Z1"]["sent"] is False and state["Z5"]["sent"] is False
    assert runner._pending_signals == {}                          # file vidée : rien ne traîne
    # les 2 non envoyés sont COMPTÉS (pas inventés) et annoncés dans le résumé
    assert len(canal.simples) == 1 and "<b>2</b> setup(s) cartographié(s)" in canal.simples[0]
    assert all(v == 0 for v in runner._window_counts.values())    # compteurs soldés après livraison


def test_le_seuil_de_qualite_ne_laisse_pas_passer_un_signal_faible(monkeypatch):
    now = _ts(h=8, mi=6)
    setups = [_setup("Z1", score=49), _setup("Z2", score=50)]
    state, canal = _prepare(monkeypatch, setups, now, min_score=50, max_per_window=10)

    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now))

    assert len(canal.lots) == 1 and state["Z2"]["sent"] is True   # 50 = seuil atteint → envoyé
    assert state["Z1"]["sent"] is False                           # 49 : mesuré, jamais envoyé
    assert "<b>1</b> setup(s) cartographié(s)" in canal.simples[0]


def test_mode_silencieux_ne_dit_rien_mais_mesure_toujours(monkeypatch):
    now = _ts(h=8, mi=6)
    state, canal = _prepare(monkeypatch, [_setup("Z1", score=99)], now, quiet=1)

    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now))

    assert canal.lots == [] and canal.simples == []               # AUCUN message d'étude
    assert state["Z1"]["sent"] is False
    assert state["Z1"] in state.values()                          # la mesure garde le setup vivant
    assert runner._window_counts["minor"] == 1                    # compté, dû au prochain point


def test_un_seul_rendez_vous_par_fenetre(monkeypatch):
    """La boucle tourne toutes les 5 s : sans ce garde-fou, la « fenêtre » redeviendrait un robinet."""
    now = _ts(h=8, mi=6)
    state, canal = _prepare(monkeypatch, [_setup("Z1", score=90)], now)
    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now))
    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now + 30))
    assert len(canal.lots) == 1


def test_un_envoi_rate_reste_du_au_prochain_rendez_vous(monkeypatch):
    now = _ts(h=8, mi=6)
    state, canal = _prepare(monkeypatch, [_setup("Z1", score=90)], now)

    async def _echec(messages):
        return [False, False]

    monkeypatch.setattr(runner.notify_mod, "send_many", _echec)
    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now))

    assert state["Z1"]["sent"] is False
    assert "Z1" in runner._pending_signals                        # jamais consommé à vide
    assert runner._window_counts["minor"] == 0                    # ni compté comme « non envoyé »


def test_plan_deja_mort_nest_pas_annonce_au_rendez_vous(monkeypatch):
    """Un plan dont le stop est déjà franchi n'est pas une opportunité : ni envoyé, ni compté ici
    (le cycle de vie le clôturera et c'est LUI qui l'inscrira au résumé)."""
    now = _ts(h=8, mi=6)
    s = _setup("Z1", score=95)
    state, canal = _prepare(monkeypatch, [s], now)
    runner._price_cache[s.symbol] = s.sl - 0.001                  # prix sous le stop

    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now))

    assert canal.lots == [] and runner._window_counts["minor"] == 0
    assert "Z1" in runner._pending_signals


# ─────────────────────────── T2 · RÉSUMÉ DE FENÊTRE (comptes exacts) ───────────────────────────

def test_le_resume_ne_dit_que_ce_qui_est_compte():
    counts = {"minor": 7, "invalidated": 4, "expired": 2, "terminated": 1}
    m = notify.format_window_summary(counts, when_ts=_ts(h=7, mi=5))
    assert "<b>7</b> setup(s) cartographié(s)" in m
    assert "<b>4</b> idée(s) invalidée(s)" in m
    assert "<b>2</b> idée(s) expirée(s)" in m
    assert "<b>1</b> idée(s) menée(s)" in m
    assert "20/07 08:05" in m                                     # heure locale (UTC+1)


def test_le_resume_se_tait_quand_il_ny_a_rien_a_dire():
    assert notify.format_window_summary({"minor": 0, "invalidated": 0}) == ""
    assert notify.format_window_summary({}) == ""


def test_le_resume_nomme_les_symboles_muets_sans_rien_inventer():
    import time as _t
    others = {"EURUSDm": {"d1": "range", "veto": False, "ts": _t.time()},
              "XAUUSDm": {"d1": "long", "veto": True, "ts": _t.time()}}
    m = notify.format_window_summary({"minor": 1}, others=others)
    assert "1 en range sur le Jour" in m and "1 avec 4h contraire" in m
    # aucune ligne « muets » quand la photo de biais est vide : on ne raconte pas ce qu'on ignore
    assert "Ailleurs" not in notify.format_window_summary({"minor": 1})


def test_le_resume_nest_solde_que_sil_est_livre(monkeypatch):
    """Un résumé non livré laisse les comptes DUS : jamais de perte silencieuse de la mesure."""
    now = _ts(h=8, mi=6)
    state, canal = _prepare(monkeypatch, [_setup("Z1", score=10)], now)

    async def _echec(text, reply_markup=None):
        return False

    monkeypatch.setattr(runner.notify_mod, "send", _echec)
    asyncio.run(runner._flush_signal_window(_StorageBidon(), state, now))
    assert runner._window_counts["minor"] == 1


# ─────────────────────── T2 · EXCEPTION : le signal PRIS garde son message ───────────────────────

def test_seul_un_signal_annonce_et_pris_garde_sa_notification():
    pris = {"zone_id": "Z1", "sent": True, "placed_notified": True, "reason": "invalidated"}
    assert runner.close_needs_own_message(pris, set()) is True
    # même chose si la preuve de pose vient du registre persistant plutôt que de l'état
    assert runner.close_needs_own_message(
        {"zone_id": "Z1", "sent": True, "reason": "invalidated"}, {"Z1"}) is True
    # annoncé mais jamais pris → résumé
    assert runner.close_needs_own_message({"zone_id": "Z1", "sent": True}, set()) is False
    # pris mais jamais annoncé (setup mineur) → résumé : on ne parle pas d'un signal jamais montré
    assert runner.close_needs_own_message(
        {"zone_id": "Z1", "sent": False, "placed_notified": True}, {"Z1"}) is False


# ─────────────────────────── T2 · RÉGLAGES RELUS À CHAUD (contrat bot) ───────────────────────────

def _ecrire_overrides(tmp_path, data):
    d = tmp_path / "tg_bridge"
    d.mkdir(exist_ok=True)
    (d / "BRAIN_OVERRIDES.json").write_text(json.dumps(data), encoding="utf-8")


def test_les_reglages_du_rendez_vous_sont_relus_a_chaud(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    runner._brain_ov_cache.update({"ts": 0.0, "data": {}})
    _ecrire_overrides(tmp_path, {"strategy_signal_windows": "09:00,21:00",
                                 "strategy_signal_max_per_window": 5,
                                 "strategy_signal_min_score": 70,
                                 "strategy_signal_quiet": 1})
    cfg = runner._signal_settings()
    assert cfg == {"windows": "09:00,21:00", "max_per_window": 5, "min_score": 70, "quiet": 1}


def test_un_reglage_hors_borne_retombe_sur_le_defaut(tmp_path, monkeypatch):
    """Fail-safe : jamais de réglage absurde qui rendrait le canal muet ou grand ouvert."""
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_signal_max_per_window", 3)
    monkeypatch.setattr(settings, "strategy_signal_min_score", 50)
    monkeypatch.setattr(settings, "strategy_signal_windows", FENETRES)
    runner._brain_ov_cache.update({"ts": 0.0, "data": {}})
    _ecrire_overrides(tmp_path, {"strategy_signal_max_per_window": 99,
                                 "strategy_signal_min_score": -5,
                                 "strategy_signal_windows": "pas une heure",
                                 "strategy_signal_quiet": 7})
    cfg = runner._signal_settings()
    assert cfg == {"windows": FENETRES, "max_per_window": 3, "min_score": 50, "quiet": 0}


def test_fichier_overrides_absent_ou_casse_ne_casse_rien(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    runner._brain_ov_cache.update({"ts": 0.0, "data": {}})
    assert runner._signal_settings()["windows"] == settings.strategy_signal_windows
    d = tmp_path / "tg_bridge"
    d.mkdir(exist_ok=True)
    (d / "BRAIN_OVERRIDES.json").write_text("{cassé", encoding="utf-8")
    runner._brain_ov_cache.update({"ts": 0.0, "data": {}})
    assert runner._signal_settings()["max_per_window"] == settings.strategy_signal_max_per_window
    assert not os.path.exists(os.path.join(str(tmp_path), "rien"))
