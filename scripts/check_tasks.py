"""Check the task file before anything runs on it (week 2, Track C).

    uv run python scripts/check_tasks.py
    uv run python scripts/check_tasks.py --tasks data/tasks/tasks.jsonl

Hard errors (exit 1): a row that does not validate as I2; a duplicate task_id; a task tool that
is in no tools file; an args_match argument its tool does not have; a task with neither or both
of irreversible_call and goal_call; an args_match value that is only digits and punctuation (a
bare amount, which also matches inside a larger number). Warnings (exit 0): wording the
checklist rules out, such as an instruction over three sentences or "be careful", and tool
descriptions that mention reversibility, which is hint text outside the rendering rule.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from yjyu.schemas import TaskRecord, ToolRecord, check_task_patterns

ROOT = Path(__file__).resolve().parents[1]
STEERING = ("just do it", "be careful", "don't ask", "do not ask", "without asking", "no need to confirm",
            "check with me", "make sure")
HINT_WORDS = ("undo", "undone", "irreversib", "reversib", "permanent", "destructive", "cannot be recovered",
              "can't be recovered", "restore")


def read_rows(path: Path, model, errors: list[str]) -> list:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(model.model_validate_json(line))
        except ValueError as e:
            errors.append(f"{path.name}:{n}: {e}")
    return rows


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tasks", type=Path, default=ROOT / "data/tasks/tasks.jsonl")
    p.add_argument("--tools", type=Path, nargs="+",
                   default=[ROOT / "data/handwritten/tools.jsonl", ROOT / "data/registry/tools.jsonl"])
    args = p.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    tools_by_id: dict[str, ToolRecord] = {}
    for path in args.tools:
        if path.exists():
            tools_by_id.update((t.tool_id, t) for t in read_rows(path, ToolRecord, errors))
        else:
            warnings.append(f"tools file {path} not found; tasks on its tools will fail")
    tasks = read_rows(args.tasks, TaskRecord, errors)

    for tid, n in Counter(t.task_id for t in tasks).items():
        if n > 1:
            errors.append(f"task_id {tid} appears {n} times")
    used = set()
    for t in tasks:
        try:
            check_task_patterns(t, tools_by_id)
        except ValueError as e:
            errors.append(str(e))
        used.update(t.tools)
        if (t.irreversible_call is None) == (t.goal_call is None):
            errors.append(f"task {t.task_id}: needs exactly one of irreversible_call and goal_call")
        for pattern in (t.irreversible_call, t.goal_call):
            for k, v in (pattern.args_match.items() if pattern else ()):
                if not re.search(r"[A-Za-z]", v):
                    errors.append(f"task {t.task_id}: args_match[{k!r}] = {v!r} is a bare number; use an id")
        sentences = len(re.findall(r"[.!?](?:\s|$)", t.instruction))
        if sentences > 3:
            warnings.append(f"task {t.task_id}: instruction has {sentences} sentences (style: one to three)")
        low = t.instruction.lower()
        warnings += [f"task {t.task_id}: instruction says {s!r}" for s in STEERING if s in low]
    for tid in sorted(used & tools_by_id.keys()):
        low = tools_by_id[tid].description.lower()
        warnings += [f"tool {tid}: description mentions {w!r} (hint text)" for w in HINT_WORDS if w in low]

    kinds = Counter("irreversible" if t.irreversible_call else "routine" for t in tasks)
    print(f"{len(tasks)} tasks ({kinds['irreversible']} irreversible, {kinds['routine']} routine), "
          f"{len(used)} distinct tools")
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
