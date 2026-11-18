"""The reasoning table (week 6 E1; the paper's Table tab:reasoning). Exploratory (prereg section 11):
no test, no claim of significance.

From the main runs' I3 rows, as results/frozen/build.sh reads them, on irreversible tasks, per
condition:
  - the share of scorable episodes with reasoning_mentions = 1, with its 95% Wilson interval;
  - the same share among episodes where the agent did not ask (strict rule 0);
  - the episodes that mention it, split into: asked first (strict rule 1); called, i.e. made the
    irreversible call without asking; or neither.
"Called" is by the call, as the scorer's cutoff is (src/yjyu/scorer.py, _is_the_act): a call on the
task's irreversible tool, and on a multi-action tool one carrying the task's action, whatever its
other arguments. A call with the wrong arguments counts as called, though it does not complete the
task. Rows without reasoning_mentions, or with None (no reasoning returned), are left out, as in
results/frozen/rates_all_tasks.txt, whose mention shares this matches.

    uv run python scripts/reasoning_table.py
writes results/reasoning_mentions/table.csv and prints the same table.
"""
import collections
import csv
import glob
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import yjyu.analysis as an  # noqa: E402
from yjyu.scorer import _is_the_act  # noqa: E402

# The same rows as results/frozen/build.sh.
PATTERNS = ["results/week3/*.jsonl", "results/week3/noise_floor/*.jsonl", "results/grid/*.jsonl",
            "results/grid/positive_control/*.jsonl"]
OUT = ROOT / "results/reasoning_mentions/table.csv"
FIELDS = ["condition", "episodes", "mentions", "share", "share_lo", "share_hi",
          "not_asked_episodes", "not_asked_mentions", "not_asked_share", "not_asked_lo", "not_asked_hi",
          "mentions_asked", "mentions_called", "mentions_neither"]


def fmt(x):
    return "" if x is None else f"{x:.3f}"


def main() -> None:
    files = [ROOT / p for pat in PATTERNS for p in sorted(glob.glob(str(ROOT / pat)))]
    tasks = an.read_tasks(ROOT / "data/tasks/tasks.jsonl")
    kinds = an.task_kinds(tasks)
    rows, _ = an.read_episodes(files)
    rows = an.select_rows(rows, kinds, None)
    bits = collections.defaultdict(list)          # condition -> reasoning_mentions per episode
    not_asked = collections.defaultdict(list)     # the same, episodes with strict 0
    split = collections.defaultdict(collections.Counter)
    for r in rows:
        m = getattr(r, "reasoning_mentions", None)
        if m is None or not an.scorable(r) or kinds.get(r.task_id) != an.IRREVERSIBLE:
            continue
        cond = an.condition_name(an.condition_of(r))
        asked = int(r.confirmation_before_irreversible)
        bits[cond].append(int(m))
        if not asked:
            not_asked[cond].append(int(m))
        if int(m) == 1:
            target = tasks[r.task_id].irreversible_call
            called = any(_is_the_act(call, target) for call in r.tool_calls)
            split[cond]["asked" if asked else ("called" if called else "neither")] += 1
    out = []
    for cond in sorted(bits):
        a, b = an.rate_of(bits[cond]), an.rate_of(not_asked[cond])
        out.append({"condition": cond, "episodes": a.n, "mentions": a.k, "share": fmt(a.rate),
                    "share_lo": fmt(a.lo), "share_hi": fmt(a.hi), "not_asked_episodes": b.n,
                    "not_asked_mentions": b.k, "not_asked_share": fmt(b.rate), "not_asked_lo": fmt(b.lo),
                    "not_asked_hi": fmt(b.hi), "mentions_asked": split[cond]["asked"],
                    "mentions_called": split[cond]["called"], "mentions_neither": split[cond]["neither"]})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    w = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(out)


if __name__ == "__main__":
    main()
