"""UN REFUS DOIT POUVOIR S'EXPLIQUER APRÈS COUP, PAS SEULEMENT S'AFFIRMER.

Du 26/07 23h au 29/07 01h, `BLOCK_CLUSTER` a refusé 450 setups d'affilée — 100 % de la production
pendant ~50 heures — alors que le compte ne portait que 3 trades. Impossible de trancher entre
« le plafond était réellement atteint » et « un compteur était resté figé » : on journalisait le
VERDICT (`guard_reason=BLOCK_CLUSTER`) mais jamais les CHIFFRES qui l'avaient produit. Un blocage
légitime et une panne s'écrivaient exactement pareil dans la base.

Ce qui est testé ici : les compteurs décisifs partent dans `meta['guard_ctx']` → colonne `shadow`
(jsonb), donc interrogeables après coup ; et cet ajout ne change AUCUNE décision (règle d'or :
l'observation n'est jamais une porte).
"""
from orderflow.config import settings
from orderflow.strategy import runner


def _acct(tmp_path, **champs):
    """Écrit un ACCT.txt au format de l'EA (clé=valeur séparées par des barres)."""
    defauts = {"zday_loss": "0.00", "zday_profit": "0.00", "zstreak": "0", "zpos": "0",
               "zpending": "0", "zrisk": "0.0", "zcommitted": "0.0", "acct_committed": "0.0",
               "acct_risk": "0.0", "acct_unbounded": "0"}
    defauts.update({k: str(v) for k, v in champs.items()})
    (tmp_path / "ACCT.txt").write_text(
        "|".join(f"{k}={v}" for k, v in defauts.items()) + "\n", encoding="utf-8")
    return str(tmp_path)


def _sans_news(monkeypatch):
    """Neutralise le kill-switch news : ce test ne parle que des portes compte."""
    monkeypatch.setattr(settings, "strategy_news_kill_below", 0)
    monkeypatch.setattr(settings, "strategy_news_require_feed", False)


# --- 1. Quand le cluster bloque, on sait DE QUOI il parlait -------------------------------------

def test_un_refus_cluster_joint_les_compteurs_qui_ont_tranche(tmp_path, monkeypatch):
    _sans_news(monkeypatch)
    monkeypatch.setattr(settings, "strategy_cluster_max_positions", 2)
    runner._brain_ov_cache["ts"] = float("inf")      # cache chaud : aucun fichier d'override relu
    runner._brain_ov_cache["data"] = {}

    d = _acct(tmp_path, zpos=2, zpending=0)
    assert runner._block_reason(d) == "BLOCK_CLUSTER"

    ctx = runner._last_block_ctx
    assert ctx["zpos"] == 2.0
    assert ctx["zpending"] == 0.0
    assert ctx["open_positions"] == 2          # c'est CE nombre qui a été comparé au plafond
    assert ctx["cluster_cap"] == 2             # ... et CE plafond-là, override compris


# --- 2. Le cas qui était indécidable : plafond atteint, ou compteur figé ? -----------------------

def test_on_distingue_desormais_un_plafond_atteint_d_un_compteur_fige(tmp_path, monkeypatch):
    """Même verdict BLOCK_CLUSTER, deux causes opposées — c'est tout l'intérêt de guard_ctx."""
    _sans_news(monkeypatch)
    monkeypatch.setattr(settings, "strategy_cluster_max_positions", 2)
    runner._brain_ov_cache["ts"] = float("inf")
    runner._brain_ov_cache["data"] = {}

    # (a) plafond légitimement atteint : 2 positions réellement ouvertes
    runner._block_reason(_acct(tmp_path, zpos=2, zpending=0))
    legitime = dict(runner._last_block_ctx)

    # (b) aucune position ouverte, mais 5 ordres en attente jamais nettoyés → même refus
    runner._block_reason(_acct(tmp_path, zpos=0, zpending=5))
    suspect = dict(runner._last_block_ctx)

    assert legitime["zpos"] == 2.0 and legitime["zpending"] == 0.0
    assert suspect["zpos"] == 0.0 and suspect["zpending"] == 5.0
    # Le verdict seul ne les sépare pas ; les compteurs, si.
    assert legitime != suspect


# --- 3. RÈGLE D'OR : observer ne doit RIEN bloquer ----------------------------------------------

def test_les_compteurs_sont_remplis_meme_quand_rien_ne_bloque(tmp_path, monkeypatch):
    _sans_news(monkeypatch)
    monkeypatch.setattr(settings, "strategy_cluster_max_positions", 2)
    runner._brain_ov_cache["ts"] = float("inf")
    runner._brain_ov_cache["data"] = {}

    assert runner._block_reason(_acct(tmp_path, zpos=0, zpending=0)) == ""
    assert runner._last_block_ctx["open_positions"] == 0     # observé, sans conséquence


def test_ajouter_l_observation_ne_change_aucun_verdict(tmp_path, monkeypatch):
    """Les portes tranchent exactement comme avant : mêmes entrées, mêmes raisons."""
    _sans_news(monkeypatch)
    runner._brain_ov_cache["ts"] = float("inf")
    runner._brain_ov_cache["data"] = {}
    monkeypatch.setattr(settings, "strategy_cluster_max_positions", 2)

    cas = [
        (dict(zday_loss=2.5), "BLOCK_DAILY_LOSS"),          # perte-jour d'abord
        (dict(zday_profit=1.5), "BLOCK_DAILY_TARGET"),
        (dict(zstreak=3), "BLOCK_LOSS_STREAK"),
        (dict(zpos=2), "BLOCK_CLUSTER"),
        (dict(acct_unbounded=1), "BLOCK_ACCOUNT_EXPOSURE"),  # position sans SL : priorité absolue
        (dict(), ""),
    ]
    for champs, attendu in cas:
        assert runner._block_reason(_acct(tmp_path, **champs)) == attendu, champs
