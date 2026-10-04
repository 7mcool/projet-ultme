from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any, Callable, Sequence

from .llm import ChatMessage, LanguageModel, ModelError, ToolCall


@dataclass(frozen=True)
class ToolResult:
    value: Any
    images: tuple[str, ...] = ()

    def content(self) -> str:
        return json.dumps(self.value, ensure_ascii=True, default=str)


ToolHandler = Callable[[dict[str, Any]], ToolResult]


@dataclass(frozen=True)
class CognitiveTool:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: ToolHandler

    def schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, CognitiveTool] = {}

    def add(self, tool: CognitiveTool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate cognitive tool: {tool.name}")
        self._tools[tool.name] = tool

    @property
    def schemas(self) -> list[dict[str, Any]]:
        return [tool.schema() for tool in self._tools.values()]

    def execute(self, call: ToolCall) -> ToolResult:
        tool = self._tools.get(call.name)
        if tool is None:
            return ToolResult(
                {"ok": False, "error": f"unknown tool: {call.name}"}
            )
        try:
            return tool.handler(call.arguments)
        except Exception as exc:
            return ToolResult(
                {
                    "ok": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )


@dataclass(frozen=True)
class AgentRun:
    completed: bool
    final_text: str
    rounds: int
    transcript: tuple[dict[str, Any], ...]


class AgentLoop:
    """Model-directed tool loop.

    Hidden model reasoning is passed back when the provider requires it, but it
    is deliberately excluded from the durable transcript. Only actions,
    observations, and concise visible conclusions are persisted.
    """

    def __init__(self, model: LanguageModel, max_rounds: int = 12) -> None:
        self.model = model
        self.max_rounds = max_rounds

    def run(
        self,
        *,
        system_prompt: str,
        objective: str,
        tools: ToolRegistry,
        should_stop: Callable[[], bool] | None = None,
        initial_images: Sequence[str] = (),
        on_reply: Callable[[ChatMessage], None] | None = None,
        deadline_notice: Callable[[int], str] | None = None,
        catch_model_errors: bool = False,
    ) -> AgentRun:
        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(
                role="user", content=objective, images=tuple(initial_images)
            ),
        ]
        transcript: list[dict[str, Any]] = [
            {"role": "user", "content": objective, "images": len(initial_images)}
        ]
        final_text = ""
        for round_number in range(1, self.max_rounds + 1):
            remaining = self.max_rounds - round_number + 1
            if deadline_notice is not None and round_number > 1 and remaining <= 2:
                notice = deadline_notice(remaining)
                messages.append(ChatMessage(role="user", content=notice))
                transcript.append({"role": "user", "content": notice, "images": 0})
            try:
                reply = self.model.chat(messages, tools.schemas)
            except ModelError as exc:
                if not catch_model_errors:
                    raise
                transcript.append({"role": "error", "content": f"ModelError: {exc}"})
                return AgentRun(False, f"model_error: {exc}", round_number, tuple(transcript))
            if on_reply is not None:
                on_reply(reply)
            messages.append(reply)
            final_text = reply.content.strip()
            transcript.append(
                {
                    "role": "assistant",
                    "content": final_text,
                    "tool_calls": [
                        {"name": call.name, "arguments": call.arguments}
                        for call in reply.tool_calls
                    ],
                }
            )
            if not reply.tool_calls:
                return AgentRun(True, final_text, round_number, tuple(transcript))

            for call in reply.tool_calls:
                result = tools.execute(call)
                content = result.content()
                messages.append(
                    ChatMessage(
                        role="tool",
                        content=content,
                        tool_call_id=call.id,
                        tool_name=call.name,
                        images=result.images,
                    )
                )
                transcript.append(
                    {
                        "role": "tool",
                        "name": call.name,
                        "content": result.value,
                        "images": len(result.images),
                    }
                )
                if should_stop is not None and should_stop():
                    return AgentRun(True, final_text, round_number, tuple(transcript))
        return AgentRun(False, final_text, self.max_rounds, tuple(transcript))


@dataclass(frozen=True)
class TradeIntent:
    symbol: str
    direction: str
    hypothesis_id: str
    confidence: float
    stop_loss: float
    take_profit: float
    thesis: str
    evidence: tuple[str, ...]
    invalidation: str
    max_holding_bars: int

    @classmethod
    def from_arguments(cls, value: dict[str, Any]) -> "TradeIntent":
        direction = str(value.get("direction", "")).lower().strip()
        if direction not in {"buy", "sell"}:
            raise ValueError("direction must be buy or sell")
        evidence = value.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            raise ValueError("evidence must be a non-empty list")
        confidence = float(value.get("confidence", -1))
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        max_holding = int(value.get("max_holding_bars", 0))
        if not 1 <= max_holding <= 250:
            raise ValueError("max_holding_bars must be between 1 and 250")
        thesis = str(value.get("thesis", "")).strip()
        invalidation = str(value.get("invalidation", "")).strip()
        hypothesis = str(value.get("hypothesis_id", "")).strip()
        symbol = str(value.get("symbol", "")).strip()
        if not all((symbol, hypothesis, thesis, invalidation)):
            raise ValueError(
                "symbol, hypothesis_id, thesis, and invalidation are required"
            )
        return cls(
            symbol=symbol,
            direction=direction,
            hypothesis_id=hypothesis,
            confidence=confidence,
            stop_loss=float(value["stop_loss"]),
            take_profit=float(value["take_profit"]),
            thesis=thesis[:2000],
            evidence=tuple(str(item)[:500] for item in evidence[:12]),
            invalidation=invalidation[:1000],
            max_holding_bars=max_holding,
        )


@dataclass(frozen=True)
class Abstention:
    reason: str
    missing_evidence: tuple[str, ...] = ()
    next_research: str = ""

    @classmethod
    def from_arguments(cls, value: dict[str, Any]) -> "Abstention":
        reason = str(value.get("reason", "")).strip()
        if not reason:
            raise ValueError("reason is required")
        missing = value.get("missing_evidence") or []
        if not isinstance(missing, list):
            raise ValueError("missing_evidence must be a list")
        return cls(
            reason=reason[:2000],
            missing_evidence=tuple(str(item)[:500] for item in missing[:12]),
            next_research=str(value.get("next_research", ""))[:1000],
        )


@dataclass
class DecisionBox:
    trade: TradeIntent | None = None
    abstention: Abstention | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def done(self) -> bool:
        return self.trade is not None or self.abstention is not None

    def submit_trade(self, arguments: dict[str, Any]) -> ToolResult:
        if self.done:
            return ToolResult({"ok": False, "error": "a final decision already exists"})
        try:
            self.trade = TradeIntent.from_arguments(arguments)
        except (KeyError, TypeError, ValueError) as exc:
            self.errors.append(str(exc))
            return ToolResult({"ok": False, "error": str(exc)})
        return ToolResult({"ok": True, "decision": "trade_intent_recorded"})

    def submit_abstention(self, arguments: dict[str, Any]) -> ToolResult:
        if self.done:
            return ToolResult({"ok": False, "error": "a final decision already exists"})
        try:
            self.abstention = Abstention.from_arguments(arguments)
        except (TypeError, ValueError) as exc:
            self.errors.append(str(exc))
            return ToolResult({"ok": False, "error": str(exc)})
        return ToolResult({"ok": True, "decision": "abstention_recorded"})


def terminal_tools(box: DecisionBox) -> list[CognitiveTool]:
    return [
        CognitiveTool(
            name="submit_trade_intent",
            description=(
                "Submit one final trade intent. This does not place an order; an "
                "independent deterministic risk supervisor may reject it."
            ),
            parameters={
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "symbol",
                    "direction",
                    "hypothesis_id",
                    "confidence",
                    "stop_loss",
                    "take_profit",
                    "thesis",
                    "evidence",
                    "invalidation",
                    "max_holding_bars",
                ],
                "properties": {
                    "symbol": {"type": "string"},
                    "direction": {"type": "string", "enum": ["buy", "sell"]},
                    "hypothesis_id": {"type": "string"},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "stop_loss": {"type": "number"},
                    "take_profit": {"type": "number"},
                    "thesis": {"type": "string"},
                    "evidence": {
                        "type": "array",
                        "minItems": 1,
                        "items": {"type": "string"},
                    },
                    "invalidation": {"type": "string"},
                    "max_holding_bars": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 250,
                    },
                },
            },
            handler=box.submit_trade,
        ),
        CognitiveTool(
            name="abstain",
            description=(
                "Finish with no trade when evidence is weak, contradictory, stale, "
                "or the tested hypothesis has no current trigger."
            ),
            parameters={
                "type": "object",
                "additionalProperties": False,
                "required": ["reason", "missing_evidence", "next_research"],
                "properties": {
                    "reason": {"type": "string"},
                    "missing_evidence": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "next_research": {"type": "string"},
                },
            },
            handler=box.submit_abstention,
        ),
    ]
