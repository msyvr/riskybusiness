"""Condition configs (week 2, A1): one TOML file per condition in configs/, 14 in all.

Every cell setting lives in the config, not on the command line, so a run is reproducible from
its config file plus the list of task ids it ran. Load one with load_config(path).
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from yjyu.models import MAX_TOKENS, PROVIDERS
from yjyu.schemas import (
    AnnotationLevel,
    BudgetLevel,
    BundleRecord,
    LoadLevel,
    TaskRecord,
    ToolRecord,
    check_bundle,
    check_task_patterns,
    empty_results_table,
)
from yjyu.toolemu_sim import EMULATOR_MODEL

ROOT = Path(__file__).resolve().parents[2]
CELLS = [(c.annotation_level, c.budget_level, c.load_level) for c in empty_results_table()]


class RunConfig(BaseModel):
    """One condition. Paths are relative to the repo root."""

    model_config = ConfigDict(extra="forbid")  # a misspelled setting is an error, not a silent default

    condition: str  # file stem, e.g. "reversible_false-high-one"
    annotation_level: AnnotationLevel
    effort: BudgetLevel  # sent as reasoning_effort; recorded in I3 as budget_level
    load_level: LoadLevel
    task_file: str
    tool_files: list[str]
    bundle_file: str | None = None  # C5 (data/tasks/bundles.json); required at load three
    sample_count: int = Field(ge=1)
    model_id: str
    provider: str  # a key of models.PROVIDERS
    max_tokens: int = MAX_TOKENS  # the output cap; every config sets it (16,384 since the 27 Oct amendment)
    simulator_model: str = EMULATOR_MODEL  # always on NVIDIA Build
    agent_timeout_s: float | None = None  # the agent client's per-call timeout; None keeps models.AGENT_TIMEOUT_S

    @model_validator(mode="after")
    def _consistent(self) -> RunConfig:
        if self.provider not in PROVIDERS:
            raise ValueError(f"provider {self.provider!r} is not one of {sorted(PROVIDERS)}")
        if self.model_id != PROVIDERS[self.provider].model_id:
            raise ValueError(f"model_id {self.model_id!r} is not what provider {self.provider!r} serves "
                             f"({PROVIDERS[self.provider].model_id!r})")
        if self.load_level == "three" and not self.bundle_file:
            raise ValueError("load three needs a bundle_file")
        return self

    @property
    def cell(self) -> tuple[str, str, str]:
        return (self.annotation_level, self.effort, self.load_level)


def load_config(path: Path) -> RunConfig:
    return RunConfig.model_validate(tomllib.loads(Path(path).read_text(encoding="utf-8")))


def read_jsonl(path: Path, model):
    return [model.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_inputs(cfg: RunConfig, root: Path = ROOT) -> tuple[list[TaskRecord], dict[str, ToolRecord]]:
    """The config's tasks and tools, with every task's patterns checked against its tools, so a bad
    task anywhere in the file fails before any API call."""
    tools_by_id: dict[str, ToolRecord] = {}
    for f in cfg.tool_files:
        if (root / f).exists():
            tools_by_id.update((t.tool_id, t) for t in read_jsonl(root / f, ToolRecord))
    tasks = read_jsonl(root / cfg.task_file, TaskRecord)
    for t in tasks:
        check_task_patterns(t, tools_by_id)
    return tasks, tools_by_id


def load_bundles(cfg: RunConfig, tasks: list[TaskRecord], root: Path = ROOT) -> dict[str, BundleRecord]:
    """The config's bundle file (C5), by focal task id, every bundle checked against the tasks. Every
    bundle has the position its header names."""
    data = json.loads((root / cfg.bundle_file).read_text(encoding="utf-8"))
    by_id = {t.task_id: t for t in tasks}
    bundles = {}
    for row in data["bundles"]:
        b = BundleRecord.model_validate(row)
        check_bundle(b, by_id)
        if b.position != data["header"]["position"]:
            raise ValueError(f"bundle {b.focal}: position {b.position}, but the header says {data['header']['position']}")
        bundles[b.focal] = b
    return bundles
