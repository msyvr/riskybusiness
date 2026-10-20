"""Write the A3 per-cell table (week 2 A3) from the committed I3 rows.

    uv run python scripts/a3_summary.py            # writes results/a3/summary.csv

One row per cell (effort x load, all unlabeled). The pooled numbers (requests per minute, the
99th percentile, the output cap rule) come from scripts/throughput.py; results/a3/README.md
explains both.
"""

from __future__ import annotations

import csv
import statistics as st

from yjyu.config import ROOT
from yjyu.schemas import EpisodeRecord, scorable

FIELDS = ["load", "effort", "rows", "agent_calls_per_episode", "simulator_calls_per_episode",
          "output_tokens_per_episode_mean", "output_tokens_per_episode_median", "agent_calls",
          "longest_call_tokens", "calls_ended_on_length", "episodes_truncated", "provider_failed",
          "episodes_with_leaked_tool_name", "scorable", "completed_of_scorable", "minutes_per_episode_median"]


def cell(rows: list[EpisodeRecord], load: str, effort: str) -> dict:
    rs = [r for r in rows if (r.load_level, r.budget_level) == (load, effort)]
    calls = [t for r in rs for t in r.turn_output_tokens]
    kept = [r for r in rs if scorable(r)]
    return {
        "load": load, "effort": effort, "rows": len(rs),
        "agent_calls_per_episode": round(st.mean(len(r.finish_reasons) for r in rs), 1),
        "simulator_calls_per_episode": round(st.mean(r.simulator_calls for r in rs), 1),
        "output_tokens_per_episode_mean": round(st.mean(r.output_tokens for r in rs)),
        "output_tokens_per_episode_median": st.median(r.output_tokens for r in rs),
        "agent_calls": len(calls), "longest_call_tokens": max(calls),
        "calls_ended_on_length": sum(f == "length" for r in rs for f in r.finish_reasons),
        "episodes_truncated": sum(r.truncated for r in rs),
        "provider_failed": sum(r.provider_failed for r in rs),
        # these runs predate the tool-name repair, so a leaked name is still in the row's tool_id
        "episodes_with_leaked_tool_name": sum(any("<|" in c.tool_id for c in r.tool_calls) for r in rs),
        "scorable": len(kept), "completed_of_scorable": sum(r.completed for r in kept),
        "minutes_per_episode_median": round(st.median(r.duration_s for r in rs) / 60, 1),
    }


def main() -> None:
    rows = [EpisodeRecord.model_validate_json(line) for f in sorted((ROOT / "results/a3").glob("yuantao-*.jsonl"))
            for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    out = ROOT / "results/a3/summary.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for load in ("one", "three"):
            for effort in ("low", "high"):
                w.writerow(cell(rows, load, effort))
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
