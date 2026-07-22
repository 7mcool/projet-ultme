"""Ingestion des décisions humaines (tg_bridge/HUMAN_DECISIONS.jsonl) : curseur d'octets, tolérance
aux lignes corrompues, et MODIFIED → variante mesurable au même format que les contrefactuels shadow."""
import asyncio
import json

from orderflow.strategy import human_decisions as hd


class _FakeStorage:
    """Storage minimal : enregistre ce qui aurait été écrit en base."""

    pool = object()          # « Postgres branché » : sans pool, l'ingestion ne consomme rien (mesure préservée)

    def __init__(self, fail_on=None):
        self.decisions = []
        self.variants = []
        self.fail_on = fail_on

    async def insert_human_decision(self, d):
        if self.fail_on and d.get("token") == self.fail_on:
            raise RuntimeError("db down")
        self.decisions.append(d)
        return True

    async def add_setup_variant(self, zone_id, name, plan):
        self.variants.append((zone_id, name, plan))
        return True


def _write(tmp_path, lines, mode="w"):
    d = tmp_path / hd.BRIDGE_SUBDIR
    d.mkdir(exist_ok=True)
    with open(d / hd.DECISIONS_NAME, mode, encoding="utf-8") as f:
        f.write(lines)


TAKEN = {"ts": 1784530000, "uid": 8641117832, "token": "ab12cd34ef",
         "zone_id": "ETHUSDm:H4:FVG:demand:1791.86:1790.98", "symbol": "ETHUSDm",
         "decision": "TAKEN", "plan": {"entry": 1790.0, "sl": 1775.0, "tp": 1806.0, "risk": 0.5},
         "orig": {"entry": 1790.98, "sl": 1775.67, "tp": 1806.29}, "result": "OK pose"}
MODIFIED = dict(TAKEN, token="ff00112233", decision="MODIFIED",
                plan={"entry": 1790.0, "sl": 1780.0, "tp": 1810.0, "risk": 0.5})
IGNORED = {"ts": 1784530100, "uid": 1, "token": "0011223344", "zone_id": "Z", "symbol": "ETHUSDm",
           "decision": "IGNORED", "plan": None, "orig": None, "result": None}


def test_ingestion_curseur_incremental(tmp_path):
    st = _FakeStorage()
    _write(tmp_path, json.dumps(TAKEN) + "\n")
    assert asyncio.run(hd.ingest(st, str(tmp_path))) == 1
    # 2e passage sans nouveauté : rien n'est réingéré (le curseur d'octets est persisté)
    assert asyncio.run(hd.ingest(st, str(tmp_path))) == 0
    _write(tmp_path, json.dumps(IGNORED) + "\n", mode="a")
    assert asyncio.run(hd.ingest(st, str(tmp_path))) == 1
    assert [d["decision"] for d in st.decisions] == ["TAKEN", "IGNORED"]


def test_ligne_corrompue_ou_partielle_ne_casse_rien(tmp_path):
    st = _FakeStorage()
    # ligne cassée + décision inconnue + dernière ligne SANS newline (le bot écrit encore)
    _write(tmp_path, "{pas du json\n" + json.dumps(dict(TAKEN, decision="WAT")) + "\n"
           + json.dumps(TAKEN) + "\n" + '{"decision":"TAK')
    assert asyncio.run(hd.ingest(st, str(tmp_path))) == 1
    assert st.decisions[0]["token"] == "ab12cd34ef"
    # la ligne partielle, une fois complétée, est bien relue ensuite
    _write(tmp_path, 'EN","token":"z","zone_id":"Z"}\n', mode="a")
    assert asyncio.run(hd.ingest(st, str(tmp_path))) == 1


def test_fichier_absent_est_silencieux(tmp_path):
    assert asyncio.run(hd.ingest(_FakeStorage(), str(tmp_path))) == 0


def test_sans_postgres_le_journal_nest_pas_consomme(tmp_path):
    """Base indisponible : on ne fait PAS avancer le curseur, sinon la décision serait perdue."""
    class _NoDb(_FakeStorage):
        pool = None

    _write(tmp_path, json.dumps(TAKEN) + "\n")
    assert asyncio.run(hd.ingest(_NoDb(), str(tmp_path))) == 0
    st = _FakeStorage()
    assert asyncio.run(hd.ingest(st, str(tmp_path))) == 1        # relue dès que la base revient


def test_erreur_base_ne_perd_aucune_decision(tmp_path):
    """CORRIGÉ 21/07 : avant, la 1re échouait, la 2e passait, et le curseur avançait quand même —
    la décision en échec était perdue POUR TOUJOURS (insert non idempotent, impossible de rejouer).
    Contrat honnête : on s'arrête au premier échec, le curseur ne dépasse pas la dernière décision
    persistée, et TOUT (la fautive puis les suivantes, dans l'ordre) est relu au cycle suivant."""
    st = _FakeStorage(fail_on="ab12cd34ef")
    _write(tmp_path, json.dumps(TAKEN) + "\n" + json.dumps(IGNORED) + "\n")
    assert asyncio.run(hd.ingest(st, str(tmp_path))) == 0          # échec → rien consommé après lui
    assert st.decisions == []                                      # la 2e n'est PAS passée devant
    st2 = _FakeStorage()                                           # la base revient
    assert asyncio.run(hd.ingest(st2, str(tmp_path))) == 2         # les DEUX, dans l'ordre
    assert [d["decision"] for d in st2.decisions] == ["TAKEN", "IGNORED"]


def test_modified_cree_une_variante_mesurable(tmp_path):
    st = _FakeStorage()
    _write(tmp_path, json.dumps(MODIFIED) + "\n")
    asyncio.run(hd.ingest(st, str(tmp_path)))
    assert len(st.variants) == 1
    zone_id, name, plan = st.variants[0]
    assert zone_id == MODIFIED["zone_id"] and name == "human_modified"
    # même forme que les plans shadow (entry/sl/tp/planned_rr/order_kind) + origine humaine
    assert plan["entry"] == 1790.0 and plan["sl"] == 1780.0 and plan["tp"] == 1810.0
    assert plan["planned_rr"] == 2.0 and plan["order_kind"] == "limit"
    assert plan["origin"] == "HUMAN" and plan["direction"] == "long" and plan["final"] is False


def test_taken_et_ignored_ne_creent_pas_de_variante(tmp_path):
    st = _FakeStorage()
    _write(tmp_path, json.dumps(TAKEN) + "\n" + json.dumps(IGNORED) + "\n")
    asyncio.run(hd.ingest(st, str(tmp_path)))
    assert st.variants == []


def test_modified_sans_plan_chiffre_ne_produit_pas_de_variante():
    assert hd.modified_variant(dict(MODIFIED, plan=None)) is None
    assert hd.modified_variant(dict(MODIFIED, plan={"entry": 1, "sl": 1, "tp": 2})) is None


def test_troncature_du_journal_reprend_au_debut(tmp_path):
    st = _FakeStorage()
    _write(tmp_path, json.dumps(TAKEN) + "\n" + json.dumps(IGNORED) + "\n")
    asyncio.run(hd.ingest(st, str(tmp_path)))
    _write(tmp_path, json.dumps(TAKEN) + "\n")                     # journal réécrit plus court
    assert asyncio.run(hd.ingest(st, str(tmp_path))) == 1
