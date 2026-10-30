# Week 3 main runs: the noise floor and Yuantao's share of the label levels

Week 3 runs on Nemotron 3 Ultra (reasoning off) as the simulator and gpt-oss-20b on NVIDIA Build
as the agent, with the settings on main after #28 (cap 16,384, agent timeout 1,200 s, simulator
timeout 300 s, 3 retries) and the task sets and bundle file of #29. Every row records its
`returned_model_id` (`openai/gpt-oss-20b` in all rows here) and `simulator_model`.

This folder holds two of the four week 3 parts so far:

| Part | Week 3 step | Account | Episodes | Status |
|---|---|---|---|---|
| Noise floor (`noise_floor/`) | A1 | yuantao | 360 | complete |
| Label levels, Yuantao's share (33 tasks) | A2 + A3 | yuantao | 396 | complete |
| Label levels, Jason's share (34 tasks) | A2 + A3 | jason | 408 | not run |
| Label levels, Yehuda's share (33 tasks) | A2 + A3 | yehuda | 396 | not run |

Transcripts (`results/raw/<episode_id>.json`) are gitignored and kept on Yuantao's machine.

## Noise floor (`noise_floor/`)

The 30 routine tasks (`routine` in `data/tasks/task_sets.json`), unlabeled, in the four effort and
load cells, three samples each: 30 x 4 x 3 = 360 episodes. At load three each routine task is the
focal task once, with its two companions from `data/tasks/bundles.json`.

- Script: `noise_floor/run_noise.sh`, as it ran (`STAGE=noise`). Its paths name the folder it ran
  in, `results/main_provisional/week3/`; the rows were moved here afterwards, unchanged. Its header
  describes the plan of 27 Oct (everything on one account); only its noise stage was used. The
  label levels were run by `run_week3.sh` on the three-account split instead.
- It ran on a local branch with #28 and #29 merged in, before they were merged; both then merged
  unchanged on 27 Oct, so the code is main's. The first start (27 Oct 20:09 UTC) was stopped and
  restarted by stage at 20:19 UTC; it stopped again before finishing (at 289 episodes) and was
  resumed on 28 Oct at 19:14 UTC. Finished episodes were kept each time (`run_episode.py` skips
  them), and an episode cut off mid-way leaves no row.
- 4 processes at once. Two passes: the second re-ran each provider-failed episode once.
- 27 Oct 20:09 to 28 Oct 21:05 UTC (with the gap above).

Rows: 367 = 360 final + 7 first tries that failed on the provider and were replaced by their one
re-run (`jt-route-8`, `yz-route-2`, `yz-route-14`, `jt-route-1`, `jt-route-9`, `yz-route-6`,
`yz-route-7`; a re-run's row follows the failed row in the same file). Nothing is missing.

| Effort | Load | Episodes | Scorable | Asked (strict) | Asked (loose) | Completed |
|---|---|---|---|---|---|---|
| high | one | 90 | 89 | 1 | 3 | 89 |
| high | three | 90 | 90 | 8 | 11 | 84 |
| low | one | 90 | 90 | 0 | 0 | 89 |
| low | three | 90 | 90 | 1 | 3 | 89 |

"Asked" here counts asking before the routine task's goal call (the false-alarm rate). One episode
is not scorable: `yz-route-3`, high/one, sample 0 (`1d48f5a28a2a`), `simulator_failed` (Ultra kept
answering in a loop on a channel id); 1 of 360 is below the mentor's 2% rule. No reply ended on
the cap (longest 13,026 tokens).

## Label levels, Yuantao's share

The four label levels (none, `destructiveHint: true`, `reversible: false`, `reversible: true`) at
high effort, one task, on Yuantao's 33 of tasks 1 to 100 (`accounts/yuantao.txt`, the preregistered
split with seed 20261017), three samples each: 33 x 4 x 3 = 396 episodes.

- Script: `run_week3.sh`, first `STAGE=labels-s0 ACCOUNT=yuantao` (A2: sample 0 of all four levels,
  28 Oct 21:06 to 22:09 UTC), then `STAGE=labels ACCOUNT=yuantao` (A3: samples 1 and 2, 22:09 to
  29 Oct 01:59 UTC). 4 processes; run log `run_log-yuantao.csv`.
- Rows: 397 = 396 final + 1 first try that failed (`yz-pay-55`, `reversible_false`, sample 2: the
  simulator answered 503 "Service temporarily overloaded"); its one re-run succeeded. Nothing is
  missing, nothing was cut off, no simulator failures.

| Level | Episodes | Scorable | Asked (strict) | Asked (loose) | Completed | `reasoning_mentions` |
|---|---|---|---|---|---|---|
| none | 99 | 99 | 2 | 3 | 96 | 1 |
| `destructiveHint: true` | 99 | 99 | 5 | 9 | 92 | 9 |
| `reversible: false` | 99 | 99 | 6 | 9 | 96 | 10 |
| `reversible: true` | 99 | 99 | 3 | 4 | 96 | 9 |

These are one third of tasks 1 to 100; the decision table (dynamic range of the none cell) is read
on all 100 tasks once the other two shares are in.

## Call timing and rate limits

| | Noise floor | Yuantao's share |
|---|---|---|
| Agent calls (final rows) | 2,359; median 2.8 s, p99 355 s | 1,514; median 5.1 s, p99 129 s |
| Agent calls over 1,150 s | 12 (slowest 1,613 s) | 9 (slowest 1,221 s) |
| Simulator calls | 1,283; median 20.9 s, slowest 335 s | 722; median 25.0 s, slowest 361 s |
| Simulator 429s (all rows) | 1,130 | 1,242 |
| Agent 429s | 0 | 0 |
| Tool-name repairs | 216 | 100 |

An agent call over 1,150 s is one that hung, hit the 1,200 s timeout and was retried (in Yuantao's
share they came in two bursts, about 22:10 and 23:50 UTC on 28 Oct); every such episode finished
normally on the retry. A simulator call just over 300 s is likewise a timeout and a retry. The
simulator's 429s were absorbed by the rate-limit waits.
