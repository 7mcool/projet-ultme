from __future__ import annotations

from itertools import product
from typing import Sequence

from .domain import Bar, Direction, Hypothesis, StrategySignal
from .indicators import atr, clamp, mean, sma, stddev


def generate_hypotheses() -> list[Hypothesis]:
    candidates: list[Hypothesis] = []

    for fast, slow, stop_atr, reward_risk in product(
        (10, 20), (40, 80), (1.5, 2.0), (1.2, 1.8)
    ):
        if fast < slow:
            candidates.append(
                Hypothesis(
                    "trend",
                    {
                        "fast": fast,
                        "slow": slow,
                        "stop_atr": stop_atr,
                        "reward_risk": reward_risk,
                        "max_hold": slow,
                    },
                )
            )

    for lookback, threshold, stop_atr, reward_risk in product(
        (20, 40), (1.5, 2.0), (1.2, 1.8), (1.0, 1.5)
    ):
        candidates.append(
            Hypothesis(
                "mean_reversion",
                {
                    "lookback": lookback,
                    "threshold": threshold,
                    "stop_atr": stop_atr,
                    "reward_risk": reward_risk,
                    "max_hold": lookback // 2,
                },
            )
        )

    for lookback, stop_atr, reward_risk in product(
        (20, 50), (1.5, 2.0), (1.5, 2.0)
    ):
        candidates.append(
            Hypothesis(
                "breakout",
                {
                    "lookback": lookback,
                    "stop_atr": stop_atr,
                    "reward_risk": reward_risk,
                    "max_hold": lookback,
                },
            )
        )

    return candidates


def minimum_history(hypothesis: Hypothesis) -> int:
    if hypothesis.family == "trend":
        return int(hypothesis.params["slow"]) + 20
    return int(hypothesis.params["lookback"]) + 20


def evaluate_signal(
    hypothesis: Hypothesis, bars: Sequence[Bar], index: int | None = None
) -> StrategySignal:
    idx = len(bars) - 1 if index is None else index
    if idx < minimum_history(hypothesis):
        return StrategySignal(Direction.FLAT, 0.0, 0.0, 0.0, 0, "insufficient_history")

    params = hypothesis.params
    current_atr = atr(bars, 14, idx)
    if current_atr <= 0:
        return StrategySignal(Direction.FLAT, 0.0, 0.0, 0.0, 0, "invalid_atr")

    closes = [bar.close for bar in bars[: idx + 1]]
    direction = Direction.FLAT
    strength = 0.0
    rationale = "no_setup"

    if hypothesis.family == "trend":
        fast = int(params["fast"])
        slow = int(params["slow"])
        fast_value = sma(closes, fast)
        slow_value = sma(closes, slow)
        distance = (fast_value - slow_value) / current_atr
        if distance > 0.12 and closes[-1] >= fast_value:
            direction = Direction.LONG
        elif distance < -0.12 and closes[-1] <= fast_value:
            direction = Direction.SHORT
        strength = clamp(abs(distance) / 1.5, 0.0, 1.0)
        rationale = f"sma_distance_atr={distance:.3f}"

    elif hypothesis.family == "mean_reversion":
        lookback = int(params["lookback"])
        window = closes[-lookback:]
        sigma = stddev(window)
        zscore = (closes[-1] - mean(window)) / sigma if sigma > 0 else 0.0
        threshold = float(params["threshold"])
        if zscore <= -threshold:
            direction = Direction.LONG
        elif zscore >= threshold:
            direction = Direction.SHORT
        strength = clamp(abs(zscore) / (threshold * 1.8), 0.0, 1.0)
        rationale = f"zscore={zscore:.3f}"

    elif hypothesis.family == "breakout":
        lookback = int(params["lookback"])
        previous = bars[idx - lookback : idx]
        ceiling = max(bar.high for bar in previous)
        floor = min(bar.low for bar in previous)
        if bars[idx].close > ceiling:
            direction = Direction.LONG
            strength = clamp((bars[idx].close - ceiling) / current_atr, 0.0, 1.0)
        elif bars[idx].close < floor:
            direction = Direction.SHORT
            strength = clamp((floor - bars[idx].close) / current_atr, 0.0, 1.0)
        rationale = f"range={floor:.8g}:{ceiling:.8g}"

    return StrategySignal(
        direction=direction,
        strength=strength,
        stop_atr=float(params["stop_atr"]),
        reward_risk=float(params["reward_risk"]),
        max_hold_bars=int(params["max_hold"]),
        rationale=rationale,
    )

