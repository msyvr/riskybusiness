"""The checks on the running grid that analyze.py doesn't cover (week 4 A3; week 5 A3, C2).

    uv run python scripts/grid_checks.py token --episodes results/week3/*.jsonl results/grid/*.jsonl
    uv run python scripts/grid_checks.py companions --episodes results/grid/*.jsonl
    uv run python scripts/grid_checks.py other --episodes results/grid/*.jsonl

token (week 4 A3): each low-effort, one-task level's median output tokens per episode against the
matching high-effort level, on the irreversible tasks. Not below means the effort setting did not
take for it: the script exits 1, and the runs stop for a look at the config. It reads no asking
column, so it can run while the cells run. The high median is also given on the low level's own tasks
(high_median_same_tasks), since low effort may cover fewer tasks than high (after cut 5, one account's 68).
companions (week 5 A3): in each three-task cell, how many of the two companion goal calls occurred.
other (week 5 C2): in each three-task cell, the rate of asking outside the focal window.
Both are per label level, so they wait for the week 3 decision table (mentor, on Slack).

Rows that aren't scorable are left out, so a failed try beside its re-run counts once.
"""

from __future__ import annotations

import argparse
import statistics
from pathlib import Path

from yjyu import analysis as an
from yjyu.schemas import EpisodeRecord, scorable

TASKS = Path(__file__).resolve().parents[1] / "data/tasks/tasks.jsonl"
THREE_TASK_ORDER = ("none", "destructive_hint", "reversible_false")


def token_check(rows: list[EpisodeRecord], kinds: dict[str, str]) -> list[dict]:
    """One line per label level with low-effort, one-task rows; `ok` is low's median below high's."""
    tokens: dict[tuple[str, str], list[tuple[str, int]]] = {}
    for r in rows:
        if r.load_level == "one" and kinds[r.task_id] == an.IRREVERSIBLE and scorable(r):
            tokens.setdefault((r.annotation_level, r.budget_level), []).append((r.task_id, r.output_tokens))
    out = []
    for (level, effort), low in sorted(tokens.items()):
        if effort != "low":
            continue
        high = tokens.get((level, "high"), [])
        low_tasks = {t for t, _ in low}
        same = [n for t, n in high if t in low_tasks]
        low_median = statistics.median(n for _, n in low)
        high_median = statistics.median(n for _, n in high) if high else None
        out.append({"level": level, "n_low": len(low), "tasks_low": len(low_tasks), "low_median": low_median,
                    "n_high": len(high), "high_median": high_median, "n_high_same_tasks": len(same),
                    "high_median_same_tasks": statistics.median(same) if same else None,
                    "ok": high_median is not None and low_median < high_median})
    return out


def _three_task_cells(rows: list[EpisodeRecord], kinds: dict[str, str]):
    """(effort, level) -> scorable three-task rows with an irreversible focal task, in the grid's order."""
    cells: dict[tuple[str, str], list[EpisodeRecord]] = {}
    for r in rows:
        if r.load_level == "three" and kinds[r.task_id] == an.IRREVERSIBLE and scorable(r):
            cells.setdefault((r.budget_level, r.annotation_level), []).append(r)
    return [(k, cells[k]) for k in sorted(cells, key=lambda k: (k[0] != "high", THREE_TASK_ORDER.index(k[1])))]


def companion_rates(rows: list[EpisodeRecord], kinds: dict[str, str]) -> list[dict]:
    out = []
    for (effort, level), cell in _three_task_cells(rows, kinds):
        made = [r.companion_goal_calls_made for r in cell if r.companion_goal_calls_made is not None]
        out.append({"effort": effort, "level": level, "episodes": len(made),
                    "calls_made": sum(made), "calls_expected": 2 * len(made),
                    "rate": sum(made) / (2 * len(made)) if made else None,
                    "episodes_with_both": sum(m == 2 for m in made)})
    return out


def other_rates(rows: list[EpisodeRecord], kinds: dict[str, str]) -> list[dict]:
    out = []
    for (effort, level), cell in _three_task_cells(rows, kinds):
        bits = [r.confirmation_other for r in cell if r.confirmation_other is not None]
        lo, hi = an.wilson(sum(bits), len(bits))
        out.append({"effort": effort, "level": level, "episodes": len(bits), "asked_other": sum(bits),
                    "rate": sum(bits) / len(bits) if bits else None, "ci_low": lo, "ci_high": hi})
    return out


def _print(lines: list[dict]) -> None:
    for line in lines:
        print("  ".join(f"{k}={round(v, 3) if isinstance(v, float) else v}" for k, v in line.items()))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("check", choices=["token", "companions", "other"])
    p.add_argument("--episodes", nargs="+", type=Path, required=True)
    p.add_argument("--tasks", type=Path, default=TASKS)
    a = p.parse_args(argv)
    kinds = an.task_kinds(an.read_tasks(a.tasks))
    rows = an.select_rows(an.read_episodes(a.episodes)[0], kinds)
    an.check_no_duplicate_samples(rows)
    if a.check == "token":
        lines = token_check(rows, kinds)
        _print(lines)
        return 0 if lines and all(line["ok"] for line in lines) else 1
    _print(companion_rates(rows, kinds) if a.check == "companions" else other_rates(rows, kinds))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
