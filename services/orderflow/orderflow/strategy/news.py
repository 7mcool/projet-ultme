"""Kill-switch NEWS avancé — PAR DEVISE et FENÊTRÉ dans le temps. Remplace le float global AI_NEWS.txt.

Lit NEWS_CAL.csv du bridge (calendrier éco produit par ecocal ; 1 ligne = `iso_utc;impact;currency`) et,
pour un symbole, calcule les minutes jusqu'au prochain event HIGH concernant SES devises.

Ancrage honnête : le filtrage news est mesuré FAIBLE (AUC≈0.5). Ici la news est un GARDE-FOU DÉFENSIF
(« ne pas trader DANS la fenêtre d'un event HIGH » = éviter la mine), PAS un prédicteur de direction.
"""
from __future__ import annotations

import datetime as dt
import os
import time

# Devises pertinentes par instrument (pour matcher les events du calendrier).
#
# CORRECTION 21/07 — FAIL-OPEN TROUVÉ : USOILm avait été ajouté au suivi (en remplacement de
# USDSGDm) mais JAMAIS ici. `_SYM_CCY['USOILm']` valait `()` : aucun event ne matchait, donc le
# pétrole était le SEUL des 16 instruments à trader sans aucun kill-switch news. Un oubli dans
# cette table ne bloque rien et n'alerte pas — il OUVRE une porte en silence. D'où la garde
# `missing_news_mapping()` plus bas : un instrument suivi sans devise est désormais signalé.
_SYM_CCY: dict[str, tuple[str, ...]] = {
    "EURUSDm": ("EUR", "USD"), "GBPUSDm": ("GBP", "USD"), "AUDUSDm": ("AUD", "USD"),
    "NZDUSDm": ("NZD", "USD"), "USDCADm": ("USD", "CAD"), "USDCHFm": ("USD", "CHF"),
    "USDJPYm": ("USD", "JPY"),
    "XAUUSDm": ("USD",), "XAGUSDm": ("USD",), "USOILm": ("USD",),
    "UKOILm": ("USD",), "XNGUSDm": ("USD",),
    "BTCUSDm": ("USD",), "ETHUSDm": ("USD",),
    "USTECm": ("USD",), "US500m": ("USD",), "JP225m": ("JPY", "USD"), "AUS200m": ("AUD", "USD"),
    # 23/07 : ajout d'instruments (Exness confirmés). Devises = kill-switch news par devise (défensif).
    "UK100m": ("GBP", "USD"), "STOXX50m": ("EUR", "USD"), "HK50m": ("USD", "CNY"),
    "XPTUSDm": ("USD",), "USDCNHm": ("USD", "CNY"),
    "EURGBPm": ("EUR", "GBP"), "EURJPYm": ("EUR", "JPY"),
    "DE30m": ("EUR", "USD"), "FR40m": ("EUR", "USD"),
}


def missing_news_mapping(symbols) -> list[str]:
    """Instruments suivis qui n'ont AUCUNE devise ici — donc aucune protection news.

    Fonction pure, appelée par la surveillance. Elle existe parce que l'oubli d'USOILm n'a été vu
    qu'en auditant le code : rien ne le disait. Un trou de protection doit se voir tout seul."""
    return [s for s in (symbols or []) if not _SYM_CCY.get(str(s))]

# Cache par mtime pour ne pas reparser le CSV à chaque symbole/boucle.
_cache: dict = {"mtime": None, "events": []}


def _parse_dt(s: str) -> dt.datetime | None:
    s = s.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S%z", "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M:%S"):
        try:
            d = dt.datetime.strptime(s, fmt)
            return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
        except ValueError:
            continue
    try:
        d = dt.datetime.fromisoformat(s)
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def calendar_status(bridge_dir: str, max_age_hours: float) -> dict:
    path = os.path.join(bridge_dir, "NEWS_CAL.csv")
    try:
        age_h = max(0.0, time.time() - os.path.getmtime(path)) / 3600
    except OSError:
        return {"status": "MISSING", "age_h": None}
    if max_age_hours <= 0 or age_h > max_age_hours:
        return {"status": "STALE", "age_h": round(age_h, 2)}
    return {"status": "OK", "age_h": round(age_h, 2)}


def load_calendar(bridge_dir: str, max_age_hours: float | None = None) -> list[tuple[dt.datetime, str, str]]:
    """Parse NEWS_CAL.csv → [(dt_utc, impact, currency)]. [] si absent. Caché par mtime."""
    path = os.path.join(bridge_dir, "NEWS_CAL.csv")
    if max_age_hours is not None and calendar_status(bridge_dir, max_age_hours)["status"] != "OK":
        return []
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return []
    if _cache["mtime"] == mt:
        return _cache["events"]
    events: list[tuple[dt.datetime, str, str]] = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line or line.lower().startswith(("iso", "ts", "date", "#")):
                    continue
                p = line.split(";")
                if len(p) < 3:
                    continue
                d = _parse_dt(p[0])
                if d is None:
                    continue
                events.append((d, p[1].strip().upper(), p[2].strip().upper()))
    except OSError:
        return []
    events.sort(key=lambda e: e[0])
    _cache.update(mtime=mt, events=events)
    return events


_IMPACT_ICON = {"HIGH": "🔴", "MEDIUM": "🟠", "LOW": "🟡"}


def symbol_news(events: list, symbol: str, now_utc: dt.datetime,
                window_min: int = 30, warn_min: int = 180) -> dict:
    """Contexte news COMPLET pour un symbole (toutes impacts) :
    - block=True SEULEMENT si un event HIGH d'une de ses devises est à ±window_min (kill-switch défensif).
    - label = l'event le plus PROCHE (tout impact : HIGH/MEDIUM/LOW) dans ±warn_min → interprété (catalyseur/risque).
    On INCLUT le non-majeur : à l'humain + à l'IA d'en tirer parti. now_utc explicite (fonction pure/testable)."""
    ccys = _SYM_CCY.get(symbol, ())
    if not ccys or not events:
        return {"block": False, "mins": None, "ccy": None, "impact": None, "label": ""}
    nearest = None          # event le plus proche, TOUT impact
    high_win = None         # HIGH dans la fenêtre de blocage
    for tdt, impact, ccy in events:
        if ccy not in ccys:
            continue
        mins = (tdt - now_utc).total_seconds() / 60.0
        if abs(mins) <= warn_min and (nearest is None or abs(mins) < abs(nearest[0])):
            nearest = (mins, impact, ccy)
        if impact == "HIGH" and abs(mins) <= window_min and (high_win is None or abs(mins) < abs(high_win[0])):
            high_win = (mins, impact, ccy)
    block = high_win is not None
    pick = high_win if block else nearest
    if pick is None:
        return {"block": False, "mins": None, "ccy": None, "impact": None, "label": ""}
    mins, impact, ccy = pick
    icon = _IMPACT_ICON.get(impact, "🗞️")
    when = f"dans {int(mins)}min" if mins >= 0 else f"il y a {int(-mins)}min"
    if block:
        extra = " → HORS trade (on ne trade pas dans la fenêtre d'un event majeur)"
    elif abs(mins) <= 90:
        extra = " (volatilité possible — catalyseur potentiel, à surveiller)"
    else:
        extra = ""
    return {"block": bool(block), "mins": round(mins, 1), "ccy": ccy, "impact": impact,
            "label": f"{icon} news {impact} {ccy} {when}{extra}"}


def hold_until(now_ts: float, news_ctx: dict | None, window_min: int = 30) -> float:
    """HYSTÉRÉSIS du kill-switch news (LOT 2) : instant (epoch s) jusqu'auquel on maintient le refus.

    POURQUOI : le blocage news s'allumait et s'éteignait au fil des cycles (calendrier rechargé,
    seuil AI_NEWS qui oscille, event le plus proche qui change) → l'EA annulait puis reposait
    l'ordre en boucle (10 annulations news en 6 h le 20/07). Une fois un symbole écarté pour news,
    on ne repose donc RIEN avant la FIN de la fenêtre.

    Fin de fenêtre = event + window_min. `mins` (signé, minutes jusqu'à l'event) vient de
    symbol_news ; sans lui (kill-switch global AI_NEWS, sans horodatage), on tient une fenêtre
    pleine — jamais moins, jamais deviné plus fin que la donnée.
    """
    window_s = max(0, int(window_min)) * 60
    mins = (news_ctx or {}).get("mins")
    try:
        remaining = float(mins) * 60.0 + window_s
    except (TypeError, ValueError):
        remaining = float(window_s)
    return float(now_ts) + max(0.0, remaining)
