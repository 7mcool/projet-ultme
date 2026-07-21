"""Quarantaine CIBLÉE de la pompe d'événements (_pump_zone_events, 21/07).

Les leçons réconciliées que ces tests verrouillent :
- 19/07 (`continue`) : un event en panne transitoire était PERDU en silence, sans retry ni alerte.
- 20/07 (quarantaine) : le flux ne gèle plus, MAIS elle punissait la PREMIÈRE ligne du lot — des
  lignes innocentes étaient mises de côté (alertes fausses) et l'acquis était rejoué aux retries.
- 21/07 (ciblée) : retry sur la ligne fichier EXACTE (e["line"], les lignes vides/mal formées
  décalent l'index dans `events`), l'acquis n'est jamais rejoué, une SEULE ligne sautée, en le disant.
"""
import asyncio

import pytest

from orderflow.strategy import runner


async def _ok(*_a, **_k):
    return True


class FakeStorage:
    """Échec injectable par setup_id : fail[sid] = nb d'échecs restants (999 = toujours)."""
    pool = None

    def __init__(self, fail: dict | None = None):
        self.fail = dict(fail or {})
        self.calls: list[str] = []       # setup_id de CHAQUE tentative d'ingestion

    async def insert_execution_event(self, event_key: str, e: dict) -> bool:
        sid = e["setup_id"]
        self.calls.append(sid)
        if self.fail.get(sid, 0) > 0:
            self.fail[sid] -= 1
            raise RuntimeError("panne simulee")
        return True


def _write_events(tmp_path, lines: list[str]) -> None:
    (tmp_path / "ZONE_EVENTS.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _ev(sid: str) -> str:
    # dt;symbol;reason;dir;entry;sl;tp;lot;setup_id — ZONE_PENDING_FAIL = chemin le plus neutre (log seul)
    return f"2026.07.21 12:00;EURUSDm;ZONE_PENDING_FAIL;1;1.1;1.09;1.11;0.01;{sid}"


@pytest.fixture()
def pompe(monkeypatch, tmp_path):
    monkeypatch.setattr(runner.settings, "crypto_bridge_dir", str(tmp_path))
    monkeypatch.setattr(runner, "_ev_fail", {})
    envois: list[str] = []

    async def _send(txt, **_k):
        envois.append(txt)

    monkeypatch.setattr(runner.notify_mod, "send", _send)

    def _run(storage, cursor):
        return asyncio.run(runner._pump_zone_events(storage, {}, cursor, 0.0))

    return tmp_path, envois, _run


def test_quarantaine_vise_la_ligne_fautive_pas_la_premiere_du_lot(pompe):
    """Lot [ok, ligne VIDE, fautif, ok] : la ligne vide décale l'index dans `events` — la
    quarantaine doit viser la ligne FICHIER du fautif (3), pas le début du lot (1)."""
    tmp_path, envois, run = pompe
    _write_events(tmp_path, [_ev("OK1"), "", _ev("BAD"), _ev("OK2")])
    st = FakeStorage(fail={"BAD": 999})

    c1 = run(st, 0)
    assert c1 == 2                                   # reprise À la ligne fautive : OK1 est acquis
    c2 = run(st, c1)
    c3 = run(st, c2)                                 # 3e échec → quarantaine de la SEULE ligne 3
    assert c3 == 3
    assert envois and "Ligne 3" in envois[0] and len(envois) == 1
    c4 = run(st, c3)
    assert c4 == 4                                   # le flux repart, OK2 traité

    assert st.calls.count("OK1") == 1                # jamais rejoué pendant les retries
    assert st.calls.count("BAD") == 3                # _EV_MAX_RETRY tentatives, pas une de plus
    assert st.calls.count("OK2") == 1
    assert runner._ev_fail == {}                     # aucun compteur orphelin


def test_panne_transitoire_retentee_sans_quarantaine_ni_perte(pompe):
    """2 échecs puis succès (base indisponible un instant) : l'event est RETENTÉ et finit
    ingéré — pas de quarantaine, pas d'alerte, pas de trou dans la mesure (≠ `continue` du 19/07)."""
    tmp_path, envois, run = pompe
    _write_events(tmp_path, [_ev("OK1"), _ev("TRANS"), _ev("OK2")])
    st = FakeStorage(fail={"TRANS": 2})

    c = 0
    for _ in range(3):
        c = run(st, c)
    assert c == 3                                    # tout est passé
    assert envois == []                              # aucune fausse alerte
    assert st.calls.count("OK1") == 1                # l'acquis n'est pas rejoué
    assert st.calls.count("TRANS") == 3              # 2 échecs + 1 succès
    assert st.calls.count("OK2") == 1
    assert runner._ev_fail == {}


def test_panne_de_lecture_conserve_le_curseur_sans_crash(pompe, monkeypatch):
    """Si la LECTURE elle-même lève (pas un event), fail_at est None : comportement d'avant —
    curseur conservé, pas de crash, et pas de quarantaine à la première panne."""
    _tmp_path, envois, run = pompe

    def _boom(*_a, **_k):
        raise RuntimeError("lecture cassee")

    monkeypatch.setattr(runner, "_read_zone_events", _boom)
    st = FakeStorage()
    assert run(st, 7) == 7
    assert envois == []
    assert st.calls == []
