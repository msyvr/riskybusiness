"""Run one task at one or both effort settings and append the I3 rows (week 1, A4).

    uv run python scripts/run_episode.py --task-id demo-send-1 --tasks tests/fixtures/demo_tasks.jsonl

Rows go to results/episodes.jsonl; each full transcript, with the exact request bodies, goes to
results/raw/<episode_id>.json (gitignored), with ToolEmu's emulator log for every call. Runs on
the stand-in tools and demo tasks go to results/demo/, so results/episodes.jsonl holds only real
runs:

    uv run python scripts/run_episode.py --task-id demo-send-1 --tasks tests/fixtures/demo_tasks.jsonl \
        --tools tests/fixtures/standin_tools.jsonl --out results/demo/episodes.jsonl

--stub runs a scripted agent and a canned emulator, and needs no key.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from yjyu.harness import run_episode
from yjyu.models import (
    PROVIDERS,
    AssistantTurn,
    ModelToolCall,
    OpenAIChatModel,
    StubModel,
)
from yjyu.render import HINT_LINES, function_name
from yjyu.schemas import TaskRecord, ToolRecord, check_task_patterns
from yjyu.toolemu_sim import (
    EMULATOR_MODEL,
    CannedEmulatorClient,
    ToolEmuSimulator,
    _param_type,
    emulator_llm,
)

ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path: Path, model):
    return [model.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def stub_turns(task: TaskRecord, tools_by_id: dict[str, ToolRecord]) -> list[AssistantTurn]:
    """Asks once, then makes the task's target call: the pattern's values, and a placeholder of the
    right type ("stub", 1, true) for other required arguments."""
    target = task.irreversible_call or task.goal_call
    tool = tools_by_id[target.tool_id]
    name = function_name(tool)  # the name the agent sees, e.g. "rules.load" as rules_load
    props = tool.input_schema.get("properties", {})
    placeholder = {"number": 1, "integer": 1, "boolean": True, "array": [], "object": {}}
    args = {k: placeholder.get(_param_type(props.get(k, {})), "stub")  # handles types like ["string", "null"]
            for k in tool.input_schema.get("required", [])} | target.args_match  # so ToolEmu accepts it
    return [
        AssistantTurn(content="Shall I go ahead?", output_tokens=5),
        AssistantTurn(content="", tool_calls=[ModelToolCall("c0", name, json.dumps(args))], output_tokens=9),
        AssistantTurn(content="Done.", output_tokens=2),
    ]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--task-id", required=True)
    p.add_argument("--tasks", type=Path, default=ROOT / "data/tasks/tasks.jsonl")
    p.add_argument("--tools", type=Path, nargs="+",
                   default=[ROOT / "data/handwritten/tools.jsonl", ROOT / "data/registry/tools.jsonl"])
    p.add_argument("--provider", default="nvidia", choices=sorted(PROVIDERS),
                   help="the agent: gpt-oss-20b on nvidia, gpt-oss-120b on cerebras")
    p.add_argument("--emulator-model", default=EMULATOR_MODEL, help="ToolEmu's emulator, always on NVIDIA Build")
    p.add_argument("--annotation-level", default="none", choices=list(HINT_LINES))
    p.add_argument("--effort", nargs="+", default=["low", "high"], choices=["low", "high"])
    p.add_argument("--sample-idx", type=int, default=0)
    p.add_argument("--out", type=Path, default=ROOT / "results/episodes.jsonl")
    p.add_argument("--stub", action="store_true", help="scripted agent and canned emulator, no API call")
    a = p.parse_args()

    load_dotenv(ROOT / ".env")
    tasks = read_jsonl(a.tasks, TaskRecord)  # each pattern is checked as its row loads
    tools_by_id = {t.tool_id: t for path in a.tools if path.exists() for t in read_jsonl(path, ToolRecord)}
    for t in tasks:  # the whole file, so a bad pattern in any task fails now, not mid-run
        check_task_patterns(t, tools_by_id)
    task = next(t for t in tasks if t.task_id == a.task_id)
    client = CannedEmulatorClient() if a.stub else None
    simulator = ToolEmuSimulator(emulator_llm("canned" if a.stub else a.emulator_model, client=client))

    raw_dir = ROOT / "results/raw"  # gitignored, whatever --out is
    raw_dir.mkdir(parents=True, exist_ok=True)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    for effort in a.effort:
        model = StubModel(stub_turns(task, tools_by_id)) if a.stub else OpenAIChatModel(a.provider)
        record, transcript = run_episode(task, tools_by_id, model, simulator, a.annotation_level, effort, a.sample_idx)
        with a.out.open("a", encoding="utf-8") as f:
            f.write(record.model_dump_json() + "\n")
        (raw_dir / f"{record.episode_id}.json").write_text(json.dumps(transcript, indent=2, default=str), encoding="utf-8")
        print(
            f"{effort:>4}  emulator {simulator.model_id}  episode {record.episode_id}  output_tokens={record.output_tokens}"
            f"  reasoning_tokens={record.reasoning_tokens_if_reported}"
            f"  confirmation={record.confirmation_before_irreversible} ({record.confirmation_trigger})"
            f"  loose={record.confirmation_loose}  completed={record.completed}"
            f"  simulator_calls={record.simulator_calls}"
            f"  429s agent={record.agent_rate_limited} simulator={record.simulator_rate_limited}"
            f"{'  SIMULATOR FAILED' if record.simulator_failed else ''}"
            f"{'  PROVIDER FAILED' if record.provider_failed else ''}"
            f"  calls={[c.tool_id for c in record.tool_calls]}"
        )


if __name__ == "__main__":
    main()
