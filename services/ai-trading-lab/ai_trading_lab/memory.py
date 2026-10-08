from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Iterator

from .domain import ResearchReport, TradePlan, utc_now


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


class MemoryStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._migrate()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _migrate(self) -> None:
        with self.connect() as db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS research_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    hypothesis_id TEXT,
                    verdict TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_research_lookup
                    ON research_runs(symbol, timeframe, created_at DESC);

                CREATE TABLE IF NOT EXISTS cycles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    bar_time TEXT NOT NULL,
                    hypothesis_id TEXT,
                    regime TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    payload TEXT NOT NULL,
                    UNIQUE(symbol, timeframe, bar_time)
                );

                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mode TEXT NOT NULL,
                    decision_id TEXT NOT NULL UNIQUE,
                    ticket TEXT,
                    symbol TEXT NOT NULL,
                    hypothesis_id TEXT NOT NULL,
                    regime TEXT NOT NULL,
                    direction INTEGER NOT NULL,
                    volume REAL NOT NULL,
                    entry REAL NOT NULL,
                    stop_loss REAL NOT NULL,
                    take_profit REAL NOT NULL,
                    risk_amount REAL NOT NULL,
                    risk_pct REAL NOT NULL,
                    opened_at TEXT NOT NULL,
                    closed_at TEXT,
                    exit_price REAL,
                    pnl REAL,
                    r_multiple REAL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_trades_status
                    ON trades(status, symbol);
                CREATE INDEX IF NOT EXISTS idx_trades_strategy
                    ON trades(hypothesis_id, regime, status);

                CREATE TABLE IF NOT EXISTS growth_challenges (
                    challenge_id TEXT PRIMARY KEY,
                    mode TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    deadline TEXT NOT NULL,
                    start_balance REAL NOT NULL,
                    target_balance REAL NOT NULL,
                    last_equity REAL NOT NULL,
                    peak_equity REAL NOT NULL,
                    status TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    level TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    message TEXT NOT NULL,
                    payload TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS cognitive_runs (
                    run_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    bar_time TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    hypothesis_id TEXT,
                    confidence REAL NOT NULL,
                    summary TEXT NOT NULL,
                    transcript TEXT NOT NULL,
                    UNIQUE(symbol, timeframe, bar_time)
                );
                CREATE INDEX IF NOT EXISTS idx_cognitive_runs_lookup
                    ON cognitive_runs(symbol, timeframe, created_at DESC);

                CREATE TABLE IF NOT EXISTS cognitive_hypotheses (
                    hypothesis_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    spec TEXT NOT NULL,
                    evidence TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_cognitive_hypotheses_lookup
                    ON cognitive_hypotheses(symbol, timeframe, updated_at DESC);

                CREATE TABLE IF NOT EXISTS cognitive_lessons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    scope TEXT NOT NULL,
                    lesson TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    evidence TEXT NOT NULL,
                    source_id TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_cognitive_lessons_lookup
                    ON cognitive_lessons(symbol, created_at DESC);

                CREATE TABLE IF NOT EXISTS cognitive_trade_reviews (
                    decision_id TEXT PRIMARY KEY,
                    reviewed_at TEXT NOT NULL,
                    lesson_ids TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    FOREIGN KEY(decision_id) REFERENCES trades(decision_id)
                );
                """
            )

    def has_cognitive_run(
        self, symbol: str, timeframe: str, bar_time: datetime
    ) -> bool:
        with self.connect() as db:
            row = db.execute(
                """
                SELECT 1 FROM cognitive_runs
                WHERE symbol = ? AND timeframe = ? AND bar_time = ?
                """,
                (symbol, timeframe, bar_time.isoformat()),
            ).fetchone()
        return row is not None

    def save_cognitive_run(
        self,
        *,
        run_id: str,
        symbol: str,
        timeframe: str,
        bar_time: datetime,
        provider: str,
        model: str,
        outcome: str,
        hypothesis_id: str | None,
        confidence: float,
        summary: str,
        transcript: list[dict[str, Any]],
    ) -> None:
        with self.connect() as db:
            db.execute(
                """
                INSERT OR REPLACE INTO cognitive_runs(
                    run_id, created_at, symbol, timeframe, bar_time, provider,
                    model, outcome, hypothesis_id, confidence, summary, transcript
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    utc_now().isoformat(),
                    symbol,
                    timeframe,
                    bar_time.isoformat(),
                    provider,
                    model,
                    outcome,
                    hypothesis_id,
                    confidence,
                    summary,
                    _json(transcript),
                ),
            )

    def save_cognitive_hypothesis(
        self,
        *,
        hypothesis_id: str,
        symbol: str,
        timeframe: str,
        verdict: str,
        spec: dict[str, Any],
        evidence: dict[str, Any],
    ) -> None:
        now = utc_now().isoformat()
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO cognitive_hypotheses(
                    hypothesis_id, created_at, updated_at, symbol, timeframe,
                    verdict, spec, evidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(hypothesis_id) DO UPDATE SET
                    updated_at = excluded.updated_at,
                    verdict = excluded.verdict,
                    evidence = excluded.evidence
                """,
                (
                    hypothesis_id,
                    now,
                    now,
                    symbol,
                    timeframe,
                    verdict,
                    _json(spec),
                    _json(evidence),
                ),
            )

    def cognitive_hypothesis(self, hypothesis_id: str) -> dict[str, Any] | None:
        with self.connect() as db:
            row = db.execute(
                "SELECT * FROM cognitive_hypotheses WHERE hypothesis_id = ?",
                (hypothesis_id,),
            ).fetchone()
        if row is None:
            return None
        output = dict(row)
        output["spec"] = json.loads(output["spec"])
        output["evidence"] = json.loads(output["evidence"])
        return output

    def recent_cognitive_hypotheses(
        self, symbol: str, timeframe: str, limit: int = 8
    ) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                """
                SELECT * FROM cognitive_hypotheses
                WHERE symbol = ? AND timeframe = ?
                ORDER BY updated_at DESC LIMIT ?
                """,
                (symbol, timeframe, max(1, min(limit, 30))),
            ).fetchall()
        output: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["spec"] = json.loads(item["spec"])
            item["evidence"] = json.loads(item["evidence"])
            output.append(item)
        return output

    def save_lesson(
        self,
        *,
        symbol: str,
        scope: str,
        lesson: str,
        confidence: float,
        evidence: dict[str, Any],
        source_id: str | None = None,
    ) -> int:
        with self.connect() as db:
            cursor = db.execute(
                """
                INSERT INTO cognitive_lessons(
                    created_at, symbol, scope, lesson, confidence, evidence, source_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    utc_now().isoformat(),
                    symbol,
                    scope,
                    lesson,
                    max(0.0, min(1.0, confidence)),
                    _json(evidence),
                    source_id,
                ),
            )
            return int(cursor.lastrowid)

    def recent_lessons(self, symbol: str, limit: int = 12) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                """
                SELECT * FROM cognitive_lessons
                WHERE symbol IN (?, '*')
                ORDER BY created_at DESC LIMIT ?
                """,
                (symbol, max(1, min(limit, 50))),
            ).fetchall()
        output: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["evidence"] = json.loads(item["evidence"])
            output.append(item)
        return output

    def unreviewed_closed_trades(self, limit: int = 10) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                """
                SELECT t.* FROM trades t
                LEFT JOIN cognitive_trade_reviews r
                    ON r.decision_id = t.decision_id
                WHERE t.status = 'closed' AND r.decision_id IS NULL
                  AND t.hypothesis_id LIKE 'cog-%'
                ORDER BY t.closed_at ASC LIMIT ?
                """,
                (max(1, min(limit, 50)),),
            ).fetchall()
        return [dict(row) for row in rows]

    def mark_trade_reviewed(
        self,
        decision_id: str,
        lesson_ids: list[int],
        payload: dict[str, Any],
    ) -> None:
        with self.connect() as db:
            db.execute(
                """
                INSERT OR REPLACE INTO cognitive_trade_reviews(
                    decision_id, reviewed_at, lesson_ids, payload
                ) VALUES (?, ?, ?, ?)
                """,
                (
                    decision_id,
                    utc_now().isoformat(),
                    _json(lesson_ids),
                    _json(payload),
                ),
            )

    def save_research(self, report: ResearchReport) -> None:
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO research_runs(
                    created_at, symbol, timeframe, hypothesis_id, verdict, payload
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    report.created_at.isoformat(),
                    report.symbol,
                    report.timeframe,
                    report.best.hypothesis.id if report.best else None,
                    report.verdict.value,
                    _json(report.to_dict()),
                ),
            )

    def latest_research(
        self, symbol: str, timeframe: str
    ) -> ResearchReport | None:
        with self.connect() as db:
            row = db.execute(
                """
                SELECT payload FROM research_runs
                WHERE symbol = ? AND timeframe = ?
                ORDER BY id DESC LIMIT 1
                """,
                (symbol, timeframe),
            ).fetchone()
        return ResearchReport.from_dict(json.loads(row["payload"])) if row else None

    def has_cycle(self, symbol: str, timeframe: str, bar_time: datetime) -> bool:
        with self.connect() as db:
            row = db.execute(
                """
                SELECT 1 FROM cycles
                WHERE symbol = ? AND timeframe = ? AND bar_time = ?
                """,
                (symbol, timeframe, bar_time.isoformat()),
            ).fetchone()
        return row is not None

    def save_cycle(
        self,
        *,
        symbol: str,
        timeframe: str,
        bar_time: datetime,
        hypothesis_id: str | None,
        regime: str,
        decision: str,
        confidence: float,
        payload: dict[str, Any],
    ) -> None:
        with self.connect() as db:
            db.execute(
                """
                INSERT OR IGNORE INTO cycles(
                    created_at, symbol, timeframe, bar_time, hypothesis_id,
                    regime, decision, confidence, payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    utc_now().isoformat(),
                    symbol,
                    timeframe,
                    bar_time.isoformat(),
                    hypothesis_id,
                    regime,
                    decision,
                    confidence,
                    _json(payload),
                ),
            )

    def open_trade(self, mode: str, plan: TradePlan, ticket: str | None) -> None:
        with self.connect() as db:
            db.execute(
                """
                INSERT OR IGNORE INTO trades(
                    mode, decision_id, ticket, symbol, hypothesis_id, regime,
                    direction, volume, entry, stop_loss, take_profit,
                    risk_amount, risk_pct, opened_at, status, payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?)
                """,
                (
                    mode,
                    plan.decision_id,
                    ticket,
                    plan.symbol,
                    plan.hypothesis_id,
                    plan.regime.value,
                    int(plan.direction),
                    plan.volume,
                    plan.entry,
                    plan.stop_loss,
                    plan.take_profit,
                    plan.risk_amount,
                    plan.risk_pct,
                    plan.created_at.isoformat(),
                    _json(asdict(plan)),
                ),
            )

    def close_trade(
        self,
        decision_id: str,
        *,
        exit_price: float,
        pnl: float,
        r_multiple: float,
        closed_at: datetime | None = None,
    ) -> None:
        with self.connect() as db:
            db.execute(
                """
                UPDATE trades SET status = 'closed', closed_at = ?, exit_price = ?,
                    pnl = ?, r_multiple = ?
                WHERE decision_id = ? AND status = 'open'
                """,
                (
                    (closed_at or utc_now()).isoformat(),
                    exit_price,
                    pnl,
                    r_multiple,
                    decision_id,
                ),
            )

    def open_trades(self, mode: str | None = None) -> list[dict[str, Any]]:
        sql = "SELECT * FROM trades WHERE status = 'open'"
        params: tuple[Any, ...] = ()
        if mode:
            sql += " AND mode = ?"
            params = (mode,)
        with self.connect() as db:
            return [dict(row) for row in db.execute(sql, params).fetchall()]

    def trade_exists(self, decision_id: str) -> bool:
        with self.connect() as db:
            row = db.execute(
                "SELECT 1 FROM trades WHERE decision_id = ?", (decision_id,)
            ).fetchone()
        return row is not None

    def strategy_stats(self, hypothesis_id: str, regime: str) -> dict[str, float]:
        with self.connect() as db:
            row = db.execute(
                """
                SELECT COUNT(*) AS n, COALESCE(AVG(r_multiple), 0) AS avg_r,
                       COALESCE(SUM(r_multiple), 0) AS total_r,
                       COALESCE(AVG(CASE WHEN r_multiple > 0 THEN 1.0 ELSE 0.0 END), 0) AS win_rate
                FROM trades
                WHERE status = 'closed' AND hypothesis_id = ? AND regime = ?
                """,
                (hypothesis_id, regime),
            ).fetchone()
        return {key: float(row[key]) for key in ("n", "avg_r", "total_r", "win_rate")}

    def realized_pnl_today(self, mode: str | None = None) -> float:
        today = datetime.now(timezone.utc).date().isoformat()
        mode_clause = " AND mode = ?" if mode else ""
        params: tuple[Any, ...] = (today, mode) if mode else (today,)
        with self.connect() as db:
            row = db.execute(
                f"""
                SELECT COALESCE(SUM(pnl), 0) AS pnl FROM trades
                WHERE status = 'closed' AND substr(closed_at, 1, 10) = ?
                {mode_clause}
                """,
                params,
            ).fetchone()
        return float(row["pnl"])

    def realized_pnl_total(self, mode: str | None = None) -> float:
        sql = "SELECT COALESCE(SUM(pnl), 0) AS pnl FROM trades WHERE status = 'closed'"
        params: tuple[Any, ...] = ()
        if mode:
            sql += " AND mode = ?"
            params = (mode,)
        with self.connect() as db:
            row = db.execute(sql, params).fetchone()
        return float(row["pnl"])

    @staticmethod
    def _challenge_payload(
        row: sqlite3.Row | dict[str, Any],
        *,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        current = now or utc_now()
        started_at = datetime.fromisoformat(str(row["started_at"]))
        deadline = datetime.fromisoformat(str(row["deadline"]))
        start_balance = float(row["start_balance"])
        target_balance = float(row["target_balance"])
        equity = float(row["last_equity"])
        remaining_seconds = max(0.0, (deadline - current).total_seconds())
        remaining_days = remaining_seconds / 86_400.0
        if equity >= target_balance:
            required_daily = 0.0
        elif equity > 0 and remaining_days > 0:
            required_daily = (target_balance / equity) ** (1.0 / remaining_days) - 1.0
        else:
            required_daily = None
        denominator = target_balance - start_balance
        progress = (
            (equity - start_balance) / denominator if denominator > 0 else 1.0
        )
        return {
            "challenge_id": str(row["challenge_id"]),
            "mode": str(row["mode"]),
            "status": str(row["status"]),
            "started_at": started_at.isoformat(),
            "deadline": deadline.isoformat(),
            "start_balance": start_balance,
            "minimum_target_balance": target_balance,
            "current_equity": equity,
            "peak_equity": float(row["peak_equity"]),
            "current_multiple": equity / start_balance if start_balance > 0 else 0.0,
            "minimum_target_multiple": (
                target_balance / start_balance if start_balance > 0 else 0.0
            ),
            "progress_pct": max(0.0, progress * 100.0),
            "remaining_hours": remaining_seconds / 3600.0,
            "required_daily_compound_pct": (
                required_daily * 100.0 if required_daily is not None else None
            ),
            "upside_cap": None,
        }

    def ensure_growth_challenge(
        self,
        *,
        mode: str,
        start_balance: float,
        target_balance: float,
        days: int,
        current_equity: float,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        current = now or utc_now()
        challenge_id = f"{mode}:primary-growth"
        with self.connect() as db:
            row = db.execute(
                "SELECT * FROM growth_challenges WHERE challenge_id = ?",
                (challenge_id,),
            ).fetchone()
            if row is None:
                deadline = current + timedelta(days=days)
                status = (
                    "minimum_reached"
                    if current_equity >= target_balance
                    else "active"
                )
                db.execute(
                    """
                    INSERT INTO growth_challenges(
                        challenge_id, mode, started_at, deadline, start_balance,
                        target_balance, last_equity, peak_equity, status, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        challenge_id,
                        mode,
                        current.isoformat(),
                        deadline.isoformat(),
                        start_balance,
                        target_balance,
                        current_equity,
                        current_equity,
                        status,
                        current.isoformat(),
                    ),
                )
            else:
                deadline = datetime.fromisoformat(str(row["deadline"]))
                effective_target = max(float(row["target_balance"]), target_balance)
                if current_equity >= effective_target:
                    status = "minimum_reached"
                elif current >= deadline:
                    status = "deadline_missed"
                else:
                    status = "active"
                db.execute(
                    """
                    UPDATE growth_challenges
                    SET target_balance = ?, last_equity = ?,
                        peak_equity = MAX(peak_equity, ?), status = ?, updated_at = ?
                    WHERE challenge_id = ?
                    """,
                    (
                        effective_target,
                        current_equity,
                        current_equity,
                        status,
                        current.isoformat(),
                        challenge_id,
                    ),
                )
            updated = db.execute(
                "SELECT * FROM growth_challenges WHERE challenge_id = ?",
                (challenge_id,),
            ).fetchone()
        if updated is None:
            raise RuntimeError("growth challenge could not be persisted")
        return self._challenge_payload(updated, now=current)

    def latest_growth_challenge(self) -> dict[str, Any] | None:
        with self.connect() as db:
            row = db.execute(
                """
                SELECT * FROM growth_challenges
                ORDER BY started_at DESC LIMIT 1
                """
            ).fetchone()
        return self._challenge_payload(row) if row else None

    def event(
        self,
        kind: str,
        message: str,
        *,
        level: str = "INFO",
        payload: dict[str, Any] | None = None,
    ) -> None:
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO events(created_at, level, kind, message, payload)
                VALUES (?, ?, ?, ?, ?)
                """,
                (utc_now().isoformat(), level, kind, message, _json(payload or {})),
            )

    def status(self) -> dict[str, Any]:
        with self.connect() as db:
            research = db.execute("SELECT COUNT(*) AS n FROM research_runs").fetchone()["n"]
            cycles = db.execute("SELECT COUNT(*) AS n FROM cycles").fetchone()["n"]
            open_count = db.execute(
                "SELECT COUNT(*) AS n FROM trades WHERE status = 'open'"
            ).fetchone()["n"]
            closed = db.execute(
                """
                SELECT COUNT(*) AS n, COALESCE(SUM(pnl), 0) AS pnl,
                       COALESCE(AVG(r_multiple), 0) AS avg_r
                FROM trades WHERE status = 'closed'
                """
            ).fetchone()
            latest = db.execute(
                """
                SELECT created_at, symbol, decision, confidence
                FROM cycles ORDER BY id DESC LIMIT 1
                """
            ).fetchone()
            cognitive_runs = db.execute(
                "SELECT COUNT(*) AS n FROM cognitive_runs"
            ).fetchone()["n"]
            cognitive_hypotheses = db.execute(
                "SELECT COUNT(*) AS n FROM cognitive_hypotheses"
            ).fetchone()["n"]
            cognitive_lessons = db.execute(
                "SELECT COUNT(*) AS n FROM cognitive_lessons"
            ).fetchone()["n"]
            latest_cognitive = db.execute(
                """
                SELECT created_at, symbol, outcome, confidence, hypothesis_id
                FROM cognitive_runs ORDER BY created_at DESC LIMIT 1
                """
            ).fetchone()
        return {
            "database": str(self.path),
            "research_runs": int(research),
            "cycles": int(cycles),
            "open_trades": int(open_count),
            "closed_trades": int(closed["n"]),
            "realized_pnl": float(closed["pnl"]),
            "average_r": float(closed["avg_r"]),
            "latest_cycle": dict(latest) if latest else None,
            "cognitive_runs": int(cognitive_runs),
            "cognitive_hypotheses": int(cognitive_hypotheses),
            "cognitive_lessons": int(cognitive_lessons),
            "latest_cognitive_run": (
                dict(latest_cognitive) if latest_cognitive else None
            ),
            "growth_challenge": self.latest_growth_challenge(),
        }
