"""Pivots PAR HORIZON : journaliers pour intraday/day, HEBDO pour le swing, MENSUELS pour le D1.

POURQUOI ce test : un pivot du JOUR servait d'objectif à un plan swing valable 48 h — il était
franchi avant même que l'ordre limite ne soit rempli, et le suivi annonçait « TP1 atteint » pour rien.
"""
import datetime as dt

from orderflow.strategy import pivots
from orderflow.strategy.types import Bar

_DAY_MS = 86_400_000


def _d1(day: dt.date, o, h, l, c) -> Bar:
    ts = int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp() * 1000)
    return Bar(ts=ts, open=o, high=h, low=l, close=c, volume=1.0)


def _serie(start: dt.date, n: int) -> list[Bar]:
    """n bougies D1 consécutives, amplitude croissante (repères faciles à vérifier)."""
    return [_d1(start + dt.timedelta(days=i), 100 + i, 110 + i, 90 + i, 105 + i) for i in range(n)]


def test_agregation_hebdo_exclut_la_semaine_en_cours():
    # 3 semaines pleines à partir du lundi 29/06/2026, « aujourd'hui » = mercredi 15/07.
    bars = _serie(dt.date(2026, 6, 29), 21)
    now = dt.datetime(2026, 7, 15, 10, 0, tzinfo=dt.timezone.utc)
    w = pivots.aggregate(bars, "W", now)
    assert len(w) == 2                                  # la semaine du 13/07 est encore ouverte
    dernier = w[-1]
    semaine = [b for b in bars if dt.date(2026, 7, 6) <= dt.datetime.fromtimestamp(
        b.ts / 1000, dt.timezone.utc).date() <= dt.date(2026, 7, 12)]
    assert dernier.high == max(b.high for b in semaine)
    assert dernier.low == min(b.low for b in semaine)
    assert dernier.close == semaine[-1].close


def test_agregation_hebdo_le_lundi_garde_la_semaine_close():
    """Le lundi, la dernière D1 disponible est celle de VENDREDI : elle appartient à la semaine
    passée, qui est bien complète. Déduire la période « en cours » de cette bougie l'aurait jetée."""
    bars = _serie(dt.date(2026, 7, 6), 5)               # lundi 06/07 → vendredi 10/07
    now = dt.datetime(2026, 7, 13, 8, 0, tzinfo=dt.timezone.utc)   # lundi suivant
    w = pivots.aggregate(bars, "W", now)
    assert len(w) == 1 and w[0].close == bars[-1].close


def test_agregation_mensuelle_exclut_le_mois_en_cours():
    bars = _serie(dt.date(2026, 5, 1), 75)             # mai → mi-juillet
    now = dt.datetime(2026, 7, 15, 0, 0, tzinfo=dt.timezone.utc)
    m = pivots.aggregate(bars, "M", now)
    assert len(m) == 2                                  # mai et juin ; juillet est en cours


def test_for_horizon_choisit_la_bonne_periode():
    bars = _serie(dt.date(2026, 5, 1), 75)
    now = dt.datetime(2026, 7, 15, 0, 0, tzinfo=dt.timezone.utc)

    jour, lib_jour = pivots.for_horizon("M15", bars, now)
    assert jour == pivots.from_prev_day(bars) and lib_jour.startswith("pivots du ")
    assert pivots.for_horizon("H1", bars, now)[0] == jour            # day = pivots du jour aussi

    semaine, lib_sem = pivots.for_horizon("H4", bars, now)
    assert lib_sem.startswith("pivots de la semaine du ")
    assert semaine != jour                                            # échelle réellement différente

    mois, lib_mois = pivots.for_horizon("D1", bars, now)
    assert lib_mois == "pivots du mois de juin 2026"
    # Plus la période est large, plus l'écart R1↔S1 (= l'amplitude de la période) est grand :
    # c'est exactement ce qui rend un pivot du JOUR inutilisable comme objectif de swing.
    ecart = lambda p: p["R1"] - p["S1"]                               # noqa: E731 (lisibilité du test)
    assert ecart(mois) > ecart(semaine) > ecart(jour)


def test_for_horizon_replie_sur_le_jour_si_lhistorique_est_trop_court():
    bars = _serie(dt.date(2026, 7, 13), 2)             # deux jours de la semaine EN COURS
    now = dt.datetime(2026, 7, 14, 12, 0, tzinfo=dt.timezone.utc)
    niveaux, libelle = pivots.for_horizon("H4", bars, now)
    assert niveaux == pivots.from_prev_day(bars)
    assert "repli" in libelle                          # le repli est DIT, pas caché


def test_for_horizon_sans_bougies():
    assert pivots.for_horizon("H4", []) == (None, "")
