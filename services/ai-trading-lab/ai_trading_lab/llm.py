from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any, Protocol, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from .config import Settings


class ModelError(RuntimeError):
    pass


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str = ""
    reasoning: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    tool_call_id: str = ""
    tool_name: str = ""
    images: tuple[str, ...] = ()


class LanguageModel(Protocol):
    provider: str
    model: str

    def health(self) -> dict[str, Any]: ...

    def chat(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[dict[str, Any]],
    ) -> ChatMessage: ...


def _request_json(
    url: str,
    *,
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int,
) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST" if payload is not None else "GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise ModelError(f"model HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise ModelError(f"model connection failed: {exc}") from exc
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ModelError("model returned invalid JSON") from exc
    if not isinstance(value, dict):
        raise ModelError("model returned a non-object response")
    return value


def _arguments(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ModelError("model emitted invalid tool arguments") from exc
        if isinstance(decoded, dict):
            return decoded
    raise ModelError("model emitted non-object tool arguments")


class OllamaClient:
    provider = "ollama"

    def __init__(
        self,
        base_url: str,
        model: str,
        timeout: int = 600,
        context_tokens: int = 12_288,
        max_output_tokens: int = 1024,
        thinking: bool = False,
        keep_alive: str = "60m",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.context_tokens = context_tokens
        self.max_output_tokens = max_output_tokens
        self.thinking = thinking
        # Keep the model loaded between agent steps: an unload discards the
        # conversation cache and forces a full CPU re-read of the context.
        self.keep_alive = keep_alive

    def health(self) -> dict[str, Any]:
        response = _request_json(
            f"{self.base_url}/api/tags", timeout=min(self.timeout, 15)
        )
        names = [
            str(item.get("name", ""))
            for item in response.get("models", [])
            if isinstance(item, dict)
        ]
        expected = self.model if ":" in self.model else f"{self.model}:latest"
        available = self.model in names or expected in names
        return {
            "provider": self.provider,
            "model": self.model,
            "reachable": True,
            "model_available": available,
            "installed_models": names,
        }

    @staticmethod
    def _message(message: ChatMessage) -> dict[str, Any]:
        output: dict[str, Any] = {"role": message.role, "content": message.content}
        if message.images:
            output["images"] = list(message.images)
        if message.role == "assistant":
            if message.reasoning:
                output["thinking"] = message.reasoning
            if message.tool_calls:
                output["tool_calls"] = [
                    {
                        "type": "function",
                        "function": {
                            "name": call.name,
                            "arguments": call.arguments,
                        },
                    }
                    for call in message.tool_calls
                ]
        if message.role == "tool" and message.tool_name:
            output["tool_name"] = message.tool_name
        return output

    def chat(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[dict[str, Any]],
    ) -> ChatMessage:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [self._message(message) for message in messages],
            "tools": list(tools),
            "stream": False,
            "think": self.thinking,
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": 0.2,
                "num_ctx": self.context_tokens,
                "num_predict": self.max_output_tokens,
            },
        }
        response = _request_json(
            f"{self.base_url}/api/chat", payload=payload, timeout=self.timeout
        )
        raw = response.get("message")
        if not isinstance(raw, dict):
            raise ModelError("Ollama response has no message")
        calls: list[ToolCall] = []
        for item in raw.get("tool_calls") or []:
            function = item.get("function", {}) if isinstance(item, dict) else {}
            name = str(function.get("name", "")).strip()
            if not name:
                continue
            calls.append(
                ToolCall(
                    id=str(item.get("id") or f"ollama-{uuid4().hex[:16]}"),
                    name=name,
                    arguments=_arguments(function.get("arguments", {})),
                )
            )
        return ChatMessage(
            role="assistant",
            content=str(raw.get("content") or ""),
            reasoning=str(raw.get("thinking") or ""),
            tool_calls=tuple(calls),
        )


class DeepSeekClient:
    provider = "deepseek"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str,
        timeout: int = 600,
        max_output_tokens: int = 1024,
        thinking: bool = False,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = timeout
        self.max_output_tokens = max_output_tokens
        self.thinking = thinking

    def health(self) -> dict[str, Any]:
        if not self.api_key:
            return {
                "provider": self.provider,
                "model": self.model,
                "reachable": False,
                "model_available": False,
                "detail": "API key missing",
            }
        response = _request_json(
            f"{self.base_url}/models",
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=min(self.timeout, 20),
        )
        models = [
            str(item.get("id", ""))
            for item in response.get("data", [])
            if isinstance(item, dict)
        ]
        return {
            "provider": self.provider,
            "model": self.model,
            "reachable": True,
            "model_available": self.model in models,
            "available_models": models,
        }

    @staticmethod
    def _message(message: ChatMessage) -> dict[str, Any]:
        content: Any = message.content
        if message.images:
            content = [{"type": "text", "text": message.content}]
            content.extend(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{item}"},
                }
                for item in message.images
            )
        output: dict[str, Any] = {"role": message.role, "content": content}
        if message.role == "assistant":
            if message.reasoning:
                output["reasoning_content"] = message.reasoning
            if message.tool_calls:
                output["tool_calls"] = [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.name,
                            "arguments": json.dumps(call.arguments),
                        },
                    }
                    for call in message.tool_calls
                ]
        if message.role == "tool":
            output["tool_call_id"] = message.tool_call_id
        return output

    def chat(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[dict[str, Any]],
    ) -> ChatMessage:
        encoded_messages = [self._message(message) for message in messages]
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": encoded_messages,
            "tools": list(tools),
            "tool_choice": "auto",
            "thinking": {"type": "enabled" if self.thinking else "disabled"},
            "max_tokens": self.max_output_tokens,
            "temperature": 0.2,
        }
        if self.thinking:
            payload["reasoning_effort"] = "high"
        last_error: ModelError | None = None
        for attempt in range(2):
            response = _request_json(
                f"{self.base_url}/chat/completions",
                payload=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=self.timeout,
            )
            choices = response.get("choices") or []
            if not choices or not isinstance(choices[0], dict):
                raise ModelError("DeepSeek response has no choice")
            raw = choices[0].get("message") or {}
            calls: list[ToolCall] = []
            try:
                for item in raw.get("tool_calls") or []:
                    function = (
                        item.get("function", {}) if isinstance(item, dict) else {}
                    )
                    name = str(function.get("name", "")).strip()
                    if not name:
                        continue
                    calls.append(
                        ToolCall(
                            id=str(
                                item.get("id")
                                or f"deepseek-{uuid4().hex[:16]}"
                            ),
                            name=name,
                            arguments=_arguments(function.get("arguments", {})),
                        )
                    )
            except ModelError as exc:
                last_error = exc
                if attempt == 0:
                    payload["messages"] = [
                        *encoded_messages,
                        {
                            "role": "user",
                            "content": (
                                "Retry the tool call now. Arguments must be one "
                                "complete valid JSON object matching the schema; "
                                "do not add prose or markdown."
                            ),
                        },
                    ]
                    payload["temperature"] = 0
                    continue
                raise ModelError(
                    "model emitted invalid tool arguments after one retry"
                ) from exc
            return ChatMessage(
                role="assistant",
                content=str(raw.get("content") or ""),
                reasoning=str(raw.get("reasoning_content") or ""),
                tool_calls=tuple(calls),
            )
        raise last_error or ModelError("DeepSeek tool argument decoding failed")


def model_from_settings(
    settings: Settings, model_override: str | None = None
) -> LanguageModel:
    model = model_override or settings.llm_model
    if settings.llm_provider == "ollama":
        return OllamaClient(
            settings.llm_base_url,
            model,
            settings.llm_timeout_seconds,
            settings.llm_context_tokens,
            settings.llm_max_output_tokens,
            settings.llm_thinking,
            settings.llm_keep_alive,
        )
    if settings.llm_provider == "deepseek":
        base_url = settings.llm_base_url
        if base_url == "http://127.0.0.1:11434":
            base_url = "https://api.deepseek.com"
        return DeepSeekClient(
            base_url,
            model,
            settings.llm_api_key,
            settings.llm_timeout_seconds,
            settings.llm_max_output_tokens,
            settings.llm_thinking,
        )
    raise ValueError(f"Unsupported model provider: {settings.llm_provider}")
