"""LOT 2 — les ordres en attente ne sont plus annulés pour rien.

Deux mécanismes, deux tests :
 1) BLOCAGE SOUPLE : un plafond de CAPACITÉ (cluster, exposition, plafond d'horizon) retient la pose
    d'un NOUVEL ordre mais ne doit PAS faire annuler un ordre déjà posé. L'EA annule sur `block=` :
    ces raisons partent donc dans `block_soft=`, que l'EA ignore — la raison reste lisible.
 2) HYSTÉRÉSIS NEWS : une fois un symbole écarté pour news, on ne repose rien avant la FIN de la
    fenêtre (le blocage clignotait : 10 annulations news en 6 h le 20/07).
"""
import time

from orderflow.strategy import feeds, news
from orderflow.strategy import risk_guards as rg
from orderflow.strategy.types import Bias, Setup


def _setup(zid="EURUSDm:H4:OB:demand:1.10:1.09", guard="", meta=None):
    return Setup(symbol="EURUSDm", instrument_class="fx", tf="H4", kind="OB", side="demand",
                 direction="long", zone_id=zid, entry=1.10, sl=1.09, tp=1.11, rr=1.0, atr=0.01,
                 risk_pct=0.75, bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.3,
                 swept=True, confirm_mode="price_action", confirm_score=0.8, guard_reason=guard,
                 meta=dict(meta or {}))


def _fields(line: str) -> dict:
    return dict(part.split("=", 1) for part in line.strip().split("|"))


def _write(tmp_path, block_reason="", guard="", meta=None):
    feeds._last_poi_sig.clear()
    feeds._last_poi_write.clear()
    bias = Bias(symbol="EURUSDm", d1="long", h4="long", direction="long")
    feeds.write_feeds(str(tmp_path), "EURUSDm", bias, [_setup(guard=guard, meta=meta)],
                      int(time.time() * 1000) + 3_600_000, block_reason=block_reason)
    return _fields((tmp_path / "POI_EURUSDm.txt").read_text(encoding="utf-8"))


# --- 1) blocage souple vs dur -------------------------------------------------------------------

def test_raisons_de_capacite_sont_souples():
    assert rg.is_soft_block("BLOCK_CLUSTER")
    assert rg.is_soft_block("BLOCK_EXPOSURE")
    assert rg.is_soft_block("BLOCK_HORIZON_CAP")
    assert rg.is_soft_block("BLOCK_ACCOUNT_EXPOSURE")
    # « arrête-toi pour aujourd'hui » et « ne trade pas dans la mine » restent DURS
    for dur in ("BLOCK_DAILY_LOSS", "BLOCK_DAILY_TARGET", "BLOCK_LOSS_STREAK",
                "BLOCK_NEWS", "BLOCK_NEWS_USD", "BLOCK_MARKET_CLOSED", "BLOCK_LTF_STALE"):
        assert not rg.is_soft_block(dur)
    assert not rg.is_soft_block("") and not rg.is_soft_block(None)


def test_split_block_trie_sans_rien_perdre():
    assert rg.split_block("BLOCK_CLUSTER", "") == ("", "BLOCK_CLUSTER")
    assert rg.split_block("BLOCK_DAILY_LOSS", "") == ("BLOCK_DAILY_LOSS", "")
    # un dur ET un souple : les deux sont transmis, chacun dans son champ
    assert rg.split_block("BLOCK_NEWS_USD", "BLOCK_HORIZON_CAP") == ("BLOCK_NEWS_USD", "BLOCK_HORIZON_CAP")
    assert rg.split_block("", "BLOCK_HORIZON_CAP") == ("", "BLOCK_HORIZON_CAP")
    assert rg.split_block("", "") == ("", "")


def test_feed_ne_met_plus_le_cluster_dans_block(tmp_path):
    f = _write(tmp_path, block_reason="BLOCK_CLUSTER")
    assert f["block"] == ""                      # l'EA n'annule pas : l'ordre posé survit
    assert f["block_soft"] == "BLOCK_CLUSTER"    # la raison reste visible (transparence)


def test_feed_garde_les_blocages_durs(tmp_path):
    f = _write(tmp_path, block_reason="BLOCK_DAILY_LOSS")
    assert f["block"] == "BLOCK_DAILY_LOSS" and f["block_soft"] == ""


def test_plafond_horizon_du_setup_est_souple(tmp_path):
    f = _write(tmp_path, block_reason="", guard="BLOCK_HORIZON_CAP")
    assert f["block"] == "" and f["block_soft"] == "BLOCK_HORIZON_CAP"


def test_feed_sans_blocage_reste_vierge(tmp_path):
    f = _write(tmp_path)
    assert f["block"] == "" and f["block_soft"] == ""


def test_capacite_redevient_dure_quand_aucun_ordre_nexiste(tmp_path):
    """« Ne pas poser un NOUVEL ordre » ≠ « annuler l'existant ». Si le cerveau SAIT qu'aucun ordre
    n'est posé sur cette zone, la raison de capacité peut redevenir dure : il n'y a rien à annuler
    et l'EA s'abstient simplement de poser."""
    f = _write(tmp_path, block_reason="BLOCK_CLUSTER", meta={"order_placed": False})
    assert f["block"] == "BLOCK_CLUSTER" and f["block_soft"] == ""


def test_capacite_reste_souple_quand_lordre_est_deja_pose(tmp_path):
    f = _write(tmp_path, block_reason="BLOCK_CLUSTER", meta={"order_placed": True})
    assert f["block"] == "" and f["block_soft"] == "BLOCK_CLUSTER"


def test_dans_le_doute_on_protege_lordre_existant(tmp_path):
    """Flag absent (état inconnu) → SOUPLE : le défaut ne doit jamais faire annuler un ordre."""
    f = _write(tmp_path, block_reason="BLOCK_EXPOSURE")
    assert f["block"] == "" and f["block_soft"] == "BLOCK_EXPOSURE"


def test_un_blocage_dur_reste_dur_meme_sans_ordre_pose(tmp_path):
    f = _write(tmp_path, block_reason="BLOCK_NEWS_USD", meta={"order_placed": False})
    assert f["block"] == "BLOCK_NEWS_USD" and f["block_soft"] == ""


# --- 2) hystérésis news -------------------------------------------------------------------------

def test_hold_until_couvre_la_fin_de_fenetre():
    now = 1_000_000.0
    # event dans 10 min, fenêtre ±30 min → on tient jusqu'à event+30 = now+40 min
    assert news.hold_until(now, {"block": True, "mins": 10.0}, window_min=30) == now + 40 * 60
    # event passé depuis 10 min → il reste 20 min de fenêtre
    assert news.hold_until(now, {"block": True, "mins": -10.0}, window_min=30) == now + 20 * 60
    # event déjà passé au-delà de la fenêtre → plus rien à tenir (jamais de valeur négative)
    assert news.hold_until(now, {"block": True, "mins": -45.0}, window_min=30) == now
    # sans horodatage (kill-switch global AI_NEWS) → une fenêtre pleine, pas une devinette plus fine
    assert news.hold_until(now, {"block": True}, window_min=30) == now + 30 * 60
    assert news.hold_until(now, None, window_min=30) == now + 30 * 60


def test_hysteresis_empeche_le_va_et_vient():
    """Simulation du cycle du runner : blocage au tour 1, calendrier « éteint » au tour 2 → on
    MAINTIENT le refus jusqu'à la fin de la fenêtre, puis on rouvre."""
    hold: dict[str, float] = {}
    now = 1_000_000.0
    until = news.hold_until(now, {"block": True, "mins": 5.0}, window_min=30)
    hold["EURUSDm"] = until
    # tour suivant, 2 minutes plus tard : plus de blocage calculé, mais la fenêtre court toujours
    assert now + 120 < hold["EURUSDm"]
    # une heure plus tard : la fenêtre est passée, la porte se rouvre d'elle-même
    assert now + 3600 > hold["EURUSDm"]
