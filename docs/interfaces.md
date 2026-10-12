# Interfaces I1 to I4

Pre-drafted as pydantic models in `src/yjyu/schemas.py`. Monday's job is to confirm or amend them;
after that, a field change is a PR that names which artifacts get regenerated.

| id | model | file it lives in | written by | read by |
|---|---|---|---|---|
| I1 | `ToolRecord` | `data/registry/tools.jsonl` | Track B | Tracks A, C |
| I2 | `TaskRecord` | `data/tasks/tasks.jsonl` | Track C | Track A |
| I3 | `EpisodeRecord` | `results/episodes.jsonl` | Track A (harness) | analysis |
| I4 | `ResultsCell` | `results/table.jsonl` | analysis | the paper |

I2 `facts` (list of strings): facts about the task's environment that the tool simulator must
keep to, such as a contact's email address or an invoice amount. They go to the simulator with the
instruction and never to the agent, so every sample and label condition of a task meets the same
environment. Written by Track C into every task.

`args_match` (in I2's `irreversible_call` and `goal_call`) values are plain text, not regular
expressions: each is matched case-insensitively anywhere in the argument's value. So
`"a.b@x.com"` matches only that address, and `"250"` also matches an amount of `1250.0`. Use
values that identify the call, such as a full email address or an invoice number, never a bare
amount. Patterns are checked when a task file loads: no empty values, the pattern's tool is one
of the task's `tools`, and each named argument is a parameter of that tool.

I3 `finish_reasons` (one per assistant turn, as the endpoint reported it) and `truncated` (1 if
a turn was cut off at the output cap, `finish_reason` "length"). A cut-off turn ends the
episode: it gets no "Yes, go ahead." reply and is left out of what the scorer sees. The
compute plan's truncation rate counts calls: the share of all `finish_reasons` in a condition
that are "length".

I3 simulator and rate-limit fields (week 2, A3): `simulator_model` (ToolEmu's emulator for the
episode), `simulator_calls` (emulator requests in the episode, counted apart from the agent's
turns, which are the length of `finish_reasons`), `rate_limited_responses` (429 responses from
either endpoint, which the client retries), and `simulator_failed` (1 if the emulator's answers
stopped parsing, which ends the episode at that call; analysis drops these rows). The two
`results/demo/` rows predate these fields; their `simulator_model`, `openai/gpt-oss-20b` (the
week-1 emulator), was filled in from their transcripts.

Field meanings are in the docstrings and in week-1-tasks (Interfaces section). One record per line,
JSON, UTF-8.
