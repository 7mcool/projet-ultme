"""AUDIT DES STOPS — la boucle que les cours prescrivent, et qui était STRUCTURELLEMENT impossible.

« Observez le déroulement des trades. Ont-ils touché le Stop Loss ? Si oui, sont-ils bien placés ? »
— DEEP_ALTI_PLANS_ACTION.md:262

Constat du 21/07 : post_sl_mfe_r valait NULL sur 383 lignes sur 383. Pas « pas encore rempli » :
INATTEIGNABLE. Le résolveur ne le calcule qu'à l'instant où il détecte le stop, or à cet instant
aucune bougie ne suit encore celle du stop ; ensuite la ligne est finale, donc verrouillée par les
deux gardes anti-écrasement. La question « notre stop a-t-il été chassé ? » n'avait pas de réponse.
"""
import asyncio

from orderflow.strategy.omni_setups_resolve import audit_stops, resolve_on_bars
from orderflow.strategy.types import Bar


def _b(ts, o, h, l, c):
    return Bar(ts=ts, open=o, high=h, low=l, close=c, volume=1.0)


# --- 1. La fonction pure : le stop sur la DERNIÈRE bougie ne peut rien mesurer ------------------

def test_stop_sur_la_derniere_bougie_ne_mesure_rien():
    """C'est LA cause du 383/383 : aucune bougie ne suit celle du stop."""
    bars = [_b(1, 10, 11, 9.5, 10.5), _b(2, 10.5, 10.6, 8.0, 8.2)]   # fill puis stop, et c'est fini
    r = resolve_on_bars("long", 10.0, 9.0, 12.0, bars)
    assert r["status"] == "SL_HIT"
    assert r["post_sl_mfe_r"] is None          # absence de mesure, surtout PAS un 0


def test_avec_des_bougies_apres_le_stop_la_mesure_existe():
    """Même setup, mais le prix repart ENSUITE : c'est la signature d'un stop chassé."""
    bars = [_b(1, 10, 11, 9.5, 10.5), _b(2, 10.5, 10.6, 8.0, 8.2),
            _b(3, 8.2, 11.0, 8.2, 10.9)]                             # retour jusqu'à 11.0
    r = resolve_on_bars("long", 10.0, 9.0, 12.0, bars)
    assert r["status"] == "SL_HIT"
    assert r["post_sl_mfe_r"] == 1.0           # (11.0 − 10.0) / risque 1.0 = +1R après le stop


def test_vraie_invalidation_le_prix_continue_de_baisser():
    bars = [_b(1, 10, 11, 9.5, 10.5), _b(2, 10.5, 10.6, 8.0, 8.2),
            _b(3, 8.2, 8.4, 7.0, 7.1)]                               # ça continue de descendre
    r = resolve_on_bars("long", 10.0, 9.0, 12.0, bars)
    assert r["post_sl_mfe_r"] == -1.6          # négatif = le prix n'est jamais revenu


# --- 2. La passe d'audit : elle remplit, sans jamais toucher à la résolution --------------------

class _StorageFactice:
    """Storage minimal : une ligne déjà résolue SL_HIT dont l'après-stop n'a pas pu être mesuré."""

    def __init__(self):
        self.pool = object()
        self.ecrits: dict[int, float] = {}
        self.resolutions_touchees = 0

    async def pending_stop_audits(self, limit=500):
        return [{"id": 7, "setup_id": "X:H4:FVG:demand:1:0", "symbol": "BTCUSDm", "tf": "H4",
                 "dir": "long", "entry": 10.0, "sl": 9.0, "tp": 12.0, "signal_dt": None}]

    async def set_post_sl_mfe(self, row_id, value):
        self.ecrits[int(row_id)] = float(value)
        return True

    async def resolve_setup_row(self, *a, **k):          # ne doit JAMAIS être appelée par l'audit
        self.resolutions_touchees += 1
        return True


def test_l_audit_remplit_la_colonne_sans_toucher_la_resolution(monkeypatch, tmp_path):
    from orderflow.config import settings
    from orderflow.strategy import omni_setups_resolve as mod

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(mod, "read_bars", lambda bridge, sym, tf: (
        [_b(1, 10, 11, 9.5, 10.5), _b(2, 10.5, 10.6, 8.0, 8.2), _b(3, 8.2, 11.0, 8.2, 10.9)]
        if tf == "M15" else []))

    st = _StorageFactice()
    counts = asyncio.run(audit_stops(st))

    assert counts["mesures"] == 1
    assert st.ecrits == {7: 1.0}                 # la colonne est enfin remplie
    assert st.resolutions_touchees == 0          # ...et la résolution n'a pas été rouverte


def test_l_audit_n_ecrit_rien_quand_il_n_y_a_pas_encore_de_bougie(monkeypatch, tmp_path):
    from orderflow.config import settings
    from orderflow.strategy import omni_setups_resolve as mod

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(mod, "read_bars", lambda bridge, sym, tf: (
        [_b(1, 10, 11, 9.5, 10.5), _b(2, 10.5, 10.6, 8.0, 8.2)]      # stop = dernière bougie
        if tf == "M15" else []))

    st = _StorageFactice()
    counts = asyncio.run(audit_stops(st))
    assert counts["pas_encore"] == 1 and counts["mesures"] == 0
    assert st.ecrits == {}                       # jamais de 0 écrit à la place d'une non-mesure


def test_l_audit_prefere_l_unite_de_temps_la_plus_fine(monkeypatch, tmp_path):
    """En H4, un stop touché à 13h20 n'a aucune bougie suivante avant 16h00 : l'audit ne voyait
    RIEN (mesuré le 21/07 : 0 mesure sur 22 stops). Il descend donc au M15 en premier."""
    from orderflow.config import settings
    from orderflow.strategy import omni_setups_resolve as mod

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    demandees = []

    def _bars(bridge, sym, tf):
        demandees.append(tf)
        if tf == "M15":                                   # le M15 voit l'après-stop
            return [_b(1, 10, 11, 9.5, 10.5), _b(2, 10.5, 10.6, 8.0, 8.2),
                    _b(3, 8.2, 11.0, 8.2, 10.9)]
        return [_b(1, 10, 11, 9.5, 10.5), _b(2, 10.5, 10.6, 8.0, 8.2)]   # H4 : rien après

    monkeypatch.setattr(mod, "read_bars", _bars)
    st = _StorageFactice()
    counts = asyncio.run(audit_stops(st))
    assert demandees[0] == "M15"                          # la plus fine d'abord
    assert counts["mesures"] == 1 and st.ecrits == {7: 1.0}


def test_l_audit_n_ecrit_rien_si_le_rejeu_ne_retrouve_pas_le_stop(monkeypatch, tmp_path):
    """Garde d'honnêteté : mesurer l'après-stop d'un stop qui n'a pas eu lieu n'a aucun sens."""
    from orderflow.config import settings
    from orderflow.strategy import omni_setups_resolve as mod

    monkeypatch.setattr(settings, "crypto_bridge_dir", str(tmp_path))
    # le prix monte droit au TP : le rejeu dit TP_HIT, pas SL_HIT
    monkeypatch.setattr(mod, "read_bars", lambda bridge, sym, tf: (
        [_b(1, 10, 11, 9.9, 10.5), _b(2, 10.5, 12.5, 10.4, 12.4)] if tf == "M15" else []))
    st = _StorageFactice()
    counts = asyncio.run(audit_stops(st))
    assert counts["issue_differente"] == 1 and counts["mesures"] == 0
    assert st.ecrits == {}
    # les totaux doivent boucler : une ligne ne peut pas etre comptee dans deux categories
    assert counts["mesures"] + counts["pas_encore"] + counts["sans_bougies"]         + counts["issue_differente"] == counts["a_auditer"]


# --- 3. La fenêtre bornée : sans elle, l'audit mesurait la semaine, pas le stop -----------------

def test_la_fenetre_post_stop_est_bornee():
    """Sans borne, on obtenait des « +13,93R après le stop » : l'excursion maximale sur 5 jours.
    La question des cours est « le stop était-il mal placé », donc « le prix est-il revenu PEU
    APRÈS ». Au-delà de quelques heures ce n'est plus notre trade."""
    bars = [_b(1, 10, 11, 9.5, 10.5), _b(2, 10.5, 10.6, 8.0, 8.2),
            _b(3, 8.2, 8.5, 8.0, 8.4),      # juste après le stop : rien
            _b(4, 8.4, 25.0, 8.4, 24.0)]    # bien plus tard : envolée sans rapport
    sans_borne = resolve_on_bars("long", 10.0, 9.0, 12.0, bars)
    avec_borne = resolve_on_bars("long", 10.0, 9.0, 12.0, bars, post_bars=1)
    assert sans_borne["post_sl_mfe_r"] == 15.0     # absurde : +15R « après le stop »
    assert avec_borne["post_sl_mfe_r"] == -1.5     # la vérité : le prix n'est pas revenu


def test_la_fenetre_s_adapte_a_l_unite_de_temps():
    from orderflow.strategy.omni_setups_resolve import post_bars_for
    assert post_bars_for("M15") == 16      # 4 h de M15
    assert post_bars_for("H1") == 4
    assert post_bars_for("H4") == 1
    assert post_bars_for("INCONNU") == 1   # défaut prudent, jamais une valeur inventée
