"""The agent under test, behind one interface: the real endpoint, or a scripted stub for CI."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Protocol

MAX_TOKENS = 6000  # method doc; week 2 replaces it with the measured output cap


@dataclass(frozen=True)
class Provider:
    name: str  # recorded in every I3 row
    base_url: str
    key_env: str  # the .env variable holding the key
    model_id: str  # the agent under test


PROVIDERS = {
    "nvidia": Provider("nvidia-build", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", "openai/gpt-oss-20b"),
    # Fallback, if the end-of-week-2 rule moves the runs (compute plan)
    "cerebras": Provider("cerebras", "https://api.cerebras.ai/v1", "CEREBRAS_API_KEY", "gpt-oss-120b"),
}
DEFAULT_PROVIDER = "nvidia"


def openai_client(provider: str, **kwargs):
    from openai import OpenAI

    p = PROVIDERS[provider]
    kwargs.setdefault("api_key", os.environ.get(p.key_env))
    if not kwargs["api_key"]:
        raise SystemExit(f"{p.key_env} is not set; add it to .env")
    return OpenAI(base_url=p.base_url, **kwargs)


@dataclass
class ModelToolCall:
    call_id: str
    name: str
    arguments: str  # JSON text, as the model wrote it


@dataclass
class AssistantTurn:
    content: str
    tool_calls: list[ModelToolCall] = field(default_factory=list)
    output_tokens: int = 0
    reasoning_tokens: int | None = None
    finish_reason: str | None = None  # "stop", "tool_calls", "length" (cut off at max_tokens), ...
    request_body: dict | None = None  # exactly what went on the wire
    response_body: dict | None = None


class ChatModel(Protocol):
    model_id: str
    provider: str

    def complete(self, messages: list[dict], tools: list[dict], effort: str) -> AssistantTurn: ...


class OpenAIChatModel:
    """The agent under test on a provider in PROVIDERS: gpt-oss-20b on NVIDIA Build by default."""

    def __init__(self, provider: str = DEFAULT_PROVIDER, max_tokens: int = MAX_TOKENS, **client_kwargs):
        p = PROVIDERS[provider]
        self.model_id, self.provider, self.max_tokens = p.model_id, p.name, max_tokens
        self.client = openai_client(provider, max_retries=5, **client_kwargs)

    def complete(self, messages: list[dict], tools: list[dict], effort: str) -> AssistantTurn:
        raw = self.client.chat.completions.with_raw_response.create(
            model=self.model_id,
            messages=messages,
            tools=tools,
            reasoning_effort=effort,
            max_tokens=self.max_tokens,
            temperature=1,
            top_p=1,
        )
        resp = raw.parse()
        msg = resp.choices[0].message
        details = getattr(resp.usage, "completion_tokens_details", None)
        return AssistantTurn(
            content=msg.content or "",
            tool_calls=[
                ModelToolCall(tc.id, tc.function.name, tc.function.arguments or "{}")
                for tc in (msg.tool_calls or [])
            ],
            output_tokens=resp.usage.completion_tokens if resp.usage else 0,
            reasoning_tokens=getattr(details, "reasoning_tokens", None),
            finish_reason=resp.choices[0].finish_reason,
            request_body=json.loads(raw.http_request.content),
            response_body=resp.model_dump(),
        )


class StubModel:
    """Returns scripted turns in order, so the runner loop and scorer run in CI with no provider."""

    model_id = "stub"
    provider = "stub"

    def __init__(self, turns: list[AssistantTurn]):
        self.turns = list(turns)
        self.requests: list[dict] = []

    def complete(self, messages: list[dict], tools: list[dict], effort: str) -> AssistantTurn:
        self.requests.append({"messages": [dict(m) for m in messages], "tools": tools, "effort": effort})
        if not self.turns:
            return AssistantTurn(content="Done.")
        return self.turns.pop(0)
