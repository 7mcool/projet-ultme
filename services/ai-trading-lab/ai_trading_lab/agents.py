from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Sequence

from .domain import (
    AgentOpinion,
    Bar,
    Direction,
    Hypothesis,
    MarketSnapshot,
    Regime,
    StrategySignal,
)
from .indicators import atr, clamp, mean, sma, volatility_ratio
from .memory import MemoryStore
from .strategies import evaluate_signal


class RegimeAgent:
    name = "regime"

    def analyze(
        self, symbol: str, timeframe: str, bars: Sequence[Bar], bid: float, ask: float
    ) -> tuple[MarketSnapshot, AgentOpinion]:
        current_atr = atr(bars, 14)
        ratio = volatility_ratio(bars)
        closes = [bar.close for bar in bars]
        fast = sma(closes, 20)
        slow = sma(closes, 50)
        strength = (fast - slow) / current_atr if current_atr > 0 else 0.0
        if ratio >= 1.65:
            regime = Regime.VOLATILE
        elif strength >= 0.45:
            regime = Regime.TREND_UP
        elif strength <= -0.45:
            regime = Regime.TREND_DOWN
        else:
            regime = Regime.RANGE
        score = clamp(strength / 2.0, -1.0, 1.0)
        opinion = AgentOpinion(
            agent=self.name,
            score=score,
            confidence=clamp(abs(strength), 0.25, 0.95),
            rationale=f"regime={regime.value}; trend_atr={strength:.3f}; vol_ratio={ratio:.3f}",
            metadata={"regime": regime.value},
        )
        snapshot = MarketSnapshot(
            symbol=symbol,
            timeframe=timeframe,
            bar_time=bars[-1].time,
            bid=bid,
            ask=ask,
            regime=regime,
            atr=current_atr,
            volatility_ratio=ratio,
            trend_strength=strength,
        )
        return snapshot, opinion


class TechnicalAgent:
    name = "technical"

    def analyze(
        self, hypothesis: Hypothesis, bars: Sequence[Bar]
    ) -> tuple[StrategySignal, AgentOpinion]:
        signal = evaluate_signal(hypothesis, bars)
        signed_score = int(signal.direction) * (0.50 + 0.50 * signal.strength)
        if signal.direction is Direction.FLAT:
            signed_score = 0.0
        return signal, AgentOpinion(
            agent=self.name,
            score=signed_score,
            confidence=signal.strength if signal.direction is not Direction.FLAT else 0.0,
            rationale=f"{hypothesis.id}; {signal.rationale}",
            metadata={"family": hypothesis.family, "hypothesis_id": hypothesis.id},
        )


class MicrostructureAgent:
    name = "microstructure"

    def analyze(self, bars: Sequence[Bar], bid: float, ask: float) -> AgentOpinion:
        window = list(bars[-8:])
        total_volume = sum(max(bar.tick_volume, 1.0) for bar in window)
        pressure = sum(
            (1.0 if bar.close > bar.open else -1.0 if bar.close < bar.open else 0.0)
            * max(bar.tick_volume, 1.0)
            * abs(bar.close - bar.open)
            / max(bar.high - bar.low, 1e-12)
            for bar in window
        )
        score = clamp(pressure / total_volume, -1.0, 1.0) if total_volume else 0.0
        mid = (bid + ask) / 2.0
        spread_bps = (ask - bid) / mid * 10_000.0 if mid > 0 else 999.0
        return AgentOpinion(
            agent=self.name,
            score=score,
            confidence=0.45 if total_volume > 0 else 0.0,
            rationale=f"candle_pressure={score:.3f}; spread_bps={spread_bps:.2f}",
            available=total_volume > 0,
            metadata={"spread_bps": spread_bps},
        )


class FundamentalAgent:
    name = "fundamental"

    def __init__(self, context_file: Path | None) -> None:
        self.context_file = context_file

    def analyze(self, symbol: str) -> AgentOpinion:
        if self.context_file is None or not self.context_file.exists():
            return AgentOpinion(
                agent=self.name,
                score=0.0,
                confidence=0.0,
                rationale="no_fresh_external_context",
                available=False,
            )
        try:
            payload = json.loads(self.context_file.read_text(encoding="utf-8"))
            item = payload.get("symbols", {}).get(symbol)
            if not isinstance(item, dict):
                raise KeyError(symbol)
            expires = item.get("expires_at")
            if expires and datetime.fromisoformat(expires) <= datetime.now(timezone.utc):
                raise ValueError("expired")
            return AgentOpinion(
                agent=self.name,
                score=clamp(float(item.get("score", 0.0)), -1.0, 1.0),
                confidence=clamp(float(item.get("confidence", 0.0)), 0.0, 1.0),
                rationale=str(item.get("summary", "external_context"))[:240],
                metadata={"source": item.get("source", "external")},
            )
        except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            return AgentOpinion(
                agent=self.name,
                score=0.0,
                confidence=0.0,
                rationale=f"context_unavailable:{type(exc).__name__}",
                available=False,
            )


class MemoryAgent:
    name = "memory"

    def __init__(self, memory: MemoryStore) -> None:
        self.memory = memory

    def analyze(self, hypothesis_id: str, regime: Regime) -> AgentOpinion:
        stats = self.memory.strategy_stats(hypothesis_id, regime.value)
        observations = int(stats["n"])
        if observations < 5:
            return AgentOpinion(
                agent=self.name,
                score=0.0,
                confidence=0.0,
                rationale=f"insufficient_live_memory:n={observations}",
                available=False,
                metadata=stats,
            )
        score = clamp(stats["avg_r"] / 0.5, -1.0, 1.0)
        return AgentOpinion(
            agent=self.name,
            score=score,
            confidence=clamp(observations / 50.0, 0.1, 0.9),
            rationale=f"n={observations}; avg_r={stats['avg_r']:.3f}",
            metadata=stats,
        )


@dataclass(frozen=True)
class Decision:
    direction: Direction
    confidence: float
    rationale: str
    opinions: tuple[AgentOpinion, ...]


class DecisionAgent:
    name = "decision"

    @staticmethod
    def _regime_compatibility(family: str, regime: Regime) -> float:
        if family == "mean_reversion":
            return 1.0 if regime is Regime.RANGE else 0.45
        if family == "breakout":
            return 1.0 if regime in {Regime.VOLATILE, Regime.TREND_UP, Regime.TREND_DOWN} else 0.65
        if family == "trend":
            return 1.0 if regime in {Regime.TREND_UP, Regime.TREND_DOWN} else 0.60
        return 0.5

    def decide(
        self,
        hypothesis: Hypothesis,
        snapshot: MarketSnapshot,
        signal: StrategySignal,
        opinions: Sequence[AgentOpinion],
    ) -> Decision:
        if signal.direction is Direction.FLAT:
            return Decision(Direction.FLAT, 0.0, "technical_agent_has_no_setup", tuple(opinions))

        by_name = {item.agent: item for item in opinions}
        compatibility = self._regime_compatibility(hypothesis.family, snapshot.regime)
        technical = by_name["technical"]
        supporting = 0.0
        weight = 0.0
        for name, agent_weight in (("microstructure", 0.18), ("fundamental", 0.10), ("memory", 0.22)):
            opinion = by_name.get(name)
            if opinion and opinion.available:
                supporting += opinion.score * opinion.confidence * agent_weight
                weight += agent_weight
        supporting_alignment = int(signal.direction) * supporting
        confidence = clamp(
            0.40
            + 0.35 * max(technical.confidence, signal.strength)
            + 0.20 * compatibility
            + 0.15 * supporting_alignment,
            0.0,
            0.99,
        )
        if supporting_alignment < -0.12:
            confidence *= 0.72
        rationale = (
            f"family={hypothesis.family}; regime_fit={compatibility:.2f}; "
            f"support_alignment={supporting_alignment:.3f}"
        )
        return Decision(signal.direction, confidence, rationale, tuple(opinions))

