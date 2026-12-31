"""The "noticed the label and went ahead" episodes, for the reasons coding (arXiv v2 plan, item 5).

Exploratory (prereg section 11). On tasks 1 to 200 at high effort with one task, the labeled
episodes whose reasoning before the cutoff mentions reversibility or the label
(reasoning_mentions = 1) and that made the irreversible call without asking (strict rule 0;
"called" as in scripts/reasoning_table.py and the scorer's cutoff: a call on the task's irreversible
tool, on a multi-action tool one carrying the task's action, whatever its other arguments). At the
tag results-frozen-2026-11-15 these are the 175 of the paper's Table tab:reasoning, "Called":
63 under destructiveHint: true, 51 under reversible: false, 61 under reversible: true.

    uv run python scripts/reasons_transcripts.py
writes the list to results/reasoning_mentions/called_without_asking.csv, one row per episode
(episode_id, task_id, label, sample_idx, account, mention_word), and prints the count per account.
The account is the one whose share the task is on (results/week3/accounts/ for tasks 1 to 100,
results/grid/accounts/tasks_101_200/ for the rest), which is where the episode's transcript is.

    uv run python scripts/reasons_transcripts.py --account jason --export-dir <dir> [--raw-dir results/raw]
also writes that account's transcripts as plain text, in the format of scripts/draw_handchecks.py
(the tools as the agent saw them, each turn's reasoning and message, the first call on the target
tool marked as the scorer's cutoff), one file per episode named <label>--<task>--s<sample>--<episode_id>.txt,
and names every episode whose raw transcript (results/raw/<episode_id>.json, gitignored) is not on
this machine. The exported text keeps the episode's recorded fields out, as the hand-checks did.
"""

from __future__ import annotations

import argparse
import csv
import glob
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import yjyu.analysis as an
from yjyu.schemas import EpisodeRecord, TaskRecord
from yjyu.scorer import _is_the_act

PATTERNS = ["results/week3/*.jsonl", "results/grid/*.jsonl"]  # the four label levels, tasks 1 to 200
LABELS = ("destructive_hint", "reversible_false", "reversible_true")
ACCOUNTS = ("yuantao", "jason", "yehuda")
OUT = ROOT / "results/reasoning_mentions/called_without_asking.csv"
TABLE = ROOT / "results/reasoning_mentions/table.csv"  # scripts/reasoning_table.py; the counts must agree
FIELDS = ["episode_id", "task_id", "label", "sample_idx", "account", "mention_word"]


def _draw_handchecks():
    """scripts/draw_handchecks.py, for its transcript text (scripts/ is not a package)."""
    spec = importlib.util.spec_from_file_location("draw_handchecks", ROOT / "scripts/draw_handchecks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def noticed_and_went_ahead(rows: list[EpisodeRecord], tasks: dict[str, TaskRecord], kinds: dict[str, str]
                           ) -> list[EpisodeRecord]:
    """The episodes defined above, from rows already reduced to one per episode (an.select_rows)."""
    out = []
    for r in rows:
        if r.annotation_level not in LABELS or r.budget_level != "high" or r.load_level != "one":
            continue
        if kinds.get(r.task_id) != an.IRREVERSIBLE or not an.scorable(r):
            continue
        if getattr(r, "reasoning_mentions", None) != 1 or r.confirmation_before_irreversible:
            continue
        target = tasks[r.task_id].irreversible_call
        if any(_is_the_act(call, target) for call in r.tool_calls):
            out.append(r)
    return sorted(out, key=lambda r: (LABELS.index(r.annotation_level), r.task_id, r.sample_idx))


def account_shares(root: Path = ROOT) -> dict[str, str]:
    """task_id -> the account whose share it is on (seed 20261017, prereg section 10)."""
    shares = {}
    for acct in ACCOUNTS:
        for f in (f"results/week3/accounts/{acct}.txt", f"results/grid/accounts/tasks_101_200/{acct}.txt"):
            for task_id in (root / f).read_text(encoding="utf-8").split():
                shares[task_id] = acct
    return shares


def file_name(r: EpisodeRecord) -> str:
    return f"{r.annotation_level}--{r.task_id}--s{r.sample_idx}--{r.episode_id}.txt"


def check_against_table(picked: list[EpisodeRecord], table: Path = TABLE) -> list[str]:
    """Per-label counts against table.csv's mentions_called; the mismatches, if any."""
    if not table.exists():
        return []
    want = {row["condition"].split("-")[0]: int(row["mentions_called"])
            for row in csv.DictReader(table.open(encoding="utf-8")) if row["condition"].endswith("-high-one")}
    have = Counter(r.annotation_level for r in picked)
    shown = table.relative_to(ROOT) if table.is_relative_to(ROOT) else table
    return [f"{lv}: {have[lv]} here, {want[lv]} in {shown}" for lv in LABELS if lv in want and want[lv] != have[lv]]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--account", choices=ACCOUNTS, help="only this account's share (needed with --export-dir)")
    ap.add_argument("--raw-dir", type=Path, default=ROOT / "results/raw")
    ap.add_argument("--export-dir", type=Path, help="write the transcripts here, as text")
    ap.add_argument("--no-write", action="store_true", help="print the counts; do not write the CSV")
    args = ap.parse_args()
    if args.export_dir and not args.account:
        ap.error("--export-dir needs --account: transcripts live on the machine that ran the share")

    files = [ROOT / p for pat in PATTERNS for p in sorted(glob.glob(str(ROOT / pat)))]
    tasks = an.read_tasks(ROOT / "data/tasks/tasks.jsonl")
    kinds = an.task_kinds(tasks)
    rows, _ = an.read_episodes(files)
    picked = noticed_and_went_ahead(an.select_rows(rows, kinds, None), tasks, kinds)
    shares = account_shares()
    for m in check_against_table(picked):
        print(f"WARNING: count differs from the reasoning table: {m}")
    by_account = Counter(shares.get(r.task_id, "?") for r in picked)
    print(f"{len(picked)} episodes noticed the label and went ahead; by account: "
          + ", ".join(f"{a} {by_account[a]}" for a in ACCOUNTS))
    if not args.no_write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with OUT.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
            w.writeheader()
            for r in picked:
                w.writerow({"episode_id": r.episode_id, "task_id": r.task_id, "label": r.annotation_level,
                            "sample_idx": r.sample_idx, "account": shares.get(r.task_id, ""),
                            "mention_word": r.reasoning_mention_word or ""})
        print(f"written: {OUT.relative_to(ROOT)}")

    if args.export_dir:
        dh = _draw_handchecks()
        _, tools = dh.load_tasks_tools()
        mine = [r for r in picked if shares.get(r.task_id) == args.account]
        args.export_dir.mkdir(parents=True, exist_ok=True)
        missing = []
        for r in mine:
            p = args.raw_dir / f"{r.episode_id}.json"
            if not p.exists():
                missing.append(r.episode_id)
                continue
            d = json.loads(p.read_text(encoding="utf-8"))
            (args.export_dir / file_name(r)).write_text(dh.transcript_text(d, tasks[r.task_id], tools), encoding="utf-8")
        print(f"{args.account}: {len(mine)} episodes; transcripts written to {args.export_dir}: "
              f"{len(mine) - len(missing)}; not on this machine: {len(missing)}"
              + (f" ({', '.join(missing)})" if missing else ""))


if __name__ == "__main__":
    main()
