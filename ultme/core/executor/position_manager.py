"""
Gestion dynamique des positions :
- Partial close à +1R et +2R
- SL → breakeven à +1R
- Pyramide à +1R, +2R, +3R, +4R (mode session agressif)
- Zone de sécurité : après partial close, le compte ne peut plus perdre sur ce trade
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Callable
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
    open_pos_count: int = 1,
    max_pyramid: int = 2,
    notify: Callable[[str], None] | None = None,
    existing_portfolio_risk_usd: float = 0.0,
) -> ManagedPosition:
    """
    Vérifie et applique la gestion pour une position.
    Modifie pos en place et retourne la version mise à jour.
    """
    r = pos.price_to_r(current_price)
    logger.debug(f"{pos.symbol} {pos.direction} : {r:.2f}R flottant")

    # ── +1R : ferme 50 %, puis SL → breakeven ────────────────────────────
    if r >= 1.0 and not pos.partial_1r:
        vol_close = _calc_close_vol(pos.lots_current, PARTIAL_1R)
        try:
            _partial_close(client, pos.position_id, pos.lots_current, vol_close)
            pos.lots_current = round(pos.lots_current - vol_close, 2)
            pos.partial_1r   = True
            if notify:
                notify(f"📦 PARTIAL CLOSE {pos.symbol}\n{vol_close} lots fermés +1R | reste {pos.lots_current}")
        except Exception as e:
            logger.warning(f"Partial close +1R {pos.symbol} : {e}")

    # Tente de sécuriser le SL si partial close fait mais SL pas encore bougé
    if pos.partial_1r and not pos.secured:
        try:
            client.modify_position(pos.position_id, sl=round(pos.entry, _prec(pos.symbol)))
            pos.secured = True
            logger.info(
                f"[+1R] {pos.symbol} : {PARTIAL_1R*100:.0f}% fermé | "
                f"SL → breakeven {pos.entry:.{_prec(pos.symbol)}f} | "
                f"reste {pos.lots_current} lots | COMPTE SÉCURISÉ"
            )
        except Exception as e:
            logger.warning(f"SL breakeven {pos.symbol} : {e} — retry prochain tick")

    # ── +2R : ferme 25 % de plus, SL → +0.5R ────────────────────────────
    elif r >= 2.0 and not pos.partial_2r and pos.secured:
        vol_close = _calc_close_vol(pos.lots_current, PARTIAL_2R)
        try:
            _partial_close(client, pos.position_id, pos.lots_current, vol_close)
            pos.lots_current = round(pos.lots_current - vol_close, 2)
            pos.partial_2r   = True
            if notify:
                notify(f"📦 PARTIAL CLOSE {pos.symbol}\n{vol_close} lots fermés +2R | reste {pos.lots_current}")
        except Exception as e:
            logger.warning(f"Partial close +2R {pos.symbol} : {e}")

    if pos.partial_2r and pos.secured:
        half_r = pos.risk_pts * 0.5
        new_sl = (pos.entry + half_r) if pos.direction == "BUY" else (pos.entry - half_r)
        try:
            client.modify_position(pos.position_id, sl=round(new_sl, _prec(pos.symbol)))
            logger.info(
                f"[+2R] {pos.symbol} : fermé {PARTIAL_2R*100:.0f}% de plus | "
                f"SL → +0.5R {new_sl:.{_prec(pos.symbol)}f} | reste {pos.lots_current} lots"
            )
        except Exception as e:
            logger.warning(f"SL +0.5R {pos.symbol} : {e} — retry prochain tick")

    # ── Pyramide aux niveaux R configurables (seulement si compte sécurisé) ─
    # max_pyramid=2 → niveaux 1R, 2R  /  max_pyramid=4 → + 3R, 4R (mode session agressif)
    # Une seule pyramide par tick pour éviter de sauter plusieurs niveaux d'un coup.
    pending_levels = [
        lvl for lvl in range(1, max_pyramid + 1)
        if r >= float(lvl) and lvl not in pos.pyramid_done and pos.secured
    ]
    if pending_levels:
        level = pending_levels[0]
        # Marque le niveau AVANT l'appel : si place_market_order lève une exception
        # réseau (état inconnu), on ne retente pas ce niveau au tick suivant.
        pos.pyramid_done.append(level)
        try:
            lots_added = _add_pyramid_unit(
                client, pos, balance, open_pos_count,
                existing_portfolio_risk_usd=existing_portfolio_risk_usd,
                current_price=current_price,
            )
            if lots_added:
                logger.info(f"[PYRAMID] {pos.symbol} +{level}R : {lots_added} lots ajoutés")
                if notify:
                    notify(f"🔺 PYRAMIDE {pos.symbol}\n+{lots_added} lots à +{level}R | SL=BE précédent")
            else:
                # Guard a bloqué — retire le niveau pour permettre un retry si conditions changent
                pos.pyramid_done.remove(level)
        except Exception as e:
            # Ordre envoyé dans un état inconnu — niveau reste marqué (pas de double-entrée)
            logger.warning(f"Pyramide +{level}R {pos.symbol} : {e} — niveau marqué, pas de retry")

    return pos


def _add_pyramid_unit(
    client,
    pos: ManagedPosition,
    balance: float,
    open_pos_count: int,
    existing_portfolio_risk_usd: float = 0.0,
    current_price: float = 0.0,
) -> float:
    """
    Ouvre un nouveau trade dans le même sens — SL au breakeven.
    Retourne le volume ajouté, ou 0.0 si bloqué.
    existing_portfolio_risk_usd : risque total $ de toutes les positions ouvertes avant cet ordre.
    """
    import os
    from ultme.strategies.macro_swing.analyzer import calc_lot_size
    from ultme.core.executor.guards import check_all

    if not pos.secured:
        logger.warning(f"[PYRAMID] {pos.symbol} : pyramide refusée — compte pas encore sécurisé")
        return 0.0

    lots   = calc_lot_size(balance, 0.01, pos.entry, pos.sl_initial, pos.symbol)
    new_sl = round(pos.entry, _prec(pos.symbol))

    # Le SL de la pyramide = pos.entry (breakeven de la position originale).
    # La pyramide ENTRE à current_price (prix courant au moment du signal).
    # Distance réelle = abs(current_price - pos.entry).
    # Si current_price n'est pas fourni ou est invalide, on refuse (fail-closed).
    if not pos.sl_initial or pos.sl_initial <= 0:
        logger.warning(f"[PYRAMID] {pos.symbol} : SL initial invalide — refusé")
        return 0.0
    entry_price = current_price if current_price > 0 else pos.entry
    sl_dist = abs(entry_price - new_sl)
    if sl_dist <= 0:
        logger.warning(f"[PYRAMID] {pos.symbol} : pyramide SL == entry price — refusé")
        return 0.0
    # Vérifie que le SL est bien du bon côté du prix d'entrée de la pyramide
    if pos.direction == "BUY" and new_sl >= entry_price:
        logger.warning(f"[PYRAMID] {pos.symbol} BUY : SL {new_sl} >= entry {entry_price} — refusé")
        return 0.0
    if pos.direction == "SELL" and new_sl <= entry_price:
        logger.warning(f"[PYRAMID] {pos.symbol} SELL : SL {new_sl} <= entry {entry_price} — refusé")
        return 0.0
    pv       = PIP_VALUES.get(pos.symbol, 10.0)
    mult     = PIP_MULT.get(pos.symbol, 10000)
    risk_usd = lots * (sl_dist * mult) * pv
    risk_pct = risk_usd / balance * 100 if balance > 0 else float("inf")

    # Risque portefeuille total projeté = toutes les positions ouvertes + cette pyramide
    total_portfolio_risk_pct = (existing_portfolio_risk_usd + risk_usd) / balance * 100 if balance > 0 else float("inf")

    env = os.getenv("EXNESS_ENV", "demo")
    ok, reason = check_all(
        balance, open_pos_count, risk_pct,
        env=env,
        portfolio_risk_pct=total_portfolio_risk_pct,
    )
    if not ok:
        logger.warning(f"[PYRAMID] {pos.symbol} bloqué par garde : {reason}")
        return 0.0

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
    return lots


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
