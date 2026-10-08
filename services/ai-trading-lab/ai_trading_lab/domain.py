from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum, IntEnum
from hashlib import sha1
import json
from typing import Any


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Direction(IntEnum):
    SHORT = -1
    FLAT = 0
    LONG = 1


class Regime(str, Enum):
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    RANGE = "range"
    VOLATILE = "volatile"
    UNKNOWN = "unknown"


class ResearchVerdict(str, Enum):
    APPROVED = "approved"
    EXPLORE = "explore"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Bar:
    time: datetime
    open: float
    high: float
    low: float
    close: float
    tick_volume: float = 0.0
    spread_points: float = 0.0


@dataclass(frozen=True)
class AccountSnapshot:
    login: int
    server: str
    company: str
    is_demo: bool
    balance: float
    equity: float
    margin_free: float
    currency: str
    trade_allowed: bool
    terminal_trade_allowed: bool


@dataclass(frozen=True)
class SymbolSpec:
    symbol: str
    digits: int
    point: float
    volume_min: float
    volume_max: float
    volume_step: float
    tick_size: float
    tick_value: float
    stops_level_points: int = 0
    filling_mode: int = 0


@dataclass(frozen=True)
class MarketSnapshot:
    symbol: str
    timeframe: str
    bar_time: datetime
    bid: float
    ask: float
    regime: Regime
    atr: float
    volatility_ratio: float
    trend_strength: float


@dataclass(frozen=True)
class AgentOpinion:
    agent: str
    score: float
    confidence: float
    rationale: str
    available: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Hypothesis:
    family: str
    params: dict[str, float | int]

    @property
    def id(self) -> str:
        raw = json.dumps(
            {"family": self.family, "params": self.params},
            sort_keys=True,
            separators=(",", ":"),
        )
        return f"{self.family}-{sha1(raw.encode('utf-8')).hexdigest()[:10]}"

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "family": self.family, "params": self.params}

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Hypothesis":
        return cls(family=str(value["family"]), params=dict(value["params"]))


@dataclass(frozen=True)
class StrategySignal:
    direction: Direction
    strength: float
    stop_atr: float
    reward_risk: float
    max_hold_bars: int
    rationale: str


@dataclass(frozen=True)
class ResearchMetrics:
    trades: int
    wins: int
    losses: int
    win_rate: float
    expectancy_r: float
    profit_factor: float
    max_drawdown_r: float
    lower_confidence_r: float
    total_r: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "ResearchMetrics":
        return cls(**value)


@dataclass(frozen=True)
class CandidateResult:
    hypothesis: Hypothesis
    discovery: ResearchMetrics
    validation: ResearchMetrics
    holdout: ResearchMetrics
    score: float
    verdict: ResearchVerdict

    def to_dict(self) -> dict[str, Any]:
        return {
            "hypothesis": self.hypothesis.to_dict(),
            "discovery": self.discovery.to_dict(),
            "validation": self.validation.to_dict(),
            "holdout": self.holdout.to_dict(),
            "score": self.score,
            "verdict": self.verdict.value,
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "CandidateResult":
        return cls(
            hypothesis=Hypothesis.from_dict(value["hypothesis"]),
            discovery=ResearchMetrics.from_dict(value["discovery"]),
            validation=ResearchMetrics.from_dict(value["validation"]),
            holdout=ResearchMetrics.from_dict(value["holdout"]),
            score=float(value["score"]),
            verdict=ResearchVerdict(value["verdict"]),
        )


@dataclass(frozen=True)
class ResearchReport:
    symbol: str
    timeframe: str
    created_at: datetime
    bars: int
    candidates_tested: int
    best: CandidateResult | None
    leaderboard: tuple[CandidateResult, ...] = ()

    @property
    def verdict(self) -> ResearchVerdict:
        return self.best.verdict if self.best else ResearchVerdict.REJECTED

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "created_at": self.created_at.isoformat(),
            "bars": self.bars,
            "candidates_tested": self.candidates_tested,
            "best": self.best.to_dict() if self.best else None,
            "leaderboard": [item.to_dict() for item in self.leaderboard],
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "ResearchReport":
        best = value.get("best")
        return cls(
            symbol=str(value["symbol"]),
            timeframe=str(value["timeframe"]),
            created_at=datetime.fromisoformat(value["created_at"]),
            bars=int(value["bars"]),
            candidates_tested=int(value["candidates_tested"]),
            best=CandidateResult.from_dict(best) if best else None,
            leaderboard=tuple(
                CandidateResult.from_dict(item)
                for item in value.get("leaderboard", [])
            ),
        )


@dataclass(frozen=True)
class TradePlan:
    decision_id: str
    symbol: str
    direction: Direction
    hypothesis_id: str
    regime: Regime
    confidence: float
    entry: float
    stop_loss: float
    take_profit: float
    volume: float
    risk_amount: float
    risk_pct: float
    rationale: str
    created_at: datetime


@dataclass(frozen=True)
class GuardDecision:
    approved: bool
    reason: str
    plan: TradePlan | None = None


@dataclass(frozen=True)
class ExecutionReceipt:
    accepted: bool
    mode: str
    decision_id: str
    ticket: str | None
    message: str
    raw: dict[str, Any] = field(default_factory=dict)

