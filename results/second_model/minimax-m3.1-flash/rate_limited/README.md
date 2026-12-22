# MiniMax rows set aside for a rate limit (HTTP 429)

Rows whose provider failure was a rate limit, moved here unchanged, under the file names they had one folder up
(`docs/prereg.md`, S6, entry of December 18, 2026). Such an episode is treated as not yet run: `run_episode.py`
reads only the files one folder up, so the episode runs again as if for the first time. These rows are counted
and reported, never scored.

| file | rows |
|---|---|
| `minimax-m3.1-flash-none-high-one-part0.jsonl` | 12 |
| `minimax-m3.1-flash-none-high-one-part1.jsonl` | 12 |
| `minimax-m3.1-flash-none-high-one-part2.jsonl` | 10 |
| `minimax-m3.1-flash-none-high-one-part3.jsonl` | 8 |

All 42 are step 1, no label, sample 0, from the first start on Jason's key with the script's four processes
(`started_at` December 15, 01:04:48 to 01:07:56 UTC; the run was stopped after about four minutes). Each has
`provider_failed` = 1, `failed_endpoint` = `agent` and `failure_error` =
`RateLimitError: Error code: 429 - {'status': 429, 'title': 'Too Many Requests'}`. They were selected by
`provider_failed` = 1 and `429` in `failure_error`, and nothing else. The other 4 episodes of that start have
usable rows and stay one folder up. The transcripts are in `results/raw/` (gitignored), on Jason's Mac.
