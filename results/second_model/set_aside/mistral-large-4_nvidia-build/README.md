# Set aside: Mistral Large 4 on NVIDIA Build (December 10 to 17, 2026)

These rows are kept unchanged, counted and reported, and never scored (docs/prereg.md, the second-model
section's entry of December 18, 2026).

- **What ran:** `results/second_model/run_study.sh` with `MODEL=mistral-large-4 ACCOUNT=yuantao`, on NVIDIA
  Build (`mistralai/mistral-large-4-1t-a52b`, Yuantao's key), from 01:52 UTC on December 11 (8:52 pm ET
  December 10).
- **Rows:** 107 episodes, all in step 1's first round: no label, sample 0, on 107 of the 200 tasks. There are no
  provider failures, no simulator failures and no truncated replies, and every row's `returned_model_id` is
  `mistralai/mistral-large-4-1t-a52b`. All 107 transcripts are in `results/raw/` (gitignored) on Yuantao's
  machine.
- **Why it stopped:** the laptop shut down at 03:00 UTC on December 11 (10:00 pm ET December 10), about an hour
  in, which ended the run. The last episode started at 02:54 UTC. No run-log line was written, since the
  processes were killed before they finished.
- **Why it can't resume:** NVIDIA Build retired the model on December 15, 09:00 UTC. The restart at 01:14 UTC
  on December 18 got `410 Gone` on every request ("The model 'mistralai/mistral-large-4-1t-a52b' has reached its
  end of life on 2026-12-15T09:00:00Z and is no longer available."), wrote no rows and ended within a minute.
  The tracebacks are in `logs/` on Yuantao's machine (gitignored, like every `*.log` file).

Committed: the four `*.jsonl` row files and the task lists the script made (`lists/`). The process and pass logs,
covering both the December 11 start and the December 18 restart, stay in `logs/` on Yuantao's machine.
