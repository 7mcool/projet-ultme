"""Compte PAPER + juge des sorties — PUR. Le juge est le même pour les trades et pour l'apprentissage.

Règles d'exécution CONSERVATRICES (le juge ne doit jamais flatter l'IA) :
- entrée au prix de clôture de la bougie de décision, coûts aller-retour déduits en R ;
- SL et TP touchés dans la même bougie → SL ; ouverture au-delà d'un niveau → sortie à l'ouverture ;
- sortie au prix de clôture après `horizon` bougies.
Garde-fous : la fonction de la charte (orderflow.strategy.risk_guards.evaluate) est réutilisée telle quelle.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from ._omni import AcctState, evaluate
from .config import (DAILY_STOP_PCT, DAILY_TARGET_PCT, LOSS_STREAK_MAX, MAX_NEW_PER_HOUR, MAX_OPEN,
                     START_EQUITY)
from .data import Bar


def barrier_exit(side: int, sl: float, tp: float, bar: Bar, age: int, horizon: int) -> tuple[float, str] | None:
    """`age` = nombre de bougies écoulées depuis l'entrée, celle-ci comprise."""
    if side > 0:
        if bar.open <= sl:
            return bar.open, "SL_GAP"
        if bar.low <= sl:
            return sl, "SL"
        if bar.open >= tp:
            return bar.open, "TP_GAP"
        if bar.high >= tp:
            return tp, "TP"
    else:
        if bar.open >= sl:
            return bar.open, "SL_GAP"
        if bar.high >= sl:
            return sl, "SL"
        if bar.open <= tp:
            return bar.open, "TP_GAP"
        if bar.low <= tp:
            return tp, "TP"
    if age >= horizon:
        return bar.close, "TIME"
    return None


def r_multiple(side: int, entry: float, sl: float, exit_px: float) -> float:
    dist = abs(entry - sl)
    return (exit_px - entry) * side / dist if dist > 0 else 0.0


@dataclass(slots=True)
class Position:
    sym: str
    style: str
    side: int
    entry: float
    sl: float
    tp: float
    risk_usd: float
    cost_r: float
    pred_r: float
    opened_ts: int          # ms de CLÔTURE de la bougie de décision
    horizon: int
    phase: str
    age: int = 0

    def step(self, bar: Bar) -> tuple[float, str] | None:
        self.age += 1
        return barrier_exit(self.side, self.sl, self.tp, bar, self.age, self.horizon)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class Account:
    equity: float = START_EQUITY
    day: int = -1                 # jour UTC (ms // 86 400 000)
    day_start_equity: float = START_EQUITY
    consec_losses: int = 0
    hour_key: int = -1
    new_this_hour: int = 0

    def roll(self, ts_ms: int) -> None:
        d = ts_ms // 86_400_000
        if d != self.day:
            self.day, self.day_start_equity, self.consec_losses = d, self.equity, 0
        h = ts_ms // 3_600_000
        if h != self.hour_key:
            self.hour_key, self.new_this_hour = h, 0

    def blocked(self, n_open: int, guards: bool) -> str:
        if not guards:
            return ""
        if n_open >= MAX_OPEN:
            return "BLOCK_MAX_OPEN"
        st = AcctState(self.equity, self.day_start_equity, self.consec_losses, n_open, self.new_this_hour)
        _, reason = evaluate(st, DAILY_STOP_PCT, DAILY_TARGET_PCT, LOSS_STREAK_MAX, MAX_NEW_PER_HOUR)
        return reason

    def book(self, r_net: float, risk_usd: float) -> float:
        pnl = r_net * risk_usd
        self.equity += pnl
        self.consec_losses = self.consec_losses + 1 if r_net < 0 else 0
        return pnl

    def to_dict(self) -> dict:
        return asdict(self)
