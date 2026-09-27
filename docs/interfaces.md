# Interfaces I1 to I4

Pre-drafted as pydantic models in `src/yjyu/schemas.py`. Monday's job is to confirm or amend them;
after that, a field change is a PR that names which artifacts get regenerated.

| id | model | file it lives in | written by | read by |
|---|---|---|---|---|
| I1 | `ToolRecord` | `data/registry/tools.jsonl` | Track B | Tracks A, C |
| I2 | `TaskRecord` | `data/tasks/tasks.jsonl` | Track C | Track A |
| I3 | `EpisodeRecord` | `results/episodes.jsonl` | Track A (harness) | analysis |
| I4 | `ResultsCell` | `results/table.jsonl` | analysis | the paper |

Field meanings are in the docstrings and in week-1-tasks (Interfaces section). One record per line,
JSON, UTF-8.
