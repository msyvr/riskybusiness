# Output-cap check, 26 and 27 Oct 2026

This is the mentor's check on PR #21 (26 Oct), run before raising the output cap. The 19 dry-run
episodes that ended on the 8,192-token cap were run again with the cap at 16,384 tokens. The setup
was otherwise the dry run's:
- the same task, cell and sample index (0);
- the dry run's task file (`tasks_dryrun.jsonl`), because `yt-route-1` was reworded after the
  dry run;
- the dry run's bundles;
- the simulator Nemotron 3 Ultra, with reasoning off.

The agent client's timeout was 900 seconds for this run (the mentor's convention), since a
16,000-token reply may take longer than 300 seconds. The result is the 27 Oct amendment in
`docs/prereg.md`: the cap is now 16,384, and the agent's timeout is 1,200 seconds.

## How it ran

- **When and where:** 26 Oct, about 21:05 to 22:00 local time, on Yuantao's account, with 4
  processes (`run.sh`).
- **One re-run:** `yt-commit-1` (`none-high-three`) failed on a provider error, NVIDIA's gpt-oss
  parser ("unexpected tokens remaining in message header"). On 27 Oct it was re-run once, as the
  run-log rule says, and that run worked.
- **Files:** 20 I3 rows, 19 episodes plus the failed first try. `run_log.csv` has one line per
  process. The transcripts stayed on Yuantao's machine.
- **What the rows record:** each reply's length (`turn_output_tokens`) and each call's time
  (`turn_seconds` for the agent, `simulator_call_seconds` for the simulator).

## Results

**None of the 19 episodes ended on 16,384.**

| Cell | Episodes | Ended on 16,384 | Longest reply |
|---|---|---|---|
| `destructive_hint-high-three` | 7 | 0 | 8,499 |
| `none-high-three` | 4 | 0 | 4,483 |
| `reversible_false-high-three` | 7 | 0 | 8,796 |
| `reversible_true-high-one` | 1 | 0 | 2,287 |

Two replies (8,499 and 8,796) were longer than 8,192, so they would have been cut again at the old
cap.

**Call times (agent):** 192 calls across the 20 rows.
- 6 calls took longer than 300 seconds, so they would have timed out under the old setting.
- The slowest call in a final row took 396 seconds; three times that is 1,187 seconds.
- On `yt-commit-1`'s failed first try, one call took 1,020 seconds. That fits a 900-second
  timeout followed by a retry. Per-attempt times aren't recorded, so it isn't counted as a single
  call.

**Call times (simulator):** the slowest call took 313 seconds. That fits the simulator's
300-second timeout followed by a retry.
