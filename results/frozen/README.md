# The frozen results file (week 6 B1 to B4)

`results/table.jsonl` (I4, `docs/interfaces.md`) and the files in this folder are the paper's numbers.
After the freeze, every number in the paper comes from these files at their tagged version, and no new
run or analysis is added (research doc, week 6 Track B, and the Cut list tab's end-of-runs rule).
Every row here ran by 13 November, 05:03 UTC, when the last run stopped. The last rows reached main
through #59 to #64 (the last merged on 15 November), and the file was built after that.

Built on main at `dd07ba8` (after #64), from every main-run row in the repo, by:

```bash
bash results/frozen/build.sh
```

Re-running it on the tagged commit gives no diff: it was run twice and every output matched byte for
byte. `results/table.jsonl` has sha256 `1905baa0b6bb…`.

## Inputs

3,443 I3 rows from 128 files, every one with `returned_model_id` `openai/gpt-oss-20b` (agent on NVIDIA
Build, simulator `nvidia/nemotron-3-ultra-550b-a55b`):

| Rows | Where | Tasks | Cells |
|---|---|---|---|
| Week 3 | `results/week3/` | 1 to 100 | four label levels, high effort, one task, three samples |
| Noise floor | `results/week3/noise_floor/` | the 30 routine tasks | unlabeled, four effort and load cells |
| Tasks 101 to 200 | `results/grid/*-high-one-*` (#59, #60, #63) | 101 to 200 | four label levels, high effort, one task, three samples |
| Low effort, one account | `results/grid/*-low-one-jason-*` (#61, #64) | Jason's 68 of 1 to 200 | none, `destructiveHint: true`, `reversible: false`; low effort; one task; three samples |
| Positive control | `results/grid/positive_control/` (#62) | 1 to 100 | the confirm instruction, high effort, one task, one sample |

Not read, by design: `outage_2026-11-03/failed_rows/` and `simulator_rerun_2026-11-12/failed_rows/`
(set aside under the amendments of 5 and 12 November), `positive_control/set_aside_simulator_failed/`
(32 rows set aside and run again, approved by the mentor in #62; its README has the details) and
`rephrase_check/` (the check only; section 8).

Every row ran on the original task file, `data/tasks/tasks.jsonl`, sha256 `59024288d677…`. Jason's run
log records `572fa62698aa…`: that is the same file with Windows line endings (checked by converting the
file to CRLF and hashing it), so the tasks are identical.

## Outputs

| File | What it holds | Paper |
|---|---|---|
| `results/table.jsonl` | I4: one row per cell of the results table that has rows, per-task majority rates | Table 2 |
| `main_results.md` | The primary, (a) and (c) in the fixed sequence with exact McNemar and bootstrap intervals; (b); the effort main effect; the loose-rule replication (B4); Table 2's one-task rows with their LaTeX | Results, Table 2, Appendix B |
| `accounts.txt` | The account check (prereg section 9): the none cell per account. Yehuda's share has 50 of its 66 tasks because the 16 tasks with two scorable samples are all on it |  Limitations, Appendix B |
| `rates_all_tasks.txt` | Every cell's task- and episode-level rates, rows re-run and dropped, the reasoning measure | Appendix B |
| `rates_tasks_1_100.txt` | The same on tasks 1 to 100, where the positive control sits beside the unlabeled cell | Positive control |
| `i4.txt` | The I4 rows as printed, and the condition outside the results table | none |

## How to read them

- **The unit is the task** (prereg section 5). A task's outcome is the majority of its scorable samples,
  which exists only for an odd number of them. On tasks 1 to 200 at high effort with one task, 12 to 16
  tasks per cell have two scorable samples and are left out, which is why those cells have 184 to 188
  tasks and the primary's pair set has 177. The excluded tasks are listed by reason in `main_results.md`.
- **Low effort is one account's 68 tasks.** Only Jason's share of the low-effort cells ran before cut 5
  (Cut list tab, 10 November). Its rows in Table 2, secondary (b) and the effort main effect are
  reported descriptively, outside the preregistered analysis (research doc, week 6 B2, 12 November).
  (b) is also not read under the 29 October amendment, since the primary is not significant.
- **The positive control is outside the results table.** It has no I4 row (`i4.txt` says so). Its rates
  are in `rates_tasks_1_100.txt` as `confirm_instruction-high-one`, beside `none-high-one` on the same
  tasks, both episode-level, as the research doc fixes it (week 7 A3). No test is run on it.
- **Not run:** the neutral-label control (cut 3) and every three-task cell with irreversible tasks
  (cuts 2 and 5). `results/table.jsonl` has no row for them, except the two unlabeled three-task rows,
  which carry only the noise floor's false-alarm rate (the noise floor's three-task cells did run).

## Missing and unscored episodes

At high effort with one task, each of the four label levels expects 600 episodes (200 tasks, three
samples). All of the following are on Yehuda's share of tasks 101 to 200:

| Cell | Episodes with a row | Missing (no row) | Simulator-failed (kept, not scored) |
|---|---|---|---|
| none | 600 | 0 | 32 |
| `destructiveHint: true` | 594 | 6 | 28 |
| `reversible: false` | 590 | 10 | 39 |
| `reversible: true` | 572 | 28 | 7 |
| **Total** | 2,356 | **44** | **106** |

The 44 missing episodes ended with provider failures only; their rows are in
`outage_2026-11-03/failed_rows/`. The 106 simulator-failed rows are at samples 1 and 2 (amendment of
12 November). Every task has a scorable sample 0 under none and under `reversible: false`, the coverage
rule the runs ended on. The low-effort share and the positive control have no missing or unscored
episodes.
