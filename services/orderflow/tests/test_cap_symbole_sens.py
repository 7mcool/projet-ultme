"""CAP « UNE seule idée par ACTIF et par SENS » — activé le 22/07 (décision utilisateur : cap dur).

Le vrai empilement n'est PAS le jumeau A/B (une seule idée, jumeau-annulé), ce sont DEUX IDÉES
DIFFÉRENTES sur le même actif, même sens, horizons différents. Mesuré : sur 17 empilements, la 2e
jambe a perdu 13 fois / gagné 4 (−9,28 R). Les cours : « jamais deux fois le même pari, préférer
la corrélation nulle ». On n'arme donc qu'UNE idée par (actif, sens), top-down (le plus haut horizon
gagne). C'est une règle de COMPTE, pas un seuil de % — un simple H4 (1,0 %) sauterait un cap à 0,50 %.
Blocage SOUPLE : n'annule jamais un ordre déjà posé. `enforce=False` → observation, rien n'est retenu.
"""
import time

from orderflow.config import settings
from orderflow.strategy import runner
from orderflow.strategy.types import Setup


def _mk(zid, direction="long", risk=0.30, tf="H4"):
    return Setup(symbol="AUDUSDm", instrument_class="fx", tf=tf, kind="FVG", side="demand",
                 direction=direction, zone_id=zid, entry=0.70, sl=0.699, tp=0.701, rr=1.0,
                 atr=0.001, risk_pct=risk, bias_d1="long", bias_h4="long", pd_side="discount",
                 fib_pos=0.3, swept=False, confirm_mode="direct", confirm_score=0.5, meta={})


def _tg_pos(tmp_path, lignes):
    contenu = "T;1\n" + "\n".join(lignes) + "\nA;10000;10000;0\n"
    (tmp_path / "TG_POS.txt").write_text(contenu, encoding="utf-8")


def test_l_annotation_de_risque_reste_mesurable(tmp_path, monkeypatch):
    """Le risque cumulé par sens reste annoté (mesure), même si la RÈGLE est désormais un compte."""
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", True)
    _tg_pos(tmp_path, [])
    a = _mk("AUDUSDm:H1:FVG:demand:2", risk=0.4196, tf="H1")
    b = _mk("AUDUSDm:M15:FVG:demand:1", risk=0.2740, tf="M15")
    runner._annoter_plafond_shadow("AUDUSDm", [a, b])
    # top-down : le H1 s'arme, le M15 (2e idee du meme actif+sens) est retenu
    assert not a.meta["cap_ss_block"] and b.meta["cap_ss_block"]
    assert b.meta["cap_ss_cumul_pct"] == 0.6936           # cumul de risque toujours mesure


def test_sans_la_colonne_risque_pas_de_position_comptee(tmp_path, monkeypatch):
    """Sans la 13e colonne (EA pas recompile), on ne compte aucune position ouverte -> la 1re idee
    s'arme normalement."""
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", True)
    _tg_pos(tmp_path, ["P;1;AUDUSDm;BUY;0.83;0.70132;0.70;0.702;12.0;AUTO;1;ZL:M15:ABC"])
    s = _mk("z9", "long", 0.30)
    runner._annoter_plafond_shadow("AUDUSDm", [s])
    assert s.meta["cap_ss_deja_ouvert_pct"] == 0.0
    assert not s.meta["cap_ss_block"]                      # pas de position comptee -> 1re idee OK


# --- 22/07 : CAP « une seule idee par actif+sens » (decision utilisateur : cap dur) -------------

def test_le_cap_dur_garde_UNE_idee_par_actif_sens(tmp_path, monkeypatch):
    """Regle de COMPTE (pas un seuil %) : top-down, seul le plus haut horizon s'arme ; les autres
    idees du meme actif+sens sont retenues. Les cours : jamais deux fois le meme pari."""
    from orderflow.config import settings
    from orderflow.strategy import runner, risk_guards
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", True)
    _tg_pos(tmp_path, [])                                  # aucune position ouverte
    h4 = _mk("AUDUSDm:H4:FVG:demand:9:8", risk=1.0, tf="H4")
    h1 = _mk("AUDUSDm:H1:FVG:demand:7:6", risk=0.6, tf="H1")
    m15 = _mk("AUDUSDm:M15:FVG:demand:5:4", risk=0.4, tf="M15")
    runner._annoter_plafond_shadow("AUDUSDm", [m15, h4, h1])   # ordre d'entree quelconque
    assert not h4.meta["cap_ss_block"], "le plus haut horizon (H4) doit s'armer"
    assert h1.meta["cap_ss_block"] and m15.meta["cap_ss_block"], "les autres idees sont retenues"
    assert risk_guards.is_soft_block("CAP_ACTIF_SENS")


def test_le_vrai_jumeau_AB_reste_UNE_idee(tmp_path, monkeypatch):
    """A (repli) et B (cassure) de la MEME zone = une seule idee (meme base) : les deux passent."""
    from orderflow.config import settings
    from orderflow.strategy import runner
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", True)
    _tg_pos(tmp_path, [])
    a = _mk("AUDUSDm:H4:FVG:demand:9:8", risk=0.5, tf="H4")
    b = _mk("AUDUSDm:H4:FVG:demand:9:8:B", risk=0.5, tf="H4")   # meme base que a
    runner._annoter_plafond_shadow("AUDUSDm", [a, b])
    assert not a.meta["cap_ss_block"] and not b.meta["cap_ss_block"]


def test_une_position_deja_ouverte_bloque_toute_nouvelle_idee_meme_sens(tmp_path, monkeypatch):
    from orderflow.config import settings
    from orderflow.strategy import runner
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", True)
    # une position AUDUSD long deja ouverte (13e colonne = risque %)
    _tg_pos(tmp_path, ["P;1;AUDUSDm;BUY;0.83;0.70132;0.70;0.702;12.0;AUTO;1;ZL:H1:ABC;0.42"])
    h4 = _mk("AUDUSDm:H4:FVG:demand:9:8", risk=1.0, tf="H4")
    runner._annoter_plafond_shadow("AUDUSDm", [h4])
    assert h4.meta["cap_ss_block"], "position deja ouverte sur ce sens -> nouvelle idee retenue"


def test_le_sens_OPPOSE_n_est_pas_bloque(tmp_path, monkeypatch):
    from orderflow.config import settings
    from orderflow.strategy import runner
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", True)
    _tg_pos(tmp_path, [])
    lo = _mk("AUDUSDm:H4:FVG:demand:9:8", "long", 1.0, "H4")
    sh = _mk("AUDUSDm:H4:FVG:supply:2:3", "short", 1.0, "H4")
    runner._annoter_plafond_shadow("AUDUSDm", [lo, sh])
    assert not lo.meta["cap_ss_block"] and not sh.meta["cap_ss_block"]  # long + short : deux paris differents


def test_desactive_les_3_horizons_arment_tous(tmp_path, monkeypatch):
    """enforce=False : rien n'est bloque, les 3 horizons continuent d'armer (etat d'observation)."""
    from orderflow.config import settings
    from orderflow.strategy import runner
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", False)
    _tg_pos(tmp_path, [])
    h4 = _mk("AUDUSDm:H4:FVG:demand:9:8", risk=1.0, tf="H4")
    h1 = _mk("AUDUSDm:H1:FVG:demand:7:6", risk=0.6, tf="H1")
    runner._annoter_plafond_shadow("AUDUSDm", [h4, h1])
    assert not h4.meta["cap_ss_block"] and not h1.meta["cap_ss_block"]
    assert h1.meta["cap_ss_aurait_refuse"] is True         # ...mais l'annotation reste mesurable



def test_le_cap_n_annule_JAMAIS_un_ordre_deja_pose():
    """RÈGLE ABSOLUE de l'utilisateur : un ordre en attente ne s'annule jamais sans raison dure.
    Le cap sort donc en block_soft (l'EA garde) quand un ordre est déjà posé, et seulement en block
    dur (l'EA s'abstient, RIEN à annuler) quand aucun ordre n'existe encore."""
    from orderflow.strategy import feeds as feeds_mod
    from orderflow.strategy.types import Setup

    def mk(order_placed):
        s = Setup(symbol="AUDUSDm", instrument_class="fx", tf="M15", kind="FVG", side="demand",
                  direction="long", zone_id="AUDUSDm:M15:FVG:demand:1:0", entry=0.70, sl=0.699,
                  tp=0.701, rr=1.0, atr=0.001, risk_pct=0.4, bias_d1="long", bias_h4="long",
                  pd_side="discount", fib_pos=0.3, swept=False, confirm_mode="direct",
                  confirm_score=0.5, meta={"order_placed": order_placed})
        s.guard_reason = "CAP_ACTIF_SENS"
        return s

    s1 = mk(True)                                          # ordre DÉJÀ posé → SOUPLE
    ligne = feeds_mod.poi_line(s1, 1, 2, *feeds_mod.risk_guards_mod.split_block("", s1.guard_reason))
    ch = dict(kv.split("=", 1) for kv in ligne.split("|") if "=" in kv)
    assert ch.get("block", "") == "" and ch.get("block_soft") == "CAP_ACTIF_SENS"

    s2 = mk(False)                                         # AUCUN ordre → dur (rien à annuler)
    hard, soft = feeds_mod.risk_guards_mod.split_block("", s2.guard_reason)
    if soft and not hard and (s2.meta or {}).get("order_placed") is False:
        hard, soft = soft, ""
    ligne2 = feeds_mod.poi_line(s2, 1, 2, block=hard, block_soft=soft)
    ch2 = dict(kv.split("=", 1) for kv in ligne2.split("|") if "=" in kv)
    assert ch2.get("block") == "CAP_ACTIF_SENS" and ch2.get("block_soft", "") == ""
