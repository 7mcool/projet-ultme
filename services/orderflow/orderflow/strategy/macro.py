"""Feed macro DXY (indice dollar) en SYNERGIE — PUR sauf lecture BARS_DXY_H4.csv.

Dérive un biais DOLLAR des barres exportées par MT5 (chart DXY ouvert) et le mappe en alignement attendu
PAR INSTRUMENT (dollar fort → USD-base montent, USD-quote & métaux baissent).

Ancrage honnête : le macro-filtrage est mesuré FAIBLE (AUC≈0.5). DXY est ici une CONFLUENCE SOUPLE
(petit boost de confiance quand aligné + annotation), JAMAIS un veto dur ni un pilote d'entrée.
"""
from __future__ import annotations

import time

from .bars import close_ts_ms, read_bars
from .fusion import ema

# Rôle du dollar dans chaque instrument :
#  +1 = le prix MONTE quand l'USD est fort (USD en base : USD/JPY, USD/CAD…)
#  -1 = le prix BAISSE quand l'USD est fort (USD en quote : EUR/USD… ; ou métal libellé en USD)
#   (absent) = pas de lien propre (indices/crypto) → macro DXY non appliqué
#
# 21/07 : USDSGDm retiré (instrument plus suivi depuis le 20/07). USOILm n'est PAS ajouté ici :
# lui donner un rôle dollar ajouterait une confluence macro là où il n'y en avait aucune — c'est
# un CHOIX DE MÉTHODE (à mesurer en shadow d'abord), pas la réparation d'un trou. Le manque de
# protection NEWS sur USOILm, lui, était un fail-open : corrigé dans news.py.
_USD_ROLE = {
    "USDJPYm": +1, "USDCADm": +1, "USDCHFm": +1,
    "EURUSDm": -1, "GBPUSDm": -1, "AUDUSDm": -1, "NZDUSDm": -1,
    "XAUUSDm": -1, "XAGUSDm": -1,
    # 23/07 : nouveaux instruments — MÊME règle mécanique (USD-base → +1, métal USD-quote → −1),
    # PAS un choix spéculatif comme USOILm. Les indices (DE30/FR40/UK100/STOXX50/HK50) et les
    # croisés sans USD (EURGBP/EURJPY) restent HORS table (rôle None) : le DXY ne s'y applique pas
    # proprement — exactement comme US500m/USTECm/JP225m/AUS200m, absents eux aussi.
    "USDCNHm": +1, "XPTUSDm": -1,
}


def dxy_state(bridge_dir: str, max_age_hours: float = 8.0, tf: str = "H4") -> dict:
    """Biais dollar depuis BARS_DXY_H4.csv : dir (+1 fort / -1 faible / 0 neutre), strength [0,1].
    Neutre (dir 0) si le chart DXY n'est pas encore exporté (fichier absent).

    CORRECTION 20/07 : l'âge se mesure sur la CLÔTURE de la dernière bougie (ouverture + durée de
    l'UT), pas sur son OUVERTURE. Une H4 qui vient de fermer avait sinon 4 h d'âge d'emblée — avec
    une limite de 8 h, le DXY basculait « périmé » mécaniquement la moitié du temps alors que la
    donnée était la plus fraîche possible."""
    bars = read_bars(bridge_dir, "DXY", tf)
    if not bars:
        return {"dir": 0, "strength": 0.0, "price": None, "ema": None,
                "status": "MISSING", "age_h": None}
    # L'âge se mesure depuis la CLÔTURE de la bougie, pas son ouverture : bars[-1].ts est l'heure
    # d'OUVERTURE, donc une H4 fraîchement close a DÉJÀ 4 h d'« âge », et jusqu'à 8 h juste avant que
    # la suivante ne close. Sans cette correction, avec le seuil appelant de 6 h, une bougie H4
    # LÉGITIME était déclarée périmée ~2 h par cycle de 4 h → la confluence macro DXY était
    # neutralisée ~50 % du temps malgré un feed parfaitement à jour.
    # (Même règle que bars.file_status, qui ajoute déjà tf_seconds à son seuil.)
    # FUSION 21/07 : deux branches avaient corrigé ce même bug. On garde la version GÉNÉRIQUE
    # (close_ts_ms déduit la durée de l'UT passée en paramètre) plutôt qu'un « 4 h » codé en dur,
    # qui redeviendrait faux le jour où ce feed serait lu dans une autre unité de temps.
    close_ms = close_ts_ms(bars[-1], tf)
    if close_ms is None:                       # UT inconnue : on ne devine pas une durée
        close_ms = bars[-1].ts
    age_h = max(0.0, (time.time() * 1000 - close_ms) / 3_600_000)
    if max_age_hours <= 0 or age_h > max_age_hours:
        return {"dir": 0, "strength": 0.0, "price": bars[-1].close, "ema": None,
                "status": "STALE", "age_h": round(age_h, 2)}
    closes = [b.close for b in bars]
    e = ema(closes, 50)
    if e is None or not closes or e == 0:
        return {"dir": 0, "strength": 0.0, "price": None, "ema": None,
                "status": "INVALID", "age_h": round(age_h, 2)}
    price = closes[-1]
    diff = (price - e) / e                         # écart relatif prix / EMA50 H4
    d = 1 if diff > 0 else (-1 if diff < 0 else 0)
    strength = min(1.0, abs(diff) / 0.01)          # 1 % d'écart = force pleine (bornée)
    return {"dir": d, "strength": round(strength, 3), "price": round(price, 3), "ema": round(e, 3),
            "status": "OK", "age_h": round(age_h, 2)}


def symbol_macro(symbol: str, dxy: dict) -> float | None:
    """Alignement macro attendu du symbole dans [-1,1] : rôle · sens_dollar · force.
    >0 = le contexte dollar POUSSE le symbole à la hausse ; None si pas de lien (indice/crypto) ou DXY neutre."""
    role = _USD_ROLE.get(symbol)
    if role is None or dxy.get("dir", 0) == 0:
        return None
    return round(role * dxy["dir"] * dxy["strength"], 3)
