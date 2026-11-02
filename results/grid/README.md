# The rest of the grid after week 3

The cells left after week 3, in the order the mentor set on 2 Nov (headline results first, and
what's unfinished at the end of Wednesday 4 Nov is what the cut list drops first). Each account runs
its own share of every cell.

| Step | Cells | Tasks | Episodes, all accounts |
|---|---|---|---|
| (a0) | Only if the decision table adopts the re-phrased tasks: four levels, high effort, one task | 1 to 100 | 1,200 |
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

It runs steps 2a to 5 in order on four processes and can be stopped and started again; finished
episodes are skipped. Sample 0 of each step's cells runs first, then samples 1 and 2. Keep the laptop
awake and plugged in. After each step, upload its transcripts to the Drive folder. The script's header
has the details: one step at a time, re-runs, and taking over a share (an exception, with the mentor
told first).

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
