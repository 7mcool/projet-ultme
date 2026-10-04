from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from math import isfinite, sqrt
import re
from statistics import mean, stdev
from typing import Any, Sequence

from .domain import Bar, Direction, ResearchMetrics, ResearchVerdict, SymbolSpec
from .indicators import true_range


class ExperimentError(ValueError):
    pass


_FIELDS = {"open", "high", "low", "close", "volume", "spread"}
_WINDOW_FUNCTIONS = {"mean", "std", "min", "max"}
_MATH_OPERATIONS = {"add", "subtract", "multiply", "divide"}
_COMPARISONS = {"gt", "gte", "lt", "lte", "crosses_above", "crosses_below"}

_EXPRESSION_EXAMPLES = (
    '{"field":"close"}, {"constant":71}, '
    '{"window":{"function":"mean","expr":{"field":"close"},"period":20}}, '
    '{"indicator":{"name":"rsi","period":14}}'
)
# Natural spellings a model tends to write, mapped onto the strict DSL.
_WINDOW_ALIASES = {
    "sma": "mean", "mean": "mean", "ma": "mean", "avg": "mean", "average": "mean",
    "std": "std", "stdev": "std", "stddev": "std",
    "max": "max", "high": "max", "highest": "max",
    "min": "min", "low": "min", "lowest": "min",
}
_UNSUPPORTED_FUNCTIONS = {
    "ema": "ema is not available in this engine; use a window mean (sma) instead",
    "wma": "wma is not available in this engine; use a window mean (sma) instead",
    "macd": "macd is not available; build it from window means with math subtract",
    "vwap": "vwap is not available in this engine",
    "bollinger": "bollinger is not available; use window mean and window std with math",
}
_COMPARISON_ALIASES = {
    ">": "gt", ">=": "gte", "<": "lt", "<=": "lte",
    "above": "gt", "below": "lt", "greater_than": "gt", "less_than": "lt",
    "cross_above": "crosses_above", "crossover": "crosses_above",
    "cross_below": "crosses_below", "crossunder": "crosses_below",
}
_CALL = re.compile(r"^\s*([A-Za-z_]+)\s*\(\s*([^()]*)\)\s*$")


def _period(raw: str, text: str) -> int:
    try:
        return int(float(raw))
    except ValueError as exc:
        raise ExperimentError(f"cannot read the period in {text!r}") from exc


def _call_to_expression(name: str, args: list[str], text: str) -> dict[str, Any]:
    if name in _UNSUPPORTED_FUNCTIONS:
        raise ExperimentError(_UNSUPPORTED_FUNCTIONS[name])
    if name in _WINDOW_ALIASES:
        if len(args) == 2:
            source, period = args
        elif len(args) == 1:
            source, period = "close", args[0]
        else:
            raise ExperimentError(f"write {name}(close, 20); got {text!r}")
        return {
            "window": {
                "function": _WINDOW_ALIASES[name],
                "expr": _normalize_expression(source),
                "period": _period(period, text),
            }
        }
    if name in {"rsi", "atr"}:
        if not args:
            raise ExperimentError(f"write {name}(14); got {text!r}")
        return {"indicator": {"name": name, "period": _period(args[-1], text)}}
    if name in {"lag", "shift", "prev", "ref"}:
        source = args[0] if args else "close"
        bars = _period(args[1], text) if len(args) > 1 else 1
        return {"lag": {"expr": _normalize_expression(source), "bars": bars}}
    raise ExperimentError(
        f"unknown function {name}() in {text!r}; supported: sma/mean, std, "
        f"max/highest, min/lowest, rsi, atr, lag. Strict examples: {_EXPRESSION_EXAMPLES}"
    )


def _normalize_expression(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return {"constant": value}
    if isinstance(value, str):
        text = value.strip()
        if text.lower() in _FIELDS:
            return {"field": text.lower()}
        try:
            return {"constant": float(text)}
        except ValueError:
            pass
        match = _CALL.match(text)
        if match:
            args = [item.strip() for item in match.group(2).split(",") if item.strip()]
            return _call_to_expression(match.group(1).lower(), args, text)
        return value
    if isinstance(value, dict) and len(value) == 1:
        kind, inner = next(iter(value.items()))
        if kind == "field" and isinstance(inner, str):
            return {"field": inner.strip().lower()}
        if kind == "indicator" and isinstance(inner, dict):
            name = str(inner.get("name", "")).strip().lower()
            if name in _UNSUPPORTED_FUNCTIONS:
                raise ExperimentError(_UNSUPPORTED_FUNCTIONS[name])
            if name in _WINDOW_ALIASES:
                source = inner.get("expr") or inner.get("source") or inner.get("field") or "close"
                return {
                    "window": {
                        "function": _WINDOW_ALIASES[name],
                        "expr": _normalize_expression(source),
                        "period": inner.get("period"),
                    }
                }
            return {"indicator": {**inner, "name": name}}
        if kind == "window" and isinstance(inner, dict):
            function = str(inner.get("function", "")).strip().lower()
            return {
                "window": {
                    **inner,
                    "function": _WINDOW_ALIASES.get(function, function),
                    "expr": _normalize_expression(inner.get("expr", "close")),
                }
            }
        if kind == "lag" and isinstance(inner, dict):
            return {"lag": {**inner, "expr": _normalize_expression(inner.get("expr", "close"))}}
        if kind == "math" and isinstance(inner, dict):
            return {
                "math": {
                    **inner,
                    "left": _normalize_expression(inner.get("left")),
                    "right": _normalize_expression(inner.get("right")),
                }
            }
    return value


def _normalize_condition(condition: Any) -> Any:
    if not isinstance(condition, dict) or len(condition) != 1:
        return condition
    kind, value = next(iter(condition.items()))
    if kind in {"all", "any"} and isinstance(value, list):
        return {kind: [_normalize_condition(item) for item in value]}
    if kind == "not":
        return {"not": _normalize_condition(value)}
    if kind == "compare" and isinstance(value, dict):
        op = str(value.get("op", "")).strip().lower()
        return {
            "compare": {
                **value,
                "op": _COMPARISON_ALIASES.get(op, op),
                "left": _normalize_expression(value.get("left")),
                "right": _normalize_expression(value.get("right")),
            }
        }
    return condition


def _numeric(value: Any) -> Any:
    if isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return value
        return int(number) if number.is_integer() else number
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def hypothesis_id(spec: dict[str, Any]) -> str:
    return f"cog-{sha256(_canonical(spec).encode('utf-8')).hexdigest()[:16]}"


def validate_hypothesis(spec: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(spec, dict):
        raise ExperimentError("hypothesis must be an object")
    spec = dict(spec)
    for key in ("long_when", "short_when"):
        if spec.get(key) is not None:
            spec[key] = _normalize_condition(spec[key])
    for key in ("stop_atr", "target_r"):
        value = _numeric(spec.get(key))
        if isinstance(value, int) and not isinstance(value, bool):
            value = float(value)
        spec[key] = value
    spec["max_hold_bars"] = _numeric(spec.get("max_hold_bars"))
    name = str(spec.get("name") or "unnamed hypothesis").strip()
    thesis = str(spec.get("thesis") or "no thesis given").strip()
    if not name or len(name) > 100:
        raise ExperimentError("name must contain 1 to 100 characters")
    if not thesis or len(thesis) > 1000:
        raise ExperimentError("thesis must contain 1 to 1000 characters")
    long_when = spec.get("long_when")
    short_when = spec.get("short_when")
    if long_when is None and short_when is None:
        raise ExperimentError("at least one of long_when or short_when is required")
    counter = [0]
    if long_when is not None:
        _validate_condition(long_when, 0, counter)
    if short_when is not None:
        _validate_condition(short_when, 0, counter)
    stop_atr = _bounded_number(spec.get("stop_atr"), "stop_atr", 0.25, 10.0)
    target_r = _bounded_number(spec.get("target_r"), "target_r", 0.25, 12.0)
    max_hold = _bounded_int(spec.get("max_hold_bars"), "max_hold_bars", 1, 250)
    return {
        "name": name,
        "thesis": thesis,
        "long_when": long_when,
        "short_when": short_when,
        "stop_atr": stop_atr,
        "target_r": target_r,
        "max_hold_bars": max_hold,
    }


def _bounded_number(value: Any, name: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ExperimentError(f"{name} must be numeric")
    number = float(value)
    if not isfinite(number) or not low <= number <= high:
        raise ExperimentError(f"{name} must be between {low} and {high}")
    return number


def _bounded_int(value: Any, name: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ExperimentError(f"{name} must be an integer between {low} and {high}")
    return value


def _touch(counter: list[int], depth: int) -> None:
    counter[0] += 1
    if counter[0] > 120:
        raise ExperimentError("hypothesis contains too many expression nodes")
    if depth > 12:
        raise ExperimentError("hypothesis expression is nested too deeply")


def _validate_expression(expression: Any, depth: int, counter: list[int]) -> None:
    _touch(counter, depth)
    if not isinstance(expression, dict) or len(expression) != 1:
        raise ExperimentError(
            "each expression must be a one-key object; got "
            f"{json.dumps(expression, default=str)[:120]}. Valid examples: {_EXPRESSION_EXAMPLES}"
        )
    kind, value = next(iter(expression.items()))
    if kind == "constant":
        _bounded_number(value, "constant", -1e12, 1e12)
        return
    if kind == "field":
        if value not in _FIELDS:
            raise ExperimentError(f"unsupported field: {value}")
        return
    if kind == "lag":
        if not isinstance(value, dict):
            raise ExperimentError("lag must be an object")
        _bounded_int(value.get("bars"), "lag.bars", 1, 250)
        _validate_expression(value.get("expr"), depth + 1, counter)
        return
    if kind == "window":
        if not isinstance(value, dict):
            raise ExperimentError("window must be an object")
        if value.get("function") not in _WINDOW_FUNCTIONS:
            raise ExperimentError("unsupported window function")
        _bounded_int(value.get("period"), "window.period", 2, 250)
        _validate_expression(value.get("expr"), depth + 1, counter)
        return
    if kind == "indicator":
        if not isinstance(value, dict) or value.get("name") not in {"atr", "rsi"}:
            raise ExperimentError(
                "indicator must be atr or rsi; for a moving average use "
                '{"window":{"function":"mean","expr":{"field":"close"},"period":20}}'
            )
        _bounded_int(value.get("period"), "indicator.period", 2, 250)
        return
    if kind == "math":
        if not isinstance(value, dict) or value.get("op") not in _MATH_OPERATIONS:
            raise ExperimentError("unsupported math operation")
        _validate_expression(value.get("left"), depth + 1, counter)
        _validate_expression(value.get("right"), depth + 1, counter)
        return
    raise ExperimentError(
        f"unsupported expression type: {kind}. Valid examples: {_EXPRESSION_EXAMPLES}"
    )


def _validate_condition(condition: Any, depth: int, counter: list[int]) -> None:
    _touch(counter, depth)
    if not isinstance(condition, dict) or len(condition) != 1:
        raise ExperimentError("each condition must be a one-key object")
    kind, value = next(iter(condition.items()))
    if kind in {"all", "any"}:
        if not isinstance(value, list) or not 1 <= len(value) <= 12:
            raise ExperimentError(f"{kind} must contain 1 to 12 conditions")
        for item in value:
            _validate_condition(item, depth + 1, counter)
        return
    if kind == "not":
        _validate_condition(value, depth + 1, counter)
        return
    if kind == "compare":
        if not isinstance(value, dict) or value.get("op") not in _COMPARISONS:
            raise ExperimentError("unsupported comparison")
        _validate_expression(value.get("left"), depth + 1, counter)
        _validate_expression(value.get("right"), depth + 1, counter)
        return
    raise ExperimentError(f"unsupported condition type: {kind}")


class ExpressionEvaluator:
    def __init__(self, bars: Sequence[Bar]) -> None:
        self.bars = bars
        self.cache: dict[tuple[str, int], float | None] = {}

    def expression(self, expression: dict[str, Any], index: int) -> float | None:
        if index < 0 or index >= len(self.bars):
            return None
        key = (_canonical(expression), index)
        if key in self.cache:
            return self.cache[key]
        kind, value = next(iter(expression.items()))
        result: float | None
        if kind == "constant":
            result = float(value)
        elif kind == "field":
            bar = self.bars[index]
            result = {
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.tick_volume,
                "spread": bar.spread_points,
            }[str(value)]
        elif kind == "lag":
            result = self.expression(value["expr"], index - int(value["bars"]))
        elif kind == "window":
            period = int(value["period"])
            values = [
                self.expression(value["expr"], item)
                for item in range(index - period + 1, index + 1)
            ]
            if any(item is None for item in values):
                result = None
            else:
                clean = [float(item) for item in values if item is not None]
                function = value["function"]
                if function == "mean":
                    result = mean(clean)
                elif function == "std":
                    result = stdev(clean) if len(clean) > 1 else 0.0
                elif function == "min":
                    result = min(clean)
                else:
                    result = max(clean)
        elif kind == "indicator":
            period = int(value["period"])
            if value["name"] == "atr":
                result = self._atr(index, period)
            else:
                result = self._rsi(index, period)
        else:
            left = self.expression(value["left"], index)
            right = self.expression(value["right"], index)
            if left is None or right is None:
                result = None
            elif value["op"] == "add":
                result = left + right
            elif value["op"] == "subtract":
                result = left - right
            elif value["op"] == "multiply":
                result = left * right
            else:
                result = None if abs(right) < 1e-15 else left / right
        if result is not None and not isfinite(result):
            result = None
        self.cache[key] = result
        return result

    def _atr(self, index: int, period: int) -> float | None:
        if index < period:
            return None
        values = [
            true_range(self.bars[item], self.bars[item - 1].close)
            for item in range(index - period + 1, index + 1)
        ]
        return mean(values)

    def _rsi(self, index: int, period: int) -> float | None:
        if index < period:
            return None
        changes = [
            self.bars[item].close - self.bars[item - 1].close
            for item in range(index - period + 1, index + 1)
        ]
        gains = mean([max(0.0, item) for item in changes])
        losses = mean([max(0.0, -item) for item in changes])
        if losses <= 1e-15:
            return 100.0 if gains > 0 else 50.0
        return 100.0 - 100.0 / (1.0 + gains / losses)

    def condition(self, condition: dict[str, Any], index: int) -> bool:
        kind, value = next(iter(condition.items()))
        if kind == "all":
            return all(self.condition(item, index) for item in value)
        if kind == "any":
            return any(self.condition(item, index) for item in value)
        if kind == "not":
            return not self.condition(value, index)
        left = self.expression(value["left"], index)
        right = self.expression(value["right"], index)
        if left is None or right is None:
            return False
        operation = value["op"]
        if operation == "gt":
            return left > right
        if operation == "gte":
            return left >= right
        if operation == "lt":
            return left < right
        if operation == "lte":
            return left <= right
        previous_left = self.expression(value["left"], index - 1)
        previous_right = self.expression(value["right"], index - 1)
        if previous_left is None or previous_right is None:
            return False
        if operation == "crosses_above":
            return previous_left <= previous_right and left > right
        return previous_left >= previous_right and left < right


def current_direction(
    spec: dict[str, Any], bars: Sequence[Bar], index: int | None = None
) -> Direction:
    clean = validate_hypothesis(spec)
    cursor = len(bars) - 1 if index is None else index
    evaluator = ExpressionEvaluator(bars)
    long_signal = bool(clean["long_when"]) and evaluator.condition(
        clean["long_when"], cursor
    )
    short_signal = bool(clean["short_when"]) and evaluator.condition(
        clean["short_when"], cursor
    )
    if long_signal == short_signal:
        return Direction.FLAT
    return Direction.LONG if long_signal else Direction.SHORT


def _metrics(results: Sequence[float]) -> ResearchMetrics:
    if not results:
        return ResearchMetrics(0, 0, 0, 0.0, 0.0, 0.0, 0.0, -999.0, 0.0)
    wins = sum(value > 0 for value in results)
    losses = sum(value < 0 for value in results)
    gross_profit = sum(value for value in results if value > 0)
    gross_loss = abs(sum(value for value in results if value < 0))
    expectancy = mean(results)
    deviation = stdev(results) if len(results) > 1 else abs(results[0])
    equity = 0.0
    peak = 0.0
    drawdown = 0.0
    for value in results:
        equity += value
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return ResearchMetrics(
        trades=len(results),
        wins=wins,
        losses=losses,
        win_rate=wins / len(results),
        expectancy_r=expectancy,
        profit_factor=gross_profit / gross_loss if gross_loss > 0 else 99.0,
        max_drawdown_r=drawdown,
        lower_confidence_r=expectancy - 1.645 * deviation / sqrt(len(results)),
        total_r=sum(results),
    )


def _simulate(
    bars: Sequence[Bar],
    symbol: SymbolSpec,
    spec: dict[str, Any],
    start: int,
    end: int,
) -> ResearchMetrics:
    evaluator = ExpressionEvaluator(bars)
    results: list[float] = []
    index = start
    while index < min(end, len(bars) - 2):
        long_signal = bool(spec["long_when"]) and evaluator.condition(
            spec["long_when"], index
        )
        short_signal = bool(spec["short_when"]) and evaluator.condition(
            spec["short_when"], index
        )
        if long_signal == short_signal:
            index += 1
            continue
        direction = Direction.LONG if long_signal else Direction.SHORT
        atr_value = evaluator._atr(index, 14)
        if atr_value is None or atr_value <= 0:
            index += 1
            continue
        entry_index = index + 1
        entry = bars[entry_index].open
        distance = atr_value * spec["stop_atr"]
        stop = entry - distance if direction is Direction.LONG else entry + distance
        target = (
            entry + distance * spec["target_r"]
            if direction is Direction.LONG
            else entry - distance * spec["target_r"]
        )
        exit_index = min(entry_index + spec["max_hold_bars"], end)
        result_r = 0.0
        closed = False
        for cursor in range(entry_index, exit_index + 1):
            bar = bars[cursor]
            stop_hit = bar.low <= stop if direction is Direction.LONG else bar.high >= stop
            target_hit = bar.high >= target if direction is Direction.LONG else bar.low <= target
            if stop_hit:
                result_r = -1.0
                exit_index = cursor
                closed = True
                break
            if target_hit:
                result_r = spec["target_r"]
                exit_index = cursor
                closed = True
                break
        if not closed:
            result_r = (
                (bars[exit_index].close - entry) * int(direction) / distance
            )
        spread = max(
            bars[entry_index].spread_points * symbol.point,
            entry * 2.0 / 10_000.0,
        )
        results.append(result_r - spread / distance)
        index = exit_index + 1
    return _metrics(results)


def _evidence_verdict(
    discovery: ResearchMetrics,
    validation: ResearchMetrics,
    holdout: ResearchMetrics,
) -> ResearchVerdict:
    total = discovery.trades + validation.trades + holdout.trades
    if (
        total >= 60
        and min(discovery.trades, validation.trades, holdout.trades) >= 8
        and validation.expectancy_r > 0
        and holdout.expectancy_r > 0
        and holdout.lower_confidence_r > 0
        and holdout.profit_factor > 1.05
    ):
        return ResearchVerdict.APPROVED
    if (
        total >= 24
        and validation.trades >= 4
        and holdout.trades >= 4
        and validation.expectancy_r > 0
        and holdout.expectancy_r > 0
        and holdout.profit_factor > 1.0
    ):
        return ResearchVerdict.EXPLORE
    return ResearchVerdict.REJECTED


@dataclass(frozen=True)
class ExperimentResult:
    hypothesis_id: str
    spec: dict[str, Any]
    discovery: ResearchMetrics
    validation: ResearchMetrics
    holdout: ResearchMetrics
    verdict: ResearchVerdict
    current_direction: Direction

    def to_dict(self) -> dict[str, Any]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "name": self.spec["name"],
            "thesis": self.spec["thesis"],
            "discovery": self.discovery.to_dict(),
            "validation": self.validation.to_dict(),
            "holdout": self.holdout.to_dict(),
            "verdict": self.verdict.value,
            "current_direction": self.current_direction.name,
        }


def run_experiment(
    bars: Sequence[Bar], symbol: SymbolSpec, hypothesis: dict[str, Any]
) -> ExperimentResult:
    spec = validate_hypothesis(hypothesis)
    if len(bars) < 400:
        raise ExperimentError("at least 400 closed bars are required")
    warmup = min(300, max(120, len(bars) // 10))
    usable = len(bars) - warmup - 2
    discovery_end = warmup + int(usable * 0.50)
    validation_end = warmup + int(usable * 0.75)
    final = len(bars) - 2
    discovery = _simulate(bars, symbol, spec, warmup, discovery_end)
    validation = _simulate(bars, symbol, spec, discovery_end + 1, validation_end)
    holdout = _simulate(bars, symbol, spec, validation_end + 1, final)
    return ExperimentResult(
        hypothesis_id=hypothesis_id(spec),
        spec=spec,
        discovery=discovery,
        validation=validation,
        holdout=holdout,
        verdict=_evidence_verdict(discovery, validation, holdout),
        current_direction=current_direction(spec, bars),
    )
