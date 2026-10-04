from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import os
from pathlib import Path


class ExecutionMode(str, Enum):
    RESEARCH = "research"
    PAPER = "paper"
    DEMO_AUTO = "demo_auto"


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    return default if raw is None or not raw.strip() else int(raw)


def _float(name: str, default: float) -> float:
    raw = os.getenv(name)
    return default if raw is None or not raw.strip() else float(raw)


@dataclass(frozen=True)
class Settings:
    mode: ExecutionMode
    terminal_path: Path
    expected_login: int | None
    expected_server: str
    symbols: tuple[str, ...]
    timeframe: str
    lookback_bars: int
    cycle_seconds: int
    paper_balance: float
    risk_pct: float
    exploration_risk_pct: float
    max_daily_loss_pct: float
    max_drawdown_pct: float
    max_open_risk_pct: float
    max_positions: int
    max_positions_per_cluster: int
    max_spread_bps: float
    require_clean_account: bool
    allow_exploration: bool
    min_confidence: float
    research_ttl_hours: int
    growth_challenge_enabled: bool
    growth_target_balance: float
    growth_challenge_days: int
    data_dir: Path
    context_file: Path | None
    magic: int
    log_level: str
    llm_provider: str
    llm_model: str
    llm_fast_model: str
    llm_base_url: str
    llm_api_key: str
    llm_timeout_seconds: int
    llm_context_tokens: int
    llm_max_output_tokens: int
    llm_thinking: bool
    llm_max_tool_rounds: int
    llm_max_specialist_calls: int
    cognitive_window_bars: int
    cognitive_research_bars: int
    web_access: bool
    web_timeout_seconds: int
    web_max_searches: int
    web_max_pages: int
    freedom: str = "guarded"
    focus_max_symbols: int = 3
    llm_keep_alive: str = "60m"

    @property
    def freedom_absolute(self) -> bool:
        return self.freedom == "absolute"

    @property
    def all_symbols(self) -> bool:
        return tuple(item.upper() for item in self.symbols) == ("ALL",)

    @property
    def scoreboard_file(self) -> Path:
        return self.data_dir / "scoreboard.json"

    @property
    def database_path(self) -> Path:
        return self.data_dir / "memory.sqlite3"

    @property
    def arm_file(self) -> Path:
        return self.data_dir / "DEMO_ARMED"

    @property
    def kill_file(self) -> Path:
        return self.data_dir / "KILL_SWITCH"

    @property
    def pid_file(self) -> Path:
        return self.data_dir / "runner.pid"

    @property
    def heartbeat_file(self) -> Path:
        return self.data_dir / "heartbeat.json"

    @property
    def stop_file(self) -> Path:
        return self.data_dir / "STOP_REQUEST"

    @classmethod
    def from_env(cls) -> "Settings":
        service_root = Path(__file__).resolve().parents[1]
        data_raw = os.getenv("ATL_DATA_DIR", str(service_root / "data"))
        context_raw = os.getenv("ATL_CONTEXT_FILE", "").strip()
        login_raw = os.getenv("ATL_EXPECTED_LOGIN", "").strip()
        llm_provider = os.getenv("ATL_LLM_PROVIDER", "ollama").strip().lower()
        default_model = "qwen3.5:9b" if llm_provider == "ollama" else "deepseek-flash"
        symbols = tuple(
            item.strip()
            for item in os.getenv("ATL_SYMBOLS", "").split(",")
            if item.strip()
        )
        settings = cls(
            mode=ExecutionMode(os.getenv("ATL_MODE", "research").strip().lower()),
            terminal_path=Path(
                os.getenv(
                    "ATL_TERMINAL_PATH",
                    r"C:\Program Files\MetaTrader 5\terminal64.exe",
                )
            ),
            expected_login=int(login_raw) if login_raw else None,
            expected_server=os.getenv("ATL_EXPECTED_SERVER", "Weltrade-Demo").strip(),
            symbols=symbols,
            timeframe=os.getenv("ATL_TIMEFRAME", "M15").strip().upper(),
            lookback_bars=_int("ATL_LOOKBACK_BARS", 3000),
            cycle_seconds=_int("ATL_CYCLE_SECONDS", 30),
            paper_balance=_float("ATL_PAPER_BALANCE", 200.0),
            risk_pct=_float("ATL_RISK_PCT", 0.25),
            exploration_risk_pct=_float("ATL_EXPLORATION_RISK_PCT", 0.05),
            max_daily_loss_pct=_float("ATL_MAX_DAILY_LOSS_PCT", 2.0),
            max_drawdown_pct=_float("ATL_MAX_DRAWDOWN_PCT", 8.0),
            max_open_risk_pct=_float("ATL_MAX_OPEN_RISK_PCT", 1.0),
            max_positions=_int("ATL_MAX_POSITIONS", 2),
            max_positions_per_cluster=_int("ATL_MAX_POSITIONS_PER_CLUSTER", 1),
            max_spread_bps=_float("ATL_MAX_SPREAD_BPS", 20.0),
            require_clean_account=_bool("ATL_REQUIRE_CLEAN_ACCOUNT", True),
            allow_exploration=_bool("ATL_ALLOW_EXPLORATION", True),
            min_confidence=_float("ATL_MIN_CONFIDENCE", 0.55),
            research_ttl_hours=_int("ATL_RESEARCH_TTL_HOURS", 24),
            growth_challenge_enabled=_bool(
                "ATL_GROWTH_CHALLENGE_ENABLED", True
            ),
            growth_target_balance=_float("ATL_GROWTH_TARGET_BALANCE", 2000.0),
            growth_challenge_days=_int("ATL_GROWTH_CHALLENGE_DAYS", 7),
            data_dir=Path(data_raw).expanduser().resolve(),
            context_file=Path(context_raw).expanduser().resolve() if context_raw else None,
            magic=_int("ATL_MAGIC", 26081001),
            log_level=os.getenv("ATL_LOG_LEVEL", "INFO").strip().upper(),
            llm_provider=llm_provider,
            llm_model=os.getenv("ATL_LLM_MODEL", default_model).strip(),
            llm_fast_model=os.getenv(
                "ATL_LLM_FAST_MODEL",
                "qwen3.5:4b" if llm_provider == "ollama" else default_model,
            ).strip(),
            llm_base_url=os.getenv(
                "ATL_LLM_BASE_URL", "http://127.0.0.1:11434"
            ).strip().rstrip("/"),
            llm_api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
            llm_timeout_seconds=_int("ATL_LLM_TIMEOUT_SECONDS", 600),
            llm_context_tokens=_int("ATL_LLM_CONTEXT_TOKENS", 4_096),
            llm_max_output_tokens=_int("ATL_LLM_MAX_OUTPUT_TOKENS", 256),
            llm_thinking=_bool("ATL_LLM_THINKING", False),
            llm_max_tool_rounds=_int("ATL_LLM_MAX_TOOL_ROUNDS", 8),
            llm_max_specialist_calls=_int("ATL_LLM_MAX_SPECIALIST_CALLS", 4),
            cognitive_window_bars=_int("ATL_COGNITIVE_WINDOW_BARS", 48),
            cognitive_research_bars=_int("ATL_COGNITIVE_RESEARCH_BARS", 3000),
            web_access=_bool("ATL_WEB_ACCESS", True),
            web_timeout_seconds=_int("ATL_WEB_TIMEOUT_SECONDS", 20),
            web_max_searches=_int("ATL_WEB_MAX_SEARCHES", 3),
            web_max_pages=_int("ATL_WEB_MAX_PAGES", 4),
            freedom=os.getenv("ATL_FREEDOM", "guarded").strip().lower(),
            focus_max_symbols=_int("ATL_FOCUS_MAX_SYMBOLS", 3),
            llm_keep_alive=os.getenv("ATL_LLM_KEEP_ALIVE", "60m").strip() or "60m",
        )
        settings.validate()
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        return settings

    def validate(self) -> None:
        if self.timeframe not in {"M1", "M5", "M15", "M30", "H1", "H4"}:
            raise ValueError(f"Unsupported ATL_TIMEFRAME: {self.timeframe}")
        if self.lookback_bars < 400:
            raise ValueError("ATL_LOOKBACK_BARS must be at least 400")
        if self.paper_balance <= 0:
            raise ValueError("ATL_PAPER_BALANCE must be positive")
        if not 0 < self.risk_pct <= 1.0:
            raise ValueError("ATL_RISK_PCT must be in (0, 1.0]")
        if not 0 < self.exploration_risk_pct <= self.risk_pct:
            raise ValueError("ATL_EXPLORATION_RISK_PCT must be in (0, ATL_RISK_PCT]")
        if not 0 < self.max_daily_loss_pct <= 5.0:
            raise ValueError("ATL_MAX_DAILY_LOSS_PCT must be in (0, 5.0]")
        if not 0 < self.max_drawdown_pct <= 15.0:
            raise ValueError("ATL_MAX_DRAWDOWN_PCT must be in (0, 15.0]")
        if not 0 < self.max_open_risk_pct <= 3.0:
            raise ValueError("ATL_MAX_OPEN_RISK_PCT must be in (0, 3.0]")
        if self.max_positions < 1 or self.max_positions > 10:
            raise ValueError("ATL_MAX_POSITIONS must be between 1 and 10")
        if not 1 <= self.max_positions_per_cluster <= self.max_positions:
            raise ValueError(
                "ATL_MAX_POSITIONS_PER_CLUSTER must be between 1 and ATL_MAX_POSITIONS"
            )
        if not 0 < self.max_spread_bps <= 100:
            raise ValueError("ATL_MAX_SPREAD_BPS must be in (0, 100]")
        if self.growth_target_balance <= 0:
            raise ValueError("ATL_GROWTH_TARGET_BALANCE must be positive")
        if not 1 <= self.growth_challenge_days <= 365:
            raise ValueError("ATL_GROWTH_CHALLENGE_DAYS must be between 1 and 365")
        if self.mode is ExecutionMode.DEMO_AUTO and self.expected_login is None:
            raise ValueError("ATL_EXPECTED_LOGIN is mandatory in demo_auto mode")
        if self.llm_provider not in {"ollama", "deepseek"}:
            raise ValueError("ATL_LLM_PROVIDER must be ollama or deepseek")
        if not self.llm_model:
            raise ValueError("ATL_LLM_MODEL cannot be empty")
        if not self.llm_fast_model:
            raise ValueError("ATL_LLM_FAST_MODEL cannot be empty")
        if self.llm_provider == "deepseek" and not self.llm_api_key:
            raise ValueError("DEEPSEEK_API_KEY is mandatory with ATL_LLM_PROVIDER=deepseek")
        if not 30 <= self.llm_timeout_seconds <= 3600:
            raise ValueError("ATL_LLM_TIMEOUT_SECONDS must be between 30 and 3600")
        if not 4096 <= self.llm_context_tokens <= 131_072:
            raise ValueError("ATL_LLM_CONTEXT_TOKENS must be between 4096 and 131072")
        if not 256 <= self.llm_max_output_tokens <= 8192:
            raise ValueError("ATL_LLM_MAX_OUTPUT_TOKENS must be between 256 and 8192")
        if not 2 <= self.llm_max_tool_rounds <= 30:
            raise ValueError("ATL_LLM_MAX_TOOL_ROUNDS must be between 2 and 30")
        if not 0 <= self.llm_max_specialist_calls <= 8:
            raise ValueError("ATL_LLM_MAX_SPECIALIST_CALLS must be between 0 and 8")
        if not 40 <= self.cognitive_window_bars <= 500:
            raise ValueError("ATL_COGNITIVE_WINDOW_BARS must be between 40 and 500")
        if not 400 <= self.cognitive_research_bars <= 20_000:
            raise ValueError("ATL_COGNITIVE_RESEARCH_BARS must be between 400 and 20000")
        if not 5 <= self.web_timeout_seconds <= 60:
            raise ValueError("ATL_WEB_TIMEOUT_SECONDS must be between 5 and 60")
        if not 0 <= self.web_max_searches <= 10:
            raise ValueError("ATL_WEB_MAX_SEARCHES must be between 0 and 10")
        if self.freedom not in {"guarded", "absolute"}:
            raise ValueError("ATL_FREEDOM must be guarded or absolute")
        if not 1 <= self.focus_max_symbols <= 10:
            raise ValueError("ATL_FOCUS_MAX_SYMBOLS must be between 1 and 10")
        if not 0 <= self.web_max_pages <= 12:
            raise ValueError("ATL_WEB_MAX_PAGES must be between 0 and 12")
