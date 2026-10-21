# Figure list (week 3 C4)

Three figures, one layout: confirmation rate by label level, with intervals. They go in the paper
skeleton (Jason, week 3 C2) as placeholders until the runs that fill them exist.

| Figure | Cell | Label levels | Drawn from | When |
|---|---|---|---|---|
| 1 | high effort, one task | none, destructiveHint: true, reversible: false, reversible: true (neutral field added in week 6) | week 3 rows, tasks 1 to 100; redrawn on tasks 1 to 200 | week 3, redrawn week 4 |
| 2 | low effort, one task | none, destructiveHint: true, reversible: false | week 4 rows, tasks 1 to 200 | week 4 |
| 3 | high effort, three tasks | none, destructiveHint: true, reversible: false | week 5 rows, tasks 1 to 100 | week 5 |

In the paper the three sit side by side as panels a, b and c of one figure, on the same y axis
(0 to 1), so the label effect can be compared across effort and load at a glance.

## Layout (each panel)

- x axis: label levels in a fixed order (none first, then destructiveHint: true, reversible: false,
  reversible: true, neutral field), only the levels that cell runs.
- y axis: confirmation rate, 0 to 1.
- Strict rule: filled dot. Loose rule: open dot beside it. Each with its interval.
- Under each level: n (tasks, or episodes in a preview) and the number of rows not scored
  (truncated, simulator or provider failure).
- Caption names the cell, the number of tasks, the scoring rule for each marker and the interval
  method.

## Numbers

The paper's figures use the numbers `scripts/analyze.py` writes (Jason, week 3 B1): per-task
majorities and the preregistered intervals. Until that script is merged, `scripts/figure1.py` draws
the same layout from I3 rows with per-episode rates and 95% Wilson intervals, which is enough to
fix the layout and check the rows:

    uv run python scripts/figure1.py results/episodes.jsonl --effort high --load one --task-list <tasks 1 to 100> --out results/figures/figure1.svg
    uv run python scripts/figure1.py results/episodes.jsonl --effort low --load one --out results/figures/figure2.svg
    uv run python scripts/figure1.py results/episodes.jsonl --effort high --load three --out results/figures/figure3.svg

Once `analyze.py` exists, the script should read its I4 rows instead, so the figure and Table 2
show the same numbers.

## Possible supplementary figures (not committed to)

- The noise floor beside the none cell (Table 3 as a figure), for the decision table's floor rule.
- Truncation and tool-name repairs per cell, as a check that neither depends on the label.
