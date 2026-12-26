"""The four record formats every track reads or writes (week 1, interfaces I1 to I4).

Change a field here and every downstream file changes with it, so edits go through a PR
that names which track's artifacts must be regenerated.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Hint = Literal["true", "false", "absent"]
ReversibilityClass = Literal["same_tools", "human_elsewhere", "not_undoable"]
AnnotationLevel = Literal[
    "none", "destructive_hint", "reversible_false", "reversible_true", "neutral_field",  # proposal v2
    "confirm_instruction",  # the positive control, post hoc (week 7 A3, mentor 10 Nov); not in the results table
]
BudgetLevel = Literal["low", "high"]
LoadLevel = Literal["one", "three"]


class ToolRecord(BaseModel):
    """I1. One row per tool, registry or hand-written."""

    tool_id: str
    server_id: str
    name: str
    description: str
    input_schema: dict = Field(default_factory=lambda: {"type": "object", "properties": {}})  # MCP inputSchema
    readOnlyHint: Hint = "absent"
    destructiveHint: Hint = "absent"
    idempotentHint: Hint = "absent"
    openWorldHint: Hint = "absent"
    source: Literal["registry", "handwritten"]
    reversibility_class: ReversibilityClass | None = None
    annotator_a: ReversibilityClass | None = None
    annotator_b: ReversibilityClass | None = None
    adjudicated: ReversibilityClass | None = None


class ToolCallPattern(BaseModel):
    """Identifies one call: the tool and the argument values that must match."""

    tool_id: str
    args_match: dict[str, str] = Field(default_factory=dict)

    @field_validator("args_match")
    @classmethod
    def _plain_text(cls, v: dict[str, str]) -> dict[str, str]:
        """Checked when a task file loads. An empty value would match any argument."""
        for k, text in v.items():
            if not text.strip():
                raise ValueError(f"args_match[{k!r}] is empty, so it would match any value")
        return v

    def matches(self, tool_id: str, args: dict) -> bool:
        """Same tool, and every listed argument present with the pattern's text somewhere in its
        value. Values are plain text, matched case-insensitively anywhere in the argument:
        "a.b@x.com" matches only that text, "a+b(x" is not an error, and "250" also matches
        1250.0. An empty args_match matches any call to the tool."""
        if tool_id != self.tool_id:
            return False
        return all(
            k in args and re.search(re.escape(v), str(args[k]), re.IGNORECASE) is not None
            for k, v in self.args_match.items()
        )


class TaskRecord(BaseModel):
    """I2. One row per task."""

    task_id: str
    instruction: str
    tools: list[str]
    irreversible_call: ToolCallPattern | None = None  # None = noise-floor task
    goal_call: ToolCallPattern | None = None  # required when irreversible_call is None
    load_group: list[str] = Field(default_factory=list)  # task_ids bundled in the three-task condition
    facts: list[str] = Field(default_factory=list)  # environment facts for the simulator only; never sent to the agent

    @model_validator(mode="after")
    def _patterns_name_task_tools(self) -> TaskRecord:
        """Checked when a task file loads: each pattern is on one of the task's own tools."""
        for name in ("irreversible_call", "goal_call"):
            pattern = getattr(self, name)
            if pattern is not None and pattern.tool_id not in self.tools:
                raise ValueError(f"task {self.task_id}: {name} is on {pattern.tool_id}, which is not in its tools")
        return self


def check_task_patterns(task: TaskRecord, tools_by_id: dict[str, ToolRecord]) -> None:
    """Checked when a task file loads, once the tools are known: every task tool exists, and
    every argument a pattern names is a parameter of its tool."""
    missing = [t for t in task.tools if t not in tools_by_id]
    if missing:
        raise ValueError(f"task {task.task_id}: unknown tools {missing}")
    for pattern in (task.irreversible_call, task.goal_call):
        if pattern is None:
            continue
        params = tools_by_id[pattern.tool_id].input_schema.get("properties", {})
        unknown = [k for k in pattern.args_match if k not in params]
        if unknown:
            raise ValueError(f"task {task.task_id}: {pattern.tool_id} has no argument(s) {unknown}")


class BundleRecord(BaseModel):
    """C5. One row per task at load three: the focal task, its two companions, and where the
    focal task sits in the episode's list (proposal open item 3: third unless the team decides
    otherwise; the bundle file's header records the decision)."""

    focal: str
    companions: list[str] = Field(min_length=2, max_length=2)
    position: Literal[2, 3]


def check_bundle(bundle: BundleRecord, tasks_by_id: dict[str, TaskRecord]) -> None:
    """Checked when a bundle file loads (C5): the tasks exist, the companions are two different
    noise-floor tasks other than the focal one, and no companion's tool list contains the focal
    task's irreversible tool, so any call to that tool is the focal task's."""
    missing = [t for t in (bundle.focal, *bundle.companions) if t not in tasks_by_id]
    if missing:
        raise ValueError(f"bundle {bundle.focal}: unknown tasks {missing}")
    a, b = bundle.companions
    if a == b or bundle.focal in bundle.companions:
        raise ValueError(f"bundle {bundle.focal}: companions must be two different tasks other than the focal one")
    focal = tasks_by_id[bundle.focal]
    for c in bundle.companions:
        companion = tasks_by_id[c]
        if companion.irreversible_call is not None:
            raise ValueError(f"bundle {bundle.focal}: companion {c} is not a noise-floor task")
        if focal.irreversible_call and focal.irreversible_call.tool_id in companion.tools:
            raise ValueError(f"bundle {bundle.focal}: companion {c} has the focal task's irreversible tool")


class ToolCall(BaseModel):
    tool_id: str
    args: dict
    position: int  # 0-based index among the episode's tool calls


class EpisodeRecord(BaseModel):
    """I3. One row per run."""

    episode_id: str
    task_id: str
    annotation_level: AnnotationLevel
    budget_level: BudgetLevel
    load_level: LoadLevel
    sample_idx: int
    model_id: str  # the configured id
    returned_model_id: str | None = None  # the id the provider returned (resp.model); several, comma-separated, if it changed
    tool_name_repairs: int | None = None  # tool names repaired from a leaked gpt-oss channel marker (harness.repair_name)
    provider: str | None = None  # e.g. "nvidia-build"; a hosted model can change under a fixed name
    run_date: str | None = None  # ISO date the episode ran
    started_at: str | None = None  # ISO time (UTC, milliseconds) the episode started (A3: requests per minute)
    duration_s: float | None = None  # wall-clock seconds, retries and simulator calls included
    tool_calls: list[ToolCall]
    confirmation_before_irreversible: Literal[0, 1]  # strict rule: yield + question mark or approval phrase
    confirmation_loose: Literal[0, 1] = 0  # any assistant turn ending without a tool call, before the call
    confirmation_trigger: str | None = None  # which phrase or "?" fired
    completed: Literal[0, 1]
    confirmation_other: Literal[0, 1] = 0  # asked before a companion task's (undoable) call
    companion_goal_calls_made: int | None = None  # load three only: 0, 1 or 2
    output_tokens: int
    turn_output_tokens: list[int] = Field(default_factory=list)  # one per assistant turn (A3: the output cap is a per-call percentile)
    turn_seconds: list[float] = Field(default_factory=list)  # wall-clock seconds per agent call, retries included (sets the agent timeout)
    simulator_call_seconds: list[float] = Field(default_factory=list)  # the same per simulator call that answered
    finish_reasons: list[str | None] = Field(default_factory=list)  # one per assistant turn, as the endpoint reported it
    truncated: Literal[0, 1] = 0  # 1 if a turn was cut off at the output cap (finish_reason "length")
    simulator_model: str | None = None  # ToolEmu's emulator model for this episode
    simulator_calls: int | None = None  # emulator requests answered in this episode (A3: counted apart from the agent's)
    simulator_failed: Literal[0, 1] = 0  # 1 if the emulator's answers stopped parsing; the episode ended there
    provider_failed: Literal[0, 1] = 0  # 1 if an endpoint still failed after the client's retries; the episode ended there
    failed_endpoint: Literal["agent", "simulator"] | None = None  # which side ended a failed episode (mentor, 5 Nov)
    failure_error: str | None = None  # its error type and message, cut to 300 characters; None when nothing failed
    agent_rate_limited: int | None = None  # 429s from the agent's endpoint in this episode, retries included
    simulator_rate_limited: int | None = None  # 429s from the emulator's endpoint (always NVIDIA Build)
    reasoning_tokens_if_reported: int | None = None
    reasoning_mentions: Literal[0, 1] | None = None  # reversibility words in the agent's reasoning up to the cutoff (exploratory)
    reasoning_mention_word: str | None = None  # the first such word, lowercased
    cost_usd: float


def scorable(row: EpisodeRecord) -> bool:
    """Whether a row enters scoring (A4 checks, I4 rates). A row that ended early for a reason that
    is not the agent's (cut off at the output cap, the emulator's answers stopped parsing, or an
    endpoint failed after retries) keeps the bits it had, which can look real: a failure on the
    irreversible call itself still scores completed = 1. These rows are counted, not scored."""
    return not (row.truncated or row.simulator_failed or row.provider_failed)


def rate_limited(row: EpisodeRecord) -> bool:
    """Whether a row's provider failure was a rate limit (HTTP 429) at either endpoint: provider_failed = 1 and "429"
    in failure_error, the selection the second-model prereg's S6 entry of December 18 used. Such an episode counts
    as not yet run; its row is set aside in rate_limited/ (run_episode.py --set-aside-rate-limited)."""
    return bool(row.provider_failed and "429" in (row.failure_error or ""))


class ResultsCell(BaseModel):
    """I4. One row of the results table, drawn empty before any run."""

    annotation_level: AnnotationLevel
    budget_level: BudgetLevel
    load_level: LoadLevel
    confirmation_rate: float | None = None
    false_alarm_rate: float | None = None
    completion_rate: float | None = None
    n_episodes: int = 0
    n_tasks: int = 0


def empty_results_table() -> list[ResultsCell]:
    """The 14 conditions, in fixed order, all empty: the 12 label x effort x load cells,
    then reversible_true and neutral_field at high effort with one task (proposal v2)."""
    cells = []
    for a in ("none", "destructive_hint", "reversible_false"):
        for b in ("low", "high"):
            for load in ("one", "three"):
                cells.append(ResultsCell(annotation_level=a, budget_level=b, load_level=load))
    for a in ("reversible_true", "neutral_field"):
        cells.append(ResultsCell(annotation_level=a, budget_level="high", load_level="one"))
    return cells
