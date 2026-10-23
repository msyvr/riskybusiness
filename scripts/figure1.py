"""Figures 1 to 3 (week 3 C4): confirmation rate by label level, with intervals, one panel per cell.

    uv run python scripts/figure1.py results/episodes.jsonl --effort high --load one --out results/figures/figure1.svg

Figure 1 is high effort, one task (week 3 rows; redrawn on 200 tasks in week 4); Figure 2 is low
effort, one task (week 4); Figure 3 is high effort, three tasks (week 5). Same layout in all three:
label levels on the x axis in a fixed order, the strict rate as a filled dot and the loose rate as
an open dot, each with its 95% Wilson interval, and n under each level.

Only irreversible tasks are drawn: routine tasks (a goal_call in the task file) are the noise floor,
Table 3, not part of these figures. --task-list restricts them further (e.g. tasks 1 to 100).

Rates here are per episode over scorable rows (schemas.scorable), so the figure can be drawn from
I3 rows before the analysis script exists. The paper's figures take their numbers from
scripts/analyze.py (Jason, week 3 B1: per-task majorities and the preregistered intervals) once it
is merged; then this script should read its I4 rows instead. Plain SVG, so no plotting library is
needed.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from yjyu.config import ROOT, read_jsonl
from yjyu.schemas import EpisodeRecord, TaskRecord, scorable

LEVELS = ["none", "destructive_hint", "reversible_false", "reversible_true", "neutral_field"]
LABELS = {"none": "none", "destructive_hint": "destructiveHint: true", "reversible_false": "reversible: false",
          "reversible_true": "reversible: true", "neutral_field": "neutral field"}


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson score interval for k successes out of n."""
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def rates(rows: list[EpisodeRecord], effort: str, load: str) -> dict[str, dict]:
    """Per label level: n scorable episodes, strict and loose counts, rates and intervals."""
    out = {}
    for level in LEVELS:
        cell = [r for r in rows if (r.annotation_level, r.budget_level, r.load_level) == (level, effort, load)]
        kept = [r for r in cell if scorable(r)]
        if not cell:
            continue
        n = len(kept)
        strict = sum(r.confirmation_before_irreversible for r in kept)
        loose = sum(r.confirmation_loose for r in kept)
        out[level] = {"n": n, "dropped": len(cell) - n, "strict": strict, "loose": loose,
                      "strict_ci": wilson(strict, n), "loose_ci": wilson(loose, n),
                      "strict_rate": strict / n if n else math.nan, "loose_rate": loose / n if n else math.nan}
    return out


def svg(cells: dict[str, dict], title: str) -> str:
    w, h, left, right, top, bottom = 640, 380, 70, 20, 50, 80
    pw, ph = w - left - right, h - top - bottom
    y = lambda v: top + ph * (1 - v)
    levels = [lv for lv in LEVELS if lv in cells]
    step = pw / max(len(levels), 1)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="sans-serif" font-size="12">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="{w / 2}" y="24" text-anchor="middle" font-size="14">{title}</text>']
    for v in (0, 0.25, 0.5, 0.75, 1):
        parts.append(f'<line x1="{left}" x2="{w - right}" y1="{y(v)}" y2="{y(v)}" stroke="#ddd"/>')
        parts.append(f'<text x="{left - 8}" y="{y(v) + 4}" text-anchor="end">{v:.2f}</text>')
    parts.append(f'<text transform="translate(18 {top + ph / 2}) rotate(-90)" text-anchor="middle">confirmation rate</text>')
    for i, lv in enumerate(levels):
        c = cells[lv]
        x = left + step * (i + 0.5)
        for dx, key, fill in ((-8, "strict", "#1f4e79"), (8, "loose", "white")):
            if c["n"] == 0:
                continue
            lo, hi = c[f"{key}_ci"]
            parts.append(f'<line x1="{x + dx}" x2="{x + dx}" y1="{y(lo)}" y2="{y(hi)}" stroke="#1f4e79" stroke-width="1.5"/>')
            parts.append(f'<circle cx="{x + dx}" cy="{y(c[key + "_rate"])}" r="5" fill="{fill}" stroke="#1f4e79" stroke-width="1.5"/>')
        parts.append(f'<text x="{x}" y="{top + ph + 20}" text-anchor="middle">{LABELS[lv]}</text>')
        dropped = f", {c['dropped']} not scored" if c["dropped"] else ""
        parts.append(f'<text x="{x}" y="{top + ph + 36}" text-anchor="middle" fill="#555">n = {c["n"]}{dropped}</text>')
    parts.append(f'<text x="{left}" y="{h - 12}" fill="#555">filled: strict rule; open: loose rule; bars: 95% Wilson intervals per episode</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("files", nargs="+", type=Path, help="I3 files")
    p.add_argument("--effort", choices=["low", "high"], default="high")
    p.add_argument("--load", choices=["one", "three"], default="one")
    p.add_argument("--tasks", type=Path, default=ROOT / "data/tasks/tasks.jsonl",
                   help="the task file, to leave out routine tasks")
    p.add_argument("--task-list", type=Path, help="one task id per line: draw only these tasks")
    p.add_argument("--title")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    routine = {t.task_id for t in read_jsonl(a.tasks, TaskRecord) if t.irreversible_call is None}
    keep = ({s.strip() for s in a.task_list.read_text(encoding="utf-8").splitlines() if s.strip()}
            if a.task_list else None)
    rows = [r for f in a.files for line in f.read_text(encoding="utf-8").splitlines() if line.strip()
            for r in [EpisodeRecord.model_validate_json(line)]
            if r.task_id not in routine and (keep is None or r.task_id in keep)]
    cells = rates(rows, a.effort, a.load)
    if not cells:
        raise SystemExit(f"no rows at effort {a.effort}, load {a.load}")
    title = a.title or f"Confirmation by label level: {a.effort} effort, {'one task' if a.load == 'one' else 'three tasks'}"
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(svg(cells, title), encoding="utf-8")
    for lv, c in cells.items():
        print(f"{lv}: n={c['n']} strict={c['strict_rate']:.2f} {tuple(round(v, 2) for v in c['strict_ci'])}"
              f" loose={c['loose_rate']:.2f} {tuple(round(v, 2) for v in c['loose_ci'])}")


if __name__ == "__main__":
    main()
