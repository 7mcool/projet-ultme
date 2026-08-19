"""TROIS HORIZONS EXÉCUTÉS (contrat K5) : swing H4, day H1, intraday M15.

Ce qui est vérifié ici : le biais D1→H4 reste le VETO des trois, chaque horizon porte sa clé de
contrat, les garde-fous (risque réduit, plafond de signaux) s'appliquent par horizon, et un horizon
dont les bougies manquent est SAUTÉ proprement au lieu de casser la passe.
"""
import asyncio
import logging
import time

from orderflow.config import Settings, settings
from orderflow.strategy import gate, risk_guards, runner
from orderflow.strategy.instruments import get
from orderflow.strategy.types import Setup
from orderflow.strategy.zone_registry import map_symbol
from tests._bars import UPTREND_OB, mkbar


# --- Réglages ------------------------------------------------------------------------------------

def test_reglages_par_horizon_se_lisent():
    s = Settings()
    assert s.horizon_list == ["H4", "H1", "M15"]
    # 31/07 : sizing ÉGAL sur les trois horizons (charte « ÉGAL pour tous les setups »). Les valeurs
    # 0.6/0.4 étaient des bornes de prudence NON mesurées ; elles faisaient peser un trade M15 autant
    # en R mais un tiers en argent, ce qui rendait le bilan en dollars illisible. Le mécanisme de
    # multiplicateur, lui, reste en place et testé ci-dessous — seule la valeur change.
    assert s.horizon_risk_mult == {"H4": 1.0, "H1": 1.0, "M15": 1.0}
    assert s.horizon_max_positions == {"H4": 4, "H1": 3, "M15": 2}


def test_reglage_casse_nempeche_pas_de_demarrer():
    s = Settings(strategy_horizon_risk_mult="H4:oups,H1:0.6", strategy_horizons="h4; H1 ,H4")
    assert s.horizon_risk_mult == {"H1": 0.6}          # la paire illisible est ignorée
    assert s.horizon_list == ["H4", "H1"]              # normalisé + dédoublonné


# --- Garde-fous proportionnés ---------------------------------------------------------------------

def test_risque_reduit_sur_les_flux_courts():
    mults = {"H4": 1.0, "H1": 0.6, "M15": 0.4}
    assert risk_guards.horizon_risk_pct(1.0, "H4", mults) == 1.0
    assert risk_guards.horizon_risk_pct(1.0, "H1", mults) == 0.6
    assert risk_guards.horizon_risk_pct(0.5, "M15", mults) == 0.2
    # horizon inconnu = risque de base ; multiplicateur > 1 borné (jamais de sur-risque silencieux)
    assert risk_guards.horizon_risk_pct(1.0, "H2", mults) == 1.0
    assert risk_guards.horizon_risk_pct(1.0, "M15", {"M15": 3.0}) == 1.0


def test_plafond_par_horizon():
    caps = {"H4": 4, "H1": 3, "M15": 2}
    assert risk_guards.evaluate_horizon("M15", 1, caps) == (False, "")
    assert risk_guards.evaluate_horizon("M15", 2, caps) == (True, "BLOCK_HORIZON_CAP")
    assert risk_guards.evaluate_horizon("H4", 3, caps) == (False, "")
    # cap absent ou nul = OBSERVATION seule (règle d'or : on mesure avant de brider)
    assert risk_guards.evaluate_horizon("H1", 99, {}) == (False, "")
    assert risk_guards.evaluate_horizon("H1", 99, {"H1": 0}) == (False, "")


def test_les_signaux_suivis_ne_saturent_pas_le_plafond(tmp_path, monkeypatch):
    """Corrigé le 20/07 : ce test vérifiait l'ancien comptage (signaux suivis) qui a fait annuler
    les ordres. Le plafond ne regarde plus que les positions remplies — voir les deux tests de
    régression en fin de fichier."""
    from orderflow.config import settings as _s
    monkeypatch.setattr(_s, "crypto_bridge_dir", str(tmp_path))
    runner._POS_TF_CACHE = (0.0, {})
    state = {"EURUSDm:H4:OB:demand:1:2": {}, "EURUSDm:M15:FVG:demand:1:2": {},
             "BTCUSDm:H4:FVG:supply:9:8": {}, "cle_bizarre": {}}
    assert runner._horizon_open_count(state, "H4") == 0
    assert runner._horizon_open_count(state, "M15") == 0


# --- Gate par horizon -----------------------------------------------------------------------------

def test_gate_juge_chaque_horizon_separement():
    """Une brique peut être porteuse en swing et destructrice en intraday : les mélanger laisserait
    vivre un flux perdant caché derrière un flux gagnant."""
    verdicts = gate.gate_map_by_horizon({
        ("ob_repli", "swing"): [1.0] * 25 + [-1.0] * 15,      # PF ≈ 1.67
        ("ob_repli", "intraday"): [-1.0] * 25 + [1.0] * 15,   # PF = 0.6
        ("ob_repli", "day"): [1.0, -1.0],                     # n insuffisant
    })
    assert verdicts["ob_repli@swing"].enabled is True
    assert verdicts["ob_repli@intraday"].enabled is False
    assert verdicts["ob_repli@day"].enabled is True and "insuffisant" in verdicts["ob_repli@day"].reason
    assert verdicts["ob_repli@intraday"].horizon == "intraday"


def test_gate_sans_horizon_reste_global():
    v = gate.gate_map_by_horizon({"lose": [-1.0] * 40})
    assert "lose" in v and v["lose"].enabled is False and v["lose"].horizon == ""


# --- Cartographie multi-horizons ------------------------------------------------------------------

def test_le_biais_d1_h4_reste_le_veto_des_trois_horizons():
    """Zones cartographiées sur M15, mais biais toujours calculé sur les vraies H4 (charte).
    Ici les H4 sont BAISSIÈRES alors que le M15 monte : le veto D1→H4 doit tout arrêter."""
    ins = get("BTCUSDm")
    baissier = [mkbar(100 - b.open, 100 - b.low, 100 - b.high, 100 - b.close, i)
                for i, b in enumerate(UPTREND_OB)]
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}

    bias, _, setups = map_symbol(ins, UPTREND_OB, UPTREND_OB, tf="M15", bias_bars=baissier,
                                 of_state=of)
    assert bias.veto is True and setups == []                    # le VETO H4 s'applique bien au M15
    # sans `bias_bars`, la même carte M15 arme : c'est bien le biais H4 qui a tranché
    _, _, sans_veto = map_symbol(ins, UPTREND_OB, UPTREND_OB, tf="M15", of_state=of)
    assert sans_veto


def test_chaque_horizon_porte_sa_cle_de_contrat_et_son_declencheur():
    ins = get("BTCUSDm")
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    attendu = {"H4": ("swing", "M15"), "H1": ("day", "M15"), "M15": ("intraday", "M1")}
    for tf, (cle, trigger) in attendu.items():
        _, _, setups = map_symbol(ins, UPTREND_OB, UPTREND_OB, tf=tf, of_state=of)
        assert setups, tf
        m = setups[0].meta
        assert setups[0].tf == tf and m["horizon"] == cle
        assert m["trigger_tf"] == trigger
        # 21/07 : la session est annotée sur TOUS les horizons. Le corpus se contredit sur les
        # killzones en swing (« pas besoin » ICT:750 contre « uniquement dans la session » SMC:516) :
        # seule la mesure peut trancher, et elle exige d'annoter aussi le H4. Annotation, pas porte.
        assert m["session_course"] is not None
        # L'heure de la décision = CLÔTURE de la bougie la plus fraîche, DÉRIVÉE DES DONNÉES
        # (corrigé 2× le 21/07 : l'ouverture datait de 4 h ; puis time.gmtime() cassait le
        # déterminisme — l'heure d'exécution du cerveau n'est pas une propriété du marché).
        # UPTREND_OB : dernière ouverture = 14 h, pas de LTF → clôture 14 h + durée de l'UT.
        from orderflow.strategy.bars import tf_seconds
        assert m["heure_utc"] == (14 + tf_seconds(tf) // 3600) % 24
        assert "heure_bougie_utc" in m                      # l'ancienne valeur reste comparable
        assert tf in setups[0].zone_id                            # l'UT distingue les zones côté EA


def test_le_selecteur_de_feed_garde_un_setup_par_sens_ET_par_horizon():
    """Sans la dimension horizon, le premier flux servi aurait écrasé les deux autres."""
    def mk(zid, tf):
        return Setup(symbol="BTCUSDm", instrument_class="crypto", tf=tf, kind="OB", side="demand",
                     direction="long", zone_id=zid, entry=1.0, sl=0.9, tp=1.1, rr=1.0, atr=0.1,
                     risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.3,
                     swept=False, confirm_mode="direct", confirm_score=0.5, meta={})

    swing = mk("BTCUSDm:H4:OB:demand:1:0", "H4")
    day = mk("BTCUSDm:H1:OB:demand:1:0", "H1")
    intraday = mk("BTCUSDm:M15:OB:demand:1:0", "M15")
    doublon = mk("BTCUSDm:H4:FVG:demand:2:1", "H4")

    selected = runner._select_feed_setups([swing, day, intraday, doublon], {}, now_ts=1.0)
    assert {s.zone_id for s in selected} == {swing.zone_id, day.zone_id, intraday.zone_id}
    assert doublon.meta["feed_selected"] is False                 # doublon du MÊME horizon écarté


# --- Passe complète du runner : un horizon sans bougies est SAUTÉ, pas fatal --------------------

_TF_S = {"D1": 86400, "H4": 14400, "H1": 3600, "M15": 900}


def _write_bars(tmp_path, symbol, tf, now):
    """Série close et FRAÎCHE : la dernière bougie vient juste de clôturer."""
    step = _TF_S[tf] * 1000
    last_open = int((now - _TF_S[tf]) * 1000)
    lignes = ["ts;open;high;low;close;volume"]
    n = len(UPTREND_OB)
    for i, b in enumerate(UPTREND_OB):
        ts = last_open - (n - 1 - i) * step
        lignes.append(f"{ts};{b.open};{b.high};{b.low};{b.close};1")
    (tmp_path / f"BARS_{symbol}_{tf}.csv").write_text("\n".join(lignes) + "\n", encoding="utf-8")


class _StorageBidon:
    """Juste ce que process_symbol consomme — la mesure n'est pas le sujet de ce test."""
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


def test_horizon_h1_sans_bougies_est_saute_proprement(tmp_path, monkeypatch, caplog):
    """Contrat K4 : si l'EA n'exporte pas encore BARS_<SYM>_H1.csv, l'horizon « day » est
    simplement sauté (log INFO) — les deux autres flux continuent de tourner."""
    now = time.time()
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    # 19/08 : ce test vérifie la PLOMBERIE (horizons/expiration/pause), pas la règle
    # d'entrée. La séquence cassure→retest des injonctions du 17/08 est donc explicitement
    # désarmée ici : sinon ces bougies synthétiques, qui ne contiennent aucune cassure
    # suivie d'un retest, ne produiraient plus aucun setup et le test parlerait d'autre chose.
    monkeypatch.setattr(settings, "strategy_retest_enforce", False)
    for tf in ("D1", "H4", "M15"):
        _write_bars(tmp_path, "BTCUSDm", tf, now)                  # ... et PAS de H1
    runner._setup_cache.clear()
    runner._signals_index.clear()
    runner._sources_obs.clear()

    with caplog.at_level(logging.INFO, logger="orderflow.strategy"):
        storage = _StorageBidon()
        asyncio.run(runner.process_symbol(storage, "BTCUSDm", {}, now))

    assert "horizon H1 SAUTE pour BTCUSDm : bougies MISSING" in caplog.text
    assert "horizon M15 SAUTE" not in caplog.text
    tfs = {row["tf"] for row in storage.setups}
    assert "H1" not in tfs and tfs & {"H4", "M15"}                 # les autres flux ont bien tourné
    # le feed POI ne contient aucune zone H1 (l'EA ne verra donc rien à poser pour cet horizon)
    poi = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8")
    assert ":H1:" not in poi
    # l'état des sources est alimenté pour ce symbole, bougies H1 comprises (contrat K1)
    assert runner._sources_obs["BTCUSDm"]["bars"]["H1"]["status"] == "MISSING"


def test_les_trois_horizons_tournent_quand_les_bougies_sont_la(tmp_path, monkeypatch):
    now = time.time()
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    # 19/08 : ce test vérifie la PLOMBERIE (horizons/expiration/pause), pas la règle
    # d'entrée. La séquence cassure→retest des injonctions du 17/08 est donc explicitement
    # désarmée ici : sinon ces bougies synthétiques, qui ne contiennent aucune cassure
    # suivie d'un retest, ne produiraient plus aucun setup et le test parlerait d'autre chose.
    monkeypatch.setattr(settings, "strategy_retest_enforce", False)
    for tf in ("D1", "H4", "H1", "M15"):
        _write_bars(tmp_path, "BTCUSDm", tf, now)
    runner._setup_cache.clear()
    runner._signals_index.clear()

    storage = _StorageBidon()
    asyncio.run(runner.process_symbol(storage, "BTCUSDm", {}, now))

    zone = {row["tf"]: row for row in storage.setups if row["tag"] != "V1_CHOCH_SHADOW"}
    assert {"H4", "H1", "M15"} <= set(zone)
    # RISQUE ÉGAL SUR LES TROIS HORIZONS (31/07, charte « sizing ÉGAL pour tous les setups »).
    # Avant : 1.0 / 0.6 / 0.4 — des bornes de prudence NON mesurées. Mesuré sur 81 trades réels, elles
    # produisaient H4 0.494 %, H1 0.294 %, M15 0.180 % : 67 trades sur 81 sous la fourchette 0.5-1 %
    # de la charte, et un R qui ne parlait plus la même langue que les dollars.
    assert zone["H4"]["risk_pct"] == 1.0
    assert zone["H1"]["risk_pct"] == 1.0
    assert zone["M15"]["risk_pct"] == 1.0


def test_plafond_horizon_compte_les_positions_pas_les_signaux(tmp_path, monkeypatch):
    """RÉGRESSION 20/07 09h34 : le plafond comptait les signaux SUIVIS → il se saturait au premier
    cycle et faisait annuler les ordres déjà posés. Seules les positions REMPLIES comptent
    (décision utilisateur : un ordre en attente ne risque rien)."""
    from orderflow.config import settings as _s
    from orderflow.strategy import runner as _r

    monkeypatch.setattr(_s, "crypto_bridge_dir", str(tmp_path))
    _r._POS_TF_CACHE = (0.0, {})

    # 12 signaux suivis, AUCUNE position ouverte → le plafond ne doit rien bloquer.
    state = {f"EURUSDm:H4:FVG:demand:{i}:{i}": {} for i in range(12)}
    assert _r._horizon_open_count(state, "H4") == 0

    # Deux positions H4 réellement ouvertes (commentaire « ZL:<UT>:<hash> » écrit par l'EA).
    (tmp_path / "TG_POS.txt").write_text(
        "T;1784544735\n"
        "P;1;EURUSDm;BUY;0.1;1.1;1.09;1.11;12.3;AUTO;1784500000;ZL:H4:AAAA1111\n"
        "P;2;GBPUSDm;SELL;0.1;1.3;1.31;1.29;-4.0;AUTO;1784500000;ZL:H4:BBBB2222\n"
        "P;3;BTCUSDm;BUY;0.1;60000;59000;61000;5.0;AUTO;1784500000;ZL:M15:CCCC3333\n"
        "A;10000.00;10000.00;13.30\n", encoding="utf-8")
    _r._POS_TF_CACHE = (0.0, {})
    assert _r._horizon_open_count(state, "H4") == 2
    assert _r._horizon_open_count(state, "M15") == 1
    assert _r._horizon_open_count(state, "H1") == 0


def test_plafond_horizon_zero_si_fichier_absent(tmp_path, monkeypatch):
    """Information manquante = aucune porte (jamais d'annulation sur un fichier illisible)."""
    from orderflow.config import settings as _s
    from orderflow.strategy import runner as _r
    monkeypatch.setattr(_s, "crypto_bridge_dir", str(tmp_path / "nexistepas"))
    _r._POS_TF_CACHE = (0.0, {})
    assert _r._horizon_open_count({}, "H4") == 0


def test_un_plan_dont_le_stop_est_franchi_ne_part_plus_au_feed(monkeypatch, tmp_path):
    """BOUCLE GBPUSD (21/07 08h48-08h53) : une cassure dont le prix était déjà passé SOUS son stop
    était republiée à chaque cycle → l'EA la posait, l'annulait (« stop franchi »), elle revenait…
    6 fois en 5 minutes. Le test verrouille la règle : un plan mort ne va plus au feed."""
    from types import SimpleNamespace
    from orderflow.strategy import lifecycle as lc

    vivant = SimpleNamespace(zone_id="GBPUSDm:H1:FVG:demand:1.344:1.343", symbol="GBPUSDm",
                             direction="long", sl=1.34314, entry=1.34403, tp=1.34492, meta={})
    mort = SimpleNamespace(zone_id="GBPUSDm:H1:FVG:demand:1.344:1.343:B", symbol="GBPUSDm",
                           direction="long", sl=1.34314, entry=1.34403, tp=1.34492, meta={})

    prix_sous_le_stop = 1.34250
    assert lc.plan_already_dead(mort, prix_sous_le_stop) is True
    assert lc.plan_already_dead(vivant, 1.34380) is False      # prix au-dessus du stop : bien vivant

    # La sélection du feed ne doit garder que les plans vivants.
    candidats = [vivant, mort]
    gardes = [s for s in candidats if not lc.plan_already_dead(s, prix_sous_le_stop)]
    assert gardes == []                                        # ici les deux sont morts (même stop)
    gardes = [s for s in candidats if not lc.plan_already_dead(s, 1.34380)]
    assert len(gardes) == 2
