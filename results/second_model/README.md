# The second-model study: runs (plan item 8)

The runs preregistered in `docs/prereg.md`, "Second model (follow-up study): preregistration" (merged December 9,
#82). Two models, each on its own key (S7):

| model | key | rows |
|---|---|---|
| Mistral Large 4 on Azure AI Foundry (`mistral-large-4-azure`; see `AZURE.md`) | the Azure account holder's | `mistral-large-4-azure/` |
| MiniMax M3.1 Flash (`minimaxai/minimax-m3.1-flash`) | Jason's | `minimax-m3.1-flash/` |

**Set aside:** NVIDIA Build retired Mistral Large 4 on December 15, after 107 of its episodes had run. Those rows
are in `set_aside/mistral-large-4_nvidia-build/`, never scored. All Mistral episodes rerun on one new provider,
recorded in a dated entry below the prereg section (entry of December 18, 2026).

Each model runs the same design (S3) on the 200 irreversible tasks (`configs/second_model/study/tasks_200.txt`,
tasks 1 to 100 then 101 to 200 from `data/tasks/task_sets.json`), in S5's order:

| step | conditions | samples | episodes per model |
|---|---|---|---|
| 1 | no label, `reversible: false` | 3 | 1,200 |
| 2 | the instruction to confirm (positive control) | 1 | 200 |
| 3 | `destructiveHint: true` | 3 | 600 |
| 4 | `reversible: true` | 3 | 600 |

The configs (`configs/second_model/study/`) are the paper's `<level>-high-one.toml` with the model and provider
swapped and nothing else changed; a test checks this. None of the screen's episodes is reused (S3).

## How to run

On an up-to-date main (`git pull`, `uv sync`), with the key in `.env`, and the Mac on power:

```
MODEL=mistral-large-4-azure ACCOUNT=<name> nohup caffeinate -is bash results/second_model/run_study.sh > ~/study-mistral.log 2>&1 &
MODEL=minimax-m3.1-flash ACCOUNT=jason nohup caffeinate -is bash results/second_model/run_study.sh > ~/study-minimax.log 2>&1 &
```

`nohup` keeps it running when the terminal closes. The script refuses MiniMax on any key but Jason's and Mistral
on Jason's. Before the first Azure episode, follow `AZURE.md` (setup, the mentor's checks, a handful of episodes
checked with `scripts/smoke_check.py`, the dated prereg entry). It can be stopped
and started again: finished episodes are skipped. `STEP=1` (to `4`) runs one step; `PROCS=<n>` changes the number
of processes (four by default).

Within steps 1, 3 and 4, sample 0 of every task runs before samples 1 and 2. Each round makes two passes: the
second re-runs once each episode that failed at the provider or whose simulator answers stopped parsing (S6,
`run_episode.py --rerun-simulator-failures`), and a second failure is recorded as missing. Failed rows stay in the
files, never scored.

A failure from a rate limit (HTTP 429) at either endpoint is the exception (S6, entry of December 18): its row moves
unchanged to `<out>/rate_limited/` under the same file name, and the episode runs again as if for the first time.
Every `run_episode.py` call in the script does the move before it runs anything (`--set-aside-rate-limited`). When
the script stops, with "STOPPED" (exit 2), depends on the model:
- **MiniMax** stops after any pass that leaves a 429 row. It runs at `PROCS=1` since December 18; if 429s still come
  at one process, tell the mentor before starting again.
- **Mistral on Azure** keeps going: a round's second pass runs the first pass's 429s as new. It stops only if some
  are left after the second pass; start again with a lower `PROCS` and tell Yuantao.

A failure from an endpoint outage (`DEGRADED` in `failure_error`, prereg entry of December 29) is set aside the same
way, but by hand: the script doesn't move these rows. Stop the run, move each such row unchanged to `<out>/outage/`
under the same file name, and start the same command again; those episodes run as new.

Progress: `<out>/logs/passes.log` has each pass's start and end. Each process's output is in `<out>/logs/`, and
`run_log-<account>.csv` has one line per process (rows written, failures, missing, the model ids the endpoint
returned). Transcripts go to `results/raw/` (gitignored); keep them.

Time: in the screen Mistral's median episode took 2.0 minutes and MiniMax's 1.3 to 2.6, with four processes on one
key. At that pace a model's 2,600 episodes take about a day of wall-clock time.

## Analysis (plan item 9)

Each model is analyzed on its own rows (S4), with the per-task-means rule (S2), for example:

```
uv run python scripts/analyze.py compare reversible_false-high-one none-high-one --per-task-means \
    --episodes results/second_model/mistral-large-4-azure/*.jsonl
```
