"""Points pivots — PUR. Enseignés dans les cours comme niveaux de réaction/objectifs.

Confluence : un POI proche d'un pivot est renforcé ; un pivot sert d'obstacle pour le TP (jamais viser
la liquidité opposée lointaine). Contexte/mesure, pas un signal seul.

PÉRIODE = HORIZON (correction 20/07) : un pivot JOURNALIER n'a aucun sens pour un plan swing valable
plusieurs jours — il est franchi avant même le remplissage de l'ordre. On calcule donc la MÊME formule
classic() sur la période qui correspond à l'horizon du signal :
  intraday (M15) / day (H1) → pivots du JOUR précédent
  swing (H4)                → pivots de la SEMAINE précédente
  long terme (D1 shadow)    → pivots du MOIS précédent
Les bougies W1/MN ne sont pas exportées par l'EA : on les AGRÈGE depuis les D1 (même donnée broker,
aucune source supplémentaire à maintenir).
"""
from __future__ import annotations

import datetime as dt

from .types import Bar


def classic(prev_high: float, prev_low: float, prev_close: float) -> dict:
    pp = (prev_high + prev_low + prev_close) / 3.0
    rng = prev_high - prev_low
    return {
        "PP": pp,
        "R1": 2 * pp - prev_low, "S1": 2 * pp - prev_high,
        "R2": pp + rng, "S2": pp - rng,
        "R3": prev_high + 2 * (pp - prev_low), "S3": prev_low - 2 * (prev_high - pp),
    }


def from_prev_day(d1_bars: list[Bar]) -> dict | None:
    """Pivots du jour à partir de la DERNIÈRE bougie D1 close (la veille)."""
    if len(d1_bars) < 1:
        return None
    b = d1_bars[-1]
    return classic(b.high, b.low, b.close)


def nearest(levels: dict, price: float) -> tuple[str, float, float]:
    """(nom, niveau, distance) du pivot le plus proche du prix."""
    best = min(levels.items(), key=lambda kv: abs(kv[1] - price))
    return best[0], best[1], abs(best[1] - price)


# --- Agrégation D1 → W1 / MN (les bougies hebdo/mensuelles ne sont pas exportées par l'EA) --------

def _date_of(bar: Bar) -> dt.date:
    return dt.datetime.fromtimestamp(bar.ts / 1000.0, dt.timezone.utc).date()


def _period_key(d: dt.date, period: str) -> tuple:
    if period == "W":
        iso = d.isocalendar()
        return (iso[0], iso[1])          # (année ISO, semaine ISO)
    if period == "M":
        return (d.year, d.month)
    return (d.year, d.month, d.day)


def aggregate(d1_bars: list[Bar], period: str, now_utc: dt.datetime | None = None) -> list[Bar]:
    """Regroupe des D1 en bougies W1 ("W") ou MN ("M"), en EXCLUANT la période EN COURS.

    La période en cours est déterminée par `now_utc` (et non par la dernière bougie) : le lundi
    matin, la dernière D1 disponible est celle de vendredi — elle appartient à la semaine PASSÉE,
    qui est bien complète. Déduire la période « en cours » de cette bougie aurait jeté à tort la
    dernière semaine close.
    """
    if not d1_bars:
        return []
    now = now_utc or dt.datetime.now(dt.timezone.utc)
    current = _period_key(now.date(), period)
    groups: dict[tuple, list[Bar]] = {}
    order: list[tuple] = []
    for b in d1_bars:
        key = _period_key(_date_of(b), period)
        if key == current:
            continue                      # période encore ouverte → pas une bougie close
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(b)
    out: list[Bar] = []
    for key in order:
        g = groups[key]
        out.append(Bar(ts=g[0].ts, open=g[0].open, high=max(b.high for b in g),
                       low=min(b.low for b in g), close=g[-1].close,
                       volume=sum(b.volume for b in g)))
    return out


def _fr_period_label(bar: Bar, period: str) -> str:
    """Libellé HONNÊTE de la période servant de base aux pivots (et donc de leur validité)."""
    d = _date_of(bar)
    if period == "W":
        return f"pivots de la semaine du {d.strftime('%d/%m')}"
    if period == "M":
        mois = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet",
                "août", "septembre", "octobre", "novembre", "décembre")[d.month - 1]
        return f"pivots du mois de {mois} {d.year}"
    return f"pivots du {d.strftime('%d/%m')}"


# Période de pivots retenue par unité de temps de cartographie (correspondance des cours).
PERIOD_FOR_TF = {"M15": "D", "H1": "D", "H4": "W", "D1": "M"}


def for_horizon(tf: str, d1_bars: list[Bar],
                now_utc: dt.datetime | None = None) -> tuple[dict | None, str]:
    """(niveaux, libellé de période) adaptés à l'horizon. Repli honnête sur les pivots du JOUR si
    l'historique D1 ne couvre pas encore une semaine/un mois complet (le libellé le dit)."""
    period = PERIOD_FOR_TF.get(str(tf).upper(), "D")
    if not d1_bars:
        return None, ""
    if period == "D":
        return from_prev_day(d1_bars), _fr_period_label(d1_bars[-1], "D")
    agg = aggregate(d1_bars, period, now_utc)
    if not agg:
        return from_prev_day(d1_bars), (_fr_period_label(d1_bars[-1], "D")
                                        + " (repli : historique trop court pour la période)")
    b = agg[-1]
    return classic(b.high, b.low, b.close), _fr_period_label(b, period)
