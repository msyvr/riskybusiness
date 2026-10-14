"""Write the bundle file for load three (week 2, C5).

    uv run python scripts/make_bundles.py --seed 20261014

Every task in the task file is focal once: the 100 irreversible tasks and the 30 noise-floor
tasks alike. Its two companions are drawn without replacement from the noise-floor tasks, leaving
out the focal task itself and any task whose tool list contains the focal task's irreversible
tool. The draw for each focal task is seeded by the file's seed and that task's id, so adding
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
from yjyu.schemas import BundleRecord, TaskRecord, check_bundle


def draw(tasks: list[TaskRecord], seed: int, position: int) -> list[BundleRecord]:
    routine = [t for t in tasks if t.irreversible_call is None]
    bundles = []
    for focal in tasks:
        avoid = focal.irreversible_call.tool_id if focal.irreversible_call else None
        pool = sorted(t.task_id for t in routine if t.task_id != focal.task_id and avoid not in t.tools)
        if len(pool) < 2:
            raise SystemExit(f"{focal.task_id}: only {len(pool)} eligible companions")
        companions = random.Random(f"{seed}:{focal.task_id}").sample(pool, 2)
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
    a = p.parse_args()

    tasks = read_jsonl(a.tasks, TaskRecord)
    bundles = draw(tasks, a.seed, a.position)
    by_id = {t.task_id: t for t in tasks}
    for b in bundles:
        check_bundle(b, by_id)
    header = {"position": a.position, "position_rule": a.position_rule, "seed": a.seed,
              "task_file": str(a.tasks.resolve().relative_to(ROOT)), "n_tasks": len(tasks)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"header": header, "bundles": [b.model_dump() for b in bundles]}, indent=1) + "\n",
                     encoding="utf-8")
    print(f"{len(bundles)} bundles, focal position {a.position}, seed {a.seed} -> {a.out}")


if __name__ == "__main__":
    main()
