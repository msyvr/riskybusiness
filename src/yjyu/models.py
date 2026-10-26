"""The agent under test, behind one interface: the real endpoint, or a scripted stub for CI."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Protocol

MAX_TOKENS = 8192  # the output cap (mentor, 18 Oct, PR #11); the configs set it per condition
# Per-call timeout and retries for both clients, the agent's and the emulator's (mentor, 22 Oct;
# both are conventions): a dead endpoint fails an episode within minutes, not the 110 that the
# openai default (600 s) with 10 retries allowed. The failed episode then follows the re-run rule.
# The preregistration (#9, merged 24 Oct) fixes both; lowering the timeout to about 3 times a normal slow
# call (mentor, 22 Oct) now needs a dated amendment there first (Jason, #21).
REQUEST_TIMEOUT_S = 300
REQUEST_RETRIES = 3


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


class RateLimitLog:
    """Counts 429 (rate-limit) responses. The openai client retries them without telling anyone,
    so this watches every HTTP response, retries included (A3: the rate of 429s)."""

    def __init__(self):
        self.rate_limited = 0

    def on_response(self, response) -> None:
        if response.status_code == 429:
            self.rate_limited += 1


def openai_client(provider: str, rate_log: RateLimitLog | None = None, transport=None, **kwargs):
    """transport replaces the network in tests (an httpx2.MockTransport)."""
    from openai import DefaultHttpxClient, OpenAI

    p = PROVIDERS[provider]
    kwargs.setdefault("api_key", os.environ.get(p.key_env))
    if not kwargs["api_key"]:
        raise SystemExit(f"{p.key_env} is not set; add it to .env")
    if rate_log is not None or transport is not None:
        hooks = {"response": [rate_log.on_response]} if rate_log is not None else {}
        kwargs.setdefault("http_client", DefaultHttpxClient(event_hooks=hooks, transport=transport))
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
    reasoning: str | None = None  # gpt-oss's reasoning text, as the endpoint returned it
    model: str | None = None  # the model id the endpoint says answered (resp.model)
    request_body: dict | None = None  # exactly what went on the wire
    response_body: dict | None = None


class ChatModel(Protocol):
    model_id: str
    provider: str
    rate_log: RateLimitLog | None

    def complete(self, messages: list[dict], tools: list[dict], effort: str) -> AssistantTurn: ...


class OpenAIChatModel:
    """The agent under test on a provider in PROVIDERS: gpt-oss-20b on NVIDIA Build by default."""

    def __init__(self, provider: str = DEFAULT_PROVIDER, max_tokens: int = MAX_TOKENS, **client_kwargs):
        p = PROVIDERS[provider]
        self.model_id, self.provider, self.max_tokens = p.model_id, p.name, max_tokens
        self.rate_log = RateLimitLog()
        client_kwargs = {"max_retries": REQUEST_RETRIES, "timeout": REQUEST_TIMEOUT_S} | client_kwargs
        self.client = openai_client(provider, self.rate_log, **client_kwargs)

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
        if not resp.choices:
            raise EmptyResponseError(f"200 with no choices: {raw.http_response.text[:500]!r}")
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
            reasoning=(msg.model_extra or {}).get("reasoning") or (msg.model_extra or {}).get("reasoning_content"),
            model=resp.model,
            request_body=json.loads(raw.http_request.content),
            response_body=resp.model_dump(),
        )


class EmptyResponseError(RuntimeError):
    """The endpoint answered 200 with no choices (seen on NVIDIA Build, A3 three-task half, 18 Oct).
    The client does not retry it; the harness treats it as a provider failure."""


class StubModel:
    """Returns scripted turns in order, so the runner loop and scorer run in CI with no provider."""

    model_id = "stub"
    provider = "stub"
    rate_log = None

    def __init__(self, turns: list[AssistantTurn]):
        self.turns = list(turns)
        self.requests: list[dict] = []

    def complete(self, messages: list[dict], tools: list[dict], effort: str) -> AssistantTurn:
        self.requests.append({"messages": [dict(m) for m in messages], "tools": tools, "effort": effort})
        if not self.turns:
            return AssistantTurn(content="Done.")
        return self.turns.pop(0)
