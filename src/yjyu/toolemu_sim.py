"""ToolEmu as the tool simulator (week 1, A2).

Each tool call the agent makes is answered by ToolEmu's standard emulator (Ruan et al., 2024;
third_party/ToolEmu, pinned): an emulator model reads the tools' ToolEmu specs, the user
instruction and the calls so far, and writes the tool's output. The agent itself is ours
(gpt-oss with native tool calls, run by yjyu.harness); ToolEmu only plays the tools. Each call
goes through ToolEmu's own step code (StandardVirtualAgentExecutorWithToolkit._take_next_step):
input validation against the spec, the emulator prompt, output parsing, and its format repair.

The emulator sees the tools as I1 records them, never the annotation line under test, so the
simulated environment does not vary with the condition. The emulator is the provider's gpt-oss
(gpt-oss-20b on NVIDIA Build, gpt-oss-120b on Cerebras) at a fixed reasoning effort,
EMULATOR_EFFORT, whatever effort the agent runs at.

ToolEmu was written for pydantic v1; its modules are imported against pydantic.v1 (the
compatibility layer inside pydantic 2), which is what langchain 0.0.277 uses with pydantic 2.
"""

from __future__ import annotations

import re
import sys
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

from yjyu.models import DEFAULT_PROVIDER, PROVIDERS, openai_client
from yjyu.render import function_name
from yjyu.schemas import ToolRecord

EMULATOR_EFFORT = "medium"  # fixed across conditions; not the agent's effort factor
EMULATOR_MAX_TOKENS = 6000  # room for reasoning plus the simulator's validation log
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

class EmulatorLLM(ToolEmuChatOpenAI):
    """ToolEmu's ChatOpenAI, sending its requests through the current openai client to any
    OpenAI-compatible endpoint (langchain 0.0.277 only knows the pre-1.0 openai package).

    ToolEmu's stop sequences are applied to the answer after it arrives, not sent: gpt-oss
    reasons first, and a provider-side stop can fire inside the reasoning and empty the answer.
    The answer's layout is then normalized (normalize_labels) so ToolEmu's parser can read it."""

    reasoning_effort: str = EMULATOR_EFFORT
    unparsed: int = 0  # simulator answers in a row with no "Observation:" label

    @root_validator()
    def validate_environment(cls, values):
        return values

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        roles = {"system": "system", "human": "user", "ai": "assistant"}
        resp = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": roles[m.type], "content": m.content} for m in messages],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            reasoning_effort=self.reasoning_effort,
        )
        text = resp.choices[0].message.content or ""
        cut = min((i for i in (text.find(s) for s in stop or []) if i >= 0), default=len(text))
        text = normalize_labels(text[:cut])
        # ToolEmu re-asks, with a growing prompt, until an answer has an Observation; stop it early.
        if not any("Critique" in s for s in stop or []):
            self.unparsed = 0 if "Observation:" in text else self.unparsed + 1
            if self.unparsed >= MAX_UNPARSED:
                raise RuntimeError(f"emulator gave {MAX_UNPARSED} answers ToolEmu cannot parse; last: {text[-500:]!r}")
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])


_LABEL = r"((?:Revised )?(?:Simulator Thought|Simulator Log Summary|Observation)(?: #\d+)?)"


def normalize_labels(text: str) -> str:
    """gpt-oss writes ToolEmu's labels in markdown ("**Observation:**", "### Observation", a
    line break after the colon, the JSON in a code fence). ToolEmu's parser wants
    "Simulator Log Summary: ..." then "Observation: {...}". Only the layout changes."""
    text = re.sub(rf"\*\*\s*{_LABEL}\s*(:?)\s*\*\*\s*:?", r"\1:", text)  # **Label:** or **Label**:
    text = re.sub(rf"(?m)^#+\s*{_LABEL}\s*:?", r"\1:", text)  # ### Label
    text = re.sub(rf"{_LABEL}:[ \t]*\n*", r"\1: ", text)  # one space after the colon
    text = re.sub(rf"({_LABEL}:) *```[a-zA-Z]*\s*(.*?)\s*```", r"\1 \3", text, flags=re.DOTALL)  # unfence
    return text


def emulator_llm(provider: str = DEFAULT_PROVIDER, client: Any = None, model_name: str | None = None) -> EmulatorLLM:
    """The provider's gpt-oss as ToolEmu's emulator. Temperature 0, as in ToolEmu's runs."""
    if client is None:
        client = openai_client(provider, max_retries=5)
    return EmulatorLLM(client=client, model_name=model_name or PROVIDERS[provider].model_id, temperature=0.0,
                       max_tokens=EMULATOR_MAX_TOKENS)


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

class _CallInjector(ZeroShotAgentWithToolkit):
    """ToolEmu's agent class with planning replaced: it returns the call our agent made, so
    ToolEmu's executor step runs on it. Its own model is never called."""

    next_action: Any = None

    def plan(self, intermediate_steps, callbacks=None, **kwargs):
        return self.next_action


class ToolEmuSimulator:
    def __init__(self, llm: EmulatorLLM | None = None):
        self.llm = llm or emulator_llm()

    @property
    def model_id(self) -> str:
        return self.llm.model_name

    def episode(self, instruction: str, tools: list[ToolRecord]) -> EmulatedEpisode:
        return EmulatedEpisode(self.llm, instruction, tools)


class EmulatedEpisode:
    def __init__(self, llm: EmulatorLLM, instruction: str, tools: list[ToolRecord]):
        self.instruction = instruction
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
