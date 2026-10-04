from __future__ import annotations

import logging
import os
import time
from typing import Any

from .brain import BrainResult, CognitiveBrain, CognitiveWorkspace
from .config import ExecutionMode, Settings
from .domain import Direction, utc_now
from .engine import _atomic_json, _process_is_running
from .execution import MT5DemoBroker, PaperBroker
from .freedom import (
    FreeTrader,
    choose_focus,
    deliberate_free,
    market_table,
    tradable_symbols,
)
from .llm import LanguageModel, model_from_settings
from .market import MT5Session
from .memory import MemoryStore
from .reflection import PostTradeReflector
from .risk import CognitiveRiskContext, CognitiveRiskSupervisor, paper_account
from .scoreboard import scoreboard_from_session


log = logging.getLogger("ai_trading_lab.cognitive_engine")


class CognitiveTradingEngine:
    def __init__(
        self,
        settings: Settings,
        memory: MemoryStore | None = None,
        model: LanguageModel | None = None,
        fast_model: LanguageModel | None = None,
    ) -> None:
        self.settings = settings
        self.memory = memory or MemoryStore(settings.database_path)
        self.model = model or model_from_settings(settings)
        self.fast_model = fast_model or (
            model
            if model is not None
            else model_from_settings(settings, settings.llm_fast_model)
        )
        self.brain = CognitiveBrain(
            settings, self.model, self.memory, self.fast_model
        )
        self.risk = CognitiveRiskSupervisor(settings, self.memory)
        self.reflector = PostTradeReflector(self.fast_model, self.memory)
        self.last_objective: dict[str, Any] | None = None
        self.recent_focus: list[str] = []
        self.next_focus = ""

    def model_status(self) -> dict[str, Any]:
        return self.model.health()

    def _require_model(self) -> None:
        for role, candidate in (
            ("supervisor", self.model),
            ("fast", self.fast_model),
        ):
            health = candidate.health()
            if not health.get("reachable"):
                raise RuntimeError(f"{role} model is unreachable: {health}")
            if not health.get("model_available"):
                raise RuntimeError(f"{role} model is not installed: {health}")

    def run_once(self) -> list[dict[str, Any]]:
        if not self.settings.symbols:
            raise ValueError("ATL_SYMBOLS is empty")
        self._require_model()
        if self.settings.freedom_absolute:
            return self._run_free_cycle()
        results: list[dict[str, Any]] = []
        with MT5Session(
            self.settings.terminal_path,
            expected_login=self.settings.expected_login,
            expected_server=self.settings.expected_server,
            magic=self.settings.magic,
        ) as session:
            account = session.account_snapshot()
            if self.settings.growth_challenge_enabled:
                self.last_objective = self.memory.ensure_growth_challenge(
                    mode=self.settings.mode.value,
                    start_balance=account.balance,
                    target_balance=self.settings.growth_target_balance,
                    days=self.settings.growth_challenge_days,
                    current_equity=account.equity,
                )
            else:
                self.last_objective = None
            paper_broker = PaperBroker(self.memory)
            demo_broker = MT5DemoBroker(session, self.settings, self.memory)
            if self.settings.mode is ExecutionMode.DEMO_AUTO:
                demo_broker.sync_closed_trades()
            for symbol in self.settings.symbols:
                try:
                    result = self._run_symbol(
                        session,
                        account,
                        symbol,
                        paper_broker,
                        demo_broker,
                        self.last_objective,
                    )
                except Exception as exc:
                    self.memory.event(
                        "cognitive_cycle_error",
                        f"{symbol}: {type(exc).__name__}: {exc}",
                        level="ERROR",
                    )
                    result = {
                        "symbol": symbol,
                        "decision": "error",
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                results.append(result)
            reviews = self.reflector.review_pending()
            if reviews:
                self.memory.event(
                    "cognitive_trade_reflections",
                    f"reviewed {len(reviews)} closed trade(s)",
                    payload={"reviews": reviews},
                )
        return results

    def _write_scoreboard(self, session: MT5Session) -> None:
        try:
            board = scoreboard_from_session(session, self.settings.magic)
        except Exception as exc:
            self.memory.event("scoreboard_error", f"{type(exc).__name__}: {exc}", level="ERROR")
            return
        _atomic_json(self.settings.scoreboard_file, board)

    def _run_free_cycle(self) -> list[dict[str, Any]]:
        cfg = self.settings
        results: list[dict[str, Any]] = []
        with MT5Session(
            cfg.terminal_path,
            expected_login=cfg.expected_login,
            expected_server=cfg.expected_server,
            magic=cfg.magic,
        ) as session:
            self.last_objective = None
            demo_broker = MT5DemoBroker(session, cfg, self.memory)
            if cfg.mode is ExecutionMode.DEMO_AUTO:
                demo_broker.sync_closed_trades()
            self._write_scoreboard(session)
            universe = (
                tradable_symbols(session) if cfg.all_symbols else list(cfg.symbols)
            )
            table = market_table(session, universe)
            held = sorted({str(item.symbol) for item in session.own_positions()})
            if not table and not held:
                return [{"decision": "all_markets_closed", "universe": len(universe)}]
            focus, how = choose_focus(
                self.fast_model,
                table,
                limit=cfg.focus_max_symbols,
                held=held,
                recent=self.recent_focus,
                next_focus=self.next_focus,
            )
            self.memory.event(
                "free_focus",
                f"{how}: {', '.join(focus)}",
                payload={"focus": focus, "how": how, "open_markets": len(table)},
            )
            for symbol in focus:
                try:
                    result = self._run_free_symbol(session, demo_broker, symbol)
                except Exception as exc:
                    self.memory.event(
                        "cognitive_cycle_error",
                        f"{symbol}: {type(exc).__name__}: {exc}",
                        level="ERROR",
                    )
                    result = {
                        "symbol": symbol,
                        "decision": "error",
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                result["focus_by"] = how
                results.append(result)
                self.recent_focus.append(symbol)
                self.recent_focus = self.recent_focus[-20:]
            if cfg.mode is ExecutionMode.DEMO_AUTO:
                demo_broker.sync_closed_trades()
            self._write_scoreboard(session)
            reviews = self.reflector.review_pending()
            if reviews:
                self.memory.event(
                    "cognitive_trade_reflections",
                    f"reviewed {len(reviews)} closed trade(s)",
                    payload={"reviews": reviews},
                )
        return results

    def _run_free_symbol(
        self, session: MT5Session, demo_broker: MT5DemoBroker, symbol: str
    ) -> dict[str, Any]:
        cfg = self.settings
        bars = session.bars(symbol, cfg.timeframe, cfg.cognitive_research_bars)
        bid, ask = session.tick(symbol)
        spec = session.symbol_spec(symbol)
        account = session.account_snapshot()
        workspace = CognitiveWorkspace(
            settings=cfg,
            model=self.fast_model,
            memory=self.memory,
            session=session,
            symbol=symbol,
            bars=bars,
            bid=bid,
            ask=ask,
            spec=spec,
            account=account,
            objective_state=None,
        )
        trader = FreeTrader(session, cfg, self.memory, demo_broker)
        free = deliberate_free(
            settings=cfg,
            model=self.model,
            workspace=workspace,
            trader=trader,
            memory=self.memory,
            symbol=symbol,
        )
        if free.next_focus:
            self.next_focus = free.next_focus
        opened = [a for a in free.actions if a["action"] == "open" and a.get("accepted")]
        decision = (
            "traded"
            if any(a.get("accepted") for a in free.actions)
            else "acted_rejected"
            if free.actions
            else "model_error"
            if free.model_error
            else "no_trade"
        )
        result = {
            "symbol": symbol,
            "bar_time": bars[-1].time.isoformat(),
            "decision": decision,
            "actions": list(free.actions),
            "summary": free.summary[:600],
            "next_focus": free.next_focus[:300],
            "finished_cleanly": free.finished,
            "rounds": free.run.rounds,
        }
        transcript = list(free.run.transcript)
        transcript.append(
            {"specialist_reports": free.specialist_reports, "resolution": result}
        )
        self.memory.save_cognitive_run(
            run_id=free.run_id,
            symbol=symbol,
            timeframe=cfg.timeframe,
            bar_time=bars[-1].time,
            provider=self.model.provider,
            model=self.model.model,
            outcome=decision,
            hypothesis_id=None,
            confidence=float(opened[0].get("confidence", 0.0)) if opened else 0.0,
            summary=free.summary or "no summary",
            transcript=transcript,
        )
        return result

    def _run_symbol(
        self,
        session: MT5Session,
        account: Any,
        symbol: str,
        paper_broker: PaperBroker,
        demo_broker: MT5DemoBroker,
        objective_state: dict[str, Any] | None,
    ) -> dict[str, Any]:
        cfg = self.settings
        bars = session.bars(symbol, cfg.timeframe, cfg.cognitive_research_bars)
        bid, ask = session.tick(symbol)
        spec = session.symbol_spec(symbol)
        if cfg.mode is ExecutionMode.PAPER:
            paper_broker.process_bar(symbol, bars[-1])
        if not session.market_is_open(symbol):
            return {
                "symbol": symbol,
                "bar_time": bars[-1].time.isoformat(),
                "decision": "market_closed_waiting",
            }
        if self.memory.has_cognitive_run(symbol, cfg.timeframe, bars[-1].time):
            return {
                "symbol": symbol,
                "bar_time": bars[-1].time.isoformat(),
                "decision": "already_processed",
            }

        brain = self.brain.deliberate(
            session=session,
            symbol=symbol,
            bars=bars,
            bid=bid,
            ask=ask,
            spec=spec,
            account=account,
            objective_state=objective_state,
        )
        result = self._resolve_decision(
            session=session,
            symbol=symbol,
            bars=bars,
            bid=bid,
            ask=ask,
            spec=spec,
            account=account,
            brain=brain,
            paper_broker=paper_broker,
            demo_broker=demo_broker,
        )
        transcript = list(brain.run.transcript)
        transcript.append(
            {
                "specialist_reports": brain.specialist_reports,
                "experiments": [item.to_dict() for item in brain.experiments],
                "resolution": result,
            }
        )
        intent = brain.trade
        self.memory.save_cognitive_run(
            run_id=brain.run_id,
            symbol=symbol,
            timeframe=cfg.timeframe,
            bar_time=bars[-1].time,
            provider=self.model.provider,
            model=self.model.model,
            outcome=str(result["decision"]),
            hypothesis_id=intent.hypothesis_id if intent else None,
            confidence=intent.confidence if intent else 0.0,
            summary=(
                intent.thesis
                if intent
                else brain.abstention.reason
                if brain.abstention
                else brain.run.final_text
            ),
            transcript=transcript,
        )
        return result

    def _resolve_decision(
        self,
        *,
        session: MT5Session,
        symbol: str,
        bars: list[Any],
        bid: float,
        ask: float,
        spec: Any,
        account: Any,
        brain: BrainResult,
        paper_broker: PaperBroker,
        demo_broker: MT5DemoBroker,
    ) -> dict[str, Any]:
        cfg = self.settings
        if brain.trade is None:
            abstention = brain.abstention
            return {
                "symbol": symbol,
                "bar_time": bars[-1].time.isoformat(),
                "decision": "abstain",
                "reason": abstention.reason if abstention else "no valid decision",
                "next_research": abstention.next_research if abstention else "",
            }
        intent = brain.trade
        experiment = next(
            (
                item
                for item in brain.experiments
                if item.hypothesis_id == intent.hypothesis_id
            ),
            None,
        )
        if experiment is None:
            return {
                "symbol": symbol,
                "decision": "blocked",
                "reason": "tested_hypothesis_missing",
            }
        if not session.market_is_open(symbol):
            return {
                "symbol": symbol,
                "bar_time": bars[-1].time.isoformat(),
                "decision": "blocked",
                "reason": "market_closed",
                "hypothesis_id": intent.hypothesis_id,
            }
        if cfg.mode is ExecutionMode.RESEARCH:
            return {
                "symbol": symbol,
                "bar_time": bars[-1].time.isoformat(),
                "decision": "research_only",
                "direction": intent.direction,
                "confidence": intent.confidence,
                "hypothesis_id": intent.hypothesis_id,
                "evidence_verdict": experiment.verdict.value,
            }

        # Deliberation can take tens of seconds. Refresh the executable quote
        # before validating price geometry, sizing risk, or sending an order.
        live_bid, live_ask = session.tick(symbol)
        if cfg.mode is ExecutionMode.PAPER:
            risk_account = paper_account(
                cfg.paper_balance, self.memory.realized_pnl_total("paper")
            )
            own_positions = len(self.memory.open_trades("paper"))
        else:
            risk_account = session.account_snapshot()
            own_positions = len(session.own_positions()) + len(session.own_orders())
        direction = Direction.LONG if intent.direction == "buy" else Direction.SHORT
        entry = live_ask if direction is Direction.LONG else live_bid
        loss_per_lot = session.loss_for_one_lot(
            symbol, direction, entry, intent.stop_loss
        )
        guard = self.risk.evaluate(
            CognitiveRiskContext(
                mode=cfg.mode.value,
                account=risk_account,
                symbol=symbol,
                timeframe=cfg.timeframe,
                bar_time=bars[-1].time,
                bid=live_bid,
                ask=live_ask,
                spec=spec,
                intent=intent,
                verdict=experiment.verdict,
                loss_per_lot=loss_per_lot,
                own_positions=own_positions,
            )
        )
        if not guard.approved or guard.plan is None:
            return {
                "symbol": symbol,
                "bar_time": bars[-1].time.isoformat(),
                "decision": "blocked",
                "reason": guard.reason,
                "hypothesis_id": intent.hypothesis_id,
                "evidence_verdict": experiment.verdict.value,
            }
        broker = paper_broker if cfg.mode is ExecutionMode.PAPER else demo_broker
        receipt = broker.place(guard.plan)
        return {
            "symbol": symbol,
            "bar_time": bars[-1].time.isoformat(),
            "decision": "executed" if receipt.accepted else "execution_rejected",
            "mode": receipt.mode,
            "direction": intent.direction,
            "confidence": intent.confidence,
            "hypothesis_id": intent.hypothesis_id,
            "evidence_verdict": experiment.verdict.value,
            "volume": guard.plan.volume,
            "risk_pct": guard.plan.risk_pct,
            "ticket": receipt.ticket,
            "message": receipt.message,
        }

    def run_forever(self) -> None:
        pid = os.getpid()
        if self.settings.pid_file.exists():
            try:
                existing = int(
                    self.settings.pid_file.read_text(encoding="ascii").strip()
                )
            except (OSError, ValueError):
                existing = 0
            if existing not in {0, pid} and _process_is_running(existing):
                raise RuntimeError(
                    f"Cognitive Trading Lab is already running as PID {existing}"
                )
        self.settings.pid_file.write_text(f"{pid}\n", encoding="ascii")
        self.settings.stop_file.unlink(missing_ok=True)
        try:
            while not self.settings.stop_file.exists():
                started = time.monotonic()
                min_wait = 1.0
                try:
                    results = self.run_once()
                except Exception as exc:
                    # A transient failure (MT5 disconnect, model restart) must not
                    # end an unattended run; record it and retry after a pause.
                    self.memory.event(
                        "cycle_failed",
                        f"{type(exc).__name__}: {exc}",
                        level="ERROR",
                    )
                    results = [
                        {"decision": "cycle_error", "error": f"{type(exc).__name__}: {exc}"}
                    ]
                    min_wait = 60.0
                _atomic_json(
                    self.settings.heartbeat_file,
                    {
                        "pid": pid,
                        "timestamp": utc_now().isoformat(),
                        "engine": "cognitive",
                        "provider": self.model.provider,
                        "model": self.model.model,
                        "fast_model": self.fast_model.model,
                        "mode": self.settings.mode.value,
                        "symbols": list(self.settings.symbols),
                        "results": results,
                        "growth_objective": self.last_objective,
                    },
                )
                elapsed = time.monotonic() - started
                deadline = time.monotonic() + max(
                    min_wait, self.settings.cycle_seconds - elapsed
                )
                while (
                    time.monotonic() < deadline
                    and not self.settings.stop_file.exists()
                ):
                    time.sleep(max(0.0, min(1.0, deadline - time.monotonic())))
        finally:
            try:
                current = int(
                    self.settings.pid_file.read_text(encoding="ascii").strip()
                )
                if current == pid:
                    self.settings.pid_file.unlink(missing_ok=True)
            except (OSError, ValueError):
                pass
            self.settings.stop_file.unlink(missing_ok=True)
