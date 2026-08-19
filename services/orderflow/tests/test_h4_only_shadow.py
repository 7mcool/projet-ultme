"""MOTEUR DE MESURE « 4h SEUL » (tag H4_ONLY_SHADOW) — ce qu'il doit faire, et surtout ce qu'il ne
doit JAMAIS faire.

Contexte honnête : « jamais contre le 4h » est LA règle des cours (et elle est mesurée : contre-biais
H4 = −36R en 16 jours). En revanche, écarter un actif parce que le JOUR est en range n'est enseigné
nulle part — c'est un choix de mise en œuvre de compute_bias, qui rendait 5 symboles sur 16 muets.
Ces tests protègent les deux bouts : la mesure existe, et la règle des cours reste intacte.
"""
import asyncio
import time

from orderflow.config import settings
from orderflow.strategy import bias as bs
from orderflow.strategy import runner
from orderflow.strategy.instruments import get
from orderflow.strategy.zone_registry import map_symbol
from tests._bars import UPTREND, UPTREND_OB, mkbar

OF_OK = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}


def _range_d1(n=14, base=25.0):
    """Jour SANS structure lisible → market_bias = 'range' (le cas qui rend un symbole muet)."""
    return [mkbar(base, base + 0.5, base - 0.5, base, i) for i in range(n)]


def _downtrend(K=50.0):
    """Miroir prix de UPTREND → tendance baissière propre (LH/LL)."""
    return [mkbar(K - b.open, K - b.low, K - b.high, K - b.close, i) for i, b in enumerate(UPTREND)]


# --- LE BIAIS DE SUBSTITUTION -------------------------------------------------------------------

def test_jour_en_range_et_4h_directionnel_donne_un_biais_de_mesure():
    b = bs.compute_bias("BTCUSDm", _range_d1(), UPTREND_OB)
    assert b.veto is True and b.d1 == "range"          # muet aujourd'hui pour cette SEULE raison
    ob = bs.h4_only_shadow_bias(b)
    assert ob is not None
    assert ob.direction == "long" and ob.h4 == "long"  # la direction vient du 4h
    assert ob.d1 == "range" and ob.veto is False       # le vrai biais du Jour est conservé tel quel


def test_4h_contredit_le_jour_ne_produit_jamais_rien():
    """LA RÈGLE DES COURS. Cette porte ne s'ouvre pas, même en mesure."""
    b = bs.compute_bias("BTCUSDm", UPTREND, _downtrend())
    assert b.veto is True and b.d1 == "long" and b.h4 == "short"
    assert bs.h4_only_shadow_bias(b) is None


def test_pas_de_mesure_quand_le_moteur_normal_produit_deja():
    b = bs.compute_bias("BTCUSDm", UPTREND_OB, UPTREND_OB)
    assert b.veto is False
    assert bs.h4_only_shadow_bias(b) is None


def test_pas_de_mesure_quand_le_4h_na_pas_de_direction():
    """Jour en range ET 4h en range : rien à substituer — on n'invente pas une direction."""
    b = bs.compute_bias("BTCUSDm", _range_d1(), _range_d1())
    assert b.veto is True and b.h4 == "range"
    assert bs.h4_only_shadow_bias(b) is None


# --- bias_override dans map_symbol --------------------------------------------------------------

def test_le_moteur_4h_seul_produit_des_setups_la_ou_le_moteur_normal_se_tait():
    ins = get("BTCUSDm")
    d1, h4 = _range_d1(), UPTREND_OB
    _, _, normaux = map_symbol(ins, d1, h4, of_state=OF_OK)
    assert normaux == []                                # muet : le Jour est en range

    ob = bs.h4_only_shadow_bias(bs.compute_bias(ins.symbol, d1, h4))
    biais, zones, mesures = map_symbol(ins, d1, h4, of_state=OF_OK, bias_override=ob)
    assert biais is ob and mesures                      # le biais imposé a bien court-circuité le calcul
    assert all(s.direction == "long" for s in mesures)  # sens du 4h
    # la ligne persistée dit la vérité : Jour en range, direction prise sur le 4h
    assert all(s.bias_d1 == "range" and s.bias_h4 == "long" for s in mesures)


def test_bias_override_absent_ne_change_rien():
    """Non-régression : le chemin de tout ce qui est EXÉCUTÉ ne bouge pas d'un iota."""
    ins = get("BTCUSDm")
    a = map_symbol(ins, UPTREND_OB, UPTREND_OB, of_state=OF_OK)
    b = map_symbol(ins, UPTREND_OB, UPTREND_OB, of_state=OF_OK, bias_override=None)
    assert a[0] == b[0]
    assert [s.zone_id for s in a[2]] == [s.zone_id for s in b[2]]
    assert [s.entry for s in a[2]] == [s.entry for s in b[2]]


# --- Passe complète du runner : mesuré, mais JAMAIS armé/notifié/publié -------------------------

_TF_S = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}


def _write_bars(tmp_path, symbol, tf, now, bars):
    """Série close et FRAÎCHE (la dernière bougie vient juste de clôturer)."""
    step = _TF_S[tf] * 1000
    last_open = int((now - _TF_S[tf]) * 1000)
    lignes = ["ts;open;high;low;close;volume"]
    n = len(bars)
    for i, b in enumerate(bars):
        ts = last_open - (n - 1 - i) * step
        lignes.append(f"{ts};{b.open};{b.high};{b.low};{b.close};1")
    (tmp_path / f"BARS_{symbol}_{tf}.csv").write_text("\n".join(lignes) + "\n", encoding="utf-8")


class _StorageBidon:
    pool = None

    def __init__(self):
        self.setups = []

    async def load_of_state(self, key):
        return {"ts": int(time.time() * 1000), "score": 45,
                "absorption_buy": 2, "absorption_sell": 0}

    async def upsert_poi(self, row):
        return None

    async def insert_setup(self, row):
        self.setups.append(row)
        return len(self.setups)


def _run_symbole_muet(tmp_path, monkeypatch, envois, arm=False):
    now = time.time()
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    # Par défaut ces tests valident le chemin SHADOW (armement 4h-seul OFF) : muet reste muet, mesuré.
    monkeypatch.setattr(settings, "strategy_h4_only_arm", arm)
    # Le JOUR est en range, le 4h (et les flux courts) sont directionnels → symbole muet aujourd'hui.
    _write_bars(tmp_path, "BTCUSDm", "D1", now, _range_d1())
    for tf in ("H4", "H1", "M15"):
        _write_bars(tmp_path, "BTCUSDm", tf, now, UPTREND_OB)
    runner._setup_cache.clear()
    runner._signals_index.clear()
    runner._pending_signals.clear()
    monkeypatch.setattr(runner.notify_mod, "send", lambda *a, **k: envois.append(a))
    storage = _StorageBidon()
    asyncio.run(runner.process_symbol(storage, "BTCUSDm", {}, now))
    return storage


def test_runner_mesure_le_4h_seul_sans_rien_executer(tmp_path, monkeypatch):
    envois = []
    storage = _run_symbole_muet(tmp_path, monkeypatch, envois)

    mesures = [r for r in storage.setups if r["tag"] == "H4_ONLY_SHADOW"]
    assert mesures, "le moteur 4h-seul doit mesurer un symbole rendu muet par le seul Jour en range"
    for r in mesures:
        assert r["bias_d1"] == "range" and r["bias_h4"] == "long"
        assert r["tf"] == "H4" and r["dir"] == "long"
        assert r["zone_id"].endswith(":H4ONLY")         # identité propre : ne masque aucun vrai setup
        assert '"shadow_only": true' in r["shadow"]
        assert '"engine": "h4_only"' in r["shadow"]
        assert '"bias_d1_real": "range"' in r["shadow"]
        assert '"bias_h4_used": "long"' in r["shadow"]

    # AUCUNE exécution : pas de zone dans le feed POI, et pas un seul message envoyé.
    poi = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8")
    assert "H4ONLY" not in poi
    assert ":OB:" not in poi and ":FVG:" not in poi     # le symbole reste muet, comme avant
    assert envois == []
    # ... et rien n'entre dans le cycle de vie ni dans la file d'envoi.
    assert runner._pending_signals == {}
    assert runner._setup_cache.get("BTCUSDm", {}) == {}


def test_reglage_off_le_moteur_se_tait_completement(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "strategy_h4_only_shadow", False)
    storage = _run_symbole_muet(tmp_path, monkeypatch, [])   # arm=False aussi (défaut)
    assert [r for r in storage.setups if r["tag"] == "H4_ONLY_SHADOW"] == []


# --- ARMEMENT (décision utilisateur 22/07, démo Zone 1) : le muet-par-Jour-en-range TRADE le 4h ---

def test_runner_arme_le_4h_seul_quand_le_flag_est_on(tmp_path, monkeypatch):
    """arm=True : le symbole rendu muet par le SEUL Jour en range est ARMÉ dans le sens du 4h.
    Les setups partent dans le feed POI, marqués engine=h4_only_armed (mesure Zone 1), et le shadow
    « 4h seul » du même actif NE double PAS (le biais publié n'est plus veto)."""
    monkeypatch.setattr(settings, "strategy_gate_require_proof_for_live", False)
    # 19/08 : ce test vérifie la PLOMBERIE (horizons/expiration/pause), pas la règle
    # d'entrée. La séquence cassure→retest des injonctions du 17/08 est donc explicitement
    # désarmée ici : sinon ces bougies synthétiques, qui ne contiennent aucune cassure
    # suivie d'un retest, ne produiraient plus aucun setup et le test parlerait d'autre chose.
    monkeypatch.setattr(settings, "strategy_retest_enforce", False)
    envois = []
    storage = _run_symbole_muet(tmp_path, monkeypatch, envois, arm=True)

    # 1) Des setups RÉELS existent maintenant (là où le moteur normal se taisait), dans le sens du 4h.
    armes = [r for r in storage.setups if (r.get("shadow") or "").find('"engine": "h4_only_armed"') >= 0]
    assert armes, "arm=True doit ARMER le symbole muet-par-Jour-en-range"
    for r in armes:
        assert r["dir"] == "long" and r["bias_h4"] == "long" and r["bias_d1"] == "range"
        assert not r["zone_id"].endswith(":H4ONLY")     # ce sont de VRAIS setups, pas la mesure suffixée

    # 2) Le feed POI décrit bien des zones exécutables (le symbole n'est plus muet).
    poi = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8")
    assert (":FVG:" in poi or ":OB:" in poi)

    # 3) Le shadow « 4h seul » ne double pas quand on arme (biais publié non-veto → None).
    assert [r for r in storage.setups if r["tag"] == "H4_ONLY_SHADOW"] == []
