"""LE PLAN PUBLIÉ DOIT DÉCRIRE LA CARTE D'AUJOURD'HUI.

Constat du 21/07 : le feed POI est écrit depuis l'UNION « setups du tour + setups du CACHE ». Un
setup repris du cache repartait avec le statut de zone qu'il portait au moment de sa mise en cache.
Cas réel journalisé : USTECm:M15:FVG:supply:29415.9 — ordre 2987460826 resté vivant ~30 min sur une
zone que la carte avait déjà abandonnée, jusqu'au ZONE_CANCEL_ABSENT.

Les cours : « après un CHoCH, TOUTES les zones du sens précédent deviennent invalides d'un coup »
(DEEP_SMART_MONEY_CONCEPTS.md:244) ; « comblée entièrement → plus d'imbalance » (:288).

MAIS la correction est volontairement ÉTROITE : seul un statut DUR retire un setup. L'absence du
tour ne retire rien — c'est ce que l'anti-churn protège, et la règle absolue de l'utilisateur est
qu'un ordre en attente ne s'annule jamais sans raison dure.
"""
from orderflow.strategy.runner import ZONE_STATUTS_MORTS, _zone_morte


def test_une_zone_invalidee_tue_son_plan():
    carte = {"USTECm:M15:FVG:supply:29415.9:29441.71": "invalidated"}
    assert _zone_morte(carte, "USTECm:M15:FVG:supply:29415.9:29441.71") is True


def test_une_zone_mitigee_ou_invalidee_par_choch_aussi():
    for statut in ("mitigated", "choch_invalidated"):
        assert _zone_morte({"Z": statut}, "Z") is True
    assert set(ZONE_STATUTS_MORTS) == {"invalidated", "choch_invalidated", "mitigated"}


def test_une_zone_saine_garde_son_plan():
    assert _zone_morte({"Z": "fresh"}, "Z") is False
    assert _zone_morte({"Z": "armed"}, "Z") is False
    assert _zone_morte({"Z": "context"}, "Z") is False


def test_une_zone_ABSENTE_de_la_carte_ne_retire_RIEN():
    """LE point de sécurité : l'absence n'est pas une invalidation. C'est exactement le cas que
    l'anti-churn existe pour couvrir (confirmation order-flow qui clignote) — et le retirer
    rouvrirait la valse d'ordres de la mi-juillet."""
    assert _zone_morte({}, "ZONE_INCONNUE") is False
    assert _zone_morte({"AUTRE": "invalidated"}, "ZONE_INCONNUE") is False


def test_la_jambe_B_suit_le_sort_de_sa_zone():
    """Le scénario B porte un zone_id suffixé « :B » alors que sa ZONE est la même que celle du
    scénario A. Sans retirer le suffixe, la jambe B survivrait à l'invalidation qui tue sa jumelle."""
    carte = {"GBPUSDm:H1:OB:demand:1.3:1.29": "invalidated"}
    assert _zone_morte(carte, "GBPUSDm:H1:OB:demand:1.3:1.29") is True
    assert _zone_morte(carte, "GBPUSDm:H1:OB:demand:1.3:1.29:B") is True


def test_la_jambe_B_d_une_zone_saine_survit():
    carte = {"GBPUSDm:H1:OB:demand:1.3:1.29": "fresh"}
    assert _zone_morte(carte, "GBPUSDm:H1:OB:demand:1.3:1.29:B") is False


# --- Bout en bout : l'anti-churn doit SURVIVRE à cette correction ------------------------------

def test_bout_en_bout_un_setup_du_cache_absent_du_tour_reste_publie(tmp_path, monkeypatch):
    """Direction RISQUÉE de ce correctif : si l'absence retirait un setup, l'EA annulerait les
    ordres posés dessus. Ce test échoue si quelqu'un durcit la condition un jour."""
    import asyncio
    import time as _t

    from orderflow.config import settings
    from orderflow.strategy import runner
    from orderflow.strategy.types import Setup
    from test_horizons import _StorageBidon, _write_bars

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    now = _t.time()
    for tf in ("D1", "H4", "H1", "M15"):
        _write_bars(tmp_path, "BTCUSDm", tf, now)
    runner._setup_cache.clear()
    runner._signals_index.clear()

    fantome = Setup(symbol="BTCUSDm", instrument_class="crypto", tf="H4", kind="OB", side="demand",
                    direction="long", zone_id="BTCUSDm:H4:OB:demand:777:776", entry=1.0, sl=0.9,
                    tp=1.1, rr=1.0, atr=0.1, risk_pct=1.0, bias_d1="long", bias_h4="long",
                    pd_side="discount", fib_pos=0.3, swept=False, confirm_mode="direct",
                    confirm_score=0.5, meta={})
    runner._setup_cache["BTCUSDm"] = {fantome.zone_id: fantome}
    etat = {fantome.zone_id: {"status": "ARME", "expiry_ts": now + 86400}}

    asyncio.run(runner.process_symbol(_StorageBidon(), "BTCUSDm", etat, now))

    # sa zone n'existe dans AUCUNE carte de ce tour → statut inconnu → il DOIT survivre
    assert fantome.zone_id in runner._setup_cache.get("BTCUSDm", {})
    assert not _zone_morte({}, fantome.zone_id)


# --- L'expiration ne doit plus pouvoir doubler ---------------------------------------------------

def test_l_expiration_est_replafonnee_a_la_duree_annoncee(tmp_path, monkeypatch):
    """Cas réel du 21/07 : USTECm:H4:FVG:supply:29361.12 vivait 96,00 h alors que le réglage dit 48.
    `prior_expiry` était réutilisé sans borne. Le réglage annonçait 48, le système vivait 96."""
    import asyncio
    import time as _t

    from orderflow.config import settings
    from orderflow.strategy import runner
    from test_horizons import _StorageBidon, _write_bars

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    # 19/08 : ce test vérifie la PLOMBERIE (horizons/expiration/pause), pas la règle
    # d'entrée. La séquence cassure→retest des injonctions du 17/08 est donc explicitement
    # désarmée ici : sinon ces bougies synthétiques, qui ne contiennent aucune cassure
    # suivie d'un retest, ne produiraient plus aucun setup et le test parlerait d'autre chose.
    monkeypatch.setattr(settings, "strategy_retest_enforce", False)
    monkeypatch.setattr(settings, "strategy_zone_expiry_hours", 48)
    monkeypatch.setattr(settings, "strategy_gate_require_proof_for_live", False)
    now = _t.time()
    for tf in ("D1", "H4", "H1", "M15"):
        _write_bars(tmp_path, "BTCUSDm", tf, now)
    runner._setup_cache.clear()
    runner._signals_index.clear()

    storage = _StorageBidon()
    asyncio.run(runner.process_symbol(storage, "BTCUSDm", {}, now))
    assert storage.setups, "il faut au moins un setup pour tester"
    zid = storage.setups[0]["setup_id"]

    # on rejoue la passe avec un suivi dont l'expiration a DÉRIVÉ à 96 h après l'annonce
    etat = {zid: {"status": "ARME", "announced_ts": now, "last_seen_ts": now,
                  "expiry_ts": now + 96 * 3600, "symbol": "BTCUSDm"}}
    runner._setup_cache.clear()
    runner._signals_index.clear()
    storage2 = _StorageBidon()
    asyncio.run(runner.process_symbol(storage2, "BTCUSDm", etat, now + 60))

    poi = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8")
    for ligne in poi.splitlines():
        if zid in ligne:
            champs = dict(kv.split("=", 1) for kv in ligne.split("|") if "=" in kv)
            heures = (int(champs["expiry"]) / 1000.0 - now) / 3600.0
            assert heures <= 48.01, f"expiration replafonnée attendue <= 48 h, obtenue {heures:.2f} h"
            break
