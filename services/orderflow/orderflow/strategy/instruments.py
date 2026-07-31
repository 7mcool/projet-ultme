"""Registre des 11 instruments suivis + leur mode de confirmation de réaction au POI.

confirm_mode :
- "order_flow"   → crypto (BTC/ETH) : delta/CVD/absorption/volume-profile/footprint (service orderflow).
- "price_action" → forex/métaux : rejet/sweep+réintégration sur bougies LTF closes (méthode des cours).
- "direct"       → entrée limite directe SL large (école Roland), armée dès zone valide.

Les valeurs point/digits servent au LOG/référence ; l'EA recalcule le lot exact sur l'equity live.
Le forex est fermé le week-end (sessions), le crypto tourne 24/7 — géré par `is_open()`.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Instrument:
    symbol: str            # nom broker MT5 (suffixe "m" Exness)
    klass: str             # "fx" | "metal" | "crypto"
    confirm_mode: str
    of_base: str           # clé order flow (BTC/ETH) ; "" si non-crypto
    digits: int
    point: float
    weekend_open: bool     # True = trade le week-end (crypto)


# 8 majors forex + XAU + XAG + BTC + ETH (noms broker Exness avec suffixe "m").
INSTRUMENTS: dict[str, Instrument] = {
    "EURUSDm": Instrument("EURUSDm", "fx", "price_action", "", 5, 1e-5, False),
    "GBPUSDm": Instrument("GBPUSDm", "fx", "price_action", "", 5, 1e-5, False),
    "USDJPYm": Instrument("USDJPYm", "fx", "price_action", "", 3, 1e-3, False),
    "AUDUSDm": Instrument("AUDUSDm", "fx", "price_action", "", 5, 1e-5, False),
    "NZDUSDm": Instrument("NZDUSDm", "fx", "price_action", "", 5, 1e-5, False),
    "USDCADm": Instrument("USDCADm", "fx", "price_action", "", 5, 1e-5, False),
    "USDCHFm": Instrument("USDCHFm", "fx", "price_action", "", 5, 1e-5, False),
    # 20/07 : USDSGDm retiré (demande utilisateur, paire peu suivie) et remplacé par le pétrole WTI.
    # Nom broker vérifié en direct (BARS_USOILm_* exportés, 3 décimales, ex. 85.695).
    "USOILm":  Instrument("USOILm", "commodity", "price_action", "", 3, 1e-3, False),
    # Noms, chiffres et pas verifies directement via l'API MetaTrader 5 du compte Exness (23/07).
    "UKOILm":  Instrument("UKOILm", "commodity", "price_action", "", 3, 1e-3, False),
    "XNGUSDm": Instrument("XNGUSDm", "commodity", "price_action", "", 4, 1e-4, False),
    "XAUUSDm": Instrument("XAUUSDm", "metal", "price_action", "", 2, 1e-2, False),
    "XAGUSDm": Instrument("XAGUSDm", "metal", "price_action", "", 3, 1e-3, False),
    "BTCUSDm": Instrument("BTCUSDm", "crypto", "order_flow", "BTC", 2, 1e-2, True),
    "ETHUSDm": Instrument("ETHUSDm", "crypto", "order_flow", "ETH", 2, 1e-2, True),
    # Indices (noms broker Exness EXACTS = suffixe "m", vérifiés dans la fenêtre Symboles). CFD : pas d'order flow.
    # L'EA les ajoute au Market Watch via SymbolSelect + exporte leurs BARS. DXY = macro (voir synergy), pas tradé.
    "USTECm":  Instrument("USTECm", "index", "price_action", "", 2, 1e-2, False),   # US Tech 100 (Nasdaq)
    "US500m":  Instrument("US500m", "index", "price_action", "", 2, 1e-2, False),   # US SPX 500
    "JP225m":  Instrument("JP225m", "index", "price_action", "", 1, 1e-1, False),   # Japan 225 (Nikkei)
    "AUS200m": Instrument("AUS200m", "index", "price_action", "", 1, 1e-1, False),  # Australia ASX 200
    # 23/07 : ajout d'instruments (demande user). Noms Exness CONFIRMÉS par le broker (BARS exportés,
    # test d'existence de l'EA). Indices CFD = pas d'order flow. digits/point = référence (l'EA recalcule).
    "UK100m":   Instrument("UK100m", "index", "price_action", "", 1, 1e-1, False),   # UK 100 (FTSE)
    "STOXX50m": Instrument("STOXX50m", "index", "price_action", "", 1, 1e-1, False), # Euro Stoxx 50
    "HK50m":    Instrument("HK50m", "index", "price_action", "", 1, 1e-1, False),    # Hang Seng (Hong Kong)
    "XPTUSDm":  Instrument("XPTUSDm", "metal", "price_action", "", 2, 1e-2, False),  # Platine
    "USDCNHm":  Instrument("USDCNHm", "fx", "price_action", "", 5, 1e-5, False),     # USD / Yuan offshore
    "EURGBPm":  Instrument("EURGBPm", "fx", "price_action", "", 5, 1e-5, False),     # EUR / GBP
    "EURJPYm":  Instrument("EURJPYm", "fx", "price_action", "", 3, 1e-3, False),     # EUR / JPY
    "DE30m":    Instrument("DE30m", "index", "price_action", "", 1, 1e-1, False),    # Allemagne 40 (DAX)
    "FR40m":    Instrument("FR40m", "index", "price_action", "", 1, 1e-1, False),    # France 40 (CAC)
}


def get(symbol: str) -> Instrument | None:
    return INSTRUMENTS.get(symbol)


def of_key_for(symbol: str) -> str | None:
    """Clé order-flow (BTC/ETH) pour un symbole broker crypto ; None sinon."""
    ins = INSTRUMENTS.get(symbol)
    return ins.of_base if ins and ins.klass == "crypto" and ins.of_base else None


def is_open(symbol: str, dow: int, hour_utc: int) -> bool:
    """Marché ouvert ? dow 0=lundi..6=dimanche. Crypto = toujours. Forex/métaux fermés le week-end
    (approx : fermé du vendredi 21h UTC au dimanche 22h UTC — clôture Exness)."""
    ins = INSTRUMENTS.get(symbol)
    if ins is None:
        return False
    if ins.weekend_open:
        return True
    if dow == 5:                       # samedi
        return False
    if dow == 6:                       # dimanche : réouverture ~22h UTC
        return hour_utc >= 22
    if dow == 4 and hour_utc >= 21:    # vendredi soir : clôture ~21h UTC
        return False
    return True
