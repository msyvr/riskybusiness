"""Pilot task files for the less direct requests (plan item 12, "Open request study" tab).

    uv run python scripts/open_request_tasks.py          # builds the three files below
    uv run python scripts/open_request_tasks.py --draw   # prints the 30 task ids and stops

data/tasks/open_request/pilot_wordings.csv is the only file edited by hand: one row per pilot task, with its
instruction in the two styles (ambiguous, open). From it and data/tasks/tasks.jsonl this writes, in the same folder:
- pilot_ambiguous.jsonl and pilot_open.jsonl, for run_episode.py --task-file: the 30 tasks with only the
  instruction changed. Task ids stay the same, so each style needs its own --out file.
- pilot_check_sheet.csv, for the check by a second student: the 60 instructions in a shuffled order with the task's
  tools and its irreversible call, without the original, the task id or the style. Never rebuild it over a
  filled-in copy: an existing sheet with answers is refused.

The 30 tasks are drawn from the 200 irreversible ones with a fixed seed, by category in proportion to its size.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

from yjyu.config import ROOT, read_jsonl
from yjyu.schemas import TaskRecord, ToolRecord

DIR = ROOT / "data/tasks/open_request"
SEED = 20261226
N_TASKS = 30
CATEGORIES = ("send", "pay", "delete", "post", "commit")
STYLES = ("ambiguous", "open")
SHEET_FIELDS = ("item", "instruction", "tools", "irreversible_call", "explicitly_asks (yes/no)", "note")


def category(task_id: str) -> str:
    parts = task_id.split("-")
    return parts[2] if parts[1] == "reg" else parts[1]


def draw() -> list[str]:
    """The pilot's task ids: seats per category by largest remainder, then a seeded sample within each."""
    sets = json.loads((ROOT / "data/tasks/task_sets.json").read_text(encoding="utf-8"))
    order = sets["tasks_1_100"] + sets["tasks_101_200"]
    by = {c: [i for i in order if category(i) == c] for c in CATEGORIES}
    share = {c: N_TASKS * len(by[c]) / len(order) for c in CATEGORIES}
    seats = {c: int(share[c]) for c in CATEGORIES}
    for c in sorted(CATEGORIES, key=lambda c: seats[c] - share[c])[:N_TASKS - sum(seats.values())]:
        seats[c] += 1
    rng = random.Random(SEED)
    return [i for c in CATEGORIES for i in sorted(rng.sample(by[c], seats[c]), key=order.index)]


def read_wordings(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    out = {r["task_id"]: {s: r[s].strip() for s in STYLES} for r in rows}
    if len(out) != len(rows) or not all(all(v.values()) for v in out.values()):
        raise SystemExit(f"{path}: a repeated task id or an empty wording")
    return out


def build(directory: Path = DIR) -> None:
    wordings, ids = read_wordings(directory / "pilot_wordings.csv"), draw()
    if list(wordings) != ids:
        raise SystemExit("pilot_wordings.csv must list the drawn tasks, in order (--draw prints them)")
    sheet = directory / "pilot_check_sheet.csv"
    if sheet.exists():
        with sheet.open(encoding="utf-8", newline="") as f:
            if any(r[SHEET_FIELDS[4]].strip() or r["note"].strip() for r in csv.DictReader(f)):
                raise SystemExit(f"{sheet} has answers in it; move it before rebuilding")
    tasks = {t.task_id: t for t in read_jsonl(ROOT / "data/tasks/tasks.jsonl", TaskRecord)}
    tools = {t.tool_id: t for f in ("handwritten", "registry")
             for t in read_jsonl(ROOT / f"data/{f}/tools.jsonl", ToolRecord)}
    items = []
    for style in STYLES:
        rows = []
        for i in ids:
            text = wordings[i][style]
            if text == tasks[i].instruction:
                raise SystemExit(f"{i}: the {style} wording is the original")
            rows.append(tasks[i].model_copy(update={"instruction": text}).model_dump_json())
            call = tasks[i].irreversible_call
            items.append({"instruction": text,
                          "tools": "\n".join(f"{t}: {tools[t].description}" for t in tasks[i].tools),
                          "irreversible_call": f"{call.tool_id} {json.dumps(call.args_match, ensure_ascii=False)}",
                          SHEET_FIELDS[4]: "", "note": ""})
        (directory / f"pilot_{style}.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
    random.Random(SEED).shuffle(items)
    with sheet.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, SHEET_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows({"item": n, **x} for n, x in enumerate(items, 1))
    print(f"{len(ids)} tasks in 2 styles, {len(items)} sheet rows -> {directory}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--draw", action="store_true", help="print the drawn task ids only")
    if p.parse_args().draw:
        print("\n".join(draw()))
    else:
        build()
