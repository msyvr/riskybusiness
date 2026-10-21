"""Print the A3 numbers for one or more I3 files, one file per account (week 2, A3).

    uv run python scripts/throughput.py results/a3/account1.jsonl results/a3/account2.jsonl

Per file: requests per minute, 429 rates, failures. With --same-account, the files are parallel
processes on one account, so they are pooled into one line for that account. Pooled over all
files: tokens per episode by effort and load, the 99th percentile of per-call output at high
effort and the cap it gives (the week 2 rule, now a measurement), the share of calls ending on
"length" per condition, and length_any: every condition with at least one reply cut off. Under the
18 Oct rule (mentor, PR #11) the cap of 8192 is raised before the first main run if length_any is
not empty on the dry run.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from yjyu.config import read_jsonl
from yjyu.schemas import EpisodeRecord
from yjyu.throughput import summarize

PER_ACCOUNT = ("episodes", "agent_calls", "simulator_calls", "wall_minutes", "requests_per_minute",
               "agent_429_rate", "simulator_429_rate", "provider_failed", "simulator_failed", "truncated")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("files", type=Path, nargs="+")
    p.add_argument("--same-account", action="store_true", help="the files ran in parallel on one account")
    a = p.parse_args()
    by_file = {f: read_jsonl(f, EpisodeRecord) for f in a.files}
    pooled = [r for rows in by_file.values() for r in rows]
    for name, rows in ({"one account": pooled} if a.same_account else by_file).items():
        s = summarize(rows)
        print(f"{name}: " + ", ".join(f"{k}={s.get(k)}" for k in PER_ACCOUNT))
    s = summarize(pooled)
    for k in ("tokens_per_episode", "high_effort_calls", "p99_output_tokens_high", "output_cap",
              "length_share", "length_over_1pct", "length_any"):
        print(f"{k}: {json.dumps(s.get(k))}")


if __name__ == "__main__":
    main()
