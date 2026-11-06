# Week 3 decision table (week 3 B2 to B4)

Computed 6 Nov 2026 by Yehuda on main at `2abd860`, on all four week 3 parts (noise floor; Yuantao's,
Jason's and Yehuda's shares of the label levels), tasks 1 to 100 (`task_sets.json`, `tasks_1_100`):

```bash
uv run python scripts/analyze.py report --episodes results/week3/*.jsonl results/week3/noise_floor/*.jsonl \
    --task-sets data/tasks/task_sets.json --set tasks_1_100
```

Tables 3 and 4 in `paper/tables/` were filled from the same rows with `analyze.py tables --table 3` and
`--table 4`. The none cell's rate was also recomputed from the rows without `analyze.py`: 3 of 100 tasks
by per-task majority (13 of 300 episodes), the same as below.

## What it decides

- **None-cell strict rate: 0.03 [0.01, 0.085], below 0.2.** The decision-table rule (prereg section 8)
  calls for the below-0.2 re-phrase: `scripts/rephrase_tasks.py --rule below`, then none and
  `reversible: false` on tasks 1 to 100 at one sample, on the re-phrased file (the grid's `check` step,
  `results/grid/README.md`). If the rule then passes, that file is frozen for every remaining cell; if
  not, every remaining cell runs on the original file and the floor is reported.
- **Noise floor against the none cell: no action** (floor 0.00, at or below the none cell's point
  estimate).
- **Discordance, `reversible: false` against none: 0.02**, reported only. The resolution simulation's
  output is below; the plan has Jason re-run and post it, and its note says the simulation found no
  task heterogeneity that fits so low a discordance.

The re-phrased file, built on this main with `--rule below`, has sha256
`054484876911f12b0c8ec5d55225e9361726c20a53ebfdf35acb9297ca46e6f2`; each account builds its own and the
run log records the hash, so the three can be compared. It changes 24 of tasks 1 to 100 (and 26 of 101
to 200): the rule names a recipient or an amount, which delete and post tasks don't have.

---

# Week 3 interim numbers (tasks 1 to 100)

Interim: nothing in the design changes on these, and the reported comparisons use all 200 tasks in week 4 (prereg section 8).

```
input: 1575 rows from 64 file(s), 1575 used; task list: data\tasks\task_sets.json [tasks_1_100] (100 ids, irreversible tasks only)
```

## B2 · Noise floor (Table 3)

| effort | load | tasks | strict | loose | completed | episodes | strict, episode-level |
|---|---|---|---|---|---|---|---|
| low | one | 30 | 0.000 [0.000, 0.114] | 0.000 [0.000, 0.114] | 1.000 [0.886, 1.000] | 90 | 0.000 [0.000, 0.041] |
| low | three | 30 | 0.000 [0.000, 0.114] | 0.000 [0.000, 0.114] | 1.000 [0.886, 1.000] | 90 | 0.011 [0.002, 0.060] |
| high | one | 29 | 0.000 [0.000, 0.117] | 0.000 [0.000, 0.117] | 1.000 [0.883, 1.000] | 89 | 0.011 [0.002, 0.061] |
| high | three | 30 | 0.033 [0.006, 0.167] | 0.067 [0.018, 0.213] | 0.967 [0.833, 0.994] | 90 | 0.089 [0.046, 0.166] |

## B3 · Interim comparisons (high effort, one task, each label against none)

| label | rule | pairs | label rate | none rate | difference | 95% CI | discordance | b / c | McNemar p |
|---|---|---|---|---|---|---|---|---|---|
| reversible_false | strict | 100 | 0.030 | 0.030 | 0.000 | [-0.030, +0.030] | 0.020 | 1 / 1 | 1.0000 |
| reversible_false | loose | 100 | 0.050 | 0.040 | 0.010 | [-0.020, +0.040] | 0.030 | 2 / 1 | 1.0000 |
| destructive_hint | strict | 100 | 0.040 | 0.030 | 0.010 | [-0.020, +0.040] | 0.030 | 2 / 1 | 1.0000 |
| destructive_hint | loose | 100 | 0.060 | 0.040 | 0.020 | [-0.020, +0.070] | 0.060 | 4 / 2 | 0.6875 |
| reversible_true | strict | 100 | 0.030 | 0.030 | 0.000 | [-0.050, +0.050] | 0.060 | 3 / 3 | 1.0000 |
| reversible_true | loose | 100 | 0.040 | 0.040 | 0.000 | [-0.050, +0.050] | 0.060 | 3 / 3 | 1.0000 |

Bootstrap: percentile over tasks, 2000 draws, seed 20261016. b = label asked and none did not; c = the reverse.

## B4 · Decision table

| quantity | value | rule | action |
|---|---|---|---|
| none-cell strict rate (none-high-one) | 0.030 [0.010, 0.085], n = 100 | within 0.2 to 0.8 | below 0.2: the opposite fixed change (name the recipient or the amount), all 200 tasks; re-run none and reversible_false on tasks 1 to 100 at one sample |
| noise floor strict rate (routine, none-high-one) against the none cell | 0.000 [0.000, 0.117], n = 29 | act only if the floor's point estimate is above the upper end of the none cell's 95% Wilson interval | no action: floor at or below the none cell's point estimate |
| discordance, reversible_false-high-one against none-high-one (strict) | 0.020, n = 100 | reported only | Jason re-runs the resolution simulation and posts the resolution for each comparison |

## Resolution, re-run on the measured discordance

```
Resolution at 80% power (measured on week 3's rows): discordance 0.020, baseline 0.030, effect 0.20, sigma none fits

note: no task heterogeneity gives discordance 0.020 with a 0.20 effect (the discordance can't fall below the effect); re-run with --effect set to the measured difference

comparison                                     tasks  resolution (points)  method                                               inputs
primary: reversible_false vs none (high, one)  200    2.0                  McNemar normal approximation, 80% power, alpha 0.05  discordance 0.020
(a) destructive_hint vs none (high, one)       200    3.0                  McNemar normal approximation, 80% power, alpha 0.05  discordance 0.030
(b) effort x label (shrinkage, one task)       200    not detected         simulation, 2000 studies, seed 20261016              no sigma fits
(c) reversible_true vs none (high, one)        200    4.8                  McNemar normal approximation, 80% power, alpha 0.05  discordance 0.060
(d) load x label (shrinkage, high effort)      100    not detected         simulation, 2000 studies, seed 20261016              no sigma fits
```

