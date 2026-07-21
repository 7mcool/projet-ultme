"""PAUSE PAR INSTRUMENT APRÈS UNE PERTE (anti revenge-trade).

Le système n'avait AUCUNE mémoire par actif : le seul compteur était global (zstreak, côté EA).
USDCHFm a donc été rejoué immédiatement après un stop touché, puis a reperdu. Les cours interdisent
de re-rentrer SOUS LE COUP d'une perte (DEEP_ALTI_BOOT_CAMP.md:216 et 636) mais n'interdisent pas de
retrader l'actif plus tard : ce qui est testé ici est bien une PAUSE, pas un bannissement.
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

def test_pendant_la_pause_aucun_setup_ne_part_au_feed_mais_tout_reste_mesure(monkeypatch, caplog):
    _reset(monkeypatch)
    now = 1_000_000.0
    runner._note_trade_exit("USDCHFm", "EXIT_SL", "-12.40", now, event_id="ev1")
    candidats = [_mk("USDCHFm:H4:OB:demand:1:0", "USDCHFm"),
                 _mk("USDCHFm:H1:FVG:demand:2:1", "USDCHFm")]

    with caplog.at_level(logging.INFO, logger="orderflow.strategy"):
        posables = runner._apply_loss_pause("USDCHFm", candidats, now + 60)

    # CORRECTIF 21/07 : la pause est un blocage SOUPLE. Elle NE RETIRE PAS du feed — sinon l'EA
    # annulerait les ordres DÉJÀ POSÉS sur cet actif (règle : un ordre en attente ne risque rien).
    # Elle marque la raison ; c'est le champ `block` du feed qui empêche une NOUVELLE pose.
    assert len(posables) == 2 and len(candidats) == 2               # rien n'est retiré ni supprimé
    from orderflow.strategy import risk_guards
    for s in candidats:                                            # la raison est écrite et mesurable
        assert s.meta["loss_pause"] == "PAUSE_APRES_PERTE"
        assert risk_guards.is_soft_block(s.meta["loss_pause"])      # → l'ordre déjà posé survit
        assert s.meta["loss_pause_streak"] == 1
        assert s.meta["loss_pause_left_min"] > 0
    assert "PAUSE APRÈS PERTE" in caplog.text or "pause après perte" in caplog.text
    # un autre actif, lui, passe intact (aucune meta de retenue posée)
    autre = [_mk("EURUSDm:H4:OB:demand:1:0", "EURUSDm")]
    assert runner._apply_loss_pause("EURUSDm", autre, now + 60) == autre
    assert "loss_pause" not in autre[0].meta


def test_passe_complete_le_symbole_en_pause_ne_pose_rien_mais_reste_persiste(tmp_path, monkeypatch):
    """Bout en bout : le feed POI de l'actif en pause est vide, alors que ses setups sont TOUJOURS
    insérés en base (la mesure ne s'arrête pas, seule la pose est retenue)."""
    _reset(monkeypatch)
    now = time.time()
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    for tf in ("D1", "H4", "H1", "M15"):
        _write_bars(tmp_path, "BTCUSDm", tf, now)
    runner._setup_cache.clear()
    runner._signals_index.clear()

    # référence : sans pause, l'actif alimente bien le feed POI
    storage = _StorageBidon()
    asyncio.run(runner.process_symbol(storage, "BTCUSDm", {}, now))
    poi_avant = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8")
    assert "BTCUSDm" in poi_avant and storage.setups

    # même passe, actif en pause après un stop touché
    runner._setup_cache.clear()
    runner._signals_index.clear()
    runner._note_trade_exit("BTCUSDm", "EXIT_SL", "-30", now, event_id="ev1")
    storage2 = _StorageBidon()
    asyncio.run(runner.process_symbol(storage2, "BTCUSDm", {}, now))

    poi_pendant = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8")
    # La zone RESTE dans le feed (sinon l'EA annulerait les ordres déjà posés sur cet actif), mais
    # elle porte la raison en blocage SOUPLE : pas de NOUVELLE pose, l'existant garde sa place.
    assert "BTCUSDm:" in poi_pendant
    assert "PAUSE_APRES_PERTE" in poi_pendant
    # Deux cas, tous deux justes :
    #  - AUCUN ordre encore posé  → la raison devient DURE : rien à annuler, l'EA s'abstient de poser ;
    #  - un ordre DÉJÀ posé       → la raison reste SOUPLE : l'EA garde l'ordre en place.
    for ligne in poi_pendant.splitlines():
        if "BTCUSDm:" in ligne:
            champs = dict(kv.split("=", 1) for kv in ligne.split("|") if "=" in kv)
            assert "PAUSE_APRES_PERTE" in (champs.get("block", ""), champs.get("block_soft", ""))

    # Avec un ordre déjà posé sur la zone, la pause NE DOIT PAS le faire annuler.
    from orderflow.strategy import feeds as feeds_mod, risk_guards
    assert risk_guards.is_soft_block("PAUSE_APRES_PERTE")
    for s_ in storage2.setups:
        pass
    setup = _mk("BTCUSDm:H4:OB:demand:9:8", "BTCUSDm")
    setup.guard_reason = "PAUSE_APRES_PERTE"
    setup.meta["order_placed"] = True                      # un ordre dort déjà sur cette zone
    ligne = feeds_mod.poi_line(setup, 1, 2, *feeds_mod.risk_guards_mod.split_block("", setup.guard_reason))
    champs = dict(kv.split("=", 1) for kv in ligne.split("|") if "=" in kv)
    assert champs.get("block", "") == "" and champs.get("block_soft") == "PAUSE_APRES_PERTE"
    assert storage2.setups                                  # …et les setups restent persistés/mesurés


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
