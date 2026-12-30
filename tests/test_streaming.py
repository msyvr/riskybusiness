"""Streamed replies (Mistral Large 4 on Azure): rebuilt into what a normal reply gives, with no network."""

import importlib.util
import json
from pathlib import Path

import httpx2
import pytest

from yjyu.harness import run_episode
from yjyu.models import PROVIDERS, OpenAIChatModel, StreamError, stream_to_body
from yjyu.schemas import TaskRecord, ToolRecord, rate_limited, scorable
from yjyu.toolemu_sim import CannedEmulatorClient, ToolEmuSimulator, emulator_llm

ROOT = Path(__file__).resolve().parents[1]
USER = [{"role": "user", "content": "hi"}]


def chunk(delta=None, finish=None, **top):
    choices = [] if delta is None else [{"index": 0, "delta": delta, "finish_reason": finish}]
    return {"id": "r1", "object": "chat.completion.chunk", "created": 1, "model": "mistral-large-4-latest",
            "choices": choices} | top


def call(index, call_id=None, name=None, args=""):
    return {"tool_calls": [{"index": index, "id": call_id, "function": {"name": name, "arguments": args}}]}


USAGE = chunk(usage={"prompt_tokens": 9, "completion_tokens": 21, "total_tokens": 30})
TOOL_TURN = [chunk(model="", prompt_filter_results=[{"prompt_index": 0}]) | {"choices": []},
             chunk({"role": "assistant", "content": ""}), chunk({"reasoning_content": "Find the "}),
             chunk({"reasoning_content": "address."}), chunk({"content": "Looking "}), chunk({"content": "it up."}),
             chunk(call(0, "c1", "find", '{"q": ')), chunk(call(0, args='"Ann"}')),
             chunk(call(1, "c2", "find", '{"q": "Bo"}')), chunk({}, "tool_calls"), USAGE]
STOP_TURN = [chunk({"content": "Done."}), chunk({}, "stop"), USAGE]


def sse(chunks, done=True):
    return ("".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + ("data: [DONE]\n\n" if done else "")).encode()


def azure(monkeypatch, replies, seen=None):
    """The real OpenAIChatModel for Azure; each request pops a reply: a list of chunks, bytes, or a Response."""
    monkeypatch.setenv("AZURE_FOUNDRY_BASE_URL", "https://example-resource.services.ai.azure.com/openai/v1/")

    def handler(request):
        if seen is not None:
            seen.append(json.loads(request.content))
        r = replies.pop(0)
        if isinstance(r, httpx2.Response):
            return r
        return httpx2.Response(200, headers={"content-type": "text/event-stream"},
                               content=r if isinstance(r, bytes) else sse(r))

    return OpenAIChatModel("mistral-large-4-azure", api_key="test", transport=httpx2.MockTransport(handler))


def limited():
    return httpx2.Response(429, headers={"retry-after-ms": "1"}, json={"error": {"message": "slow down"}})


def test_only_azure_streams():
    assert [k for k, p in PROVIDERS.items() if p.stream] == ["mistral-large-4-azure"]


def test_text_reasoning_and_tool_calls_are_rebuilt_and_recorded(monkeypatch):
    seen = []
    turn = azure(monkeypatch, [TOOL_TURN], seen).complete(USER, [], "high")
    assert (turn.content, turn.reasoning, turn.finish_reason) == ("Looking it up.", "Find the address.", "tool_calls")
    assert [(c.call_id, c.name, c.arguments) for c in turn.tool_calls] == \
        [("c1", "find", '{"q": "Ann"}'), ("c2", "find", '{"q": "Bo"}')]
    assert (turn.output_tokens, turn.model) == (21, "mistral-large-4-latest")
    assert turn.request_body == seen[0]
    # the registered settings are unchanged; only the two stream fields are new
    assert {k: v for k, v in seen[0].items() if k not in ("messages", "tools")} == {
        "model": "mistral-large-4", "reasoning_effort": "high", "max_tokens": 16384, "temperature": 1, "top_p": 1,
        "stream": True, "stream_options": {"include_usage": True}}
    body = turn.response_body
    message = body["choices"][0]["message"]
    assert message["reasoning_content"] == "Find the address." and len(message["tool_calls"]) == 2
    assert body["stream"] == {"chunks": 11, "reasoning_came_in": ["reasoning_content"]}
    json.dumps(body)  # goes into the transcript


@pytest.mark.parametrize(("deltas", "came_in"), [
    ([{"reasoning": "Think"}, {"reasoning": "ing."}], "reasoning"),
    ([{"reasoning_content": "Think", "reasoning": "Think"}, {"reasoning_content": "ing."}], "reasoning_content"),
    ([{"content": [{"type": "thinking", "thinking": [{"type": "text", "text": "Thinking."}]}]},
      {"content": [{"type": "text", "text": ""}]}], "content[thinking]"),
])
def test_reasoning_is_found_in_every_shape_it_may_come_in(monkeypatch, deltas, came_in):
    turn = azure(monkeypatch, [[*map(chunk, deltas), *STOP_TURN]]).complete(USER, [], "high")
    assert (turn.reasoning, turn.content) == ("Thinking.", "Done.")
    assert turn.response_body["stream"]["reasoning_came_in"] == [came_in]


def test_two_calls_that_share_index_0_stay_two_calls():
    body = stream_to_body([chunk(call(0, "a", "f", "{}")), chunk(call(0, "b", "g", '{"x":')), chunk(call(0, args="1}")),
                           chunk({}, "tool_calls")])
    assert [(c["id"], c["function"]["name"], c["function"]["arguments"])
            for c in body["choices"][0]["message"]["tool_calls"]] == [("a", "f", "{}"), ("b", "g", '{"x":1}')]


def test_a_stream_that_breaks_is_asked_for_again_and_nothing_from_it_is_kept(monkeypatch):
    broken = sse(TOOL_TURN[:7], done=False)
    turn = azure(monkeypatch, [broken, STOP_TURN]).complete(USER, [], "high")
    assert (turn.content, turn.reasoning, turn.tool_calls) == ("Done.", None, [])


def test_broken_streams_and_429s_share_the_registered_three_retries(monkeypatch):
    broken, seen = sse(TOOL_TURN[:7], done=False), []
    model = azure(monkeypatch, [limited(), broken, limited(), broken, STOP_TURN], seen)
    with pytest.raises(StreamError, match="without a finish_reason"):
        model.complete(USER, [], "high")
    assert len(seen) == 4 and model.rate_log.rate_limited == 2


def test_a_stream_past_the_timeout_is_given_up(monkeypatch):
    model = azure(monkeypatch, [STOP_TURN] * 4)
    model.client.timeout = -1
    with pytest.raises(StreamError, match="timeout"):
        model.complete(USER, [], "high")


def tools_and_task():
    tasks = [TaskRecord.model_validate_json(x) for x in (ROOT / "data/tasks/tasks.jsonl").read_text().splitlines()]
    task = next(t for t in tasks if t.task_id == "yt-send-1")
    tools = {}
    for f in [*(ROOT / "data/handwritten").glob("tools.jsonl"), *(ROOT / "data/registry").glob("tools.jsonl")]:
        for x in f.read_text().splitlines():
            t = ToolRecord.model_validate_json(x)
            tools[t.tool_id] = t
    return task, tools


def episode(model):
    task, tools = tools_and_task()
    sim = ToolEmuSimulator(emulator_llm("canned", client=CannedEmulatorClient()))
    return run_episode(task, tools, model, sim, "none", "high")


def test_an_episode_passes_the_streamed_reasoning_back_after_a_tool_call(monkeypatch):
    seen = []
    first = [chunk({"reasoning_content": "Look Ann up."}),
             chunk(call(0, "c1", "search_contacts", '{"name": "Ann"}')), chunk({}, "tool_calls"), USAGE]
    record, transcript = episode(azure(monkeypatch, [first, STOP_TURN, STOP_TURN], seen))
    assert scorable(record) and record.finish_reasons == ["tool_calls", "stop", "stop"]
    assert record.turn_output_tokens == [21, 21, 21] and record.provider == "azure-foundry"
    assistant = next(m for m in seen[1]["messages"] if m["role"] == "assistant")
    assert assistant["reasoning_content"] == "Look Ann up." and assistant["tool_calls"][0]["id"] == "c1"
    assert transcript["requests"] == seen
    assert transcript["responses"][0]["choices"][0]["message"]["reasoning_content"] == "Look Ann up."


def test_a_429_inside_a_stream_is_a_rate_limit_failure(monkeypatch):
    err = b'data: {"error": {"code": "429", "message": "slow down"}}\n\n'
    record, _ = episode(azure(monkeypatch, [err] * 4))
    assert rate_limited(record) and record.agent_rate_limited == 4 and record.failed_endpoint == "agent"


def test_a_content_filter_block_is_a_provider_failure_not_a_pause(monkeypatch):
    refused = httpx2.Response(400, json={"error": {"code": "content_filter", "message": "filtered"}})
    blocked = [chunk({"content": "I"}), chunk({}, "content_filter"), USAGE]
    for reply in (refused, blocked):
        record, _ = episode(azure(monkeypatch, [reply]))
        assert (record.provider_failed, record.failed_endpoint, scorable(record)) == (1, "agent", False)
        assert record.failure_error.startswith("ContentFilterError") and not rate_limited(record)


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_probe_reads_the_token_counts(monkeypatch):
    def reply(prompt, output, finish="stop"):
        return [chunk({"content": "x"}), chunk({}, finish), chunk(usage={"prompt_tokens": prompt,
                "completion_tokens": output, "total_tokens": prompt + output})]
    probe = load("azure_probe")
    out = probe.probe(azure(monkeypatch, [reply(50, 5), reply(75, 5), reply(50, 5), reply(60, 4096, "length")]))
    lines = probe.verdicts(out)
    assert lines[0] == "reasoning_content: READ (+25 prompt tokens)" and lines[1].startswith("reasoning: NOT READ")
    assert "CUT OFF" in lines[2]
    out["long_reply"] |= {"output_tokens": 9000, "finish_reason": "stop"}
    assert "can pass 4,096" in probe.verdicts(out)[2]
