from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from statistics import mean, stdev
from typing import Iterable, Sequence

from .domain import (
    Bar,
    CandidateResult,
    Direction,
    Hypothesis,
    ResearchMetrics,
    ResearchReport,
    ResearchVerdict,
    SymbolSpec,
    utc_now,
)
from .indicators import atr
from .strategies import evaluate_signal, generate_hypotheses, minimum_history


@dataclass(frozen=True)
class SimulatedTrade:
    entry_index: int
    exit_index: int
    direction: Direction
    result_r: float


def _metrics(results: Sequence[float]) -> ResearchMetrics:
    if not results:
        return ResearchMetrics(0, 0, 0, 0.0, 0.0, 0.0, 0.0, -999.0, 0.0)
    wins = sum(1 for value in results if value > 0)
    losses = sum(1 for value in results if value < 0)
    gross_profit = sum(value for value in results if value > 0)
    gross_loss = abs(sum(value for value in results if value < 0))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else 99.0
    expectancy = mean(results)
    deviation = stdev(results) if len(results) > 1 else abs(results[0])
    lower_confidence = expectancy - 1.645 * deviation / sqrt(len(results))
    equity = 0.0
    peak = 0.0
    max_drawdown = 0.0
    for value in results:
        equity += value
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)
    return ResearchMetrics(
        trades=len(results),
        wins=wins,
        losses=losses,
        win_rate=wins / len(results),
        expectancy_r=expectancy,
        profit_factor=profit_factor,
        max_drawdown_r=max_drawdown,
        lower_confidence_r=lower_confidence,
        total_r=sum(results),
    )


def simulate_hypothesis(
    bars: Sequence[Bar],
    spec: SymbolSpec,
    hypothesis: Hypothesis,
    start_index: int,
    end_index: int,
    minimum_cost_bps: float = 2.0,
) -> list[SimulatedTrade]:
    """Run one-position-at-a-time simulation with next-bar entries.

    Signals only see bars through index i. The fill occurs at i+1 open. If stop
    and target are both touched in one candle, the stop is counted first.
    """

    trades: list[SimulatedTrade] = []
    i = max(start_index, minimum_history(hypothesis))
    final_signal_index = min(end_index - 1, len(bars) - 2)
    while i <= final_signal_index:
        signal = evaluate_signal(hypothesis, bars, i)
        if signal.direction is Direction.FLAT:
            i += 1
            continue

        current_atr = atr(bars, 14, i)
        stop_distance = current_atr * signal.stop_atr
        if stop_distance <= 0:
            i += 1
            continue

        entry_index = i + 1
        entry = bars[entry_index].open
        if signal.direction is Direction.LONG:
            stop = entry - stop_distance
            target = entry + stop_distance * signal.reward_risk
        else:
            stop = entry + stop_distance
            target = entry - stop_distance * signal.reward_risk

        exit_index = min(entry_index + signal.max_hold_bars, end_index)
        raw_result = 0.0
        closed = False
        for j in range(entry_index, exit_index + 1):
            bar = bars[j]
            if signal.direction is Direction.LONG:
                stop_hit = bar.low <= stop
                target_hit = bar.high >= target
            else:
                stop_hit = bar.high >= stop
                target_hit = bar.low <= target
            if stop_hit:
                raw_result = -1.0
                exit_index = j
                closed = True
                break
            if target_hit:
                raw_result = signal.reward_risk
                exit_index = j
                closed = True
                break

        if not closed:
            exit_price = bars[exit_index].close
            raw_result = (
                (exit_price - entry) * int(signal.direction) / stop_distance
            )

        quoted_spread = max(
            bars[entry_index].spread_points * spec.point,
            entry * minimum_cost_bps / 10_000.0,
        )
        cost_r = quoted_spread / stop_distance
        trades.append(
            SimulatedTrade(
                entry_index=entry_index,
                exit_index=exit_index,
                direction=signal.direction,
                result_r=raw_result - cost_r,
            )
        )
        i = exit_index + 1
    return trades


def _verdict(
    discovery: ResearchMetrics,
    validation: ResearchMetrics,
    holdout: ResearchMetrics,
) -> ResearchVerdict:
    total_trades = discovery.trades + validation.trades + holdout.trades
    if (
        total_trades >= 60
        and min(discovery.trades, validation.trades, holdout.trades) >= 8
        and discovery.expectancy_r > 0
        and validation.expectancy_r > 0
        and holdout.expectancy_r > 0
        and holdout.profit_factor > 1.05
        and holdout.lower_confidence_r > 0
        and holdout.max_drawdown_r <= 8.0
    ):
        return ResearchVerdict.APPROVED
    if (
        total_trades >= 30
        and validation.trades >= 5
        and holdout.trades >= 5
        and validation.expectancy_r > 0
        and holdout.expectancy_r > 0
        and holdout.profit_factor > 1.02
        and holdout.max_drawdown_r <= 10.0
    ):
        return ResearchVerdict.EXPLORE
    return ResearchVerdict.REJECTED


def _selection_score(
    discovery: ResearchMetrics, validation: ResearchMetrics
) -> float:
    if discovery.trades < 5 or validation.trades < 5:
        return -999.0
    return (
        0.55 * discovery.expectancy_r
        + 0.45 * validation.expectancy_r
        + 0.03 * min(discovery.profit_factor, 3.0)
        + 0.03 * min(validation.profit_factor, 3.0)
        - 0.012 * max(discovery.max_drawdown_r, validation.max_drawdown_r)
    )


class ResearchAgent:
    def __init__(self, candidates: Iterable[Hypothesis] | None = None) -> None:
        self.candidates = list(candidates or generate_hypotheses())

    def run(
        self,
        symbol: str,
        timeframe: str,
        bars: Sequence[Bar],
        spec: SymbolSpec,
    ) -> ResearchReport:
        if len(bars) < 400:
            return ResearchReport(
                symbol=symbol,
                timeframe=timeframe,
                created_at=utc_now(),
                bars=len(bars),
                candidates_tested=0,
                best=None,
            )

        warmup = max(120, int(len(bars) * 0.10))
        usable = len(bars) - warmup - 2
        discovery_end = warmup + int(usable * 0.50)
        validation_end = warmup + int(usable * 0.75)
        holdout_end = len(bars) - 2

        results: list[CandidateResult] = []
        for hypothesis in self.candidates:
            discovery_trades = simulate_hypothesis(
                bars, spec, hypothesis, warmup, discovery_end
            )
            validation_trades = simulate_hypothesis(
                bars, spec, hypothesis, discovery_end + 1, validation_end
            )
            holdout_trades = simulate_hypothesis(
                bars, spec, hypothesis, validation_end + 1, holdout_end
            )
            discovery = _metrics([trade.result_r for trade in discovery_trades])
            validation = _metrics([trade.result_r for trade in validation_trades])
            holdout = _metrics([trade.result_r for trade in holdout_trades])
            results.append(
                CandidateResult(
                    hypothesis=hypothesis,
                    discovery=discovery,
                    validation=validation,
                    holdout=holdout,
                    score=_selection_score(discovery, validation),
                    verdict=_verdict(discovery, validation, holdout),
                )
            )

        ranked = sorted(results, key=lambda item: item.score, reverse=True)
        best = next(
            (item for item in ranked if item.verdict is ResearchVerdict.APPROVED),
            None,
        )
        if best is None:
            best = next(
                (item for item in ranked if item.verdict is ResearchVerdict.EXPLORE),
                ranked[0] if ranked else None,
            )
        return ResearchReport(
            symbol=symbol,
            timeframe=timeframe,
            created_at=utc_now(),
            bars=len(bars),
            candidates_tested=len(results),
            best=best,
            leaderboard=tuple(ranked[:10]),
        )

