"""Mathématiques LONG TERME — PUR (aucune I/O, aucun aléa). Socle mesuré des chantiers COOL long terme.

Fidèle à la charte : ces fonctions MESURENT, elles ne décident rien et ne changent aucun réel.
Une seule source de vérité, importée par le digest live (storage/notify) ET les outils offline (tools/).

Ce que ça couvre (audit COOL — dimension long terme) :
- compounding : equity-COURANTE (fixed-fractional composé) vs balance-FIXE (montant constant) ;
- drawdown : en R (courbe additive) et en % (courbe d'équité) ;
- CAGR : taux de croissance annuel composé d'une courbe ;
- croissance géométrique g(f) et fraction de Kelly (dosage du risque) ;
- classification de clôture (TARGET/STOP/OTHER) — discipline mesurable côté données.

Convention R : un « R » = 1 unité de risque (perte au SL = -1R). Une séquence `returns` est une
liste de R-multiples par trade (ex. +1.0 gagné à 1R, -1.0 perdu au stop).
"""
from __future__ import annotations

import math
from typing import Sequence

# --------------------------------------------------------------------------- #
# Drawdown                                                                     #
# --------------------------------------------------------------------------- #

def max_drawdown_r(returns: Sequence[float]) -> float:
    """Drawdown maximal EN R d'une courbe d'équité additive (cumul des R). Retour >= 0.

    C'est la métrique de risque du digest : indépendante du capital, comparable dans le temps.
    """
    eq = 0.0
    peak = 0.0
    mdd = 0.0
    for r in returns:
        eq += float(r)
        if eq > peak:
            peak = eq
        dd = peak - eq
        if dd > mdd:
            mdd = dd
    return mdd


def max_drawdown_pct(equity: Sequence[float]) -> float:
    """Drawdown maximal EN FRACTION (0..1) d'une courbe d'équité (valeurs de compte). Retour >= 0."""
    if not equity:
        return 0.0
    peak = float(equity[0])
    mdd = 0.0
    for e in equity:
        e = float(e)
        if e > peak:
            peak = e
        if peak > 0:
            dd = (peak - e) / peak
            if dd > mdd:
                mdd = dd
    return mdd


# --------------------------------------------------------------------------- #
# Courbes d'équité : balance-FIXE vs equity-COURANTE (le cœur du compounding)  #
# --------------------------------------------------------------------------- #

def equity_curve_fixed(returns: Sequence[float], start: float = 1.0,
                       risk_frac: float = 0.01) -> list[float]:
    """Balance-FIXE : chaque trade risque un montant CONSTANT = risk_frac * start.

    eq[i+1] = eq[i] + r_i * (risk_frac * start). Pas d'intérêts composés — droite de référence.
    """
    unit = risk_frac * start
    eq = start
    out = [eq]
    for r in returns:
        eq += float(r) * unit
        out.append(eq)
    return out


def equity_curve_compound(returns: Sequence[float], start: float = 1.0,
                          risk_frac: float = 0.01) -> list[float]:
    """Equity-COURANTE : chaque trade risque risk_frac de l'équité COURANTE (fixed-fractional composé).

    eq[i+1] = eq[i] * (1 + risk_frac * r_i). C'est le compounding réel du sizing OMNI (lot sur solde).
    Plancher à ~0 si un chemin se ruine (facteur <= 0).
    """
    eq = start
    out = [eq]
    for r in returns:
        eq *= (1.0 + risk_frac * float(r))
        if eq <= 0:
            eq = 1e-12
        out.append(eq)
    return out


def cagr(equity: Sequence[float], periods_per_year: float,
         n_periods: int | None = None) -> float:
    """Taux de croissance annuel composé (CAGR) d'une courbe d'équité.

    periods_per_year = nombre de « pas » (trades) par an observé sur la période.
    Retourne nan si la courbe est invalide (départ/arrivée <= 0).
    """
    if not equity or len(equity) < 2:
        return 0.0
    start = float(equity[0])
    end = float(equity[-1])
    if start <= 0 or end <= 0:
        return float("nan")
    n = (len(equity) - 1) if n_periods is None else n_periods
    if n <= 0 or periods_per_year <= 0:
        return 0.0
    years = n / periods_per_year
    if years <= 0:
        return 0.0
    return (end / start) ** (1.0 / years) - 1.0


def total_return(equity: Sequence[float]) -> float:
    """Rendement total (fraction) de la courbe : end/start - 1."""
    if not equity or float(equity[0]) == 0:
        return 0.0
    return float(equity[-1]) / float(equity[0]) - 1.0


# --------------------------------------------------------------------------- #
# Croissance géométrique & Kelly (dosage du risque)                           #
# --------------------------------------------------------------------------- #

def geo_growth_rate(returns: Sequence[float], risk_frac: float) -> float:
    """Taux de croissance géométrique PAR TRADE : moyenne de ln(1 + f * r).

    Maximiser g(f) = fraction de Kelly. g<0 => on décroît en composé. Si un facteur <= 0
    (ruine sur ce paramétrage), retourne -inf (ce f ruine à terme).
    """
    if not returns:
        return 0.0
    acc = 0.0
    n = 0
    for r in returns:
        x = 1.0 + risk_frac * float(r)
        if x <= 0:
            return float("-inf")
        acc += math.log(x)
        n += 1
    return acc / n if n else 0.0


def kelly_fraction_search(returns: Sequence[float], lo: float = 0.0005,
                          hi: float = 0.5, steps: int = 1000) -> tuple[float, float]:
    """Cherche sur grille la fraction f* qui maximise g(f). Retourne (f*, g*).

    lo/hi bornent la recherche (défaut 0.05 %..50 % du capital risqué par trade).
    """
    best_f = lo
    best_g = float("-inf")
    for i in range(steps + 1):
        f = lo + (hi - lo) * i / steps
        g = geo_growth_rate(returns, f)
        if g > best_g:
            best_g = g
            best_f = f
    return best_f, best_g


def implied_wr_rr(pf: float, rr: float) -> float:
    """Winrate impliqué par un Profit Factor et un R:R fixes.

    PF = (wr*rr) / ((1-wr)*1)  =>  wr = PF / (PF + rr). Utile pour caler un MC sur le PF mesuré (~1.16).
    """
    denom = pf + rr
    if denom <= 0:
        return 0.0
    return pf / denom


# --------------------------------------------------------------------------- #
# Discipline mesurable : classification de la clôture                         #
# --------------------------------------------------------------------------- #

def classify_close(exit_price: float | None, entry: float | None,
                   sl: float | None, tp: float | None, tol: float = 0.15) -> str | None:
    """TARGET / STOP / OTHER selon la proximité de la clôture au TP ou au SL.

    tol = tolérance relative à la distance entrée→niveau (0.15 = 15 %). Retourne None si
    on ne peut pas trancher (entry/exit manquants). Miroir de la règle SQL côté storage.
    """
    if exit_price is None or entry is None:
        return None
    exit_price = float(exit_price)
    entry = float(entry)
    if tp is not None:
        tp = float(tp)
        d = abs(tp - entry)
        if d > 0 and abs(exit_price - tp) <= tol * d:
            return "TARGET"
    if sl is not None:
        sl = float(sl)
        d = abs(sl - entry)
        if d > 0 and abs(exit_price - sl) <= tol * d:
            return "STOP"
    return "OTHER"
