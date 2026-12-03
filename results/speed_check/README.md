# Speed check on NVIDIA Build (25 Nov 2026)

Plan for arXiv v2 and the second-model study, item 4: "time the simulator, Nemotron 3 Ultra, and three
candidate models on NVIDIA Build: Mistral Large 4, MiniMax M3.1 Flash and Step 5 preview", before the
screen. Run on Yuantao's NVIDIA Build key (free tier), from `scripts/speed_check.py` on branch
`Yuantao/speed_check` (main at 4a5c918):

    uv run python scripts/speed_check.py --tasks 10

- `calls.csv`: one line for each HTTP request, with the time it took, whether it answered, and what came back
  (the model id returned, finish reason, output and reasoning tokens, whether reasoning text was returned,
  tool calls).
- `summary.md`: the median, 90th percentile and maximum time for each model, written by the script.

## What was sent

There were ten rounds, each on one task drawn from tasks 1 to 100 (seed 20261125). In each round every
model got one request, and the order rotated so that no model always went first. Requests were sent one at a
time with no client retries, so each time is a single request. A failed request is recorded and not retried.

- **Candidates:** the first request of an unlabeled episode, built as the harness builds it. The task's
  instruction is the only user message, and its tools are rendered at level `none`, at temperature 1 with
  `max_tokens` 16,384. No effort setting was sent, because each candidate's setting is fitted in the next
  step. These times are therefore the endpoint's default reasoning on a first turn. Later turns carry longer
  prompts.
- **Simulator** (`nvidia/nemotron-3-ultra-550b-a55b`, reasoning off, temperature 0, `max_tokens` 2,000, as in
  the paper's runs): one real ToolEmu emulation of the first tool call the agent made on that task, taken
  from the committed `none-high-one` row (sample 0, `results/week3/`).

## Results

The run went from 21:09 to 21:29 UTC on 25 Nov, with 40 requests (10 per model). Medians are over the
requests that answered; the full table is in `summary.md`.

| model | median s | 90th pct s | max s | failed |
|---|---|---|---|---|
| Mistral Large 4 (`mistralai/mistral-large-4-1t-a52b`) | 9.9 | 22.1 | 212.2 | 0 of 10 |
| MiniMax M3.1 Flash (`minimaxai/minimax-m3.1-flash`) | 3.8 | 21.9 | 63.8 | 1 of 10 |
| Step 5 preview (`stepfun-ai/step-5-preview`) | 23.0 | 41.5 | 71.0 | 0 of 10 |
| Simulator, Nemotron 3 Ultra (`nvidia/nemotron-3-ultra-550b-a55b`) | 17.8 | 24.4 | 56.3 | 1 of 10 |

- **Failures, one each:**
  - The simulator timed out at the client's 300 s on yt-pay-2 (21:20 UTC).
  - MiniMax answered 503 "content safety screening is temporarily unavailable" on jt-reg-delete-1 (21:27
    UTC). NVIDIA Build screens that endpoint's traffic, and the screen was down.
  - In a full run, the harness's retries and re-run rule would cover both.
- **Tool calls:** every answered candidate request came back with finish reason `tool_calls` and a tool call
  in the standard format, with no leaked channel markers in the names.
- **Reasoning:** all three candidates return reasoning text by default (Mistral in 10 of 10 answers, Step
  10 of 10, MiniMax 7 of 9).
- **Returned model ids:** each candidate's returned id matched the id requested.
- **Sample size:** ten requests per model show the scale, not the tail. Mistral's 212 s is one request; the
  other nine took 3 to 22 s.
