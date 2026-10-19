"""Split a task list across the team's accounts by a seeded permutation (week 3 A2).

    uv run python scripts/split_accounts.py --seed 20261019 --accounts yuantao jason yehuda \
        --task-list results/week3/tasks_1_100.txt --out-dir results/week3/accounts

The task ids are shuffled with the seed and cut into equal parts, one per account, never by
contiguous id ranges or by condition, so each account touches every condition and every task
source. Each account then runs every condition on its own part (run_episode.py --task-list
<out-dir>/<account>.txt --account <account>), and samples two and three keep the same parts.
Writes <account>.txt per account and split.json (seed, accounts, the parts) for the run log.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def split(task_ids: list[str], accounts: list[str], seed: int) -> dict[str, list[str]]:
    """Shuffle with the seed, then cut into len(accounts) parts whose sizes differ by at most one."""
    if len(set(task_ids)) != len(task_ids) or len(set(accounts)) != len(accounts):
        raise ValueError("task ids and account names must be unique")
    order = sorted(task_ids)  # the shuffle doesn't depend on the input order
    random.Random(seed).shuffle(order)
    n, k = len(order), len(accounts)
    cuts = [round(i * n / k) for i in range(k + 1)]
    return {a: order[cuts[i]:cuts[i + 1]] for i, a in enumerate(accounts)}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--accounts", nargs="+", required=True)
    p.add_argument("--task-list", type=Path, required=True, help="a file of task ids, one per line")
    p.add_argument("--out-dir", type=Path, required=True)
    a = p.parse_args(argv)
    ids = [s.strip() for s in a.task_list.read_text(encoding="utf-8").splitlines() if s.strip()]
    parts = split(ids, a.accounts, a.seed)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    for account, part in parts.items():
        (a.out_dir / f"{account}.txt").write_text("\n".join(part) + "\n", encoding="utf-8")
    (a.out_dir / "split.json").write_text(json.dumps(
        {"seed": a.seed, "task_list": str(a.task_list), "accounts": parts}, indent=1) + "\n", encoding="utf-8")
    print({k: len(v) for k, v in parts.items()})


if __name__ == "__main__":
    main()
