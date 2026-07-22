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
