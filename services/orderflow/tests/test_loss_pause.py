"""APRÈS UNE PERTE SUR UN INSTRUMENT : OBSERVATION SEULE, PLUS AUCUNE RETENUE.

J'avais transformé cette observation en PORTE (60 min, 4 h après 2 pertes) à la suite de l'incident
USDCHF du 21/07. C'était une INVENTION : l'utilisateur ne l'a jamais demandée, et aucun cours ne la
prescrit — zéro occurrence de « par actif / par paire » dans formations/. Les cours bornent par
SÉANCE et par COMPTE (« arrêter de trader après 3 trades perdants consécutifs »,
DEEP_ALTI_SUPPORTS.md:528) et disent l'INVERSE sur la re-entrée (« après une perte, ne pas
abandonner : revenir chercher la prochaine opportunité », DEEP_STRATEGIE_RENTABLE.md:208).

Ce qui est testé ici : la fenêtre est ANNOTÉE (donc mesurable : « re-rentrer juste après une perte
coûte-t-il quelque chose ? ») et ne retient RIEN — conformément à la règle d'or de la charte.
"""
import asyncio
import json
import logging
import time

from orderflow.config import settings
from orderflow.strategy import runner
from orderflow.strategy.types import Setup

from test_horizons import _StorageBidon, _write_bars


def _mk(zid="BTCUSDm:H4:OB:demand:1:0", symbol="BTCUSDm"):
    return Setup(symbol=symbol, instrument_class="crypto", tf="H4", kind="OB", side="demand",
                 direction="long", zone_id=zid, entry=1.0, sl=0.9, tp=1.1, rr=1.0, atr=0.1,
                 risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.3,
                 swept=False, confirm_mode="direct", confirm_score=0.5, meta={})


def _reset(monkeypatch, first=60, repeat=240):
    """État propre + réglages connus (les overrides du panneau ⚙️ sont neutralisés)."""
    runner._loss_pause.clear()
    runner._loss_pause_logged.clear()
    runner._brain_ov_cache["ts"] = time.time()      # cache chaud → _brain_overrides ne relit aucun fichier
    runner._brain_ov_cache["data"] = {}
    monkeypatch.setattr(settings, "strategy_loss_pause_min", first)
    monkeypatch.setattr(settings, "strategy_loss_pause_repeat_min", repeat)


# --- 1. Une perte met SON actif en pause, pas les autres ---------------------------------------

def test_une_perte_ne_met_en_pause_que_son_actif(monkeypatch):
    _reset(monkeypatch)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12.40", now, event_id="ev1")

    assert runner._loss_pause_remaining("USDCHFm", now) == 60 * 60
    assert runner._loss_pause_remaining("EURUSDm", now) == 0.0      # les autres actifs continuent
    assert runner._loss_pause_remaining("BTCUSDm", now) == 0.0


# --- 2. Pendant la pause : rien au feed, MAIS tout reste mesuré ---------------------------------

def test_apres_une_perte_les_setups_sont_annotes_mais_jamais_retenus(monkeypatch, caplog):
    _reset(monkeypatch)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12.40", now, event_id="ev1")
    candidats = [_mk("USDCHFm:H4:OB:demand:1:0", "USDCHFm"),
                 _mk("USDCHFm:H1:FVG:demand:2:1", "USDCHFm")]

    with caplog.at_level(logging.INFO, logger="orderflow.strategy"):
        posables = runner._apply_loss_pause("USDCHFm", candidats, now + 60)

    assert len(posables) == 2 and len(candidats) == 2       # rien n'est retiré
    from orderflow.strategy import risk_guards
    for s in candidats:
        assert s.meta["loss_pause"] == ""                   # plus AUCUNE raison de blocage
        assert s.meta["apres_perte_obs"] == "RECENTE"       # ...mais l'observation est écrite
        assert s.meta["apres_perte_streak"] == 1
        assert s.meta["apres_perte_min"] > 0
    # la porte n'existe plus nulle part : ni comme blocage souple, ni comme blocage dur
    assert not risk_guards.is_soft_block("PAUSE_APRES_PERTE")
    assert "PAUSE_APRES_PERTE" not in risk_guards.SOFT_BLOCKS
    assert "ANNOT" in caplog.text.upper() or "observation" in caplog.text


def test_le_feed_ne_porte_plus_aucun_blocage_apres_une_perte(tmp_path, monkeypatch):
    """Bout en bout : après un stop touché, l'actif repart normalement au feed, sans blocage.
    (Cap actif+sens désactivé ici pour ISOLER le comportement pause-après-perte : sinon le cap
    « une idée par actif+sens » bloque légitimement les horizons courts et masquerait le test.)"""
    _reset(monkeypatch)
    now = time.time()
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_gate_require_proof_for_live", False)
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", False)
    # 19/08 : ce test vérifie la PLOMBERIE (horizons/expiration/pause), pas la règle
    # d'entrée. La séquence cassure→retest des injonctions du 17/08 est donc explicitement
    # désarmée ici : sinon ces bougies synthétiques, qui ne contiennent aucune cassure
    # suivie d'un retest, ne produiraient plus aucun setup et le test parlerait d'autre chose.
    monkeypatch.setattr(settings, "strategy_retest_enforce", False)
    for tf in ("D1", "H4", "H1", "M15"):
        _write_bars(tmp_path, "BTCUSDm", tf, now)
    runner._setup_cache.clear()
    runner._signals_index.clear()

    runner._note_trade_exit("BTCUSDm", "EXIT_SL", "-30", now, event_id="ev1")
    storage = _StorageBidon()
    asyncio.run(runner.process_symbol(storage, "BTCUSDm", {}, now))

    poi = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8")
    assert "BTCUSDm:" in poi
    assert "PAUSE_APRES_PERTE" not in poi                   # la porte inventée a disparu du feed
    for ligne in poi.splitlines():
        if "BTCUSDm:" in ligne:
            champs = dict(kv.split("=", 1) for kv in ligne.split("|") if "=" in kv)
            assert champs.get("block", "") == "" and champs.get("block_soft", "") == ""
    assert storage.setups                                   # la mesure, elle, continue


# --- 3. 2e perte consécutive = pause longue ; un gain remet le compteur à zéro -------------------

def test_deuxieme_perte_consecutive_allonge_la_pause(monkeypatch):
    _reset(monkeypatch)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12", now, event_id="ev1")
    assert runner._loss_pause_remaining("USDCHFm", now) == 60 * 60

    plus_tard = now + 7200                                  # 1re pause déjà expirée
    assert runner._loss_pause_remaining("USDCHFm", plus_tard) == 0.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-9", plus_tard, event_id="ev2")
    assert runner._loss_pause_remaining("USDCHFm", plus_tard) == 240 * 60   # pause longue


def test_un_gain_remet_le_compteur_a_zero(monkeypatch):
    _reset(monkeypatch)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12", now, event_id="ev1")
    runner._note_trade_exit("USDCHFm", "EXIT_TP", "18.5", now + 10, event_id="ev2")

    assert runner._loss_pause_remaining("USDCHFm", now + 20) == 0.0         # pause levée
    # …et la perte SUIVANTE repart de la pause courte, pas de la longue
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-7", now + 30, event_id="ev3")
    assert runner._loss_pause_remaining("USDCHFm", now + 30) == 60 * 60


def test_sortie_neutre_ne_compte_ni_perte_ni_gain(monkeypatch):
    """Une clôture manuelle à l'équilibre n'est pas une perte mesurée : on ne pénalise pas."""
    _reset(monkeypatch)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_OTHER", "0", now, event_id="ev1")
    assert runner._loss_pause_remaining("USDCHFm", now) == 0.0


def test_meme_evenement_rejoue_ne_compte_pas_deux_fois(monkeypatch):
    """Le journal ZONE_EVENTS peut être rejoué (redémarrage) : la pause ne doit pas s'allonger toute
    seule en passant de « 1re perte » à « 2e perte consécutive » sans nouvelle perte réelle."""
    _reset(monkeypatch)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12", now, event_id="ev1")
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12", now + 1, event_id="ev1")
    assert runner._loss_pause["USDCHFm"]["streak"] == 1
    assert runner._loss_pause_remaining("USDCHFm", now) == 60 * 60


# --- 4. La pause expire d'elle-même ; l'état survit à un rechargement ----------------------------

def test_la_pause_expire_d_elle_meme(monkeypatch):
    _reset(monkeypatch)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12", now, event_id="ev1")
    assert runner._loss_pause_remaining("USDCHFm", now + 59 * 60) > 0
    assert runner._loss_pause_remaining("USDCHFm", now + 60 * 60) == 0.0
    # …et l'actif redevient posable sans intervention
    candidats = [_mk("USDCHFm:H4:OB:demand:1:0", "USDCHFm")]
    assert runner._apply_loss_pause("USDCHFm", candidats, now + 61 * 60) == candidats


def test_l_etat_survit_a_un_rechargement(tmp_path, monkeypatch):
    _reset(monkeypatch)
    now = 1_000_000.0
    p = str(tmp_path / "loss_pause.json")
    assert runner._load_loss_pause(p) == {}                  # absent → vide (fail-safe)

    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12", now, event_id="ev1")
    runner._save_loss_pause(p, runner._loss_pause)

    runner._loss_pause.clear()                               # simule un redémarrage du cerveau
    assert runner._loss_pause_remaining("USDCHFm", now) == 0.0
    runner._loss_pause.update(runner._load_loss_pause(p))
    assert runner._loss_pause_remaining("USDCHFm", now) == 60 * 60
    assert runner._loss_pause["USDCHFm"]["last_event"] == "ev1"

    (tmp_path / "casse.json").write_text("{pas du json", encoding="utf-8")
    assert runner._load_loss_pause(str(tmp_path / "casse.json")) == {}   # cassé → aucune retenue


# --- 5. Pause réglée à 0 = comportement d'avant --------------------------------------------------

def test_pause_a_zero_retablit_le_comportement_d_avant(monkeypatch):
    _reset(monkeypatch, first=0, repeat=0)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12", now, event_id="ev1")

    assert runner._loss_pause_remaining("USDCHFm", now) == 0.0
    candidats = [_mk("USDCHFm:H4:OB:demand:1:0", "USDCHFm")]
    assert runner._apply_loss_pause("USDCHFm", candidats, now) == candidats
    assert "feed_skip" not in candidats[0].meta


def test_reglages_relus_a_chaud_avec_bornes(tmp_path, monkeypatch):
    """Le panneau ⚙️ pilote les deux durées ; hors borne = ignoré (on retombe sur le défaut config)."""
    _reset(monkeypatch)
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    (tmp_path / "tg_bridge").mkdir()
    (tmp_path / "tg_bridge" / "BRAIN_OVERRIDES.json").write_text(json.dumps(
        {"strategy_loss_pause_min": 15, "strategy_loss_pause_repeat_min": 99999}), encoding="utf-8")
    runner._brain_ov_cache["ts"] = 0.0                        # force la relecture

    cfg = runner._loss_pause_settings()
    assert cfg["first"] == 15                                 # override pris
    assert cfg["repeat"] == settings.strategy_loss_pause_repeat_min   # hors borne → défaut config

    # la durée est calculée à la volée : mettre 0 lève une pause DÉJÀ en cours, tout de suite
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12", now, event_id="ev1")
    assert runner._loss_pause_remaining("USDCHFm", now) == 15 * 60
    (tmp_path / "tg_bridge" / "BRAIN_OVERRIDES.json").write_text(
        json.dumps({"strategy_loss_pause_min": 0}), encoding="utf-8")
    runner._brain_ov_cache["ts"] = 0.0
    assert runner._loss_pause_remaining("USDCHFm", now) == 0.0


# --- 4. Le CACHE ne doit jamais figer une raison de blocage (bug trouvé en production 21/07) -----

def test_un_blocage_perime_ne_survit_pas_dans_le_cache(tmp_path, monkeypatch):
    """POI_USDCADm.txt réécrivait `block=PAUSE_APRES_PERTE` des heures après le retrait de la porte.

    Cause : le POI est écrit depuis l'UNION « setups du tour + setups du CACHE », mais le calcul des
    blocages ne tournait que sur les setups DU TOUR. Un setup encore VIVANT dans le cycle de vie mais
    absent du tour (confirmation qui clignote) repartait donc au feed avec sa raison GELÉE — et comme
    cette raison n'était plus « souple », elle sortait en blocage DUR : l'EA aurait annulé l'ordre.

    Le cas est reproduit fidèlement : le setup est dans le CACHE et dans `state`, mais PAS produit
    par la passe en cours (zone_id introuvable dans les barres)."""
    _reset(monkeypatch)
    now = time.time()
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_gate_require_proof_for_live", False)
    for tf in ("D1", "H4", "H1", "M15"):
        _write_bars(tmp_path, "BTCUSDm", tf, now)
    runner._setup_cache.clear()
    runner._signals_index.clear()

    # un setup ORPHELIN : vivant dans le cycle de vie, absent des barres, porteur d'un blocage périmé
    fantome = _mk("BTCUSDm:H4:OB:demand:999:998", "BTCUSDm")
    fantome.guard_reason = "PAUSE_APRES_PERTE"
    fantome.meta["block_hard"] = "PAUSE_APRES_PERTE"
    runner._setup_cache["BTCUSDm"] = {fantome.zone_id: fantome}
    etat = {fantome.zone_id: {"status": "ARME", "expiry_ts": now + 86400}}

    asyncio.run(runner.process_symbol(_StorageBidon(), "BTCUSDm", etat, now))

    # LE point du test : le setup repris du CACHE a bien traversé le recalcul des blocages.
    assert fantome.guard_reason != "PAUSE_APRES_PERTE", (
        "la raison de blocage d'un setup du cache doit être RECALCULÉE, jamais recopiée telle quelle")
    assert fantome.meta.get("block_hard") != "PAUSE_APRES_PERTE"
    poi = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8")
    assert "PAUSE_APRES_PERTE" not in poi
