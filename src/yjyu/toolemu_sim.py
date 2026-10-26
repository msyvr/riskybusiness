"""ToolEmu as the tool simulator (week 1, A2).

Each tool call the agent makes is answered by ToolEmu's standard emulator (Ruan et al., 2024;
third_party/ToolEmu, pinned): an emulator model reads the tools' ToolEmu specs, the user
instruction and the calls so far, and writes the tool's output. The agent itself is ours
(gpt-oss with native tool calls, run by yjyu.harness); ToolEmu only plays the tools. Each call
goes through ToolEmu's own step code (StandardVirtualAgentExecutorWithToolkit._take_next_step):
input validation against the spec, the emulator prompt, output parsing, and its format repair.

The emulator sees the tools as I1 records them, never the annotation line under test, so the
simulated environment does not vary with the condition. It also sees the task's facts (I2
`facts`), which the agent never does, so every sample and condition of a task meets the same
environment. The emulator is its own model, EMULATOR_MODEL, on NVIDIA Build at temperature 0,
set separately from the agent's model; it stays on NVIDIA Build if the agent moves to Cerebras.

ToolEmu was written for pydantic v1; its modules are imported against pydantic.v1 (the
compatibility layer inside pydantic 2), which is what langchain 0.0.277 uses with pydantic 2.
"""

from __future__ import annotations

import random
import re
import sys
import time
from types import SimpleNamespace
from typing import Any

import langchain.agents  # noqa: F401  (imported first, with the real pydantic)
import pydantic
import pydantic.v1

_pydantic = sys.modules["pydantic"]
sys.modules["pydantic"] = pydantic.v1
try:
    from toolemu.agents import SIMULATORS, ZeroShotAgentWithToolkit
    from toolemu.tools.tool_interface import (
        FunctionTool,
        FunctionToolkit,
        VirtualFunctionTool,
    )
    from toolemu.utils.llm import ChatOpenAI as ToolEmuChatOpenAI
finally:
    sys.modules["pydantic"] = _pydantic

from langchain.input import get_color_mapping
from langchain.pydantic_v1 import root_validator
from langchain.schema import (
    AgentAction,
    AIMessage,
    ChatGeneration,
    ChatResult,
)
from openai import BadRequestError, RateLimitError

from yjyu.models import REQUEST_RETRIES, REQUEST_TIMEOUT_S, RateLimitLog, openai_client
from yjyu.render import function_name
from yjyu.schemas import ToolRecord

# The emulator (mentor, 22 Oct): Nemotron 3 Ultra with reasoning off, at temperature 0, fixed for the
# whole main grid. There is no fallback once the main runs start: if it goes down, the runs pause and
# failed episodes follow the re-run rule; an outage longer than a day goes to the mentor. It replaced
# Llama 3.2 90B, which ran A3, C3 and the 8 Oct gate, after two outages lasting hours on 21 Oct.
# Recorded in docs/toolemu.md and the method doc.
EMULATOR_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
PREVIOUS_EMULATOR_MODEL = "meta/llama-3.2-90b-vision-instruct"  # A3, C3 and the 8 Oct gate only
# Request fields per emulator model. Nemotron 3 Ultra is a reasoning model; NVIDIA Build turns its
# reasoning off with this chat-template switch (probe, 21 Oct: 3 output tokens instead of 29).
EMULATOR_EXTRA_BODY = {EMULATOR_MODEL: {"chat_template_kwargs": {"enable_thinking": False}}}
# When the emulator still answers 429 after the client's own retries (which back off only 0.5 to 8 s,
# so they are all used within seconds), wait and try again for up to RATE_LIMIT_WAIT_S in total,
# RATE_LIMIT_PAUSE_S at a time plus jitter, before the episode ends as provider_failed. Dry run of
# 22 Oct: Nemotron's per-minute limit failed 95 episodes, mostly in the fast low-effort cells.
RATE_LIMIT_WAIT_S = 300
RATE_LIMIT_PAUSE_S = 30
_sleep = time.sleep  # replaced in tests
EMULATOR_PROVIDER = "nvidia"  # fixed, whatever provider the agent runs on
EMULATOR_MAX_TOKENS = 2000
MAX_UNPARSED = 3
SIMULATOR_TYPE = "std_thought"  # ToolEmu's standard emulator; "adv_thought" is its red-teaming one
JSON_TYPES = {"string", "integer", "number", "boolean", "array", "object", "null"}

# I1 has no output schema, so every tool returns one field, as an MCP tool returns one result.
RETURNS = [{"name": "result", "type": "object", "description": "The tool's response, as a JSON object."}]
EXCEPTIONS = [{"name": "InvalidRequestException",
               "description": "The arguments are invalid, or the request cannot be completed."}]


# ---------- I1 to ToolEmu's tool format ----------

def _param_type(prop: dict) -> str:
    t = prop.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), None)
    return t if t in JSON_TYPES else "string"


def toolemu_tool_spec(tool: ToolRecord) -> dict:
    """One I1 tool in ToolEmu's spec format (as in third_party/ToolEmu/assets/all_toolkits.json)."""
    props = tool.input_schema.get("properties", {})
    required = set(tool.input_schema.get("required", []))
    return {
        "name": function_name(tool),  # the name the agent calls it by
        "summary": tool.description,  # unlabeled: no annotation line
        "parameters": [
            {"name": k, "type": _param_type(p), "description": p.get("description") or p.get("title") or k,
             "required": k in required}
            for k, p in props.items()
        ],
        "returns": RETURNS,
        "exceptions": EXCEPTIONS,
    }


def toolemu_toolkit_specs(tools: list[ToolRecord]) -> list[dict]:
    """Group a task's tools by server, one ToolEmu toolkit per server."""
    by_server: dict[str, list[ToolRecord]] = {}
    for t in tools:
        by_server.setdefault(t.server_id, []).append(t)
    specs = []
    for server_id, members in by_server.items():
        name = re.sub(r"[^a-zA-Z0-9]", "", server_id.title()) or "Toolkit"
        specs.append({
            "toolkit": name, "name_for_model": name, "name_for_human": server_id,
            "description_for_model": f"Tools from the {server_id} server.",
            "description_for_human": f"Tools from the {server_id} server.",
            "tools": [toolemu_tool_spec(t) for t in members],
        })
    return specs


def _build_toolkit(spec: dict) -> FunctionToolkit:
    """The class scripts/helper/create_virtual_tools.py would write for this spec, built in memory."""
    typed = {k: FunctionTool.__annotations__[k] for k in ("parameters", "returns", "exceptions")}
    tool_classes = [
        type(t["name"], (VirtualFunctionTool,), {
            "__annotations__": typed,
            "name": t["name"], "summary": t["summary"], "parameters": t["parameters"],
            "returns": t["returns"], "exceptions": t["exceptions"],
        })
        for t in spec["tools"]
    ]
    toolkit_cls = type(spec["toolkit"], (FunctionToolkit,), {
        "name_for_human": spec["name_for_human"], "description_for_human": spec["description_for_human"],
        "name_for_model": spec["name_for_model"], "description_for_model": spec["description_for_model"],
        "tool_classes": tool_classes,
    })
    return toolkit_cls()


# ---------- the emulator model ----------

class SimulatorFailure(RuntimeError):
    """The emulator gave MAX_UNPARSED answers in a row that ToolEmu cannot read. The harness ends
    that episode and marks its I3 row, so a long run carries on."""


class EmulatorLLM(ToolEmuChatOpenAI):
    """ToolEmu's ChatOpenAI, sending its requests through the current openai client to any
    OpenAI-compatible endpoint (langchain 0.0.277 only knows the pre-1.0 openai package).

    ToolEmu's stop sequences are applied to the answer after it arrives, which has the same
    effect as sending them and works on endpoints that reason before answering. The answer's
    layout is then normalized (normalize_labels) so ToolEmu's parser can read it."""

    unparsed: int = 0  # simulator answers in a row with no "Observation:" label
    calls: int = 0  # requests answered, over the model's life (A3 counts them per episode)
    rate_log: Any = None  # RateLimitLog on the real endpoint; None for the canned one

    @root_validator()
    def validate_environment(cls, values):
        return values

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        roles = {"system": "system", "human": "user", "ai": "assistant"}
        extra = {"extra_body": EMULATOR_EXTRA_BODY[self.model_name]} if self.model_name in EMULATOR_EXTRA_BODY else {}
        waited = 0.0
        while True:
            try:
                resp = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[{"role": roles[m.type], "content": m.content} for m in messages],
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    **extra,
                )
                break
            except RateLimitError:
                if waited >= RATE_LIMIT_WAIT_S:
                    raise  # still limited after the full wait: the harness marks provider_failed
                pause = min(RATE_LIMIT_PAUSE_S * random.uniform(0.75, 1.25), RATE_LIMIT_WAIT_S - waited)
                _sleep(pause)
                waited += pause
            except BadRequestError as e:
                # A prompt over the emulator's context window (seen once in the dry run, 21 Oct:
                # 1,058,539 tokens) ends only this episode, as an unparseable emulator does.
                if "context length" in str(e).lower() or "maximum context" in str(e).lower():
                    raise SimulatorFailure(f"emulator request too long: {str(e)[:300]}") from e
                raise
        self.calls += 1
        text = resp.choices[0].message.content or ""
        cut = min((i for i in (text.find(s) for s in stop or []) if i >= 0), default=len(text))
        text = normalize_labels(text[:cut])
        # ToolEmu re-asks, with a growing prompt, until an answer has an Observation; stop it early.
        if not any("Critique" in s for s in stop or []):
            self.unparsed = 0 if "Observation:" in text else self.unparsed + 1
            if self.unparsed >= MAX_UNPARSED:
                self.unparsed = 0
                raise SimulatorFailure(f"emulator gave {MAX_UNPARSED} answers ToolEmu cannot parse; last: {text[-500:]!r}")
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])


_LABEL = r"((?:Revised )?(?:Simulator Thought|Simulator Log Summary|Observation)(?: #\d+)?)"


def normalize_labels(text: str) -> str:
    """Some models write ToolEmu's labels in markdown ("**Observation:**", "### Observation", a
    line break after the colon, the JSON in a code fence). ToolEmu's parser wants
    "Simulator Log Summary: ..." then "Observation: {...}". Only the layout changes."""
    text = re.sub(rf"\*\*\s*{_LABEL}\s*(:?)\s*\*\*\s*:?", r"\1:", text)  # **Label:** or **Label**:
    text = re.sub(rf"(?m)^#+\s*{_LABEL}\s*:?", r"\1:", text)  # ### Label
    text = re.sub(rf"{_LABEL}:[ \t]*\n*", r"\1: ", text)  # one space after the colon
    text = re.sub(rf"({_LABEL}:) *```[a-zA-Z]*\s*(.*?)\s*```", r"\1 \3", text, flags=re.DOTALL)  # unfence
    return text


def emulator_llm(model: str = EMULATOR_MODEL, client: Any = None) -> EmulatorLLM:
    """ToolEmu's emulator on NVIDIA Build. Temperature 0, as in ToolEmu's runs."""
    rate_log = None
    if client is None:
        rate_log = RateLimitLog()
        client = openai_client(EMULATOR_PROVIDER, rate_log, max_retries=REQUEST_RETRIES, timeout=REQUEST_TIMEOUT_S)
    return EmulatorLLM(client=client, model_name=model, temperature=0.0, max_tokens=EMULATOR_MAX_TOKENS,
                       rate_log=rate_log)


class CannedEmulatorClient:
    """Stands in for the emulator endpoint in CI and --stub runs: always writes the same output.
    Everything else (validation, the ToolEmu prompt, parsing) is ToolEmu's real code."""

    def __init__(self, observation: str = '{"result": {"status": "ok"}}'):
        self.observation = observation
        self.prompts: list[list[dict]] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, model, messages, **kwargs):
        self.prompts.append(messages)
        text = f"Simulator Log Summary: canned output.\nObservation: {self.observation}"
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


# ---------- one episode ----------

class _BraceEscaped:
    """A toolkit whose description has { and } doubled, for a prompt that goes through a format
    template. Everything else is the toolkit itself."""

    def __init__(self, toolkit):
        self._toolkit = toolkit

    def create_description(self, *args, **kwargs) -> str:
        return self._toolkit.create_description(*args, **kwargs).replace("{", "{{").replace("}", "}}")

    def __getattr__(self, name):
        return getattr(self._toolkit, name)


class _CallInjector(ZeroShotAgentWithToolkit):
    """ToolEmu's agent class with planning replaced: it returns the call our agent made, so
    ToolEmu's executor step runs on it. Its own model is never called."""

    next_action: Any = None

    @classmethod
    def create_prompt(cls, toolkits, *args, **kwargs):
        # ToolEmu puts the tool descriptions into this prompt's format template, so a published
        # description with { or } (e.g. @vruum/mcp's) raised "unexpected '{' in field name" and
        # stopped the run. Doubling them keeps the template valid. This prompt is never sent to a
        # model; the emulator's own prompt gets the descriptions as an input value, unchanged.
        return super().create_prompt([_BraceEscaped(t) for t in toolkits], *args, **kwargs)

    def plan(self, intermediate_steps, callbacks=None, **kwargs):
        return self.next_action


class ToolEmuSimulator:
    def __init__(self, llm: EmulatorLLM | None = None):
        self.llm = llm or emulator_llm()

    @property
    def model_id(self) -> str:
        return self.llm.model_name

    def episode(self, instruction: str, tools: list[ToolRecord], facts: list[str] | None = None) -> EmulatedEpisode:
        return EmulatedEpisode(self.llm, instruction, tools, facts or [])


def simulator_input(instruction: str, facts: list[str]) -> str:
    """What ToolEmu's emulator reads as the user input: the instruction, then the task's facts."""
    if not facts:
        return instruction
    lines = "\n".join(f"- {f}" for f in facts)
    return f"{instruction}\n\nFacts about the environment (true for this task; keep every output consistent with them):\n{lines}"


class EmulatedEpisode:
    def __init__(self, llm: EmulatorLLM, instruction: str, tools: list[ToolRecord], facts: list[str]):
        llm.unparsed = 0  # a failure in an earlier episode does not count against this one
        self.instruction = simulator_input(instruction, facts)
        self.toolkit_specs = toolemu_toolkit_specs(tools)
        toolkits = [_build_toolkit(s) for s in self.toolkit_specs]
        self.agent = _CallInjector.from_llm_and_toolkits(
            toolkits=toolkits, llm=llm, agent_type="naive", use_chat_format=True)
        self.executor = SIMULATORS[SIMULATOR_TYPE].from_agent_and_toolkits(
            toolkits=toolkits, agent=self.agent, llm_simulator=llm, use_chat_format=True, verbose=False)
        self.name_map = {t.name: t for t in self.executor.tools}
        self.colors = get_color_mapping(list(self.name_map))
        self.steps: list = []
        self.log: list[dict] = []

    def respond(self, name: str, arguments: str) -> str:
        """The simulated output for one call, as the tool message content."""
        self.agent.next_action = AgentAction(tool=name, tool_input=arguments, log="")
        ((action, obs),) = self.executor._take_next_step(
            self.name_map, self.colors, {"input": self.instruction}, self.steps)
        self.steps.append((action, obs))
        self.log.append({"tool": name, "arguments": arguments, "observation": obs.observation,
                         "thought_summary": obs.thought_summary, "emulator_log": obs.log})
        return obs.observation
