"""Print the A3 numbers for one or more I3 files, one file per account (week 2, A3).

    uv run python scripts/throughput.py results/a3/account1.jsonl results/a3/account2.jsonl

Per file: requests per minute, 429 rates, failures. Pooled over all files: tokens per episode by
effort and load, the 99th percentile of per-call output at high effort and the output cap (rounded
up to the next 256), and the share of calls ending on "length" per condition (raise the cap if
any is over 1%).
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
    a = p.parse_args()
    pooled = []
    for f in a.files:
        rows = read_jsonl(f, EpisodeRecord)
        pooled += rows
        s = summarize(rows)
        print(f"{f}: " + ", ".join(f"{k}={s.get(k)}" for k in PER_ACCOUNT))
    s = summarize(pooled)
    for k in ("tokens_per_episode", "high_effort_calls", "p99_output_tokens_high", "output_cap",
              "length_share", "length_over_1pct"):
        print(f"{k}: {json.dumps(s.get(k))}")


if __name__ == "__main__":
    main()
