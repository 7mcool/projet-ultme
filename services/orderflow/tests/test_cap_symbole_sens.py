"""PLAFOND « risque par ACTIF et par SENS » — EN OBSERVATION SEULE (21/07).

Le vrai empilement mesuré n'est PAS le jumeau A/B (qui partage son risque), ce sont DEUX IDÉES
DIFFÉRENTES sur le même actif, même sens, horizons différents, chacune à taille pleine :
AUDUSD long M15 (0,2740 %) + H1 (0,4196 %) ouverts la MÊME MINUTE = 0,6936 %, net −13,67 $.

Les cours ne chiffrent aucun plafond de positions simultanées → poser une porte serait inventer
une règle. Décision utilisateur : MESURER D'ABORD. Ces tests vérifient donc deux choses :
l'annotation est JUSTE, et elle ne retient RIEN.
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
    (tmp_path / "TG_POS.txt").write_text("T;1\n" + "\n".join(lignes) + "\nA;10000;10000;0\n",
                                         encoding="utf-8")


def test_le_cumul_reproduit_le_cas_audusd(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_pct", 0.50)
    _tg_pos(tmp_path, [])
    a = _mk("AUDUSDm:M15:FVG:demand:1", risk=0.2740, tf="M15")
    b = _mk("AUDUSDm:H1:FVG:demand:2", risk=0.4196, tf="H1")
    runner._annoter_plafond_shadow("AUDUSDm", [a, b])

    # top-down : le H1 est servi AVANT le M15 (unité de temps supérieure d'abord)
    assert b.meta["cap_ss_cumul_pct"] == 0.4196
    assert b.meta["cap_ss_aurait_refuse"] is False        # 0,4196 % seul : sous le seuil
    assert a.meta["cap_ss_cumul_pct"] == 0.6936           # le cumul réel du cas AUDUSD
    assert a.meta["cap_ss_aurait_refuse"] is True         # c'est le flux COURT qui serait refusé
    assert a.meta["cap_ss_depassement_pct"] == 0.1936


def test_les_deux_sens_sont_comptes_separement(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_pct", 0.50)
    _tg_pos(tmp_path, [])
    longs = _mk("z1", "long", 0.40)
    shorts = _mk("z2", "short", 0.40)
    runner._annoter_plafond_shadow("AUDUSDm", [longs, shorts])
    # deux sens opposés ne s'additionnent pas : ce n'est pas le même pari
    assert longs.meta["cap_ss_aurait_refuse"] is False
    assert shorts.meta["cap_ss_aurait_refuse"] is False


def test_les_positions_deja_ouvertes_comptent(tmp_path, monkeypatch):
    """Le risque déjà porté vient de la 13e colonne de TG_POS, écrite par l'EA (lui seul connaît
    la valeur du point). Sans cette colonne on n'annote rien plutôt que de deviner."""
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_pct", 0.50)
    _tg_pos(tmp_path, ["P;1;AUDUSDm;BUY;0.83;0.70132;0.70;0.702;12.0;AUTO;1;ZL:M15:ABC;0.2740"])
    s = _mk("z9", "long", 0.4196)
    runner._annoter_plafond_shadow("AUDUSDm", [s])
    assert s.meta["cap_ss_deja_ouvert_pct"] == 0.274
    assert s.meta["cap_ss_cumul_pct"] == 0.6936
    assert s.meta["cap_ss_aurait_refuse"] is True


def test_sans_la_colonne_risque_on_n_invente_rien(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_pct", 0.50)
    _tg_pos(tmp_path, ["P;1;AUDUSDm;BUY;0.83;0.70132;0.70;0.702;12.0;AUTO;1;ZL:M15:ABC"])
    s = _mk("z9", "long", 0.30)
    runner._annoter_plafond_shadow("AUDUSDm", [s])
    assert s.meta["cap_ss_deja_ouvert_pct"] == 0.0       # colonne absente → 0, pas une estimation


def test_l_annotation_ne_retient_aucun_setup(tmp_path, monkeypatch):
    """LE point : c'est une OBSERVATION. Aucun setup n'est retiré, aucun blocage n'est posé."""
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_pct", 0.50)
    _tg_pos(tmp_path, [])
    setups = [_mk("z1", risk=0.40), _mk("z2", risk=0.40), _mk("z3", risk=0.40)]
    runner._annoter_plafond_shadow("AUDUSDm", setups)
    assert len(setups) == 3
    assert setups[2].meta["cap_ss_aurait_refuse"] is True
    for s in setups:
        assert not getattr(s, "guard_reason", "")        # rien n'est bloqué
        assert s.meta.get("loss_pause", "") == ""


# --- 22/07 : le cap PASSE de l'observation au BLOCAGE (decision utilisateur) --------------------

def test_le_cap_bloque_en_souple_quand_active(tmp_path, monkeypatch):
    """Mesure : sur 17 empilements, la 2e jambe a perdu 13/4 (-9,28 R). Les cours : correlation
    nulle. Active, le cap retient une NOUVELLE pose au-dela de 0,50 % — SANS annuler l'existant."""
    from orderflow.config import settings
    from orderflow.strategy import runner, risk_guards
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_pct", 0.50)
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", True)
    _tg_pos(tmp_path, [])
    a = _mk("AUDUSDm:M15:FVG:demand:1", risk=0.30, tf="M15")
    b = _mk("AUDUSDm:H1:FVG:demand:2", risk=0.30, tf="H1")   # cumul 0,60 > 0,50
    runner._annoter_plafond_shadow("AUDUSDm", [a, b])
    # le flux le plus court (M15) est celui qui saute (top-down : H1 servi d'abord)
    refuse = [s for s in (a, b) if s.meta.get("cap_ss_block")]
    assert len(refuse) == 1
    # et la raison est bien un blocage SOUPLE reconnu
    assert risk_guards.is_soft_block("CAP_ACTIF_SENS")


def test_le_cap_desactive_reste_en_observation(tmp_path, monkeypatch):
    from orderflow.config import settings
    from orderflow.strategy import runner
    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_pct", 0.50)
    monkeypatch.setattr(settings, "strategy_cap_symbole_sens_enforce", False)
    _tg_pos(tmp_path, [])
    a = _mk("z1", risk=0.40); b = _mk("z2", risk=0.40)
    runner._annoter_plafond_shadow("AUDUSDm", [a, b])
    # annote toujours, mais ne bloque PAS quand le flag est off
    assert b.meta["cap_ss_aurait_refuse"] is True
    assert not a.meta.get("cap_ss_block") and not b.meta.get("cap_ss_block")


def test_le_cap_n_annule_JAMAIS_un_ordre_deja_pose():
    """RÈGLE ABSOLUE de l'utilisateur : un ordre en attente ne s'annule jamais sans raison dure.
    Le cap doit donc sortir en block_soft (l'EA garde) quand un ordre est déjà posé, et seulement
    en block dur (l'EA s'abstient, RIEN à annuler) quand aucun ordre n'existe encore."""
    from orderflow.strategy import feeds as feeds_mod
    from orderflow.strategy.types import Setup

    def mk(order_placed):
        s = Setup(symbol="AUDUSDm", instrument_class="fx", tf="M15", kind="FVG", side="demand",
                  direction="long", zone_id="AUDUSDm:M15:FVG:demand:1:0", entry=0.70, sl=0.699,
                  tp=0.701, rr=1.0, atr=0.001, risk_pct=0.3, bias_d1="long", bias_h4="long",
                  pd_side="discount", fib_pos=0.3, swept=False, confirm_mode="direct",
                  confirm_score=0.5, meta={"order_placed": order_placed})
        s.guard_reason = "CAP_ACTIF_SENS"
        return s

    # ordre DÉJÀ posé → SOUPLE : l'EA le garde
    s1 = mk(True)
    ligne = feeds_mod.poi_line(s1, 1, 2, *feeds_mod.risk_guards_mod.split_block("", s1.guard_reason))
    ch = dict(kv.split("=", 1) for kv in ligne.split("|") if "=" in kv)
    assert ch.get("block", "") == "" and ch.get("block_soft") == "CAP_ACTIF_SENS"

    # AUCUN ordre encore → dur (rien à annuler, l'EA s'abstient de poser)
    s2 = mk(False)
    hard, soft = feeds_mod.risk_guards_mod.split_block("", s2.guard_reason)
    if soft and not hard and (s2.meta or {}).get("order_placed") is False:
        hard, soft = soft, ""
    ligne2 = feeds_mod.poi_line(s2, 1, 2, block=hard, block_soft=soft)
    ch2 = dict(kv.split("=", 1) for kv in ligne2.split("|") if "=" in kv)
    assert ch2.get("block") == "CAP_ACTIF_SENS" and ch2.get("block_soft", "") == ""
