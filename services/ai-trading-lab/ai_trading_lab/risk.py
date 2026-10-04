from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha1
from math import floor, isfinite

from .config import Settings
from .domain import (
    AccountSnapshot,
    Direction,
    GuardDecision,
    MarketSnapshot,
    Regime,
    ResearchVerdict,
    StrategySignal,
    SymbolSpec,
    TradePlan,
    utc_now,
)
from .memory import MemoryStore
from .cognitive import TradeIntent


def _round_price(value: float, digits: int) -> float:
    return round(value, digits)


def _floor_volume(value: float, spec: SymbolSpec) -> float:
    if spec.volume_step <= 0:
        return 0.0
    steps = floor((value + 1e-12) / spec.volume_step)
    return round(steps * spec.volume_step, 8)


def market_cluster(symbol: str) -> str:
    normalized = symbol.upper().replace("_I", "")
    crypto_bases = ("BTC", "ETH", "XRP", "LTC", "BCH", "DASH", "SOL")
    if normalized.startswith(crypto_bases):
        return "crypto"
    if len(normalized) == 6 and normalized.isalpha():
        return "forex"
    if normalized.startswith(("FX VOL", "SFX VOL", "PAINX", "GAINX", "SWITCHX")):
        return "syntx"
    return normalized


@dataclass(frozen=True)
class RiskContext:
    mode: str
    account: AccountSnapshot
    snapshot: MarketSnapshot
    spec: SymbolSpec
    signal: StrategySignal
    hypothesis_id: str
    confidence: float
    verdict: ResearchVerdict
    loss_per_lot: float
    own_positions: int


class RiskAgent:
    name = "risk"

    def __init__(self, settings: Settings, memory: MemoryStore) -> None:
        self.settings = settings
        self.memory = memory

    def evaluate(self, context: RiskContext) -> GuardDecision:
        cfg = self.settings
        account = context.account
        snap = context.snapshot
        if cfg.kill_file.exists():
            return GuardDecision(False, "kill_switch_active")
        if context.confidence < cfg.min_confidence:
            return GuardDecision(False, f"confidence_below_{cfg.min_confidence:.2f}")
        if context.verdict is ResearchVerdict.REJECTED:
            return GuardDecision(False, "research_rejected")
        if context.verdict is ResearchVerdict.EXPLORE and not cfg.allow_exploration:
            return GuardDecision(False, "exploration_disabled")
        if context.own_positions >= cfg.max_positions:
            return GuardDecision(False, "max_positions_reached")
        if account.equity <= 0 or account.balance <= 0:
            return GuardDecision(False, "invalid_account_equity")

        floating_drawdown = max(0.0, (account.balance - account.equity) / account.balance * 100.0)
        if floating_drawdown >= cfg.max_drawdown_pct:
            return GuardDecision(False, "max_drawdown_reached")
        daily_pnl = self.memory.realized_pnl_today(context.mode)
        if daily_pnl < 0 and abs(daily_pnl) / account.balance * 100.0 >= cfg.max_daily_loss_pct:
            return GuardDecision(False, "max_daily_loss_reached")

        mid = (snap.bid + snap.ask) / 2.0
        spread_bps = (snap.ask - snap.bid) / mid * 10_000.0 if mid > 0 else 999.0
        if spread_bps > cfg.max_spread_bps:
            return GuardDecision(False, f"spread_too_wide:{spread_bps:.2f}bps")
        if snap.atr <= 0 or context.loss_per_lot <= 0:
            return GuardDecision(False, "invalid_stop_value")

        risk_pct = (
            cfg.exploration_risk_pct
            if context.verdict is ResearchVerdict.EXPLORE
            else cfg.risk_pct
        )
        risk_amount = account.equity * risk_pct / 100.0
        open_trades = self.memory.open_trades(context.mode)
        cluster = market_cluster(snap.symbol)
        cluster_positions = sum(
            1 for item in open_trades if market_cluster(str(item["symbol"])) == cluster
        )
        if cluster_positions >= cfg.max_positions_per_cluster:
            return GuardDecision(False, f"max_cluster_positions_reached:{cluster}")
        committed = sum(float(item["risk_amount"]) for item in open_trades)
        if (committed + risk_amount) / account.equity * 100.0 > cfg.max_open_risk_pct:
            return GuardDecision(False, "max_open_risk_reached")

        raw_volume = risk_amount / context.loss_per_lot
        volume = _floor_volume(raw_volume, context.spec)
        if volume < context.spec.volume_min:
            minimum_risk = context.loss_per_lot * context.spec.volume_min
            return GuardDecision(
                False,
                f"minimum_lot_over_risks:{minimum_risk:.4f}>{risk_amount:.4f}",
            )
        volume = min(volume, context.spec.volume_max)
        actual_risk = context.loss_per_lot * volume

        direction = context.signal.direction
        entry = snap.ask if direction is Direction.LONG else snap.bid
        stop_distance = snap.atr * context.signal.stop_atr
        minimum_stop = context.spec.stops_level_points * context.spec.point
        if stop_distance <= max(minimum_stop, context.spec.point):
            return GuardDecision(False, "stop_below_broker_minimum")
        if direction is Direction.LONG:
            stop_loss = entry - stop_distance
            take_profit = entry + stop_distance * context.signal.reward_risk
        else:
            stop_loss = entry + stop_distance
            take_profit = entry - stop_distance * context.signal.reward_risk

        identity = (
            f"{snap.symbol}|{snap.timeframe}|{snap.bar_time.isoformat()}|"
            f"{context.hypothesis_id}|{int(direction)}"
        )
        decision_id = sha1(identity.encode("utf-8")).hexdigest()[:20]
        plan = TradePlan(
            decision_id=decision_id,
            symbol=snap.symbol,
            direction=direction,
            hypothesis_id=context.hypothesis_id,
            regime=snap.regime,
            confidence=context.confidence,
            entry=_round_price(entry, context.spec.digits),
            stop_loss=_round_price(stop_loss, context.spec.digits),
            take_profit=_round_price(take_profit, context.spec.digits),
            volume=volume,
            risk_amount=actual_risk,
            risk_pct=actual_risk / account.equity * 100.0,
            rationale=f"risk={actual_risk:.4f} {account.currency}; confidence={context.confidence:.3f}",
            created_at=utc_now(),
        )
        return GuardDecision(True, "approved", plan)


@dataclass(frozen=True)
class CognitiveRiskContext:
    mode: str
    account: AccountSnapshot
    symbol: str
    timeframe: str
    bar_time: datetime
    bid: float
    ask: float
    spec: SymbolSpec
    intent: TradeIntent
    verdict: ResearchVerdict
    loss_per_lot: float
    own_positions: int


class CognitiveRiskSupervisor:
    """Non-negotiable limits around a model-authored trade intent."""

    def __init__(self, settings: Settings, memory: MemoryStore) -> None:
        self.settings = settings
        self.memory = memory

    def evaluate(self, context: CognitiveRiskContext) -> GuardDecision:
        cfg = self.settings
        account = context.account
        intent = context.intent
        if cfg.kill_file.exists():
            return GuardDecision(False, "kill_switch_active")
        if intent.symbol != context.symbol:
            return GuardDecision(False, "intent_symbol_mismatch")
        if intent.confidence < cfg.min_confidence:
            return GuardDecision(False, f"confidence_below_{cfg.min_confidence:.2f}")
        if context.verdict is ResearchVerdict.REJECTED:
            return GuardDecision(False, "hypothesis_evidence_rejected")
        if context.verdict is ResearchVerdict.EXPLORE and not cfg.allow_exploration:
            return GuardDecision(False, "exploration_disabled")
        if context.own_positions >= cfg.max_positions:
            return GuardDecision(False, "max_positions_reached")
        if account.equity <= 0 or account.balance <= 0:
            return GuardDecision(False, "invalid_account_equity")

        floating_drawdown = max(
            0.0, (account.balance - account.equity) / account.balance * 100.0
        )
        if floating_drawdown >= cfg.max_drawdown_pct:
            return GuardDecision(False, "max_drawdown_reached")
        daily_pnl = self.memory.realized_pnl_today(context.mode)
        if daily_pnl < 0 and abs(daily_pnl) / account.balance * 100.0 >= cfg.max_daily_loss_pct:
            return GuardDecision(False, "max_daily_loss_reached")

        mid = (context.bid + context.ask) / 2.0
        spread_bps = (
            (context.ask - context.bid) / mid * 10_000.0 if mid > 0 else 999.0
        )
        if spread_bps > cfg.max_spread_bps:
            return GuardDecision(False, f"spread_too_wide:{spread_bps:.2f}bps")

        direction = Direction.LONG if intent.direction == "buy" else Direction.SHORT
        entry = context.ask if direction is Direction.LONG else context.bid
        stop = intent.stop_loss
        target = intent.take_profit
        if not all(isfinite(value) and value > 0 for value in (entry, stop, target)):
            return GuardDecision(False, "invalid_price_level")
        if direction is Direction.LONG and not stop < entry < target:
            return GuardDecision(False, "invalid_long_price_geometry")
        if direction is Direction.SHORT and not target < entry < stop:
            return GuardDecision(False, "invalid_short_price_geometry")
        stop_distance = abs(entry - stop)
        target_distance = abs(target - entry)
        minimum_stop = context.spec.stops_level_points * context.spec.point
        if stop_distance <= max(minimum_stop, context.spec.point):
            return GuardDecision(False, "stop_below_broker_minimum")
        if target_distance / stop_distance < 0.5:
            return GuardDecision(False, "reward_risk_below_0.5")
        if context.loss_per_lot <= 0 or not isfinite(context.loss_per_lot):
            return GuardDecision(False, "invalid_stop_value")

        risk_pct = (
            cfg.exploration_risk_pct
            if context.verdict is ResearchVerdict.EXPLORE
            else cfg.risk_pct
        )
        risk_amount = account.equity * risk_pct / 100.0
        open_trades = self.memory.open_trades(context.mode)
        if any(item["symbol"] == context.symbol for item in open_trades):
            return GuardDecision(False, "symbol_position_exists")
        cluster = market_cluster(context.symbol)
        cluster_positions = sum(
            1 for item in open_trades if market_cluster(str(item["symbol"])) == cluster
        )
        if cluster_positions >= cfg.max_positions_per_cluster:
            return GuardDecision(False, f"max_cluster_positions_reached:{cluster}")
        committed = sum(float(item["risk_amount"]) for item in open_trades)
        if (committed + risk_amount) / account.equity * 100.0 > cfg.max_open_risk_pct:
            return GuardDecision(False, "max_open_risk_reached")

        volume = _floor_volume(risk_amount / context.loss_per_lot, context.spec)
        if volume < context.spec.volume_min:
            minimum_risk = context.loss_per_lot * context.spec.volume_min
            return GuardDecision(
                False,
                f"minimum_lot_over_risks:{minimum_risk:.4f}>{risk_amount:.4f}",
            )
        volume = min(volume, context.spec.volume_max)
        actual_risk = context.loss_per_lot * volume
        identity = (
            f"cognitive|{context.symbol}|{context.timeframe}|"
            f"{context.bar_time.isoformat()}|{intent.hypothesis_id}|{int(direction)}"
        )
        decision_id = sha1(identity.encode("utf-8")).hexdigest()[:20]
        plan = TradePlan(
            decision_id=decision_id,
            symbol=context.symbol,
            direction=direction,
            hypothesis_id=intent.hypothesis_id,
            regime=Regime.UNKNOWN,
            confidence=intent.confidence,
            entry=_round_price(entry, context.spec.digits),
            stop_loss=_round_price(stop, context.spec.digits),
            take_profit=_round_price(target, context.spec.digits),
            volume=volume,
            risk_amount=actual_risk,
            risk_pct=actual_risk / account.equity * 100.0,
            rationale=(
                f"{intent.thesis[:500]} | invalidation={intent.invalidation[:300]} | "
                f"risk={actual_risk:.4f} {account.currency}"
            ),
            created_at=utc_now(),
        )
        return GuardDecision(True, "approved", plan)


def paper_account(balance: float, realized_pnl: float = 0.0) -> AccountSnapshot:
    equity = balance + realized_pnl
    return AccountSnapshot(
        login=0,
        server="paper",
        company="AI Trading Lab",
        is_demo=True,
        balance=equity,
        equity=equity,
        margin_free=equity,
        currency="USD",
        trade_allowed=True,
        terminal_trade_allowed=True,
    )
