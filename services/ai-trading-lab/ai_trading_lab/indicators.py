from __future__ import annotations

from math import sqrt
from statistics import median
from typing import Sequence

from .domain import Bar


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def stddev(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    avg = mean(values)
    return sqrt(sum((item - avg) ** 2 for item in values) / (len(values) - 1))


def sma(values: Sequence[float], period: int) -> float:
    if period <= 0 or len(values) < period:
        return 0.0
    return mean(values[-period:])


def true_range(current: Bar, previous_close: float) -> float:
    return max(
        current.high - current.low,
        abs(current.high - previous_close),
        abs(current.low - previous_close),
    )


def atr(bars: Sequence[Bar], period: int = 14, end: int | None = None) -> float:
    end_index = len(bars) if end is None else end + 1
    if end_index < period + 1:
        return 0.0
    window = bars[end_index - period : end_index]
    previous_start = end_index - period - 1
    ranges = [
        true_range(bar, bars[previous_start + index].close)
        for index, bar in enumerate(window)
    ]
    return mean(ranges)


def volatility_ratio(bars: Sequence[Bar], end: int | None = None) -> float:
    end_index = len(bars) if end is None else end + 1
    if end_index < 120:
        return 1.0
    current = atr(bars, 14, end_index - 1)
    history = []
    for index in range(end_index - 100, end_index, 5):
        value = atr(bars, 14, index)
        if value > 0:
            history.append(value)
    base = median(history) if history else current
    return current / base if base > 0 else 1.0

