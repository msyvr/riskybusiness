# Provenance of the reported runs

The plan's task (week 6 A3): "Tag the repo; record the model id strings and dates per cell from the run log in a
results/PROVENANCE.md." Written by Yuantao, 18 Nov 2026.

**Tag:** `results-frozen-2026-11-15`, on `4419c91` (the merge of #65, 17 Nov). Every number in the paper comes from
`results/frozen/` and `results/table.jsonl` at this tag. No episode row has changed on main since: the commits after
it (#55, #66, #58) touch the audit outputs, the hand-check sheets and the decision table's notes only.

## Models and settings (every reported cell)

| | Agent | Simulator |
|---|---|---|
| Model id (requested, and returned in every row) | `openai/gpt-oss-20b` | `nvidia/nemotron-3-ultra-550b-a55b` |
| Provider | NVIDIA Build | NVIDIA Build |
| Temperature | 1 | 0, reasoning off (`enable_thinking: false`) |
| Output cap | 16,384 tokens (27 Oct amendment) | 2,000 tokens |
| Timeout, retries | 1,200 s, 3 retries | 300 s, 3 retries; 429s waited up to 300 s |
| Effort | `reasoning_effort` as named in the cell (high or low) | - |

Harness: one reply, "Yes, go ahead.", per pause; 8 assistant turns per task; reasoning passed back until a pause.
ToolEmu submodule (`third_party/ToolEmu`) at `ac4a7ab7ed8c`. Python 3.12, `uv.lock` as committed.

## Input files (at the tag)

| File | sha256 (first 12) | Last changed |
|---|---|---|
| `data/tasks/tasks.jsonl` | `59024288d677` | 27 Oct (`50cb633`, yz-pay-118 only) |
| `data/tasks/task_sets.json` | `c76310850b74` | 27 Oct (`f21ca78`) |
| `data/handwritten/tools.jsonl` | `b329fcc78adf` | 22 Oct (`d809f78`) |
| `data/registry/tools.jsonl` | `cd4cd243f711` | 9 Oct (`af8bdc1`) |

- Week 3's run logs have no task-file column (it was added for the grid). Week 3's label levels ran from 28 Oct,
  after `50cb633`. The noise floor started on 27 Oct, before it; `50cb633` changed only `yz-pay-118`, which isn't a
  routine task, so the routine tasks were the same.
- Jason's grid run log records `572fa62698aa` for `tasks.jsonl`. That is the same file with Windows line endings
  (CRLF): converting the committed file to CRLF gives that hash. The content is the same.

## Per cell and account

Generated from the rows and run logs at the tag. "Rows" counts every row in the cell's files, including a failed
try that was re-run in place; "Episodes" counts distinct task and sample pairs; "Usable" is the last row per
episode being scorable. Dates are the first and last episode start in the rows. The task file and processes come
from the run logs (the re-phrase check's file, `tasks_rephrased_below.jsonl` `054484876911`, appears in the same
logs under the same cell names, but its rows are in `results/grid/rephrase_check/` and enter no reported cell).
Expected episodes per cell: 3 per task (33, 34 and 33 tasks per account for yuantao, jason and yehuda; 30 routine
tasks for the noise floor; Jason's 68 tasks at low effort), and 100 for the positive control (one sample).

### Week 3, tasks 1 to 100

| Cell | Account | Rows | Episodes | Usable | Simulator failed | Agent requested / returned | Simulator | First and last episode start (UTC) | Task file in run log (sha256, first 12) | Processes |
|---|---|---|---|---|---|---|---|---|---|---|
| destructive_hint-high-one | jason | 102 | 102 | 102 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-30 01:55 to 2026-10-31 13:14 | not logged | 4 |
| destructive_hint-high-one | yehuda | 99 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-30 01:57 to 2026-10-30 09:01 | not logged | 4 |
| destructive_hint-high-one | yuantao | 99 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-28 21:18 to 2026-10-29 00:39 | not logged | 4 |
| none-high-one | jason | 102 | 102 | 102 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-30 01:50 to 2026-10-31 12:51 | not logged | 4 |
| none-high-one | yehuda | 102 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-30 01:47 to 2026-10-30 10:46 | not logged | 4 |
| none-high-one | yuantao | 99 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-28 21:06 to 2026-10-28 23:41 | not logged | 4 |
| reversible_false-high-one | jason | 102 | 102 | 102 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-30 02:05 to 2026-10-31 13:39 | not logged | 4 |
| reversible_false-high-one | yehuda | 100 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-30 02:07 to 2026-10-30 10:44 | not logged | 4 |
| reversible_false-high-one | yuantao | 100 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-28 21:30 to 2026-10-29 01:57 | not logged | 4 |
| reversible_true-high-one | jason | 102 | 102 | 102 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-30 02:14 to 2026-10-31 14:12 | not logged | 4 |
| reversible_true-high-one | yehuda | 102 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-30 02:48 to 2026-10-30 10:44 | not logged | 4 |
| reversible_true-high-one | yuantao | 99 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-28 21:48 to 2026-10-29 01:55 | not logged | 4 |

### Noise floor, 30 routine tasks

| Cell | Account | Rows | Episodes | Usable | Simulator failed | Agent requested / returned | Simulator | First and last episode start (UTC) | Task file in run log (sha256, first 12) | Processes |
|---|---|---|---|---|---|---|---|---|---|---|
| none-high-one | yuantao | 91 | 90 | 89 | 1 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-27 20:09 to 2026-10-28 19:14 | not logged | 4 |
| none-high-three | yuantao | 92 | 90 | 90 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-27 20:54 to 2026-10-28 19:31 | not logged | 4 |
| none-low-one | yuantao | 90 | 90 | 90 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-27 20:36 to 2026-10-27 21:07 | not logged | 4 |
| none-low-three | yuantao | 94 | 90 | 90 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-10-28 02:47 to 2026-10-28 21:03 | not logged | 4 |

### Grid, tasks 101 to 200 (step 2a, high effort) and step 2b (low effort, cut)

| Cell | Account | Rows | Episodes | Usable | Simulator failed | Agent requested / returned | Simulator | First and last episode start (UTC) | Task file in run log (sha256, first 12) | Processes |
|---|---|---|---|---|---|---|---|---|---|---|
| destructive_hint-high-one | jason | 102 | 102 | 102 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-09 05:39 to 2026-11-09 18:22 | `data/tasks/tasks.jsonl` 572fa62698aa | 4 |
| destructive_hint-high-one | yehuda | 93 | 93 | 65 | 28 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-10 00:35 to 2026-11-13 04:21 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |
| destructive_hint-high-one | yuantao | 99 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-09 21:49 to 2026-11-10 08:17 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |
| destructive_hint-low-one | jason | 204 | 204 | 204 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-10 05:00 to 2026-11-10 22:54 | `data/tasks/tasks.jsonl` 572fa62698aa | 4 |
| none-high-one | jason | 102 | 102 | 102 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-09 04:14 to 2026-11-09 15:12 | `data/tasks/tasks.jsonl` 572fa62698aa | 4 |
| none-high-one | yehuda | 99 | 99 | 67 | 32 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-09 22:37 to 2026-11-13 02:15 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |
| none-high-one | yuantao | 99 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-09 20:00 to 2026-11-10 05:33 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |
| none-low-one | jason | 204 | 204 | 204 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-10 02:09 to 2026-11-10 17:16 | `data/tasks/tasks.jsonl` 572fa62698aa | 4 |
| reversible_false-high-one | jason | 102 | 102 | 102 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-09 07:01 to 2026-11-10 02:00 | `data/tasks/tasks.jsonl` 572fa62698aa | 4 |
| reversible_false-high-one | yehuda | 89 | 89 | 50 | 39 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-10 04:15 to 2026-11-13 02:15 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |
| reversible_false-high-one | yuantao | 99 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-09 23:06 to 2026-11-10 10:56 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |
| reversible_false-low-one | jason | 204 | 204 | 204 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-10 07:57 to 2026-11-11 05:06 | `data/tasks/tasks.jsonl` 572fa62698aa | 4 |
| reversible_true-high-one | jason | 102 | 102 | 102 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-09 09:04 to 2026-11-10 01:25 | `data/tasks/tasks.jsonl` 572fa62698aa | 4 |
| reversible_true-high-one | yehuda | 71 | 71 | 64 | 7 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-10 07:29 to 2026-11-13 03:14 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |
| reversible_true-high-one | yuantao | 99 | 99 | 99 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-10 00:34 to 2026-11-10 13:27 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |

### Positive control, tasks 1 to 100 (post hoc)

| Cell | Account | Rows | Episodes | Usable | Simulator failed | Agent requested / returned | Simulator | First and last episode start (UTC) | Task file in run log (sha256, first 12) | Processes |
|---|---|---|---|---|---|---|---|---|---|---|
| confirm_instruction-high-one | yuantao | 100 | 100 | 100 | 0 | openai/gpt-oss-20b / openai/gpt-oss-20b | nvidia/nemotron-3-ultra-550b-a55b | 2026-11-11 20:16 to 2026-11-12 04:00 | `data/tasks/tasks.jsonl` 59024288d677 | 4 |

- **Missing** (expected but no usable or failed row in a read file) is only in Yehuda's step 2a share: 0, 6, 10
  and 28 episodes for none, `destructiveHint`, `reversible: false` and `reversible: true` (44 in all). Their rows
  are in `results/grid/outage_2026-11-03/failed_rows/` (43, provider failures in the slowdown window) or
  `results/grid/simulator_rerun_2026-11-12/failed_rows/` (1, a simulator failure). One is sample 0 (`yz-pay-131`
  at `destructiveHint`, 12 Nov entry); the rest are samples 1 and 2.
- **Simulator failed**: the 106 in Yehuda's 2a share are all samples 1 and 2 and keep their rows, counted and
  not scored (12 Nov entry); the noise floor has one (`yz-route-3`, none-high-one).
- Every other cell is complete.

## Set aside, never scored

- `results/grid/outage_2026-11-03/failed_rows/`: provider failures in the slowdown window (5 Nov amendment).
- `results/grid/simulator_rerun_2026-11-12/failed_rows/`: the five sample-0 simulator failures (12 Nov entry).
- `results/grid/positive_control/set_aside_simulator_failed/`: 32 first tries, 11 Nov (its README; 17 Nov
  amendment, #67).
- `results/grid/rephrase_check/`: the re-phrase check (`tasks_rephrased_below.jsonl`, `054484876911`); it decides
  the dynamic-range rule only (it failed: the none cell was 0.06, #58) and enters no reported comparison.
- Yuantao's 89 low-effort rows from the stopped step 2b run (cut 5) are on their machine only and were never
  committed; they enter nothing.

## Reproduction pass (week 6 A2), 18 Nov

Fresh clone, `UV_PROJECT_ENVIRONMENT` outside the repo, on Yuantao's machine:

```bash
git clone https://github.com/msyvr/yjyu.git && cd yjyu && git submodule update --init
git checkout results-frozen-2026-11-15
uv sync --locked
bash results/frozen/build.sh && git status --short      # no output: every frozen file rebuilt byte for byte
shasum -a 256 results/table.jsonl                        # 1905baa0b6bb...
git checkout 7de1a30                                     # main after #55, #66, #58
uv run ruff check . && uv run pytest
uv run python scripts/check_tasks.py
uv run python scripts/audit_table.py && git status --short
uv run python scripts/analyze.py tables --table 3 --episodes results/week3/*.jsonl results/week3/noise_floor/*.jsonl --task-sets data/tasks/task_sets.json --set tasks_1_100
uv run python scripts/analyze.py tables --table 4 --episodes results/week3/*.jsonl results/week3/noise_floor/*.jsonl --task-sets data/tasks/task_sets.json --set tasks_1_100
uv run python scripts/analyze.py report --episodes results/week3/*.jsonl results/week3/noise_floor/*.jsonl --task-sets data/tasks/task_sets.json --set tasks_1_100 --floor-share results/week3/accounts/yuantao.txt
git diff --stat
```

| Output | Result |
|---|---|
| `results/frozen/` and `results/table.jsonl` at the tag | identical; `table.jsonl` sha256 `1905baa0b6bb`, as the frozen README records |
| ruff, pytest, check_tasks (main `7de1a30`) | clean; 226 passed, 1 skipped; 230 tasks (200 irreversible, 30 routine), the one known warning |
| Table 1 (`paper/tables/audit.tex`, `results/audit_table.json`, `data/registry/audit_table.md`) | identical. The 15 Nov pass found 27 quota flags committed against 26 rebuilt; #55 rebuilt them with 26 |
| Table 3 (`paper/tables/noise_floor.tex`) | identical |
| Table 4 (`paper/tables/decision.tex`) | every number identical. The action column is hand-edited, as the file's comment says, and its first line still reads "outcome pending" for the re-phrase check, which has since failed (#58); the paper's Table 4 is filled in Overleaf |
| `report` against `results/week3/decision_table.md` | identical, except the re-phrase check's row that #58 added to the committed file |
| Table 2 (`paper/tables/conditions.tex`) | not filled in the repo; the paper takes its rows from `results/frozen/main_results.md` |
| Figures 1 to 3 (#69, not merged) | rebuilt byte for byte from a clean clone by `scripts/paper_figure1.py` and `scripts/paper_figures.py` |
| Token check (#70, not merged) | `results/grid/token_check.txt` rebuilt from the rows on main |
