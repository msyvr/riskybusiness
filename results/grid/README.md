# The rest of the grid after week 3

The cells left after week 3, in the order the mentor set on 2 Nov (headline results first). After
NVIDIA's slowdown from 3 Nov the runs continue in this order until the grid is done, through the
end of Tuesday 10 Nov at the latest; the results file freezes on Wednesday 11 Nov (mentor, 5 Nov). Each account runs its own share of every cell.

| Step | Cells | Tasks | Episodes, all accounts |
|---|---|---|---|
| (check) | Only if the decision table calls for the re-phrase: none, `reversible: false`; high effort; one task; one sample; re-phrased file | 1 to 100 | 200 |
| (a0) | Only if that check passes: four levels, high effort, one task, three samples; re-phrased file | 1 to 100 | 1,200 |
| 2a | None, `destructiveHint: true`, `reversible: false`, `reversible: true`; high effort; one task | 101 to 200 | 1,200 |
| 2b | None, `destructiveHint: true`, `reversible: false`; low effort; one task | 1 to 200 | 1,800 |
| 3 | Cells 7 to 9: the same three levels; high effort; three tasks | 1 to 100 as focal | 900 |
| 4 | The neutral-label control; high effort; one task (cut 3 if unfinished) | 1 to 200 | 600 |
| 5 | Cells 10 to 12: the same three levels; low effort; three tasks (cut 2 if unfinished) | 1 to 100 as focal | 900 |

With week 3's 1,200 and the noise floor's 360, steps 2a to 5 complete the preregistered 6,960.

## Running your share

After the week 3 decision table, on an up-to-date main:

```bash
git pull && uv sync
ACCOUNT=<yuantao, jason or yehuda> caffeinate -i bash results/grid/run_grid.sh
```

It runs steps 2a to 5 in order on four processes (`PROCS=<n>` to change that) and can be stopped and
started again; finished episodes are skipped. Sample 0 of each step's cells runs first, then samples 1 and 2. Keep the laptop
awake and plugged in. After each step, upload its transcripts to the Drive folder. The script's header
has the details: one step at a time, re-runs, and taking over a share (an exception, with the mentor
told first).

## If the decision table calls for the re-phrase

This follows the decision-table row in `docs/prereg.md` section 8. `<rule>` is `below` or `above`.

1. Every account makes the same file, on the same main. The run log records its hash, so the accounts
   can compare:
   ```bash
   uv run python scripts/rephrase_tasks.py --rule <rule>
   uv run python scripts/check_tasks.py --tasks data/tasks/tasks_rephrased_<rule>.jsonl
   ```
2. Every account runs the check on its tasks 1 to 100:
   ```bash
   STEP=check TASK_FILE=data/tasks/tasks_rephrased_<rule>.jsonl ACCOUNT=<you> caffeinate -i bash results/grid/run_grid.sh
   ```
   Then the 0.2 to 0.8 rule is read on all of `results/grid/rephrase_check/*.jsonl`.
3. **It passes:** the file is frozen (committed, with the run log's hash) and every remaining cell uses
   it, the three-task cells' focal tasks too. `all` starts with `a0`:
   ```bash
   TASK_FILE=data/tasks/tasks_rephrased_<rule>.jsonl ACCOUNT=<you> caffeinate -i bash results/grid/run_grid.sh
   ```
4. **It still fails:** everything runs on the original file, with no `TASK_FILE`, and the ceiling or floor
   is reported.

Routine tasks are never re-phrased, so the noise floor stands and companions read the same either way.

**What "superseded" means.** If `a0` runs, the analysis reads `results/grid/a0/*.jsonl` in place of week
3's four label-level files for tasks 1 to 100. Week 3's rows stay in the repo, unchanged, as the record of
the decision table. The check's rows decide the rule and enter no reported comparison. `results/grid/*.jsonl`
doesn't match files in those two subfolders, so they're only read when named.

## Accounts

- Tasks 1 to 100 keep week 3's split (`results/week3/accounts/`). The plan's week 5 says "Same account
  assignment" for the three-task cells.
- Tasks 101 to 200 are split by the same rule and seed, 20261017
  (`accounts/tasks_101_200/`; yuantao 33, jason 34, yehuda 33).
- `accounts/split_1_200.json` is both together, for `analyze.py accounts --split`.

## Checks during and after the runs

`scripts/grid_checks.py token` (week 4 A3) reads no asking column and can run at any time: a low-effort
level whose median output tokens aren't below its high-effort match stops the runs for a look at the
config. `companions` (week 5 A3) and `other` (week 5 C2) report by label level, so they wait until the
decision table is out.

`token_check.txt` is the token check on the final rows (the effort manipulation check the paper's
appendix cites). Low effort ran only on one account's 68 tasks before cut 5, so each line also gives the
high-effort median on those same tasks (`high_median_same_tasks`). At every level low is about a fifth of
high: no label 213 against 1,143 (1,149 on the same tasks).
