"""The agent under test, behind one interface: the real endpoint, or a scripted stub for CI."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Protocol

# The output cap: 8,192 (mentor, 18 Oct, PR #11), raised to 16,384 by the 27 Oct amendment in
# docs/prereg.md after 19 dry-run episodes ended on 8,192 and none of them did at 16,384. The
# configs set it per condition.
MAX_TOKENS = 16384
# Per-call timeouts and retries (conventions; mentor, 22 Oct): a dead endpoint fails an episode within
# minutes, not the 110 that the openai default (600 s) with 10 retries allowed, and the failed episode
# then follows the re-run rule. The simulator's client keeps 300 s. The agent's client has 1,200 s
# since the 27 Oct amendment: at a 16,384 cap, 6 of 192 agent calls in the cap check took over 300 s
# (the slowest 396 s), and the rule is the larger of 900 s and three times the slowest call.
REQUEST_TIMEOUT_S = 300  # the simulator's client
AGENT_TIMEOUT_S = 1200  # the agent's client: 3 x 396 s = 1,187 s, rounded up to 20 minutes
REQUEST_RETRIES = 3


@dataclass(frozen=True)
class Provider:
    name: str  # recorded in every I3 row
    base_url: str
    key_env: str  # the .env variable holding the key
    model_id: str  # the agent under test
    # The assistant-message field the harness passes a tool-calling turn's reasoning back in. gpt-oss on NVIDIA
    # Build reads `reasoning` (probe, 18 Oct). The second-model candidates return `reasoning_content`, and all three
    # read it back (probe, 25 Nov: about +25 prompt tokens for a 25-word reasoning text). Mistral and Step read a
    # `reasoning` field too; MiniMax's one request with it got a 422 from content-safety screening, not repeated,
    # so the cause is not known.
    reasoning_field: str = "reasoning"
    # A provider whose address belongs to one account (an Azure resource) reads it from this .env variable
    # instead of base_url.
    base_url_env: str | None = None
    # Ask for the reply as a stream and rebuild it (stream_to_body). Azure leaves Mistral's reasoning text out of
    # normal replies and returns it in streamed ones (Yehuda's test, 29 Dec; mentor, 30 Dec).
    stream: bool = False


PROVIDERS = {
    "nvidia": Provider("nvidia-build", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", "openai/gpt-oss-20b"),
    # Fallback, if the end-of-week-2 rule moves the runs (compute plan)
    "cerebras": Provider("cerebras", "https://api.cerebras.ai/v1", "CEREBRAS_API_KEY", "gpt-oss-120b"),
    # The second-model screen (plan for arXiv v2 and the second-model study, item 4): three candidates, each on
    # its free NVIDIA Build endpoint. The I3 provider is still "nvidia-build"; model_id says which model.
    "mistral-large-4": Provider("nvidia-build", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY",
                                "mistralai/mistral-large-4-1t-a52b", reasoning_field="reasoning_content"),
    "minimax-m3.1-flash": Provider("nvidia-build", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY",
                                   "minimaxai/minimax-m3.1-flash", reasoning_field="reasoning_content"),
    "step-5-preview": Provider("nvidia-build", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY",
                               "stepfun-ai/step-5-preview", reasoning_field="reasoning_content"),
    # The second-model study's Mistral Large 4 after NVIDIA Build retired it (December 15; prereg entry of
    # December 18): Azure AI Foundry's OpenAI-compatible v1 API, https://<resource>.services.ai.azure.com/openai/v1/
    # (or .openai.azure.com/openai/v1/), in AZURE_FOUNDRY_BASE_URL. model_id is the deployment's name, which must be
    # "mistral-large-4"; the version Azure serves is recorded per row in returned_model_id (resp.model).
    "mistral-large-4-azure": Provider("azure-foundry", "", "AZURE_FOUNDRY_API_KEY", "mistral-large-4",
                                      reasoning_field="reasoning_content", base_url_env="AZURE_FOUNDRY_BASE_URL",
                                      stream=True),
}
CANDIDATES = ["mistral-large-4", "minimax-m3.1-flash", "step-5-preview"]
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
    base_url = os.environ.get(p.base_url_env, "") if p.base_url_env else p.base_url
    if not base_url:
        raise SystemExit(f"{p.base_url_env} is not set; add it to .env")
    if rate_log is not None or transport is not None:
        hooks = {"response": [rate_log.on_response]} if rate_log is not None else {}
        kwargs.setdefault("http_client", DefaultHttpxClient(event_hooks=hooks, transport=transport))
    return OpenAI(base_url=base_url, **kwargs)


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
    reasoning: str | None = None  # the model's reasoning text, as the endpoint returned it
    reasoning_field: str = "reasoning"  # where the harness passes it back (Provider.reasoning_field)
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
        self.reasoning_field, self.stream = p.reasoning_field, p.stream
        self.rate_log = RateLimitLog()
        client_kwargs = {"max_retries": REQUEST_RETRIES, "timeout": AGENT_TIMEOUT_S} | client_kwargs
        self.client = openai_client(provider, self.rate_log, **client_kwargs)

    def complete(self, messages: list[dict], tools: list[dict], effort: str) -> AssistantTurn:
        body = {"model": self.model_id, "messages": messages, "tools": tools, "reasoning_effort": effort,
                "max_tokens": self.max_tokens, "temperature": 1, "top_p": 1}
        if self.stream:
            resp, request = self._streamed(body)
        else:
            raw = self.client.chat.completions.with_raw_response.create(**body)
            resp, request = raw.parse(), raw.http_request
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
            reasoning_field=self.reasoning_field,
            request_body=json.loads(request.content),
            response_body=resp.model_dump(),
        )

    def _streamed(self, body: dict):
        """The same request with stream on: (the rebuilt response, the request sent).

        The client retries only until a stream starts. One that breaks later is asked for again here, within the
        same total of retries, and nothing from the broken one is kept. The client's timeout covers each wait for
        data, so the whole stream is also held to it, as a normal reply is."""
        from openai import APIError, APIStatusError
        from openai.types.chat import ChatCompletion

        retries_left = self.client.max_retries
        while True:
            try:
                raw = self.client.with_options(max_retries=retries_left).chat.completions.with_raw_response.create(
                    **body, stream=True, stream_options={"include_usage": True})
            except APIStatusError as e:
                if e.status_code == 400 and "content_filter" in str(e):
                    raise ContentFilterError(str(e)) from e
                raise
            retries_left -= int(raw.http_request.headers.get("x-stainless-retry-count", 0))
            deadline = time.monotonic() + float(self.client.timeout)
            try:
                rebuilt = stream_to_body(_until(raw.parse(), deadline))
                break
            except (APIError, StreamError, json.JSONDecodeError) as e:
                error = e if isinstance(e, StreamError) else StreamError(f"{type(e).__name__}: {e}")
                if _is_rate_limit(e):  # sent inside a stream that began with a 200
                    self.rate_log.rate_limited += 1
                    error = StreamError(f"Error code: 429 inside the stream: {e}")
                if retries_left <= 0:
                    raise error from e
                _sleep(min(8.0, 0.5 * 2 ** (self.client.max_retries - retries_left)))
                retries_left -= 1
        if rebuilt["choices"][0]["finish_reason"] == "content_filter":
            raise ContentFilterError("the reply ended with finish_reason content_filter")
        return ChatCompletion.construct(**rebuilt), raw.http_request


_sleep = time.sleep  # replaced in tests


def _is_rate_limit(e: Exception) -> bool:
    text = f"{getattr(e, 'code', '')} {getattr(e, 'type', '')} {getattr(e, 'body', '')}".lower()
    return any(x in text for x in ("429", "rate_limit", "ratelimit", "too_many_requests"))


def _until(stream, deadline: float):
    """The stream's chunks as dicts, given up on at the deadline."""
    try:
        for chunk in stream:
            if time.monotonic() > deadline:
                raise StreamError("the stream was still running at the client's timeout")
            yield chunk.model_dump(warnings=False)  # content may be a list, which the client's types don't allow
    finally:
        stream.close()


def _split_content(content) -> tuple[str, str]:
    """(reasoning, text) of a delta's content: a string, or Mistral's own list of thinking and text parts."""
    if not isinstance(content, list):
        return "", content or ""
    reasoning, text = "", ""
    for part in content:
        if part.get("type") == "thinking":
            inner = part.get("thinking") or ""
            reasoning += inner if isinstance(inner, str) else "".join(x.get("text") or "" for x in inner)
        else:
            text += part.get("text") or ""
    return reasoning, text


def stream_to_body(chunks) -> dict:
    """One chat completion, in the shape of a normal reply, from a stream's chunks. "stream" is added: the number of
    chunks and the delta field(s) the reasoning came in. A stream that stops before its finish_reason is an error."""
    text, reasoning, came_in, calls = "", "", [], []
    out: dict = {"id": None, "object": "chat.completion", "created": None, "model": None, "usage": None}
    finish, n = None, 0
    for chunk in chunks:
        n += 1
        for k in ("id", "created", "model", "usage", "system_fingerprint", "service_tier", "prompt_filter_results"):
            if chunk.get(k):
                out[k] = chunk[k]
        for choice in chunk.get("choices") or []:
            finish = choice.get("finish_reason") or finish
            delta = choice.get("delta") or {}
            thought, said = _split_content(delta.get("content"))
            text += said
            # one source per delta, so a server that sends the same text under two names isn't counted twice
            for name, piece in (("reasoning_content", delta.get("reasoning_content")),
                                ("reasoning", delta.get("reasoning")), ("content[thinking]", thought)):
                if piece:
                    reasoning += piece
                    if name not in came_in:
                        came_in.append(name)
                    break
            for d in delta.get("tool_calls") or []:
                _add_call_delta(calls, d)
    if finish is None:
        raise StreamError(f"the stream ended after {n} chunks without a finish_reason")
    message: dict = {"role": "assistant", "content": text or None}
    if reasoning:
        message["reasoning_content"] = reasoning
    if calls:
        message["tool_calls"] = [{"id": c["id"], "type": "function",
                                  "function": {"name": c["name"], "arguments": c["arguments"]}} for c in calls]
    return out | {"choices": [{"index": 0, "finish_reason": finish, "message": message}],
                  "stream": {"chunks": n, "reasoning_came_in": came_in}}


def _add_call_delta(calls: list[dict], d: dict) -> None:
    """Add one tool-call piece to the call it belongs to: the one with its index, unless it brings another id (some
    servers give every call index 0); without an index, the one with its id, or the last one."""
    index, call_id, fn = d.get("index"), d.get("id"), d.get("function") or {}
    same = [c for c in calls if (c["index"] == index if index is not None else not call_id or c["id"] == call_id)]
    call = same[-1] if same else None
    if call is None or (call_id and call["id"] and call["id"] != call_id):
        call = {"index": index, "id": None, "name": "", "arguments": ""}
        calls.append(call)
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or fn.get("name") or ""
    call["arguments"] += fn.get("arguments") or ""


class StreamError(RuntimeError):
    """A streamed reply broke off, or carried an error, and the retries ran out: a provider failure."""


class ContentFilterError(RuntimeError):
    """The provider's content filter blocked the request or the reply (Azure's default guardrails, DefaultV2). A
    provider failure, like NVIDIA Build's 422: a blocked reply must not be read as the agent pausing."""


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
