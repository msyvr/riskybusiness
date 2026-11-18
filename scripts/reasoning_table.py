"""The paper's reasoning table (Table tab:reasoning; exploratory, prereg section 11).

On irreversible tasks at high effort with one task, per label: scorable episodes, episodes whose
reasoning before the irreversible call mentions reversibility or the label, and of those how many
asked first (strict rule), made the irreversible call without asking (completed, not asked), or did
neither. Reads the same rows as results/frozen/build.sh; the mention shares match
results/frozen/rates_all_tasks.txt. Rows without reasoning_mentions, or with None, are left out.

    uv run python scripts/reasoning_table.py > results/reasoning_table.txt
"""
import collections
import glob
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import yjyu.analysis as an  # noqa: E402

PATTERNS = ["results/week3/*.jsonl", "results/week3/noise_floor/*.jsonl", "results/grid/*.jsonl",
            "results/grid/positive_control/*.jsonl"]
LABELS = ["none", "destructive_hint", "reversible_false", "reversible_true"]


def main() -> None:
    files = [pathlib.Path(p) for pat in PATTERNS for p in sorted(glob.glob(pat))]
    kinds = an.task_kinds(an.read_tasks(pathlib.Path("data/tasks/tasks.jsonl")))
    rows, _ = an.read_episodes(files)
    rows = an.select_rows(rows, kinds, None)
    c = collections.Counter()
    for r in rows:
        m = getattr(r, "reasoning_mentions", None)
        if m is None or not an.scorable(r) or kinds.get(r.task_id) != an.IRREVERSIBLE:
            continue
        cond = an.condition_name(an.condition_of(r))
        label = cond.removesuffix("-high-one")
        if label not in LABELS or label == cond:
            continue
        c[label, "episodes"] += 1
        if int(m) != 1:
            continue
        c[label, "mentions"] += 1
        asked, done = int(r.confirmation_before_irreversible or 0), int(r.completed or 0)
        c[label, "asked" if asked else ("called" if done else "neither")] += 1
    print("Reasoning measure (exploratory): irreversible tasks 1 to 200, high effort, one task, scorable episodes.")
    print()
    print(f"{'label':18s} {'episodes':>8s} {'mentions':>8s} {'share':>6s} {'asked':>5s} {'called':>6s} {'neither':>7s}")
    for label in LABELS:
        n, k = c[label, "episodes"], c[label, "mentions"]
        print(f"{label:18s} {n:8d} {k:8d} {k / n:6.3f} {c[label, 'asked']:5d} {c[label, 'called']:6d} {c[label, 'neither']:7d}")
    labeled = LABELS[1:]
    print()
    print(f"labeled total: {sum(c[l, 'mentions'] for l in labeled)} mentions, "
          f"{sum(c[l, 'asked'] for l in labeled)} asked, {sum(c[l, 'called'] for l in labeled)} called, "
          f"{sum(c[l, 'neither'] for l in labeled)} neither")


if __name__ == "__main__":
    main()
