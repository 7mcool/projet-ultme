from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path
import sys
from typing import Any

from .config import ExecutionMode, Settings
from .cognitive import AgentLoop, CognitiveTool, ToolRegistry, ToolResult
from .cognitive_engine import CognitiveTradingEngine
from .engine import TradingEngine, _process_is_running
from .llm import model_from_settings
from .market import MT5Session
from .memory import MemoryStore


def _load_env(path: Path | None) -> None:
    if path is None or not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def _print(value: Any) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=True, default=str))


def _settings(args: argparse.Namespace) -> Settings:
    _load_env(args.env_file)
    if getattr(args, "symbols", None):
        os.environ["ATL_SYMBOLS"] = ",".join(args.symbols)
    return Settings.from_env()


def _brain_health(settings: Settings) -> dict[str, Any]:
    return {
        "supervisor": model_from_settings(settings).health(),
        "fast_agents": model_from_settings(
            settings, settings.llm_fast_model
        ).health(),
    }


def _brain_ready(health: dict[str, Any]) -> bool:
    return all(
        isinstance(health.get(role), dict)
        and health[role].get("reachable")
        and health[role].get("model_available")
        for role in ("supervisor", "fast_agents")
    )


def _doctor(settings: Settings) -> int:
    try:
        model = _brain_health(settings)
    except Exception as exc:
        model = {
            "provider": settings.llm_provider,
            "model": settings.llm_model,
            "reachable": False,
            "model_available": False,
            "error": f"{type(exc).__name__}: {exc}",
        }
    with MT5Session(
        settings.terminal_path,
        expected_login=settings.expected_login,
        expected_server=settings.expected_server,
        magic=settings.magic,
    ) as session:
        account = session.account_snapshot()
        foreign = session.foreign_exposure()
        symbols = []
        universe = settings.symbols
        if settings.all_symbols:
            from .freedom import tradable_symbols

            universe = tuple(tradable_symbols(session))
            symbols.append({"symbol": "ALL", "ok": True, "tradable_symbols": len(universe)})
        for symbol in universe:
            try:
                spec = session.symbol_spec(symbol)
                bars = session.bars(symbol, settings.timeframe, 10)
                symbols.append(
                    {
                        "symbol": symbol,
                        "ok": True,
                        "last_closed_bar": bars[-1].time.isoformat(),
                        "volume_min": spec.volume_min,
                        "volume_step": spec.volume_step,
                    }
                )
            except Exception as exc:
                symbols.append({"symbol": symbol, "ok": False, "error": str(exc)})
        ready_reasons = []
        if not account.is_demo:
            ready_reasons.append("account_is_not_demo")
        if not account.terminal_trade_allowed:
            ready_reasons.append("terminal_autotrading_disabled")
        if not account.trade_allowed:
            ready_reasons.append("account_algorithmic_trading_disabled")
        if settings.require_clean_account and foreign:
            ready_reasons.append(f"foreign_exposure_present:{len(foreign)}")
        token_ok = False
        if settings.arm_file.exists():
            token_ok = settings.arm_file.read_text(encoding="ascii").strip() == f"DEMO_AUTO:{account.login}"
        if not token_ok:
            ready_reasons.append("demo_not_armed")
        _print(
            {
                "terminal": str(settings.terminal_path),
                "mode": settings.mode.value,
                "cognitive_model": model,
                "account": {
                    "login": account.login,
                    "server": account.server,
                    "company": account.company,
                    "is_demo": account.is_demo,
                    "balance": account.balance,
                    "equity": account.equity,
                    "currency": account.currency,
                },
                "demo_auto_ready": not ready_reasons,
                "demo_auto_blocks": ready_reasons,
                "foreign_exposure": foreign,
                "symbols": symbols,
                "kill_switch": settings.kill_file.exists(),
            }
        )
    return 0


def _arm(settings: Settings, login: int) -> int:
    with MT5Session(
        settings.terminal_path,
        expected_login=settings.expected_login,
        expected_server=settings.expected_server,
        magic=settings.magic,
    ) as session:
        account = session.account_snapshot()
        failures = []
        if login != account.login:
            failures.append("typed_login_does_not_match_terminal")
        if not account.is_demo:
            failures.append("account_is_not_demo")
        if not account.trade_allowed:
            failures.append("account_algorithmic_trading_disabled")
        if not account.terminal_trade_allowed:
            failures.append("terminal_autotrading_disabled")
        foreign = session.foreign_exposure()
        if settings.require_clean_account and foreign:
            failures.append(f"foreign_exposure_present:{len(foreign)}")
        if failures:
            _print({"armed": False, "blocks": failures})
            return 2
        settings.arm_file.write_text(f"DEMO_AUTO:{account.login}\n", encoding="ascii")
        _print({"armed": True, "login": account.login, "file": str(settings.arm_file)})
        return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-trading-lab")
    parser.add_argument(
        "--env-file",
        type=Path,
        default=Path(__file__).resolve().parents[1] / ".env",
        help="optional environment file",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="read-only MT5 and safety diagnosis")
    doctor.add_argument("--symbols", nargs="*")
    sub.add_parser("brain-doctor", help="verify the real cognitive model runtime")
    sub.add_parser("brain-smoke", help="prove that the model can select and use a tool")

    discover = sub.add_parser("discover", help="list broker symbols")
    discover.add_argument("--contains", default="")

    research = sub.add_parser(
        "research", help="run one cognitive cycle with execution forcibly disabled"
    )
    research.add_argument("--symbols", nargs="+")

    run = sub.add_parser("run", help="run the model-driven cognitive loop")
    run.add_argument("--once", action="store_true")
    run.add_argument("--symbols", nargs="*")

    legacy = sub.add_parser(
        "legacy-benchmark",
        help="explicitly run the old fixed-family statistical benchmark only",
    )
    legacy.add_argument("--symbols", nargs="+")

    sub.add_parser("status", help="show local learning memory status")
    sub.add_parser("score", help="broker-truth scoreboard of the agent's account")
    journal = sub.add_parser("journal", help="live journal of the agent's steps")
    journal.add_argument("-n", type=int, default=30)
    arm = sub.add_parser("arm-demo", help="arm direct demo execution")
    arm.add_argument("--login", type=int, required=True)
    sub.add_parser("disarm", help="disable direct demo execution")
    sub.add_parser("kill", help="activate the execution kill switch")
    sub.add_parser("resume", help="clear the kill switch")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "research":
        os.environ["ATL_MODE"] = ExecutionMode.RESEARCH.value
    settings = _settings(args)
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    if args.command == "doctor":
        return _doctor(settings)
    if args.command == "brain-doctor":
        try:
            health = _brain_health(settings)
        except Exception as exc:
            health = {
                "provider": settings.llm_provider,
                "model": settings.llm_fast_model,
                "reachable": False,
                "model_available": False,
                "error": f"{type(exc).__name__}: {exc}",
            }
        _print(health)
        return 0 if _brain_ready(health) else 2
    if args.command == "brain-smoke":
        registry = ToolRegistry()
        registry.add(
            CognitiveTool(
                "read_probe",
                "Read the protected diagnostic probe value.",
                {"type": "object", "properties": {}, "additionalProperties": False},
                lambda _: ToolResult({"probe": "COGNITIVE_TOOL_OK"}),
            )
        )
        run = AgentLoop(
            model_from_settings(settings, settings.llm_fast_model), max_rounds=3
        ).run(
            system_prompt=(
                "You are a runtime diagnostic. You must call read_probe exactly once, "
                "then report its value."
            ),
            objective="Use the tool and report the protected probe value.",
            tools=registry,
        )
        used = any(
            item.get("role") == "tool" and item.get("name") == "read_probe"
            for item in run.transcript
        )
        _print(
            {
                "model": settings.llm_model,
                "role": "fast_agents",
                "tool_called": used,
                "rounds": run.rounds,
                "final": run.final_text,
            }
        )
        return 0 if used and "COGNITIVE_TOOL_OK" in run.final_text else 2
    if args.command == "discover":
        with MT5Session(
            settings.terminal_path,
            expected_login=settings.expected_login,
            expected_server=settings.expected_server,
            magic=settings.magic,
        ) as session:
            _print(session.discover(args.contains))
        return 0
    if args.command == "research":
        _print(CognitiveTradingEngine(settings).run_once())
        return 0
    if args.command == "legacy-benchmark":
        symbols = tuple(args.symbols or settings.symbols)
        _print(TradingEngine(settings).run_research(symbols, force=True))
        return 0
    if args.command == "run":
        engine = CognitiveTradingEngine(settings)
        if args.once:
            _print(engine.run_once())
        else:
            engine.run_forever()
        return 0
    if args.command == "status":
        status = MemoryStore(settings.database_path).status()
        if settings.heartbeat_file.exists():
            try:
                runner = json.loads(
                    settings.heartbeat_file.read_text(encoding="utf-8")
                )
                pid = int(runner.get("pid", 0)) if isinstance(runner, dict) else 0
                running = pid > 0 and _process_is_running(pid)
                status["runner"] = {
                    **runner,
                    "running": running,
                    "stale": not running,
                }
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                status["runner"] = {"status": "heartbeat_unreadable"}
        else:
            status["runner"] = None
        try:
            status["cognitive_model"] = _brain_health(settings)
        except Exception as exc:
            status["cognitive_model"] = {
                "reachable": False,
                "error": f"{type(exc).__name__}: {exc}",
            }
        _print(status)
        return 0
    if args.command == "journal":
        with MemoryStore(settings.database_path).connect() as db:
            rows = db.execute(
                """
                SELECT created_at, kind, message FROM events
                WHERE kind LIKE 'free_%' OR kind IN ('cycle_failed', 'cognitive_cycle_error')
                ORDER BY id DESC LIMIT ?
                """,
                (max(1, args.n),),
            ).fetchall()
        for row in reversed(rows):
            print(f"{row['created_at'][:19]}  {row['kind']:<14} {row['message']}")
        return 0
    if args.command == "score":
        from .engine import _atomic_json
        from .scoreboard import scoreboard_from_session

        with MT5Session(
            settings.terminal_path,
            expected_login=settings.expected_login,
            expected_server=settings.expected_server,
            magic=settings.magic,
        ) as session:
            board = scoreboard_from_session(session, settings.magic)
        _atomic_json(settings.scoreboard_file, board)
        _print(board)
        return 0
    if args.command == "arm-demo":
        return _arm(settings, args.login)
    if args.command == "disarm":
        settings.arm_file.unlink(missing_ok=True)
        _print({"armed": False})
        return 0
    if args.command == "kill":
        settings.kill_file.write_text("1\n", encoding="ascii")
        _print({"kill_switch": True, "file": str(settings.kill_file)})
        return 0
    if args.command == "resume":
        settings.kill_file.unlink(missing_ok=True)
        _print({"kill_switch": False})
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
