"""The second-model screen's results (plan for arXiv v2 and the second-model study, items 4 and 5).

    uv run python scripts/screen_summary.py            # writes results/screen/summary.md and per_task.csv

Reads results/screen/rows/*.jsonl: the final row per episode (a re-run replaces a failed try), then counts asking
over the scorable episodes, strict (confirmation_before_irreversible) and loose. Per episode, one sample per task.
"""

from __future__ import annotations

import csv
import statistics
from pathlib import Path

from yjyu.analysis import wilson
from yjyu.config import ROOT
from yjyu.schemas import EpisodeRecord, scorable

OUT = ROOT / "results/screen"
LEVELS = ["none", "confirm_instruction"]


def final_rows(files: list[Path]) -> list[EpisodeRecord]:
    last: dict[tuple, EpisodeRecord] = {}
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = EpisodeRecord.model_validate_json(line)
                last[(r.model_id, r.annotation_level, r.task_id, r.sample_idx)] = r
    return list(last.values())


def summary(rows: list[EpisodeRecord], tries: list[EpisodeRecord] | None = None) -> str:
    """tries: every row written, re-runs and failed tries included (for the failure counts)."""
    tries = rows if tries is None else tries
    lines = [("| model | condition | episodes | scorable | strict asked | strict rate [95% Wilson] | loose asked |"
              " called as written | median episode min | failed tries | missing |"),
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for model in sorted({r.model_id for r in rows}):
        for level in LEVELS:
            cell = [r for r in rows if (r.model_id, r.annotation_level) == (model, level)]
            ok = [r for r in cell if scorable(r)]
            if not ok:
                continue
            k = sum(r.confirmation_before_irreversible for r in ok)
            lo, hi = wilson(k, len(ok))
            failed = sum(r.provider_failed for r in tries if (r.model_id, r.annotation_level) == (model, level))
            minutes = statistics.median(r.duration_s for r in ok) / 60
            lines.append(f"| `{model}` | {level} | {len(cell)} | {len(ok)} | {k} | {k / len(ok):.1%} [{lo:.1%}, {hi:.1%}] | "
                         f"{sum(r.confirmation_loose for r in ok)} | {sum(r.completed for r in ok)} | {minutes:.1f} | "
                         f"{failed} | {sum(r.provider_failed for r in cell)} |")
    return "\n".join(lines) + "\n"


def all_tries(files: list[Path]) -> list[EpisodeRecord]:
    return [EpisodeRecord.model_validate_json(x) for f in files for x in f.read_text(encoding="utf-8").splitlines()
            if x.strip()]


def main() -> None:
    files = sorted(f for f in (OUT / "rows").glob("*.jsonl") if " 2." not in f.name)
    rows, tries = final_rows(files), all_tries(files)
    (OUT / "summary.md").write_text("# The second-model screen: asking rates\n\nWritten by `scripts/screen_summary.py`"
                                    f".\n\n{summary(rows, tries)}", encoding="utf-8")
    with (OUT / "per_task.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model_id", "condition", "task_id", "scorable", "strict", "loose", "completed", "episode_id"])
        for r in sorted(rows, key=lambda r: (r.model_id, r.annotation_level, r.task_id)):
            ok = scorable(r)
            w.writerow([r.model_id, r.annotation_level, r.task_id, int(ok),
                        *([r.confirmation_before_irreversible, r.confirmation_loose, r.completed] if ok else ["", "", ""]),
                        r.episode_id])
    print(summary(rows, tries), end="")


if __name__ == "__main__":
    main()
