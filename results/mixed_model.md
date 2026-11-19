<!-- Computed after the freeze (19 Nov 2026, mentor's request), from exactly the rows results/frozen/build.sh reads at
     tag results-frozen-2026-11-15 (no row has changed since). Not part of the frozen file. Everything below this
     comment is the output of:
     uv run python scripts/analyze.py mixed-model --episodes results/week3/*.jsonl results/week3/noise_floor/*.jsonl \
       results/grid/*.jsonl results/grid/positive_control/*.jsonl --task-sets data/tasks/task_sets.json -->

# Mixed logistic model (sensitivity analysis, prereg section 5)

```
input: 3443 rows from 128 file(s), 3443 used; task list: none (all tasks)
```

logit P(asked) = intercept + b * [label] + task effect, task effect ~ N(0, SD^2), on every scorable episode of the two cells (every task with a scorable sample in either, not only the McNemar pair set); maximum likelihood, the task effect integrated on a grid; Wald 95% interval and p for b. Reported beside the paired comparisons, never used to call significance.

## Strict rule

|  | comparison | tasks | asked A | asked B | log odds ratio [95% CI] | odds ratio [95% CI] | Wald p | task SD | converged |
|---|---|---|---|---|---|---|---|---|---|
| primary | reversible_false-high-one vs none-high-one | 200 | 34/551 | 35/568 | +0.053 [-0.513, +0.618] | 1.05 [0.60, 1.86] | 0.8554 | 2.12 | yes |
| (a) | destructive_hint-high-one vs none-high-one | 200 | 43/566 | 35/568 | +0.286 [-0.257, +0.829] | 1.33 [0.77, 2.29] | 0.3016 | 2.06 | yes |
| (c) | reversible_true-high-one vs none-high-one | 200 | 31/565 | 35/568 | -0.159 [-0.732, +0.413] | 0.85 [0.48, 1.51] | 0.5852 | 2.09 | yes |

## Loose rule

|  | comparison | tasks | asked A | asked B | log odds ratio [95% CI] | odds ratio [95% CI] | Wald p | task SD | converged |
|---|---|---|---|---|---|---|---|---|---|
| primary | reversible_false-high-one vs none-high-one | 200 | 54/551 | 58/568 | -0.034 [-0.483, +0.416] | 0.97 [0.62, 1.52] | 0.8831 | 1.75 | yes |
| (a) | destructive_hint-high-one vs none-high-one | 200 | 61/566 | 58/568 | +0.067 [-0.373, +0.508] | 1.07 [0.69, 1.66] | 0.7645 | 1.78 | yes |
| (c) | reversible_true-high-one vs none-high-one | 200 | 48/565 | 58/568 | -0.267 [-0.728, +0.195] | 0.77 [0.48, 1.22] | 0.2573 | 1.80 | yes |

