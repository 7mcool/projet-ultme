"""GARDE ANTI-ÉCRASEMENT DE LA MESURE : le résolveur H4 (runner) ne doit JAMAIS réécrire une ligne
déjà résolue par le résolveur M1 du VPS (statut final + result_r chiffré). Le M1 voit l'intérieur des
bougies : il fait foi. Sans cette garde, un TP/SL tranché finement pouvait être remplacé par un
verdict H4 grossier — mesure corrompue en silence."""
import asyncio

from orderflow import storage as storage_mod
from orderflow.storage import Storage, is_final_resolution


class _Con:
    def __init__(self, row):
        self.row = row
        self.queries = []

    async def fetchrow(self, q, *a):
        self.queries.append(q)
        return self.row

    async def fetchval(self, q, *a):
        self.queries.append(q)
        return 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


class _Pool:
    def __init__(self, row):
        self.con = _Con(row)

    def acquire(self):
        return self.con


def _storage(row):
    s = Storage()
    s.pool = _Pool(row)
    return s


def test_predicat_final():
    assert is_final_resolution("TP_HIT", -1.0) is True
    assert is_final_resolution("SL_HIT", 0.0) is True          # 0R reste une mesure (pas None)
    assert is_final_resolution("TP_HIT", None) is False        # statut final sans chiffre = incomplet
    assert is_final_resolution("PENDING_FILL", 1.0) is False
    assert is_final_resolution(None, None) is False


def test_ligne_resolue_par_le_m1_nest_pas_reecrite():
    st = _storage({"status": "TP_HIT", "result_r": 1.0})
    ok = asyncio.run(st.resolve_setup_row(7, "SL_HIT", -1.0, None, None, None))
    assert ok is False
    assert not any(q.strip().upper().startswith("UPDATE") for q in st.pool.con.queries)


def test_ligne_en_attente_est_bien_resolue_et_le_sql_porte_la_garde():
    st = _storage({"status": "PENDING_FILL", "result_r": None})
    ok = asyncio.run(st.resolve_setup_row(7, "TP_HIT", 1.0, None, 1.2, -0.3))
    assert ok is True
    update = [q for q in st.pool.con.queries if q.strip().upper().startswith("UPDATE")]
    assert len(update) == 1
    # double garde : la condition existe AUSSI en SQL (course avec le résolveur M1 entre SELECT et UPDATE)
    assert "result_r IS NOT NULL" in update[0] and "ANY($7::text[])" in update[0]


def test_resolveur_saute_les_lignes_deja_finales(monkeypatch):
    """Défense en profondeur côté boucle : une ligne finale remontée par le SELECT est ignorée."""
    from orderflow.strategy import omni_setups_resolve as res

    class _St:
        pool = object()
        calls = []

        async def load_pending_setups(self, limit):
            return [{"id": 1, "symbol": "EURUSDm", "dir": "long", "entry": 1.0, "sl": 0.9,
                     "tp": 1.1, "signal_dt": None, "status": "SL_HIT", "result_r": -1.0}]

        async def resolve_setup_row(self, *a, **k):
            self.calls.append(a)

    st = _St()
    monkeypatch.setattr(res, "read_bars", lambda *a, **k: [])
    counts = asyncio.run(res.run(st))
    assert counts.get("SKIPPED_M1") == 1 and st.calls == []


def test_final_statuses_couvre_les_deux_resolveurs():
    for s in ("TP_HIT", "SL_HIT", "EXPIRED", "CANCELLED", "AMBIGUOUS_FILL_BAR", "BOTH_HIT_SAME_BAR"):
        assert s in storage_mod.FINAL_STATUSES
