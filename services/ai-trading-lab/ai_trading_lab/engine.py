from __future__ import annotations

from dataclasses import asdict
from datetime import timedelta
import json
import logging
import os
from pathlib import Path
import time
from typing import Any

from .agents import (
    DecisionAgent,
    FundamentalAgent,
    MemoryAgent,
    MicrostructureAgent,
    RegimeAgent,
    TechnicalAgent,
)
from .config import ExecutionMode, Settings
from .domain import Direction, ResearchReport, ResearchVerdict, utc_now
from .execution import MT5DemoBroker, PaperBroker
from .market import MT5Session
from .memory import MemoryStore
from .research import ResearchAgent
from .risk import RiskAgent, RiskContext, paper_account


log = logging.getLogger("ai_trading_lab.engine")


def _process_is_running(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        ctypes.windll.kernel32.CloseHandle(handle)
        return True
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, sort_keys=True, default=str) + "\n", encoding="utf-8"
    )
    os.replace(temporary, path)


class TradingEngine:
    def __init__(self, settings: Settings, memory: MemoryStore | None = None) -> None:
        self.settings = settings
        self.memory = memory or MemoryStore(settings.database_path)
        self.research_agent = ResearchAgent()
        self.regime_agent = RegimeAgent()
        self.technical_agent = TechnicalAgent()
        self.microstructure_agent = MicrostructureAgent()
        self.fundamental_agent = FundamentalAgent(settings.context_file)
        self.memory_agent = MemoryAgent(self.memory)
        self.decision_agent = DecisionAgent()
        self.risk_agent = RiskAgent(settings, self.memory)

    def _research(
        self, session: MT5Session, symbol: str, bars: list[Any], force: bool = False
    ) -> ResearchReport:
        latest = self.memory.latest_research(symbol, self.settings.timeframe)
        fresh_after = utc_now() - timedelta(hours=self.settings.research_ttl_hours)
        if latest and latest.created_at >= fresh_after and not force:
            return latest
        spec = session.symbol_spec(symbol)
        report = self.research_agent.run(
            symbol, self.settings.timeframe, bars, spec
        )
        self.memory.save_research(report)
        self.memory.event(
            "research_completed",
            f"{symbol} verdict={report.verdict.value}",
            payload={
                "candidates": report.candidates_tested,
                "best": report.best.hypothesis.id if report.best else None,
            },
        )
        return report

    def run_research(self, symbols: tuple[str, ...], force: bool = True) -> list[dict[str, Any]]:
        output: list[dict[str, Any]] = []
        with MT5Session(
            self.settings.terminal_path,
            expected_login=self.settings.expected_login,
            expected_server=self.settings.expected_server,
            magic=self.settings.magic,
        ) as session:
            for symbol in symbols:
                bars = session.bars(
                    symbol, self.settings.timeframe, self.settings.lookback_bars
                )
                report = self._research(session, symbol, bars, force=force)
                output.append(report.to_dict())
        return output

    def run_once(self, *, force_research: bool = False) -> list[dict[str, Any]]:
        if not self.settings.symbols:
            raise ValueError("ATL_SYMBOLS is empty")
        results: list[dict[str, Any]] = []
        with MT5Session(
            self.settings.terminal_path,
            expected_login=self.settings.expected_login,
            expected_server=self.settings.expected_server,
            magic=self.settings.magic,
        ) as session:
            paper_broker = PaperBroker(self.memory)
            demo_broker = MT5DemoBroker(session, self.settings, self.memory)
            if self.settings.mode is ExecutionMode.DEMO_AUTO:
                synced = demo_broker.sync_closed_trades()
                if synced:
                    log.info("Synchronized %s closed MT5 trade(s)", synced)

            for symbol in self.settings.symbols:
                try:
                    result = self._run_symbol(
                        session,
                        symbol,
                        paper_broker,
                        demo_broker,
                        force_research=force_research,
                    )
                except Exception as exc:  # keep other symbols alive
                    self.memory.event(
                        "symbol_cycle_error",
                        f"{symbol}: {type(exc).__name__}: {exc}",
                        level="ERROR",
                    )
                    result = {
                        "symbol": symbol,
                        "decision": "error",
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                results.append(result)
        return results

    def _run_symbol(
        self,
        session: MT5Session,
        symbol: str,
        paper_broker: PaperBroker,
        demo_broker: MT5DemoBroker,
        *,
        force_research: bool,
    ) -> dict[str, Any]:
        cfg = self.settings
        bars = session.bars(symbol, cfg.timeframe, cfg.lookback_bars)
        bid, ask = session.tick(symbol)
        spec = session.symbol_spec(symbol)

        if cfg.mode is ExecutionMode.PAPER:
            paper_broker.process_bar(symbol, bars[-1])

        if self.memory.has_cycle(symbol, cfg.timeframe, bars[-1].time):
            return {
                "symbol": symbol,
                "bar_time": bars[-1].time.isoformat(),
                "decision": "already_processed",
            }

        report = self._research(session, symbol, bars, force=force_research)
        snapshot, regime_opinion = self.regime_agent.analyze(
            symbol, cfg.timeframe, bars, bid, ask
        )
        if not session.market_is_open(symbol):
            self._save_cycle(
                snapshot,
                report.best.hypothesis.id if report.best else None,
                "market_closed",
                0.0,
                {"research": report.to_dict(), "regime": asdict(regime_opinion)},
            )
            return {
                "symbol": symbol,
                "bar_time": snapshot.bar_time.isoformat(),
                "decision": "market_closed",
            }
        if report.best is None or report.verdict is ResearchVerdict.REJECTED:
            decision = "research_rejected"
            self._save_cycle(
                snapshot,
                None,
                decision,
                0.0,
                {"research": report.to_dict(), "regime": asdict(regime_opinion)},
            )
            return {
                "symbol": symbol,
                "bar_time": snapshot.bar_time.isoformat(),
                "decision": decision,
                "research_verdict": report.verdict.value,
            }

        hypothesis = report.best.hypothesis
        signal, technical_opinion = self.technical_agent.analyze(hypothesis, bars)
        micro_opinion = self.microstructure_agent.analyze(bars, bid, ask)
        fundamental_opinion = self.fundamental_agent.analyze(symbol)
        memory_opinion = self.memory_agent.analyze(hypothesis.id, snapshot.regime)
        opinions = (
            regime_opinion,
            technical_opinion,
            micro_opinion,
            fundamental_opinion,
            memory_opinion,
        )
        decision = self.decision_agent.decide(
            hypothesis, snapshot, signal, opinions
        )
        payload = {
            "research": report.best.to_dict(),
            "snapshot": asdict(snapshot),
            "signal": asdict(signal),
            "opinions": [asdict(item) for item in decision.opinions],
            "decision_rationale": decision.rationale,
        }

        if decision.direction is Direction.FLAT:
            self._save_cycle(snapshot, hypothesis.id, "no_setup", 0.0, payload)
            return {
                "symbol": symbol,
                "bar_time": snapshot.bar_time.isoformat(),
                "decision": "no_setup",
                "hypothesis": hypothesis.id,
                "regime": snapshot.regime.value,
            }
        if cfg.mode is ExecutionMode.RESEARCH:
            self._save_cycle(
                snapshot, hypothesis.id, "research_only", decision.confidence, payload
            )
            return {
                "symbol": symbol,
                "bar_time": snapshot.bar_time.isoformat(),
                "decision": "research_only",
                "direction": decision.direction.name,
                "confidence": decision.confidence,
            }

        if cfg.mode is ExecutionMode.PAPER:
            account = paper_account(
                cfg.paper_balance, self.memory.realized_pnl_total("paper")
            )
            own_positions = len(self.memory.open_trades("paper"))
        else:
            account = session.account_snapshot()
            own_positions = len(session.own_positions()) + len(session.own_orders())

        same_symbol_open = any(
            row["symbol"] == symbol
            for row in self.memory.open_trades(cfg.mode.value)
        )
        if same_symbol_open:
            self._save_cycle(
                snapshot,
                hypothesis.id,
                "symbol_position_exists",
                decision.confidence,
                payload,
            )
            return {
                "symbol": symbol,
                "bar_time": snapshot.bar_time.isoformat(),
                "decision": "symbol_position_exists",
            }

        entry = ask if decision.direction is Direction.LONG else bid
        stop_distance = snapshot.atr * signal.stop_atr
        provisional_stop = (
            entry - stop_distance
            if decision.direction is Direction.LONG
            else entry + stop_distance
        )
        loss_per_lot = session.loss_for_one_lot(
            symbol, decision.direction, entry, provisional_stop
        )
        guard = self.risk_agent.evaluate(
            RiskContext(
                mode=cfg.mode.value,
                account=account,
                snapshot=snapshot,
                spec=spec,
                signal=signal,
                hypothesis_id=hypothesis.id,
                confidence=decision.confidence,
                verdict=report.verdict,
                loss_per_lot=loss_per_lot,
                own_positions=own_positions,
            )
        )
        if not guard.approved or guard.plan is None:
            payload["guard"] = guard.reason
            self._save_cycle(
                snapshot,
                hypothesis.id,
                f"blocked:{guard.reason}",
                decision.confidence,
                payload,
            )
            return {
                "symbol": symbol,
                "bar_time": snapshot.bar_time.isoformat(),
                "decision": "blocked",
                "reason": guard.reason,
                "confidence": decision.confidence,
            }

        broker = paper_broker if cfg.mode is ExecutionMode.PAPER else demo_broker
        receipt = broker.place(guard.plan)
        payload["plan"] = asdict(guard.plan)
        payload["receipt"] = asdict(receipt)
        cycle_decision = "executed" if receipt.accepted else "execution_rejected"
        self._save_cycle(
            snapshot,
            hypothesis.id,
            cycle_decision,
            decision.confidence,
            payload,
        )
        return {
            "symbol": symbol,
            "bar_time": snapshot.bar_time.isoformat(),
            "decision": cycle_decision,
            "mode": receipt.mode,
            "direction": guard.plan.direction.name,
            "confidence": decision.confidence,
            "volume": guard.plan.volume,
            "risk_pct": guard.plan.risk_pct,
            "ticket": receipt.ticket,
            "message": receipt.message,
        }

    def _save_cycle(
        self,
        snapshot: Any,
        hypothesis_id: str | None,
        decision: str,
        confidence: float,
        payload: dict[str, Any],
    ) -> None:
        self.memory.save_cycle(
            symbol=snapshot.symbol,
            timeframe=snapshot.timeframe,
            bar_time=snapshot.bar_time,
            hypothesis_id=hypothesis_id,
            regime=snapshot.regime.value,
            decision=decision,
            confidence=confidence,
            payload=payload,
        )

    def run_forever(self) -> None:
        pid = os.getpid()
        if self.settings.pid_file.exists():
            try:
                existing_pid = int(
                    self.settings.pid_file.read_text(encoding="ascii").strip()
                )
            except (OSError, ValueError):
                existing_pid = 0
            if existing_pid not in {0, pid} and _process_is_running(existing_pid):
                raise RuntimeError(
                    f"AI Trading Lab is already running as PID {existing_pid}"
                )
        self.settings.pid_file.write_text(f"{pid}\n", encoding="ascii")
        self.settings.stop_file.unlink(missing_ok=True)
        log.info(
            "AI Trading Lab started mode=%s symbols=%s timeframe=%s",
            self.settings.mode.value,
            ",".join(self.settings.symbols),
            self.settings.timeframe,
        )
        try:
            while not self.settings.stop_file.exists():
                started = time.monotonic()
                results = self.run_once()
                for result in results:
                    log.info("cycle=%s", result)
                _atomic_json(
                    self.settings.heartbeat_file,
                    {
                        "pid": pid,
                        "timestamp": utc_now().isoformat(),
                        "mode": self.settings.mode.value,
                        "symbols": list(self.settings.symbols),
                        "results": results,
                    },
                )
                elapsed = time.monotonic() - started
                remaining = max(1.0, self.settings.cycle_seconds - elapsed)
                deadline = time.monotonic() + remaining
                while (
                    time.monotonic() < deadline
                    and not self.settings.stop_file.exists()
                ):
                    time.sleep(min(1.0, deadline - time.monotonic()))
        finally:
            try:
                current_pid = int(
                    self.settings.pid_file.read_text(encoding="ascii").strip()
                )
                if current_pid == pid:
                    self.settings.pid_file.unlink(missing_ok=True)
            except (OSError, ValueError):
                pass
            self.settings.stop_file.unlink(missing_ok=True)
