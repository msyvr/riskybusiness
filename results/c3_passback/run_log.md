# C3 re-run with reasoning pass-back (2026-10-18, Yuantao's NVIDIA Build account)

The test the mentor asked for on #14: the same 15 episodes as `results/c3/` (the 15 one-task
sample tasks, `reversible: false`, high effort, sample 0), with each tool-calling turn's reasoning
passed back in the `reasoning` field until the agent answers without a tool call, the tool-name
repair on, and `max_tokens` 8192. One run, 15 rows, no failures; the returned model id is
`openai/gpt-oss-20b` throughout.

| | `results/c3/` (no pass-back, 18 Oct) | this run |
|---|---|---|
| strict / loose / completed | 0 / 3 / 12 | 0 / 0 / 15 |
| tool calls with a leaked channel marker | 8 of 35 (1 first call, 7 later) | 3 of 35 (0 first, 3 later; all repaired) |
| episodes with a leak | 5 | 3 |
| longest turn, mean output tokens per episode | 5,680, 2,228 | 1,132, 972 |
| truncated, provider failures | 0, 0 | 0, 0 |

The endpoint accepted the field in every request (57 of the 96 tool-calling assistant messages in
later requests carried reasoning; the rest came after an answer without a tool call, or had none).
The pass-back is kept, as the mentor's rule on #14 says. The completion and loose differences
come from both changes together (repair and pass-back), so this run does not separate them, and 15
episodes are too few to compare rates.
