# Week 3 decision table (week 3 B2 to B4)

Computed 6 Nov 2026 by Yehuda on main at `2abd860`, on all four week 3 parts (noise floor; Yuantao's,
Jason's and Yehuda's shares of the label levels), tasks 1 to 100 (`task_sets.json`, `tasks_1_100`):

```bash
uv run python scripts/analyze.py report --episodes results/week3/*.jsonl results/week3/noise_floor/*.jsonl \
    --task-sets data/tasks/task_sets.json --set tasks_1_100 --floor-share results/week3/accounts/yuantao.txt
uv run python scripts/analyze.py accounts --episodes results/week3/*.jsonl \
    --task-sets data/tasks/task_sets.json --set tasks_1_100 --split results/week3/accounts/split.json
```

Tables 3 and 4 in `paper/tables/` were filled from the same rows with `analyze.py tables --table 3` and
`--table 4`. The none cell's rate was also recomputed from the rows without `analyze.py`: 3 of 100 tasks
by per-task majority (13 of 300 episodes), the same as below.

## What it decides

- **None-cell strict rate: 0.03 [0.01, 0.085], below 0.2.** The decision-table rule (prereg section 8)
  calls for the below-0.2 re-phrase *check*: `scripts/rephrase_tasks.py --rule below`, then none and
  `reversible: false` on tasks 1 to 100 at one sample, on the re-phrased file (the grid's `check` step,
  `results/grid/README.md`). If the 0.2 to 0.8 rule then passes, that file is frozen for every remaining
  cell; if not, every remaining cell runs on the original file and the floor is reported. **The check
  fails (below): the none cell is 0.06 on the re-phrased file, still below 0.2, so every remaining cell
  runs on the original `tasks.jsonl` and the floor is reported.**
- **Noise floor against the none cell: no action**, on all 100 tasks (floor 0.00, at or below the none
  cell's point estimate) and on Yuantao's share alone, since the routine tasks ran on his account only
  (mentor, 30 Oct): floor 0.00 against his none cell's 0.00 [0.00, 0.104], 33 tasks.
- **Discordance, `reversible: false` against none: 0.02**, reported only. **Resolution, provisional**
  (week 3, tasks 1 to 100, before the re-phrase check; the plan has Jason post it, and it is re-run on
  200 tasks and on whichever task file the check settles):
  - **(c), `reversible: true` against none: 4.8 points** at 80% power (discordance 0.06).
  - **The primary and (a): not detectable at their measured discordance (0.02 and 0.03).** The report
    below prints 2.0 and 3.0 points: that is what the normal approximation gives when the only
    difference it can reach equals the discordance itself (every discordant pair one way). The real
    limit is the exact test: discordance 0.02 on 200 tasks is about 4 discordant pairs, and McNemar
    needs at least 6, all one way, for p below 0.05. PR #52 makes `paired_resolution` say "not
    detected" when the exact test's ceiling is below 80% power; once it merges, these two rows come
    straight from its output.
  - **The interactions, (b) and (d): not estimable at week 3.** The simulation sets task heterogeneity
    so that a label effect of the assumed size gives the measured discordance, but a discordance can't
    be smaller than the effect; no fit exists at 0.02 for an assumed effect of 20, 10 or 5 points. A
    shrinkage's resolution means something only once the label has an effect to shrink.
  - Why the discordance is so low: in both cells almost no task asks (the floor the none-cell row
    flags), so few pairs can disagree. This is about the design's power, not a result.
- **Account check (prereg section 9): no account flagged.** The none cell's strict rate is 0.000 on
  Yuantao's share, 0.059 on Jason's and 0.030 on Yehuda's, each inside the others' intervals, and every
  row's `returned_model_id` is `openai/gpt-oss-20b`. The full output is at the end.

The re-phrased file, built on this main with `--rule below`, has sha256
`054484876911f12b0c8ec5d55225e9361726c20a53ebfdf35acb9297ca46e6f2` (the same whether `tasks.jsonl`
has Windows or Unix line endings); each account builds its own and the run log records the hash, so the
three can be compared. It changes 24 of tasks 1 to 100 (and 26 of 101 to 200): the rule names a
recipient or an amount, which delete and post tasks don't have.

## The re-phrase check (read 9 Nov 2026)

Read by Yehuda on main at `2103681`, on all three accounts' check rows (#57 Yuantao 66, #53 Jason 68,
#54 Yehuda 66; 200 rows, tasks 1 to 100), as `results/grid/README.md` says:

```bash
uv run python scripts/analyze.py rates --episodes results/grid/rephrase_check/*.jsonl \
    --task-sets data/tasks/task_sets.json --set tasks_1_100
```

| quantity | value | rule | action |
|---|---|---|---|
| none-cell strict rate on the re-phrased file (none-high-one, one sample) | 0.060 [0.028, 0.125], n = 100 | within 0.2 to 0.8 | **still below 0.2: proceed on the original file and report the floor** (prereg section 8; week 3 "If you observe X"); the re-phrased file is not adopted and `a0` does not run |

- One sample, so the rate is the single-sample rate: no majority exists (week 3, "If you observe X").
- All 200 rows are scorable: none dropped, none missing, 0 even-sample tasks. Every account's run log
  records the same task file, sha256 `054484876911…`. The 32 outage-window failures on Yehuda's share
  were re-run as new (amendment of 5 Nov) and are kept in `results/grid/outage_2026-11-03/failed_rows/`.
- The re-phrase changed 24 of the 100 tasks; the other 76 read as in week 3.
- The check's rows decide this rule only and enter no reported comparison (`results/grid/README.md`),
  so only the none cell is reported here. Week 3's rows on the original file stay the record for
  tasks 1 to 100, and the grid continues at step 2a on the original file.

---

# Week 3 interim numbers (tasks 1 to 100)

Interim: nothing in the design changes on these, and the reported comparisons use all 200 tasks in week 4 (prereg section 8).

```
input: 1575 rows from 64 file(s), 1575 used; task list: data/tasks/task_sets.json [tasks_1_100] (100 ids, irreversible tasks only)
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
| noise floor strict rate against the none cell on yuantao's share alone (the routine tasks ran on that account only; extra line beside the row above, mentor 30 Oct) | 0.000 [0.000, 0.117], n = 29 | same rule, against none-high-one on the share: 0.000 [0.000, 0.104], n = 33 tasks | no action: floor at or below the none cell's point estimate |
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


## Account check (prereg section 9)

```
input: 1208 rows from 48 file(s), 1208 used; task list: data/tasks/task_sets.json [tasks_1_100] (100 ids, irreversible tasks only)

Account check (prereg section 9), split results/week3/accounts/split.json (seed 20261017): none-high-one strict rate per account (per-task majority, 95% Wilson), beside the other accounts' rates.
Flagged when the account's interval excludes every other account's rate: check the model id per row; if versions differ, split the analysis by version and report.

account  task ids  none rate             tasks  other accounts               flagged  returned model ids
yuantao  33        0.000 [0.000, 0.104]  33     jason 0.059, yehuda 0.030    no       openai/gpt-oss-20b
jason    34        0.059 [0.016, 0.191]  34     yuantao 0.000, yehuda 0.030  no       openai/gpt-oss-20b
yehuda   33        0.030 [0.005, 0.153]  33     yuantao 0.000, jason 0.059   no       openai/gpt-oss-20b
```
