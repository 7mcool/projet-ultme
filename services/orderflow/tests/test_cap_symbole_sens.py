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
