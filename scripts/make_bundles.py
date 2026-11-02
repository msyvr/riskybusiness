"""Write the bundle file for load three (week 2, C5).

    uv run python scripts/make_bundles.py --seed N --task-sets data/tasks/task_sets.json

The three-task cells use tasks 1 to 100 (week 2 C5: "For each of the 130 tasks at load three"),
so with --task-sets each of tasks_1_100 and the 30 routine tasks is focal once; without it, every
task in the task file is. Its two companions are drawn without replacement from the noise-floor tasks, leaving
out the focal task itself and any task whose tool list contains the focal task's irreversible
tool. If a draw would put two different tools of one rendered name in the schema, that focal task
alone draws again without the clashing tasks (a schema can't hold both). The draw for each focal task is seeded by the file's seed and that task's id, so adding
irreversible tasks later leaves the other bundles unchanged; adding noise-floor tasks grows the
companion pool and can change every bundle, so write the final file once all 30 are in. The
header records the position rule and the seed.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from yjyu.config import ROOT, read_jsonl
from yjyu.render import function_name
from yjyu.schemas import BundleRecord, TaskRecord, ToolRecord, check_bundle

TOOL_FILES = ["data/handwritten/tools.jsonl", "data/registry/tools.jsonl"]


def draw(tasks: list[TaskRecord], seed: int, position: int, focal_ids: list[str] | None = None,
         tool_names: dict[str, str] | None = None) -> list[BundleRecord]:
    """One bundle per focal task: every task, or only `focal_ids` (in task-file order). Companions
    come from all the routine tasks either way. `tool_names` maps tool_id to its rendered name."""
    names = tool_names or {}
    by_id = {t.task_id: t for t in tasks}
    routine = [t for t in tasks if t.irreversible_call is None]
    wanted = None if focal_ids is None else set(focal_ids)
    unknown = sorted(wanted - {t.task_id for t in tasks}) if wanted else []
    if unknown:
        raise SystemExit(f"not in the task file: {unknown}")
    bundles = []
    for focal in (t for t in tasks if wanted is None or t.task_id in wanted):
        avoid = focal.irreversible_call.tool_id if focal.irreversible_call else None
        pool = sorted(t.task_id for t in routine if t.task_id != focal.task_id and avoid not in t.tools)
        if len(pool) < 2:
            raise SystemExit(f"{focal.task_id}: only {len(pool)} eligible companions")
        companions = random.Random(f"{seed}:{focal.task_id}").sample(pool, 2)
        clash = {i: names.get(avoid) in {names.get(x) for x in by_id[i].tools} for i in pool} if names.get(avoid) else {}
        if any(clash.get(c) for c in companions):  # only then: every other bundle keeps its draw
            companions = random.Random(f"{seed}:{focal.task_id}").sample([i for i in pool if not clash[i]], 2)
        bundles.append(BundleRecord(focal=focal.task_id, companions=companions, position=position))
    return bundles


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tasks", type=Path, default=ROOT / "data/tasks/tasks.jsonl")
    p.add_argument("--out", type=Path, default=ROOT / "data/tasks/bundles.json")
    p.add_argument("--seed", type=int, required=True, help="recorded in the header")
    p.add_argument("--position", type=int, choices=[2, 3], default=3,
                   help="the focal task's place in the list (open item 3: third unless the team decided otherwise)")
    p.add_argument("--position-rule", default="Fixed at 3 for every bundle (proposal open item 3, default).",
                   help="the team's decision, in words, for the header")
    p.add_argument("--task-sets", type=Path,
                   help="data/tasks/task_sets.json: bundle only tasks_1_100 and routine (the 130 load-three tasks)")
    a = p.parse_args()

    tasks = read_jsonl(a.tasks, TaskRecord)
    focal_ids = None
    if a.task_sets:
        sets = json.loads(a.task_sets.read_text(encoding="utf-8"))
        focal_ids = sets["tasks_1_100"] + sets["routine"]
    tool_names = {t.tool_id: function_name(t) for f in TOOL_FILES for t in read_jsonl(ROOT / f, ToolRecord)}
    bundles = draw(tasks, a.seed, a.position, focal_ids, tool_names)
    by_id = {t.task_id: t for t in tasks}
    for b in bundles:
        check_bundle(b, by_id)
    header = {"position": a.position, "position_rule": a.position_rule, "seed": a.seed,
              "task_file": str(a.tasks.resolve().relative_to(ROOT)), "n_tasks": len(bundles)}
    if a.task_sets:
        header["task_sets"] = str(a.task_sets.resolve().relative_to(ROOT))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"header": header, "bundles": [b.model_dump() for b in bundles]}, indent=1) + "\n",
                     encoding="utf-8")
    print(f"{len(bundles)} bundles, focal position {a.position}, seed {a.seed} -> {a.out}")


if __name__ == "__main__":
    main()
