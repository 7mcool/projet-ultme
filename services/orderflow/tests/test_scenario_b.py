"""LOT 4 — DEUX scénarios par idée (contrat L1/L2).

Les cours enseignent deux entrées sur une même zone : le REPLI (ordre limite, plan A) et la CASSURE
confirmée (ordre stop, plan B), « on accepte deux scénarios sur la même zone ». Le plan B a sa
propre géométrie : SL sous/au-dessus du NIVEAU CASSÉ (pas le distal), TP 1R comme le reste.
"""
import time

from orderflow.strategy import entry as en
from orderflow.strategy import feeds
from orderflow.strategy.instruments import get
from orderflow.strategy.runner import _select_feed_setups
from orderflow.strategy.types import Bias, Zone
from orderflow.strategy.zone_registry import map_symbol
from tests._bars import UPTREND_OB, series


def _demande():
    return Zone("BTCUSDm", "H4", "OB", "demand", proximal=100.0, distal=98.0,
                impulse_hi=105.0, impulse_lo=98.0, created_ts=0)


def _offre():
    return Zone("BTCUSDm", "H4", "OB", "supply", proximal=100.0, distal=102.0,
                impulse_hi=102.0, impulse_lo=95.0, created_ts=0)


def _bars_avec_repli():
    """OB demand formé (proximal 24.3 / distal 23) puis repli du prix JUSTE au-dessus de la zone :
    les deux scénarios ont alors un sens (repli dans la zone, ou cassure du haut de zone)."""
    rows = [(b.open, b.high, b.low, b.close) for b in UPTREND_OB]
    rows += [(35, 36, 31, 32), (32, 33, 28, 29), (29, 30, 26, 27),
             (27, 28, 25, 26), (26, 27, 24.6, 25)]
    return series(rows)


# --- géométrie pure -----------------------------------------------------------------------------

def test_plan_b_achat_declenche_au_dessus_de_la_zone():
    b = en.build_breakout(_demande(), atr_val=1.0, cur_price=99.5, sl_buffer_atr=0.15)
    assert b is not None
    assert b["order_kind"] == "stop" and b["scenario"] == "B"
    assert b["trigger"] > 100.0                       # au-DELÀ du haut de zone (marge anti-mèche)
    assert b["trigger"] > 99.5                        # un stop d'achat est toujours au-dessus du marché
    assert b["entry"] == b["trigger"]                 # l'ordre se pose AU déclencheur
    assert b["sl"] < b["trigger"] and b["level"] == 100.0
    assert abs((b["tp"] - b["entry"]) - (b["entry"] - b["sl"])) < 1e-9   # TP 1R


def test_plan_b_vente_est_le_miroir():
    b = en.build_breakout(_offre(), atr_val=1.0, cur_price=100.5, sl_buffer_atr=0.15)
    assert b is not None and b["direction"] == "short"
    assert b["trigger"] < 100.0 and b["trigger"] < 100.5
    assert b["sl"] > b["trigger"]
    assert abs((b["entry"] - b["tp"]) - (b["sl"] - b["entry"])) < 1e-9


def test_plan_b_refuse_si_le_marche_a_deja_depasse_le_declencheur():
    """On ne court pas après un prix parti : un stop d'achat sous le marché n'a aucun sens."""
    assert en.build_breakout(_demande(), atr_val=1.0, cur_price=120.0) is None
    assert en.build_breakout(_offre(), atr_val=1.0, cur_price=80.0) is None


def test_plan_b_refuse_une_cassure_trop_lointaine():
    """Un déclencheur à 10 ATR n'est pas un plan : c'est une théorie."""
    assert en.build_breakout(_demande(), atr_val=1.0, cur_price=80.0, max_trigger_atr=3.0) is None


def test_plan_b_refuse_sans_atr_ni_prix():
    assert en.build_breakout(_demande(), atr_val=0.0, cur_price=99.5) is None
    assert en.build_breakout(_demande(), atr_val=1.0, cur_price=None) is None


def test_sl_du_plan_b_part_du_niveau_casse_pas_du_distal():
    """Le SL du plan B se réfère au NIVEAU CASSÉ (haut de zone), pas au distal de la zone."""
    z = _demande()                                   # distal = 98, niveau cassé = 100
    b = en.build_breakout(z, atr_val=0.2, cur_price=99.9, sl_buffer_atr=0.15, min_stop_atr=0.5)
    assert b is not None
    assert b["sl"] > z.distal                        # bien plus haut que le distal
    assert b["sl"] < 100.0                           # et sous le niveau cassé


# --- production par le moteur -------------------------------------------------------------------

def test_map_symbol_produit_les_deux_plans_de_la_meme_idee():
    ins = get("BTCUSDm")
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    bars = _bars_avec_repli()
    _, _, setups = map_symbol(ins, bars, bars, of_state=of, scenario_b=True, bos_lookback_pivots=3)
    scen = {(s.meta or {}).get("scenario"): s for s in setups}
    assert set(scen) == {"A", "B"}
    a, b = scen["A"], scen["B"]
    assert b.zone_id == a.zone_id + ":B"             # contrat L2 : suffixe « :B »
    assert b.fingerprint == b.zone_id                # dedup base : A et B sont deux lignes distinctes
    assert a.meta["order_kind"] == "limit" and a.meta["trigger"] == 0.0
    assert b.meta["order_kind"] == "stop" and b.meta["trigger"] == b.entry
    assert b.meta["break_confirm_rule"].startswith("clôture de corps")
    assert b.meta["break_confirmed"] in (True, False)
    assert b.direction == a.direction == "long"
    assert abs((b.tp - b.entry) - (b.entry - b.sl)) < 1e-6


def test_scenario_b_desactivable_sans_rien_changer_au_plan_a():
    ins = get("BTCUSDm")
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    bars = _bars_avec_repli()
    _, _, avec = map_symbol(ins, bars, bars, of_state=of, scenario_b=True, bos_lookback_pivots=3)
    _, _, sans = map_symbol(ins, bars, bars, of_state=of, scenario_b=False, bos_lookback_pivots=3)
    assert [s.zone_id for s in sans] == [s.zone_id for s in avec if not s.zone_id.endswith(":B")]
    a_avec = [s for s in avec if not s.zone_id.endswith(":B")][0]
    assert (sans[0].entry, sans[0].sl, sans[0].tp) == (a_avec.entry, a_avec.sl, a_avec.tp)


def test_le_feed_porte_order_kind_et_trigger(tmp_path):
    ins = get("BTCUSDm")
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    bars = _bars_avec_repli()
    _, _, setups = map_symbol(ins, bars, bars, of_state=of, scenario_b=True, bos_lookback_pivots=3)
    feeds._last_poi_sig.clear()
    feeds._last_poi_write.clear()
    bias = Bias(symbol="BTCUSDm", d1="long", h4="long", direction="long")
    feeds.write_feeds(str(tmp_path), "BTCUSDm", bias, setups, int(time.time() * 1000) + 3_600_000)
    lignes = (tmp_path / "POI_BTCUSDm.txt").read_text(encoding="utf-8").strip().splitlines()
    champs = [dict(p.split("=", 1) for p in ln.split("|")) for ln in lignes]
    par_id = {c["setup_id"]: c for c in champs}
    b_id = [k for k in par_id if k.endswith(":B")][0]
    a_id = [k for k in par_id if not k.endswith(":B")][0]
    assert par_id[a_id]["order_kind"] == "limit" and float(par_id[a_id]["trigger"]) == 0.0
    assert par_id[b_id]["order_kind"] == "stop"
    assert float(par_id[b_id]["trigger"]) == float(par_id[b_id]["entry"])


def test_selection_du_feed_garde_a_et_b_du_meme_flux():
    """Le filtre « une zone active par sens » ne doit pas écraser le second scénario (contrat L2 :
    2 plans par flux, 6 par symbole = 3 horizons × 2 scénarios)."""
    ins = get("BTCUSDm")
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    bars = _bars_avec_repli()
    _, _, setups = map_symbol(ins, bars, bars, of_state=of, scenario_b=True, bos_lookback_pivots=3)
    gardes = _select_feed_setups(setups, {}, time.time())
    assert len(gardes) == 2
    assert {(s.meta or {}).get("scenario") for s in gardes} == {"A", "B"}


def test_les_deux_scenarios_partagent_le_risque_et_se_connaissent():
    """LEÇON USDCHF (21/07 04h13) : A et B de la MÊME zone se sont remplis à 11 min d'intervalle →
    risque DOUBLÉ sur une seule idée (même stop, même invalidant). Les cours divisent le risque sur
    DEUX ZONES, pas deux fois la même. Donc : risque partagé + chacun connaît son jumeau."""
    ins = get("BTCUSDm")
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    bars = _bars_avec_repli()
    _, _, setups = map_symbol(ins, bars, bars, of_state=of, scenario_b=True, bos_lookback_pivots=3)
    scen = {(s.meta or {}).get("scenario"): s for s in setups}
    a, b = scen["A"], scen["B"]
    assert a.risk_pct + b.risk_pct <= 1.0 + 1e-9, "l'idée ne doit jamais risquer plus qu'un plan"
    assert a.meta["twin"] == b.zone_id
    assert b.meta["twin"] == a.zone_id


def test_le_feed_transmet_le_jumeau():
    from orderflow.strategy.feeds import poi_line
    from orderflow.strategy.types import Setup
    s = Setup(symbol="EURUSDm", instrument_class="forex", tf="H4", kind="OB", side="demand",
              direction="long", zone_id="Z1", entry=1.1, sl=1.09, tp=1.11, rr=1.0, atr=0.01,
              risk_pct=0.5, bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.3,
              swept=True, confirm_mode="price_action", confirm_score=0.8, guard_reason="",
              meta={"twin": "Z1:B"})
    assert "|twin=Z1:B|" in poi_line(s, 1, 2)

    seul = Setup(symbol="EURUSDm", instrument_class="forex", tf="H4", kind="OB", side="demand",
                 direction="long", zone_id="Z2", entry=1.1, sl=1.09, tp=1.11, rr=1.0, atr=0.01,
                 risk_pct=1.0, bias_d1="long", bias_h4="long", pd_side="discount", fib_pos=0.3,
                 swept=True, confirm_mode="price_action", confirm_score=0.8, guard_reason="", meta={})
    assert "|twin=|" in poi_line(seul, 1, 2)
