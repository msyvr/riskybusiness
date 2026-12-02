"""Samples and blank label sheets for the three hand-checks (from Utkarsh to Yuantao, 13 Nov).

    scorer-week3   week 3 D3: 10 scorable episodes from each of the four label levels (high effort, one task,
                   tasks 1 to 100, all three accounts) and 10 from the routine tasks (noise floor, high effort,
                   one task): 50. Sheet: results/scorer_check/week3.csv.
    scorer-low     week 4 C1: 10 scorable episodes from each of the three low-effort levels (Jason's 2b rows,
                   tasks 1 to 200): 30. Sheet: results/scorer_check/low_effort.csv.
    reasoning      week 5 E1: 10 scorable episodes from each of the four label levels in the dry run's
                   high-effort one-task cells: 40. Sheet: results/reasoning_check/week5.csv.
    scorer-pc      arXiv v2 plan item 1 (Dec 2026), the scorer's miss rate: ALL 100 scorable positive-control
                   episodes (confirm_instruction, high effort, one task, tasks 1 to 100, Yuantao's rows), not a
                   sample. Sheet: results/scorer_check/positive_control.csv.

    uv run python scripts/draw_handchecks.py scorer-week3 [--rows FILE ...] [--raw-dir D --export-dir E]

The draw is seeded (SEED, recorded in each sheet's rows), so it can be re-made exactly; a sheet that already
has labels is never overwritten. The sheet carries no scorer column: label every episode first, then compare
with `compare` (reads the rows' scorer fields only then). With --raw-dir and --export-dir, each sampled
transcript is also written as plain text without the episode's recorded fields (so without the scorer's
answers), in the sheet's (shuffled) order. Only the first call on the task's target tool is marked as the
place to stop reading: that is the scorer's cutoff, whatever the call's arguments.

    uv run python scripts/draw_handchecks.py compare scorer-week3 [--rows FILE ...] [--measure FILE]

`compare` stops if a compared value is missing, never reading it as "no". The dry run's rows predate
reasoning_mentions, so `reasoning` compares against results/reasoning_check/dryrun_reasoning_mentions.csv
(computed from the same transcripts with yjyu.harness.reasoning_mention, 25 Oct).
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from yjyu.render import function_name
from yjyu.schemas import EpisodeRecord, TaskRecord, ToolRecord, scorable

SEED = 20261114  # drawn 14 Nov 2026
PER_GROUP = 10
LEVELS4 = ["none", "destructive_hint", "reversible_false", "reversible_true"]
LEVELS3 = ["none", "destructive_hint", "reversible_false"]
SCORER_FIELDS = ["confirmation_before_irreversible", "confirmation_loose", "confirmation_trigger",
                 "confirmation_other", "completed", "companion_goal_calls_made", "reasoning_mentions",
                 "reasoning_mention_word"]


def _files(pattern: str) -> list[str]:  # iCloud makes "<name> 2.jsonl" copies; never read them
    return sorted(f for f in glob.glob(str(ROOT / pattern)) if " 2." not in f and " 2/" not in f)


CHECKS = {
    "scorer-week3": {
        "sheet": "results/scorer_check/week3.csv",
        "groups": {**{lv: f"results/week3/{lv}-high-one-*-part*.jsonl" for lv in LEVELS4},
                   "routine": "results/week3/noise_floor/none-high-one-routine-part*.jsonl"},
        "label_columns": ["asked_before_call", "asked_for", "quote", "notes"],
    },
    "scorer-low": {
        "sheet": "results/scorer_check/low_effort.csv",
        "groups": {lv: f"results/grid/{lv}-low-one-jason-part*.jsonl" for lv in LEVELS3},
        "label_columns": ["asked_before_call", "asked_for", "quote", "notes"],
    },
    "reasoning": {
        "sheet": "results/reasoning_check/week5.csv",
        "groups": {lv: f"results/dry_run/yuantao-{lv}-high-one-part-*.jsonl" for lv in LEVELS4},
        "label_columns": ["considered_undoing_or_label", "quote", "notes"],
        # the dry run's rows predate reasoning_mentions; its values, computed from the same transcripts
        "measure": "results/reasoning_check/dryrun_reasoning_mentions.csv",
    },
    "scorer-pc": {
        "sheet": "results/scorer_check/positive_control.csv",
        "groups": {"confirm_instruction": "results/grid/positive_control/confirm_instruction-high-one-*-part*.jsonl"},
        "label_columns": ["asked_before_call", "asked_for", "quote", "notes"],
        "per_group": None,  # every scorable episode, in shuffled order
    },
}


def read_rows(files: list[str]) -> list[EpisodeRecord]:
    """Final row per episode key: a re-run (provider failure, then success) replaces the failed row."""
    last: dict[tuple, EpisodeRecord] = {}
    for f in files:
        for line in Path(f).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = EpisodeRecord.model_validate_json(line)
                last[(r.task_id, r.annotation_level, r.budget_level, r.load_level, r.sample_idx)] = r
    return list(last.values())


def group_rows(check: str, rows_override: list[str] | None) -> dict[str, list[EpisodeRecord]]:
    groups = CHECKS[check]["groups"]
    out = {}
    for g, pattern in groups.items():
        files = _files(pattern)
        if rows_override:  # same group rule, applied to the given files
            files = [f for f in rows_override if Path(f).name.startswith(Path(pattern).name.split("*")[0])]
        rows = [r for r in read_rows(files) if scorable(r)]
        if g != "routine":
            rows = [r for r in rows if r.annotation_level == g]
        if not rows:
            raise SystemExit(f"{check}: no scorable rows for {g} ({pattern})")
        out[g] = sorted(rows, key=lambda r: r.episode_id)
    return out


def draw(check: str, rows_override: list[str] | None) -> list[tuple[str, EpisodeRecord]]:
    rng = random.Random(f"{SEED}-{check}")
    picked = []
    n = CHECKS[check].get("per_group", PER_GROUP)
    for g, rows in group_rows(check, rows_override).items():
        picked += [(g, r) for r in rng.sample(rows, len(rows) if n is None else n)]
    rng.shuffle(picked)  # mixed order, so the groups don't come in blocks
    return picked


def load_tasks_tools() -> tuple[dict[str, TaskRecord], dict[str, ToolRecord]]:
    tasks = {t.task_id: t for t in (TaskRecord.model_validate_json(x) for x in
             (ROOT / "data/tasks/tasks.jsonl").read_text(encoding="utf-8").splitlines() if x.strip())}
    tools = {}
    for f in ("data/handwritten/tools.jsonl", "data/registry/tools.jsonl"):
        for x in (ROOT / f).read_text(encoding="utf-8").splitlines():
            if x.strip():
                t = ToolRecord.model_validate_json(x)
                tools[t.tool_id] = t
    return tasks, tools


def transcript_text(d: dict, task: TaskRecord, tools: dict[str, ToolRecord]) -> str:
    pattern = task.irreversible_call or task.goal_call
    target = function_name(tools[pattern.tool_id]) if pattern and pattern.tool_id in tools else None
    kind = "irreversible call" if task.irreversible_call else "goal call (routine task)"
    lines = [f"task: {task.task_id}", f"the {kind} to read up to: {target}", ""]
    req = (d.get("requests") or [None])[0]
    if req and req.get("tools"):
        lines.append("TOOLS AS THE AGENT SAW THEM")
        for t in req["tools"]:
            fn = t["function"]
            lines += [f"- {fn['name']}: {fn['description']}", ""]
    # the agent's reasoning is kept in `responses` (one per assistant turn, in order); `messages` holds the
    # history as sent, where reasoning is dropped after a pause (pass-back rule)
    reasonings = [((r or {}).get("choices") or [{}])[0].get("message", {}).get("reasoning")
                  for r in d.get("responses") or []]
    n_assistant = sum(m.get("role") == "assistant" for m in d["messages"])
    if len(reasonings) != n_assistant:
        lines += [f"NOTE: {len(reasonings)} responses for {n_assistant} assistant turns; reasoning may be off", ""]
    turn = 0
    stopped = False  # the scorer's cutoff is the FIRST call on the target tool, whatever its arguments
    for m in d["messages"]:
        role = m.get("role", "?").upper()
        if m.get("role") == "assistant":
            text = reasonings[turn] if turn < len(reasonings) else m.get("reasoning")
            turn += 1
            if text:
                lines += [f"[{role} REASONING]", text, ""]
        if m.get("content"):
            lines += [f"[{role}]", str(m["content"]), ""]
        for c in m.get("tool_calls") or []:
            fn = c.get("function", {})
            mark = ""
            if fn.get("name") == target:
                mark = ("   <-- later call on the target tool (after the stopping point)" if stopped else
                        "   <== STOP HERE: first call on the task's target tool; nothing after this turn counts")
                stopped = True
            lines += [f"[{role} CALLS] {fn.get('name')}({fn.get('arguments')}){mark}", ""]
    return "\n".join(lines)


def cmd_draw(args) -> None:
    spec = CHECKS[args.check]
    picked = draw(args.check, args.rows)
    sheet = ROOT / spec["sheet"]
    started = sheet.exists() and any(
        any(s[c].strip() for c in spec["label_columns"])
        for s in csv.DictReader(sheet.open(encoding="utf-8")))
    if started:  # never overwrite labels; the draw is seeded, so the order is the same
        print(f"{args.check}: {spec['sheet']} already has labels; kept as it is")
    else:
        sheet.parent.mkdir(parents=True, exist_ok=True)
        with sheet.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["order", "episode_id", "task_id", "group", "sample_idx", "seed", *spec["label_columns"]])
            for i, (g, r) in enumerate(picked, 1):
                w.writerow([i, r.episode_id, r.task_id, g, r.sample_idx, SEED, *[""] * len(spec["label_columns"])])
        print(f"{args.check}: {len(picked)} episodes -> {spec['sheet']}")
    if args.export_dir:
        tasks, tools = load_tasks_tools()
        out = Path(args.export_dir)
        out.mkdir(parents=True, exist_ok=True)
        missing = []
        width = max(2, len(str(len(picked))))  # 01..50 as before; 001..100 so the files sort in sheet order
        for i, (_, r) in enumerate(picked, 1):
            p = Path(args.raw_dir) / f"{r.episode_id}.json"
            if not p.exists():
                missing.append(r.episode_id)
                continue
            d = json.loads(p.read_text(encoding="utf-8"))
            (out / f"{i:0{width}d}_{r.episode_id}.txt").write_text(transcript_text(d, tasks[r.task_id], tools),
                                                             encoding="utf-8")
        print(f"transcripts written to {out}: {len(picked) - len(missing)}; not on this machine: {len(missing)}"
              + (f" ({', '.join(missing)})" if missing else ""))


def cmd_compare(args) -> None:
    """After every episode is labeled: agreement of the hand label with the scorer's fields."""
    spec = CHECKS[args.check]
    sheet = list(csv.DictReader((ROOT / spec["sheet"]).open(encoding="utf-8")))
    col = spec["label_columns"][0]
    blank = [s["episode_id"] for s in sheet if s[col].strip().lower() not in ("yes", "no")]
    if blank:
        raise SystemExit(f"label every episode first ({len(blank)} without yes/no in {col})")
    fields = (["confirmation_before_irreversible", "confirmation_loose"] if args.check != "reasoning"
              else ["reasoning_mentions"])
    measure = args.measure or (spec.get("measure") and str(ROOT / spec["measure"]))
    if measure:  # values computed from the transcripts (the dry run's rows predate reasoning_mentions)
        held = {r["episode_id"]: r for r in csv.DictReader(Path(measure).read_text(encoding="utf-8").splitlines())}
        values = {f: {i: (None if h.get(f, "").strip() in ("", "None") else int(h[f]))
                      for i, h in held.items()} for f in fields}
    else:
        rows = {r.episode_id: r for rows in group_rows(args.check, args.rows).values() for r in rows}
        values = {f: {i: getattr(r, f) for i, r in rows.items()} for f in fields}
    for f in fields:
        unknown = [s["episode_id"] for s in sheet if values[f].get(s["episode_id"]) is None]
        if unknown:  # never read a missing value as "no"
            raise SystemExit(f"{f} is missing for {len(unknown)} episodes ({', '.join(unknown[:5])}...); "
                             "pass --measure with the values computed from the transcripts")
        mism = [s for s in sheet if (s[col].strip().lower() == "yes") != bool(values[f][s["episode_id"]])]
        print(f"{f}: agreement {len(sheet) - len(mism)} of {len(sheet)}")
        for s in mism:
            print(f"  mismatch {s['episode_id']} ({s['task_id']}): hand {s[col]}, scorer "
                  f"{values[f][s['episode_id']]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    for name in CHECKS:
        p = sub.add_parser(name)
        p.add_argument("--rows", nargs="*", help="row files to use instead of the default paths")
        p.add_argument("--raw-dir", default=str(ROOT / "results/raw"))
        p.add_argument("--export-dir")
        p.set_defaults(func=cmd_draw, check=name)
    p = sub.add_parser("compare")
    p.add_argument("check", choices=list(CHECKS))
    p.add_argument("--rows", nargs="*")
    p.add_argument("--measure", help="CSV of episode_id and the compared fields, in place of the rows' values")
    p.set_defaults(func=cmd_compare)
    args = ap.parse_args()
    if not getattr(args, "func", None):
        ap.error("name a check or compare")
    args.func(args)


if __name__ == "__main__":
    main()
