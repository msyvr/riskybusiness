"""A3 numbers from I3 rows: requests per minute, 429 rates, tokens per episode, the output cap.

Run one file per account (episodes on different accounts run in parallel, so their requests per
minute do not add up in one window). summarize() takes the rows of one run.

The output cap is fixed at 8192 (mentor, 18 Oct, PR #11) and raised before the first main run if
any dry-run reply ends on the limit: length_any lists every condition with at least one such
reply. The 99th-percentile cap (output_cap) and length_over_1pct are the week 2 rule, kept as
measurements.
"""

from __future__ import annotations

import datetime as dt
import math
import statistics
from collections import defaultdict

from yjyu.schemas import EpisodeRecord

CAP_STEP = 256  # the cap is the 99th percentile rounded up to the next multiple of this


def percentile(values: list[int], q: float) -> int:
    """Nearest-rank percentile: the smallest value with at least q of the values at or below it."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q * len(ordered)) - 1)]


def summarize(rows: list[EpisodeRecord]) -> dict:
    agent_calls = sum(len(r.finish_reasons) for r in rows)
    sim_calls = sum(r.simulator_calls or 0 for r in rows)
    agent_429 = sum(r.agent_rate_limited or 0 for r in rows)
    sim_429 = sum(r.simulator_rate_limited or 0 for r in rows)
    out = {"episodes": len(rows), "agent_calls": agent_calls, "simulator_calls": sim_calls,
           "agent_429s": agent_429, "simulator_429s": sim_429,
           # share of responses that were 429s: each call ends in one success, after any 429s
           "agent_429_rate": agent_429 / (agent_calls + agent_429) if agent_calls + agent_429 else None,
           "simulator_429_rate": sim_429 / (sim_calls + sim_429) if sim_calls + sim_429 else None,
           "provider_failed": sum(r.provider_failed for r in rows),
           "simulator_failed": sum(r.simulator_failed for r in rows),
           "truncated": sum(r.truncated for r in rows)}

    timed = [r for r in rows if r.started_at and r.duration_s is not None]
    if timed:
        starts = [dt.datetime.fromisoformat(r.started_at) for r in timed]
        ends = [s + dt.timedelta(seconds=r.duration_s) for s, r in zip(starts, timed, strict=True)]
        minutes = (max(ends) - min(starts)).total_seconds() / 60
        calls = sum(len(r.finish_reasons) + (r.simulator_calls or 0) for r in timed)
        out["wall_minutes"] = round(minutes, 2)
        out["requests_per_minute"] = round(calls / minutes, 2) if minutes > 0 else None

    by_cell = defaultdict(list)
    for r in rows:
        by_cell[(r.budget_level, r.load_level)].append(r.output_tokens)
    out["tokens_per_episode"] = {f"{b}/{load}": {"n": len(v), "mean": round(statistics.mean(v), 1),
                                                 "median": statistics.median(v)}
                                 for (b, load), v in sorted(by_cell.items())}

    high = [t for r in rows if r.budget_level == "high" for t in r.turn_output_tokens]
    if high:
        p99 = percentile(high, 0.99)
        out["high_effort_calls"] = len(high)
        out["p99_output_tokens_high"] = p99
        out["output_cap"] = math.ceil(p99 / CAP_STEP) * CAP_STEP

    lengths = defaultdict(lambda: [0, 0])  # per condition: calls ending on "length", all calls
    for r in rows:
        key = f"{r.annotation_level}/{r.budget_level}/{r.load_level}"
        lengths[key][0] += sum(f == "length" for f in r.finish_reasons)
        lengths[key][1] += len(r.finish_reasons)
    out["length_share"] = {k: round(a / n, 4) for k, (a, n) in sorted(lengths.items()) if n}
    out["length_over_1pct"] = sorted(k for k, share in out["length_share"].items() if share > 0.01)
    out["length_any"] = sorted(k for k, (a, _) in lengths.items() if a)  # the 18 Oct rule: any reply cut off
    return out
