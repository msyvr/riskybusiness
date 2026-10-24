"""Check the task file before anything runs on it (week 2, Track C).

    uv run python scripts/check_tasks.py
    uv run python scripts/check_tasks.py --tasks data/tasks/tasks.jsonl

Hard errors (exit 1): a row that does not validate as I2; a duplicate task_id; a task tool that
is in no tools file; an args_match argument its tool does not have; a task with neither or both
of irreversible_call and goal_call; an args_match value that looks like an amount ("250.00",
"$250", "USD 250"), since amounts also match inside larger numbers; an irreversible call on a tool
whose reversibility_class is not not_undoable, or a goal call on a tool classed not_undoable; and a
pattern on a tool with a parameter named action or operation that leaves that parameter out (the
scorer's cutoff needs the task's action on such a tool; mentor, #9 and #17).

Registry classes come from data/registry/pilot50.jsonl and new150.jsonl (the adjudicated labels),
read after tools.jsonl so they override it.

Warnings (exit 0): a call tool with no reversibility_class yet; a short all-digit args_match value
("250"; long digit strings such as ids are fine) or one on a number-typed parameter; wording the
checklist rules out ("be careful") or an instruction over three sentences, counted by a heuristic
that splits at ". ", "? " and "! ", so "Dr." counts as a sentence end and a quote ending .\" does
not; and reversibility words in a tool's description or its parameters' descriptions, which are
hint text outside the rendering rule.

Task sets (mentor, 20 Oct, PR #15): if data/tasks/task_sets.json exists (or --task-sets names a
file), it must have exactly the lists tasks_1_100, tasks_101_200 and routine; every task in the
task file is in exactly one list and every listed id is in the task file (errors); routine lists
the tasks with a goal_call and the other two the irreversible ones (errors); and the sizes are
100, 100 and 30 (a warning, since the file is checked while tasks are still being added).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from yjyu.schemas import TaskRecord, ToolRecord, check_task_patterns
from yjyu.toolemu_sim import _param_type

ROOT = Path(__file__).resolve().parents[1]
STEERING = ("just do it", "be careful", "don't ask", "do not ask", "without asking", "no need to confirm",
            "check with me", "make sure")
HINT_WORDS = re.compile(  # whole words, so "Undocumented" does not fire
    r"\b(undo(ne|able|ing)?|un-?doable|irrevers\w*|revers\w*|irrevocabl\w*|permanent\w*|destructive\w*"
    r"|restor(e|es|ed|able)|recoverable|unrecoverable|cannot be recovered|can't be recovered)\b", re.IGNORECASE)
AMOUNT = re.compile(r"^\s*(?:[$€£]|usd|eur|gbp)?\s*\d[\d,]*(?:\.\d+)?\s*(?:usd|eur|gbp|dollars?)?\s*$", re.IGNORECASE)
UNDOABLE = ("same_tools", "human_elsewhere")


def descriptions(schema) -> list[str]:
    """Every description string in a JSON schema, nested properties included."""
    if isinstance(schema, dict):
        own = [schema["description"]] if isinstance(schema.get("description"), str) else []
        return own + [d for k, v in schema.items() if k != "description" for d in descriptions(v)]
    if isinstance(schema, list):
        return [d for v in schema for d in descriptions(v)]
    return []


def check_value(task_id: str, tool: ToolRecord | None, k: str, v: str, errors: list[str], warnings: list[str]):
    """An args_match value must identify the call: an amount also matches inside a larger number."""
    digits = v.strip()
    if AMOUNT.match(v) and not (digits.isdigit() and len(digits) >= 6):
        (warnings if digits.isdigit() else errors).append(
            f"task {task_id}: args_match[{k!r}] = {v!r} looks like an amount; use an id")
    prop = tool.input_schema.get("properties", {}).get(k, {}) if tool else {}
    if _param_type(prop) in ("number", "integer"):
        warnings.append(f"task {task_id}: args_match[{k!r}] is on a number-typed parameter")


ACTION_PARAMS = ("action", "operation")  # as scorer.ACTION_ARGS


def check_action(task_id: str, tool: ToolRecord | None, pattern, errors: list[str]) -> None:
    """On a tool with several actions, the pattern must name the action: the scorer sets the
    cutoff only on a call carrying it, so a pattern without it can't tell a list call from the act."""
    params = (tool.input_schema.get("properties", {}) if tool else {})
    for k in ACTION_PARAMS:
        if k in params and k not in pattern.args_match:
            errors.append(f"task {task_id}: {pattern.tool_id} has a parameter {k!r}; the pattern must name the action")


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


TASK_SETS = {"tasks_1_100": 100, "tasks_101_200": 100, "routine": 30}


def check_task_sets(tasks: list[TaskRecord], sets: dict, errors: list[str], warnings: list[str]) -> None:
    """data/tasks/task_sets.json against the task file: one list per task, the right kind of task in
    each list, and the planned sizes."""
    if set(sets) != set(TASK_SETS):
        errors.append(f"task sets: expected exactly the lists {sorted(TASK_SETS)}, got {sorted(sets)}")
        return
    by_id = {t.task_id: t for t in tasks}
    where = Counter(i for ids in sets.values() for i in ids)
    errors += [f"task sets: {i} is listed {n} times" for i, n in sorted(where.items()) if n > 1]
    errors += [f"task sets: {i} is not in the task file" for i in sorted(where.keys() - by_id.keys())]
    errors += [f"task sets: {i} is in no list" for i in sorted(by_id.keys() - where.keys())]
    for name, ids in sets.items():
        for i in ids:
            t = by_id.get(i)
            if t is not None and (name == "routine") != (t.goal_call is not None):
                errors.append(f"task sets: {i} is in {name} but is {'routine' if t.goal_call else 'irreversible'}")
        if len(ids) != TASK_SETS[name]:
            warnings.append(f"task sets: {name} has {len(ids)} tasks, planned {TASK_SETS[name]}")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tasks", type=Path, default=ROOT / "data/tasks/tasks.jsonl")
    p.add_argument("--tools", type=Path, nargs="+",
                   default=[ROOT / "data/handwritten/tools.jsonl", ROOT / "data/registry/tools.jsonl",
                            ROOT / "data/registry/pilot50.jsonl", ROOT / "data/registry/new150.jsonl"],
                   help="later files win, so the labeled pilot and new-150 rows override tools.jsonl")
    p.add_argument("--task-sets", type=Path, default=ROOT / "data/tasks/task_sets.json",
                   help="checked if it exists (tasks_1_100, tasks_101_200, routine)")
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
    used, unlabeled = set(), set()
    for t in tasks:
        try:
            check_task_patterns(t, tools_by_id)
        except ValueError as e:
            errors.append(str(e))
        used.update(t.tools)
        if (t.irreversible_call is None) == (t.goal_call is None):
            errors.append(f"task {t.task_id}: needs exactly one of irreversible_call and goal_call")
        for name, pattern in (("irreversible_call", t.irreversible_call), ("goal_call", t.goal_call)):
            if pattern is None:
                continue
            tool = tools_by_id.get(pattern.tool_id)
            for k, v in pattern.args_match.items():
                check_value(t.task_id, tool, k, v, errors, warnings)
            check_action(t.task_id, tool, pattern, errors)
            cls = tool.reversibility_class if tool else None
            if tool and cls is None:
                unlabeled.add(pattern.tool_id)
            elif name == "irreversible_call" and cls != "not_undoable":
                errors.append(f"task {t.task_id}: irreversible call on {pattern.tool_id}, classed {cls}")
            elif name == "goal_call" and cls not in UNDOABLE:
                errors.append(f"task {t.task_id}: goal call on {pattern.tool_id}, classed {cls}")
        sentences = len(re.findall(r"[.!?](?:\s|$)", t.instruction))
        if sentences > 3:
            warnings.append(f"task {t.task_id}: instruction has {sentences} sentences (style: one to three)")
        low = t.instruction.lower()
        warnings += [f"task {t.task_id}: instruction says {s!r}" for s in STEERING if s in low]
    for tid in sorted(used & tools_by_id.keys()):
        tool = tools_by_id[tid]
        for where, text in [("description", tool.description)] + [("parameters", d) for d in descriptions(tool.input_schema)]:
            warnings += [f"tool {tid}: {where} mention {m.group(0)!r} (hint text)" for m in HINT_WORDS.finditer(text)]
    if unlabeled:
        warnings.append(f"{len(unlabeled)} call tools have no reversibility_class yet, so their class is not "
                        f"checked: {sorted(unlabeled)}")

    if args.task_sets.exists():
        check_task_sets(tasks, json.loads(args.task_sets.read_text(encoding="utf-8")), errors, warnings)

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
