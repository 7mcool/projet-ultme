from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .cognitive import AgentLoop, CognitiveTool, ToolRegistry, ToolResult
from .llm import LanguageModel
from .memory import MemoryStore


REFLECTION_PROMPT = """
You are the post-trade learning agent. Review one completed cognitive trade and
its original tested hypothesis. Distinguish decision quality from outcome luck:
a winner can be a bad decision and a loser can be a sound decision. Do not infer
a durable rule from one sample. Record only small, falsifiable lessons tied to
specific evidence. Use record_lesson zero or more times, then finish_review.
Write lesson text in French. Never claim that the model weights were retrained;
this is durable episodic memory for future deliberation.
""".strip()


@dataclass
class ReflectionBox:
    memory: MemoryStore
    symbol: str
    decision_id: str
    lesson_ids: list[int] = field(default_factory=list)
    finished: bool = False

    def record(self, arguments: dict[str, Any]) -> ToolResult:
        lesson = str(arguments.get("lesson", "")).strip()
        scope = str(arguments.get("scope", "setup")).strip()
        evidence = arguments.get("evidence")
        confidence = float(arguments.get("confidence", -1))
        if not lesson:
            raise ValueError("lesson is required")
        if scope not in {"setup", "regime", "execution", "risk", "data"}:
            raise ValueError("unsupported lesson scope")
        if not isinstance(evidence, list) or not evidence:
            raise ValueError("evidence must be a non-empty list")
        if not 0 <= confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        lesson_id = self.memory.save_lesson(
            symbol=self.symbol,
            scope=scope,
            lesson=lesson[:1500],
            confidence=confidence,
            evidence={"items": [str(item)[:500] for item in evidence[:12]]},
            source_id=self.decision_id,
        )
        self.lesson_ids.append(lesson_id)
        return ToolResult({"ok": True, "lesson_id": lesson_id})

    def finish(self, arguments: dict[str, Any]) -> ToolResult:
        self.finished = True
        return ToolResult(
            {
                "ok": True,
                "review": "finished",
                "summary": str(arguments.get("summary", ""))[:1500],
            }
        )


class PostTradeReflector:
    def __init__(self, model: LanguageModel, memory: MemoryStore) -> None:
        self.model = model
        self.memory = memory

    def review_pending(self, limit: int = 3) -> list[dict[str, Any]]:
        reviews: list[dict[str, Any]] = []
        for trade in self.memory.unreviewed_closed_trades(limit):
            hypothesis = self.memory.cognitive_hypothesis(
                str(trade["hypothesis_id"])
            )
            box = ReflectionBox(
                self.memory, str(trade["symbol"]), str(trade["decision_id"])
            )
            registry = ToolRegistry()
            registry.add(
                CognitiveTool(
                    "record_lesson",
                    "Store one cautious, evidence-linked lesson for future agents.",
                    {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["scope", "lesson", "confidence", "evidence"],
                        "properties": {
                            "scope": {
                                "type": "string",
                                "enum": ["setup", "regime", "execution", "risk", "data"],
                            },
                            "lesson": {"type": "string"},
                            "confidence": {
                                "type": "number",
                                "minimum": 0,
                                "maximum": 1,
                            },
                            "evidence": {
                                "type": "array",
                                "minItems": 1,
                                "items": {"type": "string"},
                            },
                        },
                    },
                    box.record,
                )
            )
            registry.add(
                CognitiveTool(
                    "finish_review",
                    "Finish the review after recording every justified lesson.",
                    {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["summary"],
                        "properties": {"summary": {"type": "string"}},
                    },
                    box.finish,
                )
            )
            evidence = {
                "trade": {
                    key: trade.get(key)
                    for key in (
                        "decision_id",
                        "symbol",
                        "direction",
                        "entry",
                        "stop_loss",
                        "take_profit",
                        "risk_pct",
                        "opened_at",
                        "closed_at",
                        "exit_price",
                        "pnl",
                        "r_multiple",
                    )
                },
                "hypothesis": hypothesis,
            }
            run = AgentLoop(self.model, max_rounds=6).run(
                system_prompt=REFLECTION_PROMPT,
                objective=f"Review this completed trade evidence: {evidence}",
                tools=registry,
                should_stop=lambda: box.finished,
            )
            payload = {
                "lesson_ids": box.lesson_ids,
                "finished": box.finished,
                "summary": run.final_text,
                "transcript": list(run.transcript),
            }
            self.memory.mark_trade_reviewed(
                str(trade["decision_id"]), box.lesson_ids, payload
            )
            reviews.append(
                {
                    "decision_id": trade["decision_id"],
                    "lesson_ids": box.lesson_ids,
                    "finished": box.finished,
                }
            )
        return reviews
