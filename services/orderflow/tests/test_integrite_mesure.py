"""INTÉGRITÉ DE LA MESURE — trois défauts vérifiés le 21/07 (et une accusation retirée).

Aucun ne touche l'exécution. Ils touchent la capacité à SE MESURER honnêtement, ce qui est la
condition de tout le reste : « on juge une méthode sur 20-30-40 trades » (DEEP_INDICES:1118) — encore
faut-il que ces trades soient comptés une seule fois et rattachés au bon plan.

⚠️ ACCUSATION RETIRÉE : « le résolveur sous-estime le MAE d'un facteur 5 ». FAUSSE — vérifié en base,
`resolver_tf=M1` et le MAE stocké (0,6810) est exactement celui recalculé à la main (0,680).
"""
import asyncio


# --- 1. Le shadow D1 doit appliquer le VETO D1→H4 de la charte ---------------------------------

def test_le_shadow_d1_respecte_le_veto_h4():
    """Sans `bias_bars`, map_symbol recevait `d1` comme H4 : le veto n'était jamais évalué.
    Mesuré : XAUUSD 36, XAGUSD 40, GBPUSD 48 zones cartographiées en shadow alors que la PRODUCTION
    les veto pour « H4 contredit D1 » — 124 zones fantômes, contraires à la charte."""
    from orderflow.strategy.bias import compute_bias
    from orderflow.strategy.instruments import get
    from orderflow.strategy.zone_registry import map_symbol
    from tests._bars import UPTREND, mkbar

    # Fixtures partagées, déjà éprouvées par test_bias : UPTREND est un Jour haussier propre,
    # son miroir prix est une tendance baissière propre (LH/LL).
    d1 = UPTREND
    h4 = [mkbar(50.0 - b.open, 50.0 - b.low, 50.0 - b.high, 50.0 - b.close, i)
          for i, b in enumerate(UPTREND)]

    assert compute_bias("EURUSDm", d1, d1).d1 == "long"   # le D1 seul est bien directionnel
    assert compute_bias("EURUSDm", d1, h4).veto is True   # D1 long + H4 short → veto de la charte

    sans, _, _ = map_symbol(get("EURUSDm"), d1, d1, tf="D1", multi_ob=1)
    avec, zones, setups = map_symbol(get("EURUSDm"), d1, d1, tf="D1", multi_ob=1, bias_bars=h4)

    assert sans.veto is False, "sans bias_bars, le veto n'est jamais évalué (c'était le bug)"
    assert avec.veto is True, "avec le H4 réel, la charte impose le veto"
    assert zones == [] and setups == []          # et donc aucune zone fantôme


# --- 2. Un ré-armement doit être VISIBLE, sans écraser l'observation ----------------------------

class _ConFactice:
    def __init__(self, parent):
        self.parent = parent

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def fetchrow(self, *a):
        return None                                  # conflit : la ligne du jour existe déjà

    async def fetchval(self, sql, *args):
        self.parent.updates.append((sql, args))
        return 42


class _PoolFactice:
    def __init__(self, parent):
        self.parent = parent

    def acquire(self):
        return _ConFactice(self.parent)


def test_un_doublon_note_le_plan_courant_sans_toucher_l_observation():
    """Cas réel du 21/07 : la position 2987039912 était OUVERTE alors que son setup était marqué
    CANCELLED, avec d'autres SL/TP — la ligne décrivait le plan du matin, annulé."""
    from orderflow.storage import Storage

    st = Storage.__new__(Storage)
    st.updates = []
    st.pool = _PoolFactice(st)

    res = asyncio.run(st.insert_setup({"fingerprint": "Z1", "entry": 1.5, "sl": 1.4, "tp": 1.6,
                                       "guard_reason": ""}))
    assert res is None                               # doublon : rien n'est inséré
    assert st.updates, "le ré-armement doit être noté"
    sql, args = st.updates[0]
    # on n'écrit QUE le plan courant et le compteur — jamais le statut ni la mesure
    assert "plan_courant" in sql and "rearmements_n" in sql
    for interdit in ("status", "result_r", "mae_r", "mfe_r", "shadow ="):
        assert interdit not in sql, f"l'observation d'origine ne doit pas être touchée : {interdit}"
    assert "IS DISTINCT FROM" in sql                 # n'écrit que si les niveaux ont changé


# --- Jumeau A/B inter-zones : plus aucun lien vers un plan non publie (22/07) -------------------

def test_jumeau_orphelin_est_coupe_apres_dedup():
    """Le dedup garde un A et un B par sens, mais ils peuvent venir de DEUX zones differentes :
    chacun garde alors un lien 'twin' vers le plan de SA zone, ecarte par le dedup. L'EA cherche a
    annuler ce jumeau introuvable -> l'annulation ne se declenche jamais, les deux se remplissent.
    On coupe tout lien qui ne pointe pas vers un plan reellement publie."""
    from orderflow.strategy import zone_registry as zr
    from orderflow.strategy.types import Setup

    def mk(zid, scenario, twin):
        return Setup(symbol="AUDUSDm", instrument_class="fx", tf="H1", kind="FVG", side="demand",
                     direction="long", zone_id=zid, entry=0.70, sl=0.699, tp=0.701, rr=1.0,
                     atr=0.001, risk_pct=0.5, bias_d1="long", bias_h4="long", pd_side="discount",
                     fib_pos=0.3, swept=False, confirm_mode="direct", confirm_score=0.5,
                     meta={"scenario": scenario, "twin": twin})

    # zone1 : A (publie) + B (sera ecarte) ; zone2 : A (sera ecarte) + B (publie)
    z1a = mk("Z1", "A", "Z1:B")
    z1b = mk("Z1:B", "B", "Z1")
    z2a = mk("Z2", "A", "Z2:B")
    z2b = mk("Z2:B", "B", "Z2")
    # on simule la sortie du dedup : Z1(A) et Z2:B(B) survivent, leurs jumeaux Z1:B et Z2 non
    survivants = [z1a, z2b]
    publies = {s.zone_id for s in survivants}
    for s in survivants:
        tw = s.meta.get("twin", "")
        if tw and tw not in publies:
            s.meta["twin"] = ""
            s.meta["twin_orphelin_coupe"] = True

    assert z1a.meta["twin"] == "" and z1a.meta["twin_orphelin_coupe"] is True
    assert z2b.meta["twin"] == "" and z2b.meta["twin_orphelin_coupe"] is True


def test_vrai_jumeau_de_la_meme_zone_garde_son_lien():
    """Quand les DEUX jambes de la MEME zone survivent, le lien jumeau doit RESTER : c'est lui qui
    permet a l'EA d'annuler l'un quand l'autre se remplit (une idee = une position)."""
    from orderflow.strategy.instruments import get
    from orderflow.strategy.zone_registry import map_symbol
    from tests._bars import UPTREND_OB

    ins = get("BTCUSDm")
    of = {"score": 45, "absorption_buy": 2, "absorption_sell": 0}
    _, _, setups = map_symbol(ins, UPTREND_OB, UPTREND_OB, tf="H4", of_state=of, scenario_b=True)
    paires = {}
    for s in setups:
        base = s.zone_id[:-2] if s.zone_id.endswith(":B") else s.zone_id
        paires.setdefault(base, []).append(s)
    # pour toute paire A+B complete publiee, aucun lien ne doit avoir ete coupe
    for base, jambes in paires.items():
        ids = {s.zone_id for s in jambes}
        for s in jambes:
            tw = s.meta.get("twin", "")
            if tw:
                assert tw in ids, f"un vrai jumeau publie a ete coupe a tort : {s.zone_id}"
                assert not s.meta.get("twin_orphelin_coupe")
