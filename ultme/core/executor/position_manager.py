"""
Gestion dynamique des positions :
- Partial close à +1R et +2R
- SL → breakeven à +1R
- Pyramide à +1R (ajoute des lots dans le sens gagnant)
- Zone de sécurité : après partial close, le compte ne peut plus perdre sur ce trade
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from loguru import logger


PIP_VALUES   = {"EURUSD": 10.0, "USDJPY": 9.0, "XAUUSD": 100.0}
PIP_MULT     = {"EURUSD": 10000, "USDJPY": 100, "XAUUSD": 1}
MIN_LOTS     = 0.01
PARTIAL_1R   = 0.50   # ferme 50 % à +1R
PARTIAL_2R   = 0.25   # ferme 25 % de plus à +2R


@dataclass
class ManagedPosition:
    """État suivi d'une position ouverte."""
    position_id:  str
    symbol:       str
    direction:    str          # "BUY" | "SELL"
    entry:        float
    sl_initial:   float
    tp:           float
    lots_initial: float
    lots_current: float = 0.0
    secured:      bool  = False   # True après le premier partial close
    partial_1r:   bool  = False
    partial_2r:   bool  = False
    pyramid_done: list  = field(default_factory=list)  # liste des niveaux pyramidés

    def __post_init__(self):
        if self.lots_current == 0.0:
            self.lots_current = self.lots_initial

    @property
    def risk_pts(self) -> float:
        """Distance entry→SL en points (1R)."""
        return abs(self.entry - self.sl_initial)

    def price_to_r(self, current_price: float) -> float:
        """Convertit le prix courant en multiples de R."""
        if self.direction == "BUY":
            return (current_price - self.entry) / self.risk_pts if self.risk_pts else 0
        return (self.entry - current_price) / self.risk_pts if self.risk_pts else 0


def pip_value_per_lot(symbol: str) -> float:
    return PIP_VALUES.get(symbol, 10.0)


def _calc_close_vol(lots_current: float, pct: float) -> float:
    """Volume à fermer arrondi au minimum lot."""
    raw = round(lots_current * pct, 2)
    return max(MIN_LOTS, raw)


def manage_position(
    client,
    pos: ManagedPosition,
    current_price: float,
    balance: float,
) -> ManagedPosition:
    """
    Vérifie et applique la gestion pour une position.
    Modifie pos en place et retourne la version mise à jour.
    """
    r = pos.price_to_r(current_price)
    logger.debug(f"{pos.symbol} {pos.direction} : {r:.2f}R flottant")

    # ── +1R : ferme 50 %, SL → breakeven ─────────────────────────────────
    if r >= 1.0 and not pos.partial_1r:
        vol_close = _calc_close_vol(pos.lots_current, PARTIAL_1R)
        try:
            _partial_close(client, pos.position_id, pos.lots_current, vol_close)
            pos.lots_current  = round(pos.lots_current - vol_close, 2)
            pos.partial_1r    = True
            pos.secured       = True
            # SL → entrée (breakeven)
            client.modify_position(pos.position_id, sl=round(pos.entry, _prec(pos.symbol)))
            logger.info(
                f"[+1R] {pos.symbol} : fermé {vol_close} lots | "
                f"SL → breakeven {pos.entry:.{_prec(pos.symbol)}f} | "
                f"reste {pos.lots_current} lots | COMPTE SÉCURISÉ"
            )
        except Exception as e:
            logger.warning(f"Partial close +1R {pos.symbol} : {e}")

    # ── +2R : ferme 25 % de plus, SL → +0.5R ────────────────────────────
    elif r >= 2.0 and not pos.partial_2r and pos.partial_1r:
        vol_close = _calc_close_vol(pos.lots_current, PARTIAL_2R)
        try:
            _partial_close(client, pos.position_id, pos.lots_current, vol_close)
            pos.lots_current = round(pos.lots_current - vol_close, 2)
            pos.partial_2r   = True
            # SL → +0.5R
            half_r = pos.risk_pts * 0.5
            new_sl = (pos.entry + half_r) if pos.direction == "BUY" else (pos.entry - half_r)
            client.modify_position(pos.position_id, sl=round(new_sl, _prec(pos.symbol)))
            logger.info(
                f"[+2R] {pos.symbol} : fermé {vol_close} lots | "
                f"SL → +0.5R {new_sl:.{_prec(pos.symbol)}f} | reste {pos.lots_current} lots"
            )
        except Exception as e:
            logger.warning(f"Partial close +2R {pos.symbol} : {e}")

    # ── Pyramide à +1R (si pas encore fait à ce niveau) ──────────────────
    if r >= 1.0 and 1 not in pos.pyramid_done and pos.lots_current > 0:
        try:
            _add_pyramid_unit(client, pos, balance)
            pos.pyramid_done.append(1)
        except Exception as e:
            logger.warning(f"Pyramide +1R {pos.symbol} : {e}")

    if r >= 2.0 and 2 not in pos.pyramid_done and pos.lots_current > 0:
        try:
            _add_pyramid_unit(client, pos, balance)
            pos.pyramid_done.append(2)
        except Exception as e:
            logger.warning(f"Pyramide +2R {pos.symbol} : {e}")

    return pos


def _add_pyramid_unit(client, pos: ManagedPosition, balance: float):
    """Ouvre un nouveau trade dans le même sens — SL au breakeven."""
    from ultme.strategies.macro_swing.analyzer import calc_lot_size
    # Lots basés sur le capital actuel, risque conservateur (1%)
    lots = calc_lot_size(balance, 0.01, pos.entry, pos.sl_initial, pos.symbol)
    new_sl = round(pos.entry, _prec(pos.symbol))  # SL au breakeven de l'entrée initiale
    side = pos.direction.lower()
    client.place_market_order(
        symbol=pos.symbol,
        side=side,
        volume=lots,
        sl=new_sl,
        tp=pos.tp,
        comment="ULTME-PYRAMID",
    )
    logger.info(f"[PYRAMID] {pos.symbol} {pos.direction} {lots} lots | SL={new_sl} TP={pos.tp}")


def _partial_close(client, position_id: str, lots_total: float, lots_close: float):
    """
    Fermeture partielle via Exness.
    Exness supporte DELETE /positions/{id} avec body {"volume": X} pour partial close.
    """
    if lots_close >= lots_total:
        client.close_position(position_id)
        return

    # Partial close : DELETE avec volume dans le corps
    body = {"volume": str(lots_close)}
    client._delete_with_body(
        f"/v1/trading/accounts/{client.ACCT_ID}/positions/{position_id}",
        body,
    )


def _prec(symbol: str) -> int:
    if "JPY" in symbol:   return 3
    if "XAU" in symbol:   return 1
    return 5
